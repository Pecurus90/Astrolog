"""A frame the plugin announces, taken in (notte-col-plugin.md par. 8): its night, its project and
the filter of the plan's row it comes from; then the provisional hours, or a Ricerca event done."""

import sqlite3
from dataclasses import replace

from ..db.keep_once import keep_once
from ..site_of import night_said
from . import (
    announced_frames,
    announced_hours,
    download_times,
    planner_create,
    project_read,
    project_write,
    research_done,
    rig_filters,
    rig_wheel,
    rigs,
)
from .announced_frames import Shot
from .declarations import answer_key

_RIG_KEY = "SELECT rig_key FROM projects WHERE id = ?"  # a project's setup; no row: no project


def arrive(conn: sqlite3.Connection, shot: Shot) -> bool:
    """Caller's transaction. `False` when its id had already arrived: nothing changes."""
    pid, night = shot.project_id, night_said(conn, shot.night_date, shot.start_utc)
    rig = conn.execute(_RIG_KEY, (pid,)).fetchone()
    if pid is None or rig is None:  # out of the plan, or its project deleted since it was asked
        key = answer_key("filter", shot.filter_name)
        shot = replace(shot, project_id=None, night_date=night, filter_key=key)
    else:
        key = _filter(conn, pid, rig[0], shot.filter_name)
        shot = replace(shot, night_date=night, filter_key=key)
    if not keep_once(conn, "announced_frames", shot):
        return False
    download_times.write(conn, shot.setup_id)
    if shot.block == announced_frames.STARS:  # announced late, its frame may count already
        project_write.follow(conn)
    else:
        announced_hours.write(conn)
    research_done.arrive(conn, shot)
    return True


def _colour(conn: sqlite3.Connection, rig_key: str) -> bool:
    """Whether the setup's camera is known to be a colour one."""
    cameras = [planner_create.rig_filters(conn, r["id"]) for k, r in rigs.rigs_with_keys(conn)
               if k == rig_key]  # fmt: skip
    return any(c is not None and c.mono is False for c in cameras)


def _filter(conn: sqlite3.Connection, project_id: int, rig_key: str, written: str | None) -> str:
    """The key of the plan's row: the project's filter the plan calls by this name of the wheel;
    without a name, the project's only one."""
    goals = project_read.planned_filters(conn, project_id)
    if written is None:
        return goals[0] if len(goals) == 1 else ""
    names = rig_wheel.names(conn, rig_key, _colour(conn, rig_key), None) or {}
    planned = next((k for k in goals if names.get(k) == written), None)
    if planned is not None:
        return planned
    key = answer_key("filter", written)
    if key in goals:
        return key
    # not a row of the plan: the filter the wheel holds under that name
    places = rig_filters.read(conn, rig_key)
    return next((p.filter_key for p in places if p.nina_name == written and p.filter_key), key)
