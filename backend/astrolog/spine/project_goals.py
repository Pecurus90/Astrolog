"""A filter's whole goal written on the rows that count (planner.md): a mosaic with a goal on every
panel shares it among them, any other project keeps it on the whole field."""

import sqlite3

from .project_read import goal_rows, panels_of

# the numbers that say how many panels
_PROJECT = 'SELECT ra_deg, cols, "rows" FROM projects WHERE id = ?'
# the goals of the images, never the stars rows
_LIGHT = "SELECT panel, filter_key, goal_s FROM project_goals WHERE project_id = ? AND role = ?"
# A goal on its row; exposure and binning stay as the row had them.
_PUT = (
    "INSERT INTO project_goals (project_id, panel, role, filter_key, goal_s)"
    " VALUES (?, ?, 'light', ?, ?)"
    " ON CONFLICT (project_id, panel, role, filter_key) DO UPDATE SET goal_s = excluded.goal_s"
)


def write_whole(conn: sqlite3.Connection, project_id: int, filter_key: str, goal_s: float) -> None:
    """The filter's goal over all panels becomes `goal_s`: each panel keeps its share, a filter
    without a goal is shared evenly."""
    project = dict(conn.execute(_PROJECT, (project_id,)).fetchone())
    light = [dict(r) for r in conn.execute(_LIGHT, (project_id, "light"))]
    counted = goal_rows(light, count := panels_of(project))
    shares = {s["panel"]: s["goal_s"] for s in counted if s["filter_key"] == filter_key}
    if not shares:
        on_panels = any(s["panel"] > 0 for s in counted)
        shares = dict.fromkeys(range(1, count + 1) if on_panels else [0], 1.0)
    whole = sum(shares.values())
    conn.executemany(
        _PUT, [(project_id, p, filter_key, goal_s * part / whole) for p, part in shares.items()]
    )
