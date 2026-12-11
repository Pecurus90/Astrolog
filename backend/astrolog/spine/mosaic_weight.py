"""Whether a panel counts in its mosaic: an uncentred meridian flip opens a second panel of a few
frames, while a real mosaic has every panel shot at length."""

import json
import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

from . import counts

# Equal time per panel or seams show (Astrophotography Magazine, Mosaic Images; Smart Scope Tonight,
# Mosaic Mode Explained; Chaotic Nebula). No number given: 25% of the longest panel doubles noise.
MIN_SHARE = 0.25  # [P docs/domini/mosaico.md]

# Template: frames, seconds and untimed frames of each panel, by mosaic ids or panel ids.
_WORK = f"""
SELECT p.id, p.mosaic_id, p.counts_in_mosaic, {counts.AGGREGATE}, {counts.UNTIMED}
FROM panels p JOIN frames f ON f.panel_id = p.id AND f.copy_of IS NULL
WHERE {{where}} IN (SELECT value FROM json_each(?))
GROUP BY p.id
"""  # noqa: S608 - constants of counts, not a user value
# The work of every panel of the listed mosaics.
_BY_MOSAIC = _WORK.format(where="p.mosaic_id")
# The work of the listed panels.
_BY_PANEL = _WORK.format(where="p.id")
# module level: mutmut upper-cases SQL and row keys in functions, and SQLite ignores case

_ID, _MOSAIC_ID, _COUNTS = "id", "mosaic_id", "counts_in_mosaic"  # Panel row keys.
# Writes whether a panel counts in its mosaic.
_SET_COUNTS = "UPDATE panels SET counts_in_mosaic = ? WHERE id = ?"


@dataclass(frozen=True, slots=True)
class Work:
    """A panel's frames, their seconds, and how many of them do not tell their time."""

    frames: int
    seconds: float
    untimed: int


@dataclass(slots=True)
class Flips:
    """Panels that started (`up`) or stopped (`down`) counting, and the mosaics of the latter."""

    up: set[int] = field(default_factory=set)
    down: set[int] = field(default_factory=set)
    down_mosaics: set[int] = field(default_factory=set)


def of_panels(conn: sqlite3.Connection, panel_ids: Iterable[int]) -> dict[int, Work]:
    """The work of each given panel, by panel id; panels without frames left out."""
    return {r["id"]: _work(r) for r in _rows(conn, _BY_PANEL, panel_ids)}


def of_mosaics(conn: sqlite3.Connection, mosaic_ids: Iterable[int]) -> dict[int, dict[int, Work]]:
    """The work of each panel of the given mosaics, by mosaic then panel."""
    return _by_mosaic(_rows(conn, _BY_MOSAIC, mosaic_ids))


def _by_mosaic(rows: Iterable[sqlite3.Row]) -> dict[int, dict[int, Work]]:
    """Work rows grouped by mosaic, then by panel."""
    by_mosaic: dict[int, dict[int, Work]] = {}
    for r in rows:
        by_mosaic.setdefault(r[_MOSAIC_ID], {})[r[_ID]] = _work(r)
    return by_mosaic


def shares(works: Mapping[int, Work]) -> dict[int, float]:
    """Time is weighed, frames only when one frame among them lacks its time, or a panel of such
    frames would weigh zero."""
    untimed = any(w.untimed for w in works.values())
    return {k: float(w.frames if untimed else w.seconds) for k, w in works.items()}


def counting(works: Mapping[int, Work]) -> set[int]:
    """Panels weighing at least `MIN_SHARE` of the heaviest one."""
    weights = shares(works)
    if not weights:
        return set()
    threshold = MIN_SHARE * max(weights.values())
    return {k for k, v in weights.items() if v >= threshold}


def holds(groups: Iterable[Mapping[int, Work]]) -> bool:
    """Every panel counting in its group still counts once they are one: else the merge would
    split again in the same run, and an answer would go with the smaller part."""
    listed = list(groups)
    kept = counting({k: w for g in listed for k, w in g.items()})
    return all(counting(g) <= kept for g in listed)


def weigh(conn: sqlite3.Connection, mosaic_ids: Iterable[int]) -> Flips:
    """Writes each panel's verdict within its mosaic, and says which ones changed."""
    flips = Flips()
    rows = _rows(conn, _BY_MOSAIC, mosaic_ids)
    before = {r[_ID]: r[_COUNTS] for r in rows}
    for mosaic_id, works in _by_mosaic(rows).items():
        counts = counting(works)
        for panel_id in works:
            now = int(panel_id in counts)
            if now and not before[panel_id]:
                flips.up.add(panel_id)
            elif before[panel_id] and not now:
                flips.down.add(panel_id)
                flips.down_mosaics.add(mosaic_id)
        conn.executemany(_SET_COUNTS, [(int(pid in counts), pid) for pid in works])
    return flips


def _rows(conn: sqlite3.Connection, sql: str, ids: Iterable[int]) -> list[sqlite3.Row]:
    """Rows of a work query for the given ids."""
    return conn.execute(sql, (json.dumps(sorted(ids)),)).fetchall()


def _work(row: sqlite3.Row) -> Work:
    """A work row as `Work`."""
    return Work(row["frames"], row["integration_s"], row["untimed"])
