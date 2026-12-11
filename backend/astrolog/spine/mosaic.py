"""Written mosaics: `group` writes panels and mosaics once per frame, the answer whoever answers,
and nobody recomputes them. The product rule lives in `docs/domini/mosaico.md`."""

import json
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, NamedTuple

from ..db.inserted import inserted_id
from . import (
    archive_criteria,
    counts,
    mosaic_describe,
    mosaic_proposals,
    mosaic_split,
    object_answer,
    project_write,
)
from . import declarations as decl
from . import mosaic_weight as weight
from .identify_geometry import frame_radius_deg, frame_shape
from .mosaic_geometry import Relation, overlap, same_pointing

# A frame's or panel's measured sky: centre, field size and rotation, degrees.
_SKY = ("ra_deg", "dec_deg", "width_deg", "height_deg", "rotation_deg")

# In shooting order. Copies are not another frame.
_FRAMES = f"""
SELECT f.id, s.fingerprint, f.rig_id, f.panel_id, f.exposure_s, {", ".join("w." + c for c in _SKY)}
FROM frames f JOIN frame_sky w ON w.frame_id = f.id JOIN pipeline_frames s ON s.id = f.id
WHERE f.id IN (SELECT value FROM json_each(?)) AND f.copy_of IS NULL
ORDER BY f.date_obs IS NULL, f.date_obs, f.id
"""  # noqa: S608 - constant fragments

# The panel columns the placing reads.
_PANEL_COLUMNS = f"id, rig_id, mosaic_id, counts_in_mosaic, radius_deg, {', '.join(_SKY)}"
# A rig's panels within a declination band.
_BAND = f"""
SELECT {_PANEL_COLUMNS} FROM panels
WHERE rig_id IS ? AND dec_deg BETWEEN ? AND ?
ORDER BY id
"""  # noqa: S608 - constant fragments

# Opens a panel on a rig with its sky and radius.
_NEW_PANEL = (
    f"INSERT INTO panels(rig_id, {', '.join(_SKY)}, radius_deg) VALUES(?, ?, ?, ?, ?, ?, ?)"
)

# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

_SET_PANEL = "UPDATE frames SET panel_id = ? WHERE id = ?"  # Puts a frame in a panel.
# Clears frames' mosaic keys whose mosaic no longer has two panels.
_DROP_DEAD_KEYS = (
    "UPDATE frames SET mosaic_key = NULL"  # noqa: S608 - constant fragments
    " WHERE mosaic_key IS NOT NULL AND mosaic_key NOT IN"
    f" (SELECT m.key FROM mosaics m JOIN ({mosaic_proposals.LIVE}) r ON r.mosaic_id = m.id)"
)
# Which of the listed mosaics still exist, by id.
_LIVE = "SELECT id FROM mosaics WHERE id IN (SELECT value FROM json_each(?)) ORDER BY id"
# The mosaics of the listed panels.
_MOSAICS_OF = (
    "SELECT DISTINCT mosaic_id FROM panels WHERE id IN (SELECT value FROM json_each(?))"
    " AND mosaic_id IS NOT NULL"
)
# The panels of the listed frames.
_PANELS_LEFT = (
    "SELECT panel_id FROM frames WHERE id IN (SELECT value FROM json_each(?))"
    " AND panel_id IS NOT NULL"
)
# Unlinks the listed frames from panel and mosaic.
_LEAVE = (
    "UPDATE frames SET panel_id = NULL, mosaic_key = NULL"
    " WHERE id IN (SELECT value FROM json_each(?))"
)
# The keys of the listed mosaics.
_KEYS = "SELECT id, key FROM mosaics WHERE id IN (SELECT value FROM json_each(?))"
# Id of the mosaic with this key, created if new.
_NEW_MOSAIC = (
    "INSERT INTO mosaics(key, ra_deg, dec_deg, proposed) VALUES(?, 0, 0, '')"
    " ON CONFLICT(key) DO UPDATE SET key = excluded.key RETURNING id"
)
# A mosaic's panels.
_PANELS_IN = "SELECT id FROM panels WHERE mosaic_id = ?"
# Moves every panel of one mosaic into another.
_FOLD = "UPDATE panels SET mosaic_id = ? WHERE mosaic_id = ?"
# Deletes a mosaic.
_DROP_MOSAIC = "DELETE FROM mosaics WHERE id = ?"
# A panel's rig and its mosaic's key.
_PANEL_RIG = (
    "SELECT p.rig_id, m.key FROM panels p LEFT JOIN mosaics m ON m.id = p.mosaic_id WHERE p.id = ?"
)
# Gives a panel a new rig once none of its frames is on another.
_TAKE_RIG = (
    "UPDATE panels SET rig_id = ? WHERE id = ? AND NOT EXISTS"
    " (SELECT 1 FROM frames f WHERE f.panel_id = ? AND f.rig_id IS NOT ?)"
)
# Deletes panels without frames, returning their mosaics.
_SWEEP_PANELS = (
    "DELETE FROM panels WHERE NOT EXISTS"
    " (SELECT 1 FROM frames f WHERE f.panel_id = panels.id) RETURNING mosaic_id"
)
# Deletes mosaics without panels.
_SWEEP_MOSAICS = (
    "DELETE FROM mosaics WHERE NOT EXISTS (SELECT 1 FROM panels p WHERE p.mosaic_id = mosaics.id)"
)
# The listed panels that are in a mosaic and count in it.
_GROWING = (
    f"SELECT {_PANEL_COLUMNS} FROM panels p WHERE id IN (SELECT value FROM json_each(?))"  # noqa: S608
    f" AND mosaic_id IS NOT NULL AND {counts.COUNTING} ORDER BY id"
)
# A twin panel's mosaic.
_TWIN_MOSAIC = "SELECT mosaic_id FROM panels WHERE id = ?"
# Moves a twin panel's frames onto the panel that absorbs it.
_TWIN_FRAMES = "UPDATE frames SET panel_id = ? WHERE panel_id = ?"
# Deletes a panel.
_DROP_PANEL = "DELETE FROM panels WHERE id = ?"


@dataclass(slots=True)
class Changes:
    """What a run did to the links: panels that took another rig, and where each panel stood
    before a merge moved it (None: born in the run), so a split gives the answer back."""

    moved: set[int] = field(default_factory=set)
    origin: dict[int, int | None] = field(default_factory=dict)


def place(conn: sqlite3.Connection, frame_ids: Iterable[int]) -> None:
    """A panel is measured on the frame that opened it: without a fixed anchor, a chain of steps
    under the threshold would walk across the sky."""
    widest: dict[int | None, float] = {}
    panels: set[int] = set()
    changes = Changes()
    for frame in map(dict, conn.execute(_FRAMES, (json.dumps(list(frame_ids)),)).fetchall()):
        if frame["panel_id"] is not None:
            panels.add(frame["panel_id"])  # the one it leaves too: its mosaic is reweighed
            if _stays(conn, frame, changes):
                continue
        if frame_shape(frame) is None or frame_radius_deg(frame) is None:
            continue  # without a sky, or the field's size, what it frames is unknown
        band = _band(conn, frame, widest)
        panel = next((p for p in band if same_pointing(p, frame)), None)
        panel_id = panel["id"] if panel else _open(conn, frame, band, widest, changes)
        conn.execute(_SET_PANEL, (panel_id, frame["id"]))
        panels.add(panel_id)
    settle(conn, _mosaics_of(conn, panels), changes)


def settle(
    conn: sqlite3.Connection, mosaic_ids: Iterable[int], changes: Changes | None = None
) -> None:
    """Only the mosaics frames reached or left. Links are looked at again only where a panel left,
    stopped or started counting (`docs/domini/mosaico.md`), in a fixed order with no loop."""
    changes = changes or Changes()
    lost = _sweep(conn)
    ids = _live(conn, {*mosaic_ids, *lost})
    first = weight.weigh(conn, ids)
    grown = first.up | changes.moved
    _grow(conn, grown, changes)
    ids = _live(conn, {*ids, *_mosaics_of(conn, grown)})
    second = weight.weigh(conn, ids)
    # a panel started counting: a non-counting one may be all that binds it to the rest
    started = _mosaics_of(conn, first.up | second.up)
    broken = _live(conn, {*lost, *first.down_mosaics, *second.down_mosaics, *started})
    parts = [p for m in broken for p in mosaic_split.split(conn, m, changes.origin)]
    ids = _live(conn, {*ids, *parts})
    weight.weigh(conn, ids)
    for mosaic_id in ids:
        mosaic_describe.describe(conn, mosaic_id)
        _write_key(conn, mosaic_id)
    conn.execute(_DROP_DEAD_KEYS)


def _live(conn: sqlite3.Connection, mosaic_ids: Iterable[int]) -> list[int]:
    """The given mosaics that still exist, by id."""
    return [r[0] for r in conn.execute(_LIVE, (json.dumps(sorted(set(mosaic_ids))),))]


def _mosaics_of(conn: sqlite3.Connection, panel_ids: Iterable[int]) -> set[int]:
    """Asked before the empty panels are removed."""
    return {r[0] for r in conn.execute(_MOSAICS_OF, (json.dumps(sorted(panel_ids)),))}


def leave(conn: sqlite3.Connection, frame_ids: Iterable[int]) -> set[int]:
    """The mosaics they leave, to reweigh with `settle`: after the detach nothing says so any
    more."""
    listed = json.dumps(list(frame_ids))
    left = _mosaics_of(conn, [r[0] for r in conn.execute(_PANELS_LEFT, (listed,))])
    conn.execute(_LEAVE, (listed,))
    return left


def _stays(conn: sqlite3.Connection, frame: dict[str, Any], changes: Changes) -> bool:
    """A frame that changed rig stays if its mosaic has an answer, the panel taking the new rig
    once all its frames have it; otherwise it re-places and joins that rig's mosaic there."""
    rig_id, key = conn.execute(_PANEL_RIG, (frame["panel_id"],)).fetchone()
    if rig_id == frame["rig_id"]:
        return True
    if key is not None and answer_of(conn, key) is not None:
        taken = conn.execute(
            _TAKE_RIG, (frame["rig_id"], frame["panel_id"], frame["panel_id"], frame["rig_id"])
        )
        if taken.rowcount:
            changes.moved.add(frame["panel_id"])  # it may now lie on that rig's question
        return True
    leave(conn, [frame["id"]])
    return False


def _sweep(conn: sqlite3.Connection) -> set[int]:
    """An empty panel would still bind its neighbours: the mosaics that lost one are asked again
    whether they still hold together."""
    lost = {r[0] for r in conn.execute(_SWEEP_PANELS).fetchall() if r[0] is not None}
    conn.execute(_SWEEP_MOSAICS)
    return lost


def write_answer(conn: sqlite3.Connection, key: str, value: str, now: str | None = None) -> None:
    """`decl.MosaicAnswer.NO` or the target. A mosaic that is gone or down to one panel is a stale
    page, and raises: an answer to nothing would sit there unseen."""
    row = conn.execute(
        f"SELECT m.id FROM mosaics m JOIN ({mosaic_proposals.LIVE}) r"  # noqa: S608
        " ON r.mosaic_id = m.id"
        " WHERE m.key = ?",
        (key,),
    ).fetchone()
    if row is None:
        raise LookupError(f"mosaico {key}")
    decl.write_declaration(conn, decl.EntityType.MOSAIC, key, decl.MOSAIC_FIELD, value, now)
    _write_key(conn, row["id"])
    archive_criteria.write(conn)  # no round follows: the answer itself moves the rows
    project_write.follow(conn)  # the mosaic's pair for Planner and projects, and their measures


def answer_of(conn: sqlite3.Connection, key: str) -> str | None:
    """The user's answer on a mosaic, by key; None if unanswered."""
    return decl.declared(conn, decl.EntityType.MOSAIC, key, decl.MOSAIC_FIELD)


def _band(
    conn: sqlite3.Connection, frame: dict[str, Any], widest: dict[int | None, float]
) -> list[dict[str, Any]]:
    """The rig's panels within reach in declination, never the archive; right ascension is left to
    the geometry. The rig's widest radius is asked once per run."""
    rig = frame["rig_id"]
    if rig not in widest:
        (widest[rig],) = conn.execute(
            "SELECT COALESCE(MAX(radius_deg), 0) FROM panels WHERE rig_id IS ?", (rig,)
        ).fetchone()
    reach = widest[rig] + (frame_radius_deg(frame) or 0.0)
    rows = conn.execute(
        _BAND, (frame["rig_id"], frame["dec_deg"] - reach, frame["dec_deg"] + reach)
    )
    return [dict(r) for r in rows]


def _open(
    conn: sqlite3.Connection,
    frame: dict[str, Any],
    band: list[dict[str, Any]],
    widest: dict[int | None, float],
    changes: Changes,
) -> int:
    """Id of a new panel opened on the frame, joined to the panels it partly overlaps."""
    radius = frame_radius_deg(frame) or 0.0
    widest[frame["rig_id"]] = max(widest.get(frame["rig_id"], 0.0), radius)
    panel_id = inserted_id(
        conn.execute(_NEW_PANEL, (frame["rig_id"], *(frame[c] for c in _SKY), radius))
    )
    changes.origin[panel_id] = None
    touching = [p for p in band if overlap(p, frame) == Relation.PARTIAL]
    if touching:
        seconds = frame["exposure_s"]
        work = weight.Work(1, seconds or 0.0, int(seconds is None))
        _attach(conn, _Opened(panel_id, frame["fingerprint"]), work, touching, changes)
    return panel_id


class _Opened(NamedTuple):
    """A panel, and the fingerprint of the frame that opened it: a new mosaic's last key."""

    id: int
    fingerprint: str = ""


def _attach(
    conn: sqlite3.Connection,
    opened: _Opened,
    work: weight.Work,
    touching: list[dict[str, Any]],
    changes: Changes,
) -> None:
    """Binds what it touches only if it, and every panel counting there, would count; else goes
    alone beside the longest panel it touches: stray frames never join two mosaics."""
    panel_id = opened.id
    groups = _groups_around(conn, touching)
    works = {pid: w for g in groups.values() for pid, w in g.items()} | {panel_id: work}
    binding = [p for p in touching if _binds(p)]
    if binding and weight.holds([*groups.values(), {panel_id: work}]):
        _join(conn, opened, binding, changes)
        return
    shares = weight.shares(works)

    def longest(group: tuple[int, int]) -> tuple[float, tuple[int, int]]:
        # the older one if even: mosaics before free panels, lower id first
        return max((shares[i] for i in groups[group]), default=0.0), (-group[0], -group[1])

    best = max(groups, key=longest)
    beside = next(p for p in touching if _group(p) == best)
    _join(conn, opened, [beside], changes)
    conn.execute("UPDATE panels SET counts_in_mosaic = 0 WHERE id = ?", (panel_id,))


def _binds(panel: dict[str, Any]) -> bool:
    """Whether a touched panel can bind: free, or counting in its mosaic."""
    return panel["mosaic_id"] is None or bool(panel["counts_in_mosaic"])


def _group(panel: dict[str, Any]) -> tuple[int, int]:
    """A touched panel stands in its mosaic, or alone if free."""
    return (0, panel["mosaic_id"]) if panel["mosaic_id"] is not None else (1, panel["id"])


def _groups_around(
    conn: sqlite3.Connection, touching: list[dict[str, Any]]
) -> dict[tuple[int, int], dict[int, weight.Work]]:
    """The work of every panel of the mosaics touched, and of each free panel touched."""
    mosaics = weight.of_mosaics(conn, {p["mosaic_id"] for p in touching} - {None})
    free = weight.of_panels(conn, [p["id"] for p in touching if p["mosaic_id"] is None])
    groups: dict[tuple[int, int], dict[int, weight.Work]] = {}
    for p in touching:
        key = _group(p)
        if key[0] == 0:
            groups[key] = mosaics.get(key[1], {})
        else:
            groups[key] = {p["id"]: free[p["id"]]} if p["id"] in free else {}
    return groups


def _grow(conn: sqlite3.Connection, panel_ids: set[int], changes: Changes) -> None:
    """A panel that started counting, or took another rig, binds the mosaics of that rig it now
    touches, if no counting panel stops counting in the union."""
    for panel_id in sorted(panel_ids):
        # read at its turn: a join before it may have moved its mosaic, or absorbed it
        row = conn.execute(_GROWING, (json.dumps([panel_id]),)).fetchone()
        if row is not None:
            _grow_one(conn, dict(row), moved=panel_id in changes.moved, changes=changes)


def _grow_one(
    conn: sqlite3.Connection, panel: dict[str, Any], *, moved: bool, changes: Changes
) -> None:
    """Merges a panel's mosaic with the touched ones and twins of its rig, if all still count."""
    own = panel["mosaic_id"]
    band = [p for p in _band(conn, panel, {}) if p["id"] != panel["id"]]
    others = [p for p in band if p["mosaic_id"] != own]
    touching = [p for p in others if _binds(p) and overlap(p, panel) == Relation.PARTIAL]
    # a twin may already be in its mosaic, brought by the panel moved before it
    twins = [p for p in band if moved and same_pointing(p, panel)]
    if not touching and not twins:
        return
    around = _groups_around(conn, touching + twins)
    if not weight.holds([weight.of_mosaics(conn, [own])[own], *around.values()]):
        return  # it, or a panel it binds through, would stop counting
    # the panel goes with its own mosaic: kept, or folded into the target
    target = _merge(conn, _mosaics(touching + twins) | {own}, changes, own=own)
    _take_free(conn, target, [p["id"] for p in touching + twins if p["mosaic_id"] is None])
    for twin in twins:
        _absorb(conn, twin["id"], panel["id"], target)


def _absorb(conn: sqlite3.Connection, twin_id: int, panel_id: int, target: int) -> None:
    """The same framing, now in the same mosaic: one panel, not two."""
    (mosaic_id,) = conn.execute(_TWIN_MOSAIC, (twin_id,)).fetchone()
    if mosaic_id != target:
        return  # its mosaic has an answer of its own: two answers never merge
    conn.execute(_TWIN_FRAMES, (panel_id, twin_id))
    conn.execute(_DROP_PANEL, (twin_id,))


def _join(
    conn: sqlite3.Connection, opened: _Opened, touching: list[dict[str, Any]], changes: Changes
) -> None:
    """The new panel, and the free ones it touches, into the mosaics it touches, or a new one."""
    found = _mosaics(touching)
    if found:
        target = _merge(conn, found, changes)
    else:
        # the same frames remaking the same mosaic get the same key back, and its answer
        key = _new_key(conn, touching, opened.fingerprint)
        target = conn.execute(_NEW_MOSAIC, (key,)).fetchone()[0]
    _take_free(conn, target, [p["id"] for p in touching if p["mosaic_id"] is None] + [opened.id])


def _mosaics(panels: list[dict[str, Any]]) -> set[int]:
    """The mosaics the given panels are in."""
    return {p["mosaic_id"] for p in panels if p["mosaic_id"] is not None}


def _merge(
    conn: sqlite3.Connection, found: set[int], changes: Changes, own: int | None = None
) -> int:
    """Into the oldest answered mosaic, or the oldest; it takes only the unanswered others: two
    user answers never merge silently. A panel already in an answered mosaic keeps it."""
    ids = sorted(found)
    keys = dict(conn.execute(_KEYS, (json.dumps(ids),)).fetchall())
    answered = [i for i in ids if answer_of(conn, keys[i]) is not None]
    target = own if own in answered else (answered or ids)[0]
    for i in (i for i in ids if i != target and i not in answered):
        for (moved,) in conn.execute(_PANELS_IN, (i,)).fetchall():
            changes.origin.setdefault(moved, i)  # unset: in its mosaic before the run
        conn.execute(_FOLD, (target, i))
        conn.execute(_DROP_MOSAIC, (i,))
    return target


def _take_free(conn: sqlite3.Connection, target: int, panel_ids: list[int]) -> None:
    """Moves the given panels into the target mosaic."""
    conn.executemany(mosaic_split.MOVE_PANEL, [(target, i) for i in panel_ids])


def _new_key(conn: sqlite3.Connection, panels: list[dict[str, Any]], fingerprint: str) -> str:
    """The oldest frame's fingerprint, fixed at birth, never a live mosaic's key: a frame that
    changed rig carries its old mosaic's key, and reusing it would join the two across rigs."""
    for (candidate,) in conn.execute(
        "SELECT s.fingerprint FROM frames f JOIN pipeline_frames s ON s.id = f.id"
        " WHERE f.panel_id IN (SELECT value FROM json_each(?))"
        " ORDER BY f.date_obs IS NULL, f.date_obs, f.id",
        (json.dumps([p["id"] for p in panels]),),
    ):
        if not _alive(conn, candidate):
            return candidate
    return fingerprint


def _alive(conn: sqlite3.Connection, key: str) -> bool:
    """Whether a mosaic with this key still has a panel."""
    return (
        conn.execute(
            "SELECT 1 FROM mosaics m JOIN panels p ON p.mosaic_id = m.id WHERE m.key = ? LIMIT 1",
            (key,),
        ).fetchone()
        is not None
    )


def _write_key(conn: sqlite3.Connection, mosaic_id: int) -> None:
    """Only a yes writes the key, and not on panels that do not count: those frames keep their
    object."""
    (key,) = conn.execute("SELECT key FROM mosaics WHERE id = ?", (mosaic_id,)).fetchone()
    said = object_answer.mosaic_word(answer_of(conn, key))
    confirmed = key if said == decl.MosaicAnswer.YES else None
    conn.execute(
        f"UPDATE frames SET mosaic_key = CASE WHEN {counts.COUNTING} THEN ? END"  # noqa: S608 - constant fragments
        " FROM panels p WHERE frames.panel_id = p.id AND p.mosaic_id = ?",
        (confirmed, mosaic_id),
    )
