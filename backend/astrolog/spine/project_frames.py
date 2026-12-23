"""Each raw frame's project and each project's hours (planner.md, "Avanzamento"), written with
the gear's hours. One project per object and rig: a frame has one at most."""

import sqlite3
from collections import defaultdict
from dataclasses import dataclass

from ..db import derived_fresh
from ..db.replace_table import replace_rows
from ..frame_type import FrameType
from . import announced_frames, archive_finished, counts, project_offers
from .archive import OF_SLUG
from .declarations import (  # the spine's door to the filter words (ADR 0030)
    MOSAIC_FIELD,
    EntityType,
    answer_key,
)
from .project_panels import Framing, panel_of
from .rigs import rigs_with_keys

# Panel of a frame in a one-panel project, or whose panel cannot be told.
NO_PANEL = 0
# a project's framing, as `projects` stores it
FRAMING_COLUMNS = ("ra_deg", "dec_deg", "rotation_deg", "cols", "rows", "overlap_pct")
# the frame's night: its session's, in the site's zone as Notti; before group, the scan's (#141)
_NIGHT = "COALESCE(n.night_date, f.local_night)"
# the session's night row that `_NIGHT` reads
_NIGHT_JOIN = "LEFT JOIN nights n ON n.id = f.night_id"
# each project's last night of a frame that counts (selezione.md, "Le ore"; D4)
LAST_NIGHTS = f"""
SELECT pf.project_id, MAX({_NIGHT}) FROM project_frames pf JOIN frames f ON f.id = pf.frame_id
{_NIGHT_JOIN}
WHERE {counts.COUNTED} AND {announced_frames.NOT_STARS} GROUP BY pf.project_id
"""  # noqa: S608 - constant fragments

# A confirmed mosaic's frames carry the answer's slug, if the catalog still has it (C4c2a).
_FRAMES = f"""
SELECT f.id, f.rig_id, f.object_id, o.catalog_slug, e.slug AS mosaic_slug, fl.name AS filter_name,
       f.exposure_s, f.set_aside, f.mosaic_key, f.panel_id, {_NIGHT} AS night, f.night_id, s.ra_deg,
       s.dec_deg, w.rotation_deg AS crota_deg, w.mirrored, p.created_at AS read_at
FROM frames f LEFT JOIN objects o ON o.id = f.object_id
JOIN pipeline_frames p ON p.id = f.id
LEFT JOIN declarations d ON d.entity_type = '{EntityType.MOSAIC}' AND d.field = '{MOSAIC_FIELD}'
     AND d.entity_key = f.mosaic_key
LEFT JOIN catalog_entries e ON e.slug = {OF_SLUG}
LEFT JOIN filters fl ON fl.id = f.filter_id
LEFT JOIN frame_sky s ON s.frame_id = f.id
LEFT JOIN pipeline_solutions w ON w.frame_id = s.frame_id
{_NIGHT_JOIN}
WHERE f.image_type = '{FrameType.LIGHT}' AND f.copy_of IS NULL AND f.rig_id IS NOT NULL
  AND (o.catalog_slug IS NOT NULL OR e.slug IS NOT NULL)
"""  # noqa: S608 - constant fragments of the spine

# Each rig's measured field width and height, degrees (`gear_usage.write_fields` reads it too).
RIG_FIELDS = """SELECT subject_id, width_deg, height_deg FROM gear_usage
WHERE subject = 'rig' AND width_deg IS NOT NULL AND height_deg IS NOT NULL"""


# the frames an open project holds: rewritten whole, so a trigger would fire on every round
_OPEN_HELD = """SELECT pf.frame_id FROM project_frames pf JOIN projects p ON p.id = pf.project_id
WHERE p.finished_at IS NULL"""


@dataclass(frozen=True)
class _Project:
    """A project as its frames are assigned: id, framing, and whether it is finished."""

    id: int
    framing: Framing | None
    finished: bool = False


def _projects(conn: sqlite3.Connection) -> dict[tuple[str, str], _Project]:
    """Every project by (catalog slug, rig key), with its framing and whether it is finished."""
    out = {}
    for r in conn.execute("SELECT * FROM projects"):
        framing = None
        if r["ra_deg"] is not None:
            framing = Framing(
                r["ra_deg"], r["dec_deg"], r["rotation_deg"], r["cols"], r["rows"],
                r["overlap_pct"],
            )  # fmt: skip
        out[(r["catalog_slug"], r["rig_key"])] = _Project(
            r["id"], framing, r["finished_at"] is not None
        )
    return out


def _seen(
    frame: sqlite3.Row, project: _Project | None, panel: int | None, pair: tuple[str, str] | None
) -> archive_finished.Seen | None:
    """The frame as the Archive has it, with its holder (a closed project's even off its framing);
    None out of the Archive (set aside, or an open project's outside a mosaic: `counts.ALONE`)."""
    held = project if panel is not None or (project and project.finished) else None
    mosaic = frame["mosaic_key"]
    if frame["set_aside"] is not None or (held and not held.finished and mosaic is None):
        return None
    return archive_finished.Seen(
        f"m:{mosaic}" if mosaic is not None else f"o:{frame['object_id']}",
        frame["rig_id"],
        held.id if held else None,
        None if held else pair,
        frame["read_at"],
        frame["night"],
    )


def _panel(project: _Project, field: tuple[float, float] | None, frame: sqlite3.Row) -> int | None:
    """The panel, `NO_PANEL` when it cannot be told, `None` when the frame is outside."""
    return _panel_at(project, field, frame["ra_deg"], frame["dec_deg"])


def _panel_at(
    project: _Project, field: tuple[float, float] | None, ra: float | None, dec: float | None
) -> int | None:
    """`_panel` of a point of the sky, J2000."""
    f = project.framing
    if f is None or field is None or ra is None or dec is None:
        return NO_PANEL
    n = panel_of(f, *field, ra, dec)
    if n is None:
        return None
    return n if f.cols * f.rows > 1 else NO_PANEL


class Panels:
    """The projects' framings on their rigs' fields, read once: the panel of an announced frame."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        """Every project's framing and every rig's field."""
        fields = {r[0]: (r[1], r[2]) for r in conn.execute(RIG_FIELDS)}
        self._projects = _projects(conn)
        self._fields = {key: fields.get(r["id"]) for key, r in rigs_with_keys(conn)}

    def of(self, slug: str, rig_key: str, ra: float | None, dec: float | None) -> int:
        """`NO_PANEL` also outside the framing: the plan says whose the frame is."""
        project = self._projects[(slug, rig_key)]
        return _panel_at(project, self._fields.get(rig_key), ra, dec) or NO_PANEL


def _home(
    projects: dict[tuple[str, str], _Project],
    field: tuple[float, float] | None,
    frame: sqlite3.Row,
    key: str,
) -> tuple[_Project | None, int | None, str | None]:
    """Project and panel, or the slug of the offer. Its object's project first (born before the
    mosaic's yes); then the mosaic's, if the frame is inside; else back to its object (C4c2a)."""
    own, mosaic = frame["catalog_slug"], frame["mosaic_slug"]
    project = projects.get((own, key)) if own else None
    if project is not None:
        return project, _panel(project, field, frame), None
    project = projects.get((mosaic, key)) if mosaic else None
    if project is None:
        return None, None, mosaic or own
    panel = _panel(project, field, frame)
    return (project, panel, None) if panel is not None else (None, None, own)


def _open_held(conn: sqlite3.Connection) -> set[int]:
    """Ids of the frames unfinished projects hold."""
    return {r[0] for r in conn.execute(_OPEN_HELD)}


def write(conn: sqlite3.Connection) -> None:
    """Redone whole, after the rigs' fields: a framing, an answer or a solve moves any frame. The
    frames no project takes make the first reading's question (`project_offers`)."""
    projects = _projects(conn)
    keys = {r["id"]: key for key, r in rigs_with_keys(conn)}
    fields = {r[0]: (r[1], r[2]) for r in conn.execute(RIG_FIELDS)}
    first_end = project_offers.first_reading_end(conn)
    owned: list[tuple[int, int, int]] = []
    hours: dict[tuple[int, int, str], list[float]] = defaultdict(project_offers.new_tally)
    nights: dict[tuple[int, int], list[float]] = defaultdict(project_offers.new_tally)
    pairs: dict[tuple[str, str], project_offers.Pair] = {}
    seen: list[archive_finished.Seen | None] = []
    stars = announced_frames.star_frames(conn)
    for frame in conn.execute(_FRAMES):
        key = keys.get(frame["rig_id"], "")
        filter_key = answer_key("filter", frame["filter_name"])
        project, panel, offer_slug = _home(projects, fields.get(frame["rig_id"]), frame, key)
        pair = (offer_slug, key) if key and offer_slug else None
        seen.append(_seen(frame, project, panel, pair))
        if project is None:
            if key and offer_slug:  # a rig without a key cannot make a project
                offer = pairs.setdefault((offer_slug, key), project_offers.Pair(frame["rig_id"]))
                project_offers.meet(offer, frame, filter_key, first_end, offer_slug)
            continue
        if panel is None:
            continue
        owned.append((frame["id"], project.id, panel))
        if frame["set_aside"] is not None or frame["id"] in stars:
            continue  # it stays the project's, the hours leave it (selezione.md, "Le ore"; D4)
        project_offers.tally(hours[(project.id, panel, filter_key)], frame)
        if frame["night_id"] is not None:
            project_offers.tally(nights[(project.id, frame["night_id"])], frame)
    project_offers.write(conn, pairs, fields)
    archive_finished.write(conn, (s for s in seen if s is not None))
    held = _open_held(conn)
    replace_rows(conn, "project_frames", ("frame_id", "project_id", "panel"), owned)
    if _open_held(conn) != held:
        derived_fresh.mark_stale(conn)  # an open project's frames leave the Archive (counts.ALONE)
    replace_rows(
        conn,
        "project_hours",
        ("project_id", "panel", "filter_key", "frames", "integration_s", "untimed"),
        [(*k, int(n), s, int(u)) for k, (n, s, u) in hours.items()],
    )
    replace_rows(
        conn,
        "project_nights",
        ("project_id", "night_id", "frames", "integration_s", "untimed"),
        [(*k, int(n), s, int(u)) for k, (n, s, u) in nights.items()],
    )
