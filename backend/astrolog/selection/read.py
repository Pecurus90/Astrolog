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
from . import preview_read
from .aside import SetAside
from .formula import Measure
from .gestures import GroupKeys, key_text
from .rules import STARTS, Origin, Rule, Written, expression_layer, layered
from .shots import Shot, load

MS_PER_S = 1000.0  # [U] exposure_ms is written in milliseconds

_GROUPS = f"""
SELECT g.*, o.catalog_slug, {objects.NAME_COLUMNS}, fl.name AS filter_name,
       (SELECT COUNT(*) FROM selection_frames AS d JOIN frames AS x ON x.id = d.frame_id
        WHERE d.group_id = g.id AND d.draft = 0 AND d.state = 'discard'
          AND x.set_aside IS NULL) AS discard_by_rules
FROM selection_groups AS g JOIN objects AS o ON o.id = g.object_id
LEFT JOIN filters AS fl ON fl.id = g.filter_id
"""  # noqa: S608 - constant fragments of the spine
_IN_NIGHTS = """
WHERE EXISTS (SELECT 1 FROM selection_frames AS s JOIN frames AS f ON f.id = s.frame_id
              JOIN nights AS n ON n.id = f.night_id
              WHERE s.group_id = g.id AND s.draft = 0 AND n.night_date IN ({marks}))
"""


@dataclass(frozen=True)
class GroupRow:
    row: sqlite3.Row
    rig_title: str | None

    @property
    def keys(self) -> GroupKeys:
        return self.row["rig_key"], self.row["filter_key"], self.row["group_key"]

    def summary(self) -> dict[str, Any]:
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
    rows = conn.execute(sql + " ORDER BY g.id", tuple(nights)).fetchall()
    return [GroupRow(r, names.get(r["rig_id"])) for r in rows]


def group(conn: sqlite3.Connection, keys: GroupKeys) -> GroupRow | None:
    row = conn.execute(
        _GROUPS + " WHERE g.rig_key = ? AND g.filter_key = ? AND g.group_key = ?", keys
    ).fetchone()
    return None if row is None else GroupRow(row, titles(conn).get(row["rig_id"]))


def rules(conn: sqlite3.Connection, found: GroupRow) -> list[dict[str, Any]]:
    """The rows in the board's order, the draft's when there is one, with their written bound."""
    draft = bool(found.row["draft"])
    layers = layered(conn, *found.keys, draft=draft)
    rig_key, filter_key, _ = found.keys
    setup = layered(conn, rig_key, filter_key, "", draft=False)  # Impostazioni: Ripristina's
    bounds = {
        r["measure"]: r
        for r in conn.execute(
            "SELECT measure, bound, silent, takes_all FROM selection_bounds"
            " WHERE group_id = ? AND draft = ?",
            (found.row["id"], int(draft)),
        )
    }
    hits = discards(conn, found)
    out = []
    for m, (rule, origin) in layers.items():
        start = setup[m][0]
        bound = bounds.get(m.value)
        out.append(_rule(rule, origin, bound) | {
            "discards": hits.get(m.value, 0),
            "setup": {"enabled": start.enabled, "kind": start.kind.value,
                      "comparison": start.comparison.value, "amount": start.amount},
            "changed": origin in (Origin.GROUP, Origin.DRAFT) and rule != start,
            "below_floor": rule.enabled and bound is not None and bool(bound["takes_all"]),
        })  # fmt: skip
    return out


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


def _rule(rule: Rule, origin: Origin, bound: sqlite3.Row | None) -> dict[str, Any]:
    return {
        "measure": rule.measure.value, "enabled": rule.enabled, "kind": rule.kind.value,
        "comparison": rule.comparison.value, "amount": rule.amount, "origin": origin.value,
        "bound": None if bound is None else bound["bound"],
        "silent": None if bound is None else bound["silent"],
    }  # fmt: skip


def expression(conn: sqlite3.Connection, found: GroupRow) -> Written | None:
    return expression_layer(conn, *found.keys, draft=bool(found.row["draft"]))


def stats(conn: sqlite3.Connection, found: GroupRow) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT measure, median, dispersion, minimum, maximum, n FROM selection_group_stats"
        " WHERE group_id = ? ORDER BY measure",
        (found.row["id"],),
    ).fetchall()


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
    for v in conn.execute(
        "SELECT v.* FROM selection_verdicts AS v JOIN selection_frames AS s"
        " ON s.frame_id = v.frame_id AND s.draft = v.draft WHERE s.group_id = ?"
        " ORDER BY v.rule",
        (gid,),
    ):
        verdicts[v["frame_id"], v["draft"]].append(
            {
                "rule": v["rule"],
                "comparison": comparisons[v["draft"]].get(v["rule"]),
                "at_limit": bool(v["at_limit"]),
                "value": v["value"],
                "bound": v["bound"],
            }  # fmt: skip
        )
    values = {s.id: s for s in load(conn, group_id=gid)}
    out: dict[int, dict[str, Any]] = {}
    for r in conn.execute(_FRAMES, (gid,)):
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
