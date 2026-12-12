"""What the selection page reads: groups, one group's rows, stats and frames, as written by
`rewrite`. No sums, no bounds, no statistics here."""

import sqlite3
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from ..clock import local_iso
from ..spine import objects
from ..spine.rigs import titles
from ..units import MS_PER_S
from . import preview_read
from .aside import SetAside
from .formula import Measure
from .gestures import GroupKeys, key_text
from .rules import STARTS, Origin, Rule, Written, expression_layer, layered, setup_layered
from .shots import Shot, load

# Selection groups with object names, filter name and frames discarded by the rules.
_GROUPS = f"""
SELECT g.*, o.catalog_slug, {objects.NAME_COLUMNS}, fl.name AS filter_name,
       (SELECT COUNT(*) FROM selection_frames AS d JOIN frames AS x ON x.id = d.frame_id
        WHERE d.group_id = g.id AND d.draft = 0 AND d.state = 'discard'
          AND x.set_aside IS NULL) AS discard_by_rules
FROM selection_groups AS g JOIN objects AS o ON o.id = g.object_id
LEFT JOIN filters AS fl ON fl.id = g.filter_id
"""  # noqa: S608 - constant fragments of the spine
# Condition on `_GROUPS`: groups with a selection frame in the given night dates.
_IN_NIGHTS = """
WHERE EXISTS (SELECT 1 FROM selection_frames AS s JOIN frames AS f ON f.id = s.frame_id
              JOIN nights AS n ON n.id = f.night_id
              WHERE s.group_id = g.id AND s.draft = 0 AND n.night_date IN ({marks}))
"""


@dataclass(frozen=True)
class GroupRow:
    """A selection group's row with its setup's title, for the group list."""

    row: dict[str, Any]  # not a sqlite3.Row: exact key names
    rig_title: str | None

    @property
    def keys(self) -> GroupKeys:
        """The group's rig, filter and group keys."""
        return self.row["rig_key"], self.row["filter_key"], self.row["group_key"]

    def summary(self) -> dict[str, Any]:
        """The group as the page shows it: object, setup, filter, exposure, camera settings and
        counts."""
        r = self.row
        return {
            "key": key_text(self.keys),
            "object_key": objects.stable_key(r),
            "object_name": objects.label(r),
            "setup_name": self.rig_title,
            "filter_name": r["filter_name"],
            "exposure_s": None if r["exposure_ms"] is None else r["exposure_ms"] / MS_PER_S,
            "gain": r["gain"], "offset": r["offset"], "binning": r["binning"],
            "frames": r["frames"], "measured": r["measured"], "discard": r["discard"],
            "discard_by_rules": r["discard_by_rules"],
            "draft_discard": r["draft_discard"], "has_draft": bool(r["draft"]),
            "arcsec": bool(r["arcsec"]), "floor_arcsec": r["floor_arcsec"],
        }  # fmt: skip


def groups(conn: sqlite3.Connection, nights: Sequence[str]) -> list[GroupRow]:
    """Every group, or the ones with a frame in the given nights (evening dates)."""
    sql = _GROUPS
    if nights:
        sql += _IN_NIGHTS.format(marks=", ".join("?" * len(nights)))  # segnaposto-ok: dates
    names = titles(conn)
    rows = conn.execute(sql + _BY_ID, tuple(nights)).fetchall()
    return [GroupRow(d, names.get(d["rig_id"])) for d in map(dict, rows)]


def group(conn: sqlite3.Connection, keys: GroupKeys) -> GroupRow | None:
    """One selection group by its three keys, with its setup's title; None if not there."""
    row = conn.execute(_ONE_GROUP, keys).fetchone()
    if row is None:
        return None
    found = dict(row)
    return GroupRow(found, titles(conn).get(found["rig_id"]))


# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

_BY_ID = " ORDER BY g.id"  # Selection groups in creation order.
# One selection group by its setup, filter and group keys.
_ONE_GROUP = _GROUPS + " WHERE g.rig_key = ? AND g.filter_key = ? AND g.group_key = ?"
# A group's written bounds per measure, applied or draft.
_BOUNDS = (
    "SELECT measure, bound, silent, takes_all FROM selection_bounds"
    " WHERE group_id = ? AND draft = ?"
)


def rules(conn: sqlite3.Connection, found: GroupRow) -> list[dict[str, Any]]:
    """The rows in the board's order, the draft's when there is one, with their written bound:
    rewrite writes one for every row, off ones too."""
    draft = bool(found.row["draft"])
    layers = layered(conn, *found.keys, draft=draft)
    rig_key, filter_key, _ = found.keys
    setup = setup_layered(conn, rig_key, filter_key)  # Impostazioni: Ripristina's
    bounds = {
        measure: (bound, silent, bool(takes_all))
        for measure, bound, silent, takes_all in conn.execute(
            _BOUNDS, (found.row["id"], int(draft))
        )
    }
    hits = discards(conn, found)
    out = []
    for m, (rule, origin) in layers.items():
        start = setup[m][0]
        bound, silent, takes_all = bounds[m.value]
        out.append(_rule(rule, origin) | {
            "bound": bound, "silent": silent,
            "discards": hits.get(m.value, 0),
            "setup": {"enabled": start.enabled, "kind": start.kind.value,
                      "comparison": start.comparison.value, "amount": start.amount},
            "changed": rule != start,  # only a group's or a draft's row differs from the setup
            "below_floor": rule.enabled and takes_all,
        })  # fmt: skip
    return out


# Per rule, how many frames of a group its verdicts take, those at the limit left out.
_DISCARDS = """
SELECT v.rule, COUNT(*) FROM selection_verdicts AS v JOIN selection_frames AS s
  ON s.frame_id = v.frame_id AND s.draft = v.draft
WHERE s.group_id = ? AND v.draft = ? AND v.at_limit = 0 GROUP BY v.rule
"""


def discards(conn: sqlite3.Connection, found: GroupRow) -> dict[str, int]:
    """Per row and for the formula, the frames it takes: the verdict rows already written (the
    draft's when there is one), counted, not judged."""
    draft = int(bool(found.row["draft"]))
    return dict(conn.execute(_DISCARDS, (found.row["id"], draft)).fetchall())


def _rule(rule: Rule, origin: Origin) -> dict[str, Any]:
    """A rule row for the page: measure, on/off, kind, comparison, amount, where it comes from."""
    return {
        "measure": rule.measure.value, "enabled": rule.enabled, "kind": rule.kind.value,
        "comparison": rule.comparison.value, "amount": rule.amount, "origin": origin.value,
    }  # fmt: skip


def expression(conn: sqlite3.Connection, found: GroupRow) -> Written | None:
    """The formula holding for the group: its draft's if it has one, else its own applied one,
    else the setup's; None if none."""
    return expression_layer(conn, *found.keys, draft=bool(found.row["draft"]))


def stats(conn: sqlite3.Connection, found: GroupRow) -> list[sqlite3.Row]:
    """The group's written statistics per measure: median, dispersion, min, max, count."""
    return conn.execute(_STATS, (found.row["id"],)).fetchall()


# A group's statistics per measure, as `rewrite` wrote them.
_STATS = (
    "SELECT measure, median, dispersion, minimum, maximum, n FROM selection_group_stats"
    " WHERE group_id = ? ORDER BY measure"
)
# Every verdict on a group's frames, applied and draft: rule, at limit, value and bound.
_VERDICTS = (
    "SELECT v.frame_id, v.draft, v.rule, v.at_limit, v.value, v.bound FROM selection_verdicts"
    " AS v JOIN selection_frames AS s ON s.frame_id = v.frame_id AND s.draft = v.draft"
    " WHERE s.group_id = ? ORDER BY v.rule"
)


# A group's frames, applied and draft rows, in shooting order: state, night, file, preview.
_FRAMES = f"""
SELECT s.frame_id, s.draft, s.state, f.date_obs, n.night_date, pf.rel_path, f.set_aside,
       st.timezone, {preview_read.COLUMNS}
FROM selection_frames AS s JOIN frames AS f ON f.id = s.frame_id
JOIN pipeline_frames AS p ON p.id = f.id
LEFT JOIN pipeline_files AS pf ON pf.id = p.card_file_id
LEFT JOIN nights AS n ON n.id = f.night_id
LEFT JOIN sites AS st ON st.id = n.site_id
{preview_read.JOINS}
WHERE s.group_id = ? ORDER BY f.date_obs, s.frame_id, s.draft
"""  # noqa: S608 - constant fragments
# the chart's measures: the board's rows and the two sizes
CHART = (Measure.FWHM, Measure.HFD, *[m for m in STARTS if m is not Measure.FWHM])


AIRMASS, SKY_BRIGHTNESS = "airmass", "sky_brightness"  # chart only, beside the rows' measures


def _values(shot: Shot, arcsec: bool) -> dict[str, float]:
    """A frame's chart values: the known measures, airmass and sky brightness."""
    out = {m.value: v for m in CHART if (v := shot.value(m, arcsec)) is not None}
    extra = ((AIRMASS, shot.airmass), (SKY_BRIGHTNESS, shot.sky_brightness))
    return out | {k: v for k, v in extra if v is not None}


def frames(conn: sqlite3.Connection, found: GroupRow) -> list[dict[str, Any]]:
    """Each frame with its state, the draft's beside, why, and the written measures."""
    gid, arcsec = found.row["id"], bool(found.row["arcsec"])
    comparisons = {
        draft: {m.value: rule.comparison.value
                for m, (rule, _) in layered(conn, *found.keys, draft=bool(draft)).items()}
        for draft in (0, 1)
    }  # fmt: skip
    verdicts: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    for frame_id, draft, rule, at_limit, value, bound in conn.execute(_VERDICTS, (gid,)):
        verdicts[frame_id, draft].append(
            {
                "rule": rule,
                "comparison": comparisons[draft].get(rule),
                "at_limit": bool(at_limit),
                "value": value,
                "bound": bound,
            }  # fmt: skip
        )
    values = {s.id: s for s in load(conn, group_id=gid)}
    out: dict[int, dict[str, Any]] = {}
    for r in map(dict, conn.execute(_FRAMES, (gid,))):
        if r["draft"]:
            out[r["frame_id"]] |= {"draft_state": r["state"],
                                   "draft_verdicts": verdicts[r["frame_id"], 1]}  # fmt: skip
            continue
        shot = values.get(r["frame_id"])
        out[r["frame_id"]] = {
            "id": r["frame_id"],
            "name": PurePosixPath(r["rel_path"]).name if r["rel_path"] else None,
            "night": r["night_date"], "start": local_iso(r["date_obs"], r["timezone"]),
            "start_utc": r["date_obs"],  # the order: a local hour repeats at the clock change
            "state": r["state"],
            "in_scartate": r["set_aside"] == SetAside.MOVED,
            "verdicts": verdicts[r["frame_id"], 0], "draft_state": None, "draft_verdicts": [],
            "values": {} if shot is None else _values(shot, arcsec),
            "preview": preview_read.of(r),
        }  # fmt: skip
    return list(out.values())
