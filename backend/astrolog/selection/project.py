"""Selection from a project (board v139 "Parti da: Un progetto in corso"): its `project_frames`
in every night, the projects in progress for the dropdown, the ring of kept hours on the goal."""

import sqlite3
from collections.abc import Sequence
from typing import Any

from ..spine import project_read
from ..spine.project_ahead import Group

# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

_EXISTS = "SELECT 1 FROM projects WHERE id = ?"  # Whether the project is there.
_FRAMES = "SELECT frame_id FROM project_frames WHERE project_id = ?"  # A project's frames.
# The evenings of the given frames, in date order.
_NIGHTS = """
SELECT DISTINCT n.night_date FROM frames AS f JOIN nights AS n ON n.id = f.night_id
WHERE f.id IN ({marks}) ORDER BY n.night_date
"""


def frame_ids(conn: sqlite3.Connection, project_id: int) -> set[int] | None:
    """The project's frames; None when the project is not there."""
    if conn.execute(_EXISTS, (project_id,)).fetchone() is None:
        return None
    return {r[0] for r in conn.execute(_FRAMES, (project_id,))}


def nights(conn: sqlite3.Connection, ids: set[int]) -> list[str]:
    """Every evening the frames were shot in: the project's whole span."""
    if not ids:
        return []
    found = sorted(ids)
    sql = _NIGHTS.format(marks=", ".join("?" * len(found)))  # segnaposto-ok: frame ids
    return [r[0] for r in conn.execute(sql, found)]


def _goals(row: dict[str, Any]) -> list[dict[str, Any]]:
    """A Progetti row's filters with a goal, as its bar sums them over the panels."""
    return [b for b in row["bar"] if b["goal_s"] is not None]


def running(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """The projects in progress (Progetti's "In corso"), for the board's dropdown: names, the goal
    per filter, the frames the project holds."""
    return [
        {"id": r["id"], "name": r["name"], "object_name": r["object_name"],
         "common_name": r["common_name"], "rig_title": r["rig_title"],
         "frames": sum(b["frames"] for b in r["bar"]),
         "goals": [{k: b[k] for k in ("filter_name", "passband", "goal_s")} for b in _goals(r)]}
        for r in project_read.rows(conn) if r["group"] == Group.RUNNING
    ]  # fmt: skip


def progress(
    conn: sqlite3.Connection, project_id: int, kept: dict[str, float], total_s: float, not_kept: int
) -> dict[str, Any]:
    """The board's ring (`PC`): the kept hours against the goal, per filter with a goal; as
    Progetti counts it, one filter's extra does not cover another's missing hours."""
    (row,) = project_read.rows(conn, project_id)
    filters = [
        {"filter_name": b["filter_name"], "passband": b["passband"], "goal_s": b["goal_s"],
         "kept_s": kept.get(b["filter_key"], 0.0),
         "done_pct": project_read.done_pct(kept.get(b["filter_key"], 0.0), b["goal_s"])}
        for b in _goals(row)
    ]  # fmt: skip
    kept_s = sum(kept.values())
    goal = row["goal_s"]
    toward = sum(min(f["kept_s"], f["goal_s"]) for f in filters)
    reached = goal is not None and toward >= goal
    pct = project_read.done_pct(kept_s if reached else toward, goal)
    return {
        "id": project_id, "name": row["name"], "object_name": row["object_name"],
        "common_name": row["common_name"], "goal_s": goal, "kept_s": kept_s, "total_s": total_s,
        "not_kept": not_kept, "done_pct": pct,
        "goal_reached": reached, "filters": filters,
    }  # fmt: skip


def blocks(found: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """The board's "Per filtro e posa" (`RS.blocchi`): the first block whose rows tell two
    exposures apart, alone; none when the project has one exposure per filter."""
    shown = [b for b in found if any(r["shows_exposure"] for r in b["rows"])]
    return shown[:1]
