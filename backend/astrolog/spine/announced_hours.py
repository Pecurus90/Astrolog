"""Provisional hours of the open projects and the ones never found (notte-col-plugin.md par. 2),
written with the projects' hours and when the plugin announces a frame."""

import sqlite3
from collections import defaultdict
from datetime import timedelta
from enum import StrEnum

from ..clock import iso_z, parse_iso
from ..db.replace_table import replace_rows
from ..pipeline.receipts import ScanStatus, SkipReason
from . import announced_frames, project_frames
from .stages import StageName, StageStatus


class Hours(StrEnum):
    """`project_announced.state`."""

    PROVISIONAL = "provisional"
    NOT_FOUND = "not_found"


# Every announced frame with its project; no project: out of a plan.
_SHOTS = """
SELECT a.id, a.setup_id, a.night_date, a.block, a.filter_key, a.exposure_s, a.start_utc, a.ra_deg,
       a.dec_deg, a.project_id, p.catalog_slug, p.rig_key, p.finished_at
FROM announced_frames a LEFT JOIN projects p ON p.id = a.project_id
"""
# Frames the hours already know: in a project, or placed elsewhere. One still waiting in Da
# confermare is not: its hours stay provisional.
_KNOWN = """
SELECT frame_id FROM project_frames
UNION SELECT frame_id FROM frame_stages WHERE stage = ? AND status = ?
"""
# The folders holding a file of each frame, or that held it.
_ROOTS = "SELECT DISTINCT frame_id, root_id FROM pipeline_files"
# When the user's scan last read each folder to the end, no file left as still being written
# (it is in the folder). Behind's own rounds keep no such count: they say nothing.
_READ = f"""SELECT root_id, MAX(scanned_at) FROM pipeline_scans
WHERE status = '{ScanStatus.OK}'
  AND json_extract(skipped_by_reason, '$.{SkipReason.STILL_WRITING}') IS NULL
GROUP BY root_id"""  # noqa: S608 - our constants
# Columns of `project_announced`.
_ROW = ("project_id", "panel", "filter_key", "night_date", "state", "frames", "integration_s")


def _end(shot: sqlite3.Row) -> str:
    """When the exposure closed; '' without a start."""
    start = parse_iso(shot["start_utc"])
    return "" if start is None else iso_z(start + timedelta(seconds=shot["exposure_s"] or 0))


class _Passed:
    """Which nights a scan went over: the folder that holds a setup's frames of that night, or of
    a later one, was read to the end after the night's last frame."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        shots: list[sqlite3.Row],
        found: dict[str, list[announced_frames.Match]],
    ) -> None:
        """Each setup's newest night per folder, from the frames found, and when nights ended."""
        roots: dict[int, set[int]] = defaultdict(set)
        if found:
            for frame, root in conn.execute(_ROOTS):
                roots[frame].add(root)
        self._read = {r[0]: r[1] for r in conn.execute(_READ)}
        self._ends: dict[tuple[int | None, str], str] = {}
        self._newest: dict[int | None, dict[int, str]] = defaultdict(dict)
        for s in shots:
            setup, night = s["setup_id"], s["night_date"] or ""
            self._ends[(setup, night)] = max(self._ends.get((setup, night), ""), _end(s))
            newest = self._newest[setup]
            for root in {r for m in found.get(s["id"], ()) for r in roots[m.frame_id]}:
                newest[root] = max(newest.get(root, ""), night)

    def over(self, shot: sqlite3.Row) -> bool:
        """Whether a file of this frame's night, missing now, was looked for."""
        setup, night = shot["setup_id"], shot["night_date"] or ""
        ended = self._ends[(setup, night)]
        return any(
            newest >= night and self._read.get(root, "") > ended
            for root, newest in self._newest[setup].items()
        )


def write(conn: sqlite3.Connection) -> None:
    """Redone whole, after `project_frames`: a frame read counts there and no more here."""
    shots = conn.execute(_SHOTS).fetchall()
    found = announced_frames.matches(conn) if shots else {}
    done = (StageName.GROUP, StageStatus.DONE)
    known = {r[0] for r in conn.execute(_KNOWN, done)} if found else set()
    passed = _Passed(conn, shots, found)
    panels = project_frames.Panels(conn)
    last = {r[0]: r[1] for r in conn.execute(project_frames.LAST_NIGHTS)}
    rows: dict[tuple[int, int, str, str, str], list[float]] = defaultdict(lambda: [0, 0.0])
    for s in shots:
        if s["project_id"] is None or s["finished_at"] or s["block"] == announced_frames.STARS:
            continue  # no hours to add to
        frames = found.get(s["id"], [])
        if any(m.aside or m.frame_id in known for m in frames):
            continue
        state = Hours.NOT_FOUND if not frames and passed.over(s) else Hours.PROVISIONAL
        if state == Hours.NOT_FOUND and (last.get(s["project_id"]) or "") > (s["night_date"] or ""):
            continue  # said until a later night of the project is read
        panel = panels.of(s["catalog_slug"], s["rig_key"], s["ra_deg"], s["dec_deg"])
        row = rows[(s["project_id"], panel, s["filter_key"], s["night_date"] or "", state)]
        row[0] += 1
        row[1] += s["exposure_s"] or 0.0
    replace_rows(conn, "project_announced", _ROW, [(*k, int(n), t) for k, (n, t) in rows.items()])
