"""Which setups of an Archive row are finished projects (archivio.md, tavola v83): written with the
projects' frames (`project_frames.write`), read by the rows, the criterion and the window."""

import sqlite3
from collections import defaultdict
from collections.abc import Collection, Iterable
from dataclasses import dataclass
from typing import Any

from ..db import derived_fresh, idlist
from ..db.replace_table import replace_rows

# Columns of `archive_finished`: a row's setup, when its project finished, whether all done.
_COLUMNS = (
    "row_key", "rig_id", "optics_id", "camera_id", "finished_on", "month_only", "project_id",
    "production_done",
)  # fmt: skip
# a row with a production all finished: the label, and the criterion 'progetto finito'
FINISHED_ROWS = "SELECT row_key FROM archive_finished WHERE production_done = 1"


@dataclass(frozen=True)
class Seen:
    """A frame of the Archive and who holds it: a project, a pair of the offer, or nobody."""

    row_key: str
    rig_id: int
    project_id: int | None
    pair: tuple[str, str] | None
    read_at: str
    night: str | None


@dataclass(frozen=True)
class Done:
    """When a frame's holder finished: its project's end day, or for an offered pair the last night
    read before the answer (shown as month only); the project id, None for a pair."""

    on: str  # YYYY-MM-DD, or the last night of a month_only
    month_only: bool
    project_id: int | None


def _ends(conn: sqlite3.Connection) -> tuple[dict[int, str], dict[tuple[str, str], str]]:
    """When each finished project ended, and when each offered pair was answered."""
    finished = {
        r[0]: r[1] for r in conn.execute("SELECT id, finished_at FROM projects WHERE finished_at")
    }
    sql = "SELECT catalog_slug, rig_key, answered_at FROM project_offer_answers"
    answered = {(r[0], r[1]): r[2] for r in conn.execute(sql)}
    return finished, answered


def _pair_nights(seen: list[Seen], answered: dict[tuple[str, str], str]) -> dict[Any, str]:
    """A Finito's day: the last night read before the answer; later frames do not move it."""
    out: dict[Any, str] = {}
    for s in seen:
        when = answered.get(s.pair) if s.pair else None
        if when is not None and s.night and s.read_at <= when:
            out[s.pair] = max(out.get(s.pair, s.night), s.night)
    return out


def _done(s: Seen, finished: dict[int, str], pairs: dict[Any, str]) -> Done | None:
    """When a frame's holder finished: its project's end day, or its pair's night; None if open."""
    if s.project_id is not None:
        end = finished.get(s.project_id)
        return Done(end[:10], False, s.project_id) if end else None
    night = pairs.get(s.pair)
    return Done(night, True, None) if night else None


def rows_of(
    seen: Iterable[Seen],
    finished: dict[int, str],
    answered: dict[tuple[str, str], str],
    pieces: dict[int, tuple[int | None, int | None]],
) -> list[tuple[Any, ...]]:
    """One row per (row, rig): finished when every frame is, on the latest end among them."""
    seen = list(seen)
    pairs = _pair_nights(seen, answered)
    ends: dict[tuple[str, int], list[Done | None]] = defaultdict(list)
    for s in seen:
        ends[(s.row_key, s.rig_id)].append(_done(s, finished, pairs))
    last = {
        k: None if None in v else max(v, key=lambda d: (d.on, d.project_id or 0))  # type: ignore[union-attr]
        for k, v in ends.items()
    }
    production_open = {
        (row, *pieces.get(rig, (None, None))) for (row, rig), d in last.items() if d is None
    }
    out = []
    for (row, rig), d in sorted(last.items()):
        optics, camera = pieces.get(rig, (None, None))
        done = (row, optics, camera) not in production_open
        values = (None, None, None) if d is None else (d.on, int(d.month_only), d.project_id)
        out.append((row, rig, optics, camera, *values, int(done)))
    return out


def write(conn: sqlite3.Connection, seen: Iterable[Seen]) -> None:
    """Whole; the Archive's counts go stale when it moves (the criterion 'Progetto')."""
    finished, answered = _ends(conn)
    pieces = {r[0]: (r[1], r[2]) for r in conn.execute("SELECT id, optics_id, camera_id FROM rigs")}
    new = rows_of(seen, finished, answered, pieces)
    old = [tuple(r) for r in conn.execute("SELECT * FROM archive_finished ORDER BY 1, 2")]
    if old != new:
        replace_rows(conn, "archive_finished", _COLUMNS, new)
        derived_fresh.mark_stale(conn)


def _out(r: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
    """A written finished setup as the API says it: day, month only, project."""
    return {
        "on": r["finished_on"],
        "month_only": bool(r["month_only"]),
        "project_id": r["project_id"],
    }


# Finished productions of the listed rows, latest end first.
_PRODUCTIONS = """
SELECT row_key, optics_id, camera_id, finished_on, month_only, project_id FROM archive_finished
WHERE row_key IN {listed} AND production_done = 1
ORDER BY finished_on DESC, project_id IS NULL, project_id DESC"""


def of_productions(
    conn: sqlite3.Connection, row_keys: Collection[str]
) -> dict[tuple[str, int | None, int | None], dict[str, Any]]:
    """`{(row key, optics id, camera id): {on, month_only, project_id}}`, the latest setup's."""
    out: dict[tuple[str, int | None, int | None], dict[str, Any]] = {}
    for row_key, found in idlist.grouped(conn, _PRODUCTIONS, row_keys, "row_key", dict).items():
        for r in found:
            out.setdefault((row_key, r["optics_id"], r["camera_id"]), _out(r))
    return out


def of_row(productions: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The row's label: how many of its productions are finished, and the latest one's end."""
    ends = [p["finished"] for p in productions if p.get("finished")]
    if not ends:
        return None
    latest = max(ends, key=lambda e: e["on"])
    return {**latest, "productions": len(productions), "finished": len(ends)}


def of_rigs(conn: sqlite3.Connection, row_key: str) -> dict[int, dict[str, Any]]:
    """`{rig id: {on, month_only, project_id}}` of the row's finished setups, for its window."""
    found = conn.execute(
        "SELECT * FROM archive_finished WHERE row_key = ? AND finished_on IS NOT NULL", (row_key,)
    )
    return {r["rig_id"]: _out(r) for r in found}
