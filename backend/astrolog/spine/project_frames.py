"""Each raw frame's project and each project's hours (planner.md, "Avanzamento"), written with
the gear's hours. One project per object and rig: a frame has one at most."""

import sqlite3
from collections import defaultdict
from dataclasses import dataclass

from ..db.replace_table import replace_rows
from .declarations import answer_key  # the spine's door to the filter words (ADR 0030)
from .project_panels import Framing, panel_of
from .rigs import rigs_with_keys

NO_PANEL = 0
# a project's framing, as `projects` stores it
FRAMING_COLUMNS = ("ra_deg", "dec_deg", "rotation_deg", "cols", "rows", "overlap_pct")
# each project's last night of a frame that counts (selezione.md, "Le ore")
LAST_NIGHTS = """
SELECT pf.project_id, MAX(f.local_night) FROM project_frames pf JOIN frames f ON f.id = pf.frame_id
WHERE f.copy_of IS NULL AND f.set_aside IS NULL GROUP BY pf.project_id
"""

_FRAMES = """
SELECT f.id, f.rig_id, o.catalog_slug, fl.name AS filter_name, f.exposure_s,
       f.set_aside, s.ra_deg, s.dec_deg
FROM frames f JOIN objects o ON o.id = f.object_id
LEFT JOIN filters fl ON fl.id = f.filter_id
LEFT JOIN frame_sky s ON s.frame_id = f.id
WHERE f.image_type = 'light' AND f.copy_of IS NULL AND f.rig_id IS NOT NULL
  AND o.catalog_slug IS NOT NULL
"""

# the rig's measured field (`gear_usage.write_fields` reads the same)
_FIELDS = """SELECT subject_id, width_deg, height_deg FROM gear_usage
WHERE subject = 'rig' AND width_deg IS NOT NULL AND height_deg IS NOT NULL"""


@dataclass(frozen=True)
class _Project:
    id: int
    framing: Framing | None


def _projects(conn: sqlite3.Connection) -> dict[tuple[str, str], _Project]:
    out = {}
    for r in conn.execute("SELECT * FROM projects"):
        framing = None
        if r["ra_deg"] is not None:
            framing = Framing(
                r["ra_deg"], r["dec_deg"], r["rotation_deg"], r["cols"], r["rows"],
                r["overlap_pct"],
            )  # fmt: skip
        out[(r["catalog_slug"], r["rig_key"])] = _Project(r["id"], framing)
    return out


def _panel(project: _Project, field: tuple[float, float] | None, frame: sqlite3.Row) -> int | None:
    """The panel, `NO_PANEL` when it cannot be told, `None` when the frame is outside."""
    f = project.framing
    if f is None or field is None or frame["ra_deg"] is None:
        return NO_PANEL
    n = panel_of(f, *field, frame["ra_deg"], frame["dec_deg"])
    if n is None:
        return None
    return n if f.cols * f.rows > 1 else NO_PANEL


def write(conn: sqlite3.Connection) -> None:
    """Redone whole, after the rigs' fields: a framing, an answer or a solve moves any frame."""
    projects = _projects(conn)
    keys = {r["id"]: key for key, r in rigs_with_keys(conn)}
    fields = {r[0]: (r[1], r[2]) for r in conn.execute(_FIELDS)}
    owned: list[tuple[int, int, int]] = []
    hours: dict[tuple[int, int, str], list[float]] = defaultdict(lambda: [0, 0.0])
    for frame in conn.execute(_FRAMES):
        project = projects.get((frame["catalog_slug"], keys.get(frame["rig_id"], "")))
        if project is None:
            continue
        panel = _panel(project, fields.get(frame["rig_id"]), frame)
        if panel is None:
            continue
        owned.append((frame["id"], project.id, panel))
        if frame["set_aside"] is not None:
            continue  # it stays the project's, the hours leave it (selezione.md, "Le ore")
        tally = hours[(project.id, panel, answer_key("filter", frame["filter_name"]))]
        tally[0] += 1
        tally[1] += frame["exposure_s"] or 0.0
    replace_rows(conn, "project_frames", ("frame_id", "project_id", "panel"), owned)
    replace_rows(
        conn,
        "project_hours",
        ("project_id", "panel", "filter_key", "frames", "integration_s"),
        [(*k, int(n), s) for k, (n, s) in hours.items()],
    )
