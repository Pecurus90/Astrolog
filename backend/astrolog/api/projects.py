"""Projects (planner.md, "La pagina Progetti"; ADR 0023): one per object and rig. Every write
moves the derived rows at once: frames, hours, measures, group and next night."""

import sqlite3
from typing import Any, NoReturn

from fastapi import APIRouter, Depends, HTTPException

from ..clock import now_iso
from ..db import config
from ..db.transaction import transaction
from ..site_of import home_site, home_tonight
from ..spine import (
    announced_frames,
    archive,
    previews,
    project_ahead,
    project_frames,
    project_goals,
    project_read,
    project_write,
)
from ..spine.declarations import answer_key
from .archive import production_of, url_of
from .deps import get_db
from .models_archive import ArchivePreview
from .models_projects import (
    Framing,
    GoalIn,
    OffersLater,
    OffersOut,
    ProjectCreate,
    ProjectDeleted,
    ProjectDetail,
    ProjectEdit,
    ProjectList,
    ProjectRow,
)
from .planner_stars import proposed_stars
from .rig_key import rig_key_by_id

router = APIRouter(prefix="/api/v1", tags=["projects"])

_FRAMING = project_frames.FRAMING_COLUMNS  # a project's framing columns, as stored


def _counted(conn: sqlite3.Connection, project_id: int) -> dict[int, float]:
    """Frames whose hours count for the project (as `project_hours`), with their exposure."""
    rows = conn.execute(
        "SELECT f.id, COALESCE(f.exposure_s, 0) FROM project_frames pf"
        " JOIN frames f ON f.id = pf.frame_id"
        " WHERE pf.project_id = ? AND f.set_aside IS NULL AND f.copy_of IS NULL",
        (project_id,),
    )
    stars = announced_frames.star_frames(conn)
    return {fid: float(exp) for fid, exp in rows if fid not in stars}


# Frames, hours and medians in the write; group and next night after it (a slow search must not
# hold the lock).
_follow = project_write.follow


def _ahead(conn: sqlite3.Connection) -> None:
    """Rewrites the projects' good months, group and next night from tonight at home, committed."""
    project_ahead.follow(conn, home_tonight(conn))
    conn.commit()


def _object_or_raise(conn: sqlite3.Connection, slug: str) -> None:
    """Refuses an object that cannot be a project: 422 if it moves, 404 if unknown."""
    code = project_write.refusal(conn, slug)
    if code is not None:
        status = 422 if code == project_write.MOVING else 404
        raise HTTPException(status_code=status, detail={"code": code})


def _exists_or_raise(
    conn: sqlite3.Connection, err: sqlite3.IntegrityError, slug: str, key: str
) -> NoReturn:
    """A project already there for that object and rig becomes 409 `project_exists` with its id;
    any other integrity error is raised as is."""
    if "projects.catalog_slug" not in str(err):
        raise err
    row = conn.execute(
        "SELECT id FROM projects WHERE catalog_slug = ? AND rig_key = ?", (slug, key)
    ).fetchone()
    raise HTTPException(
        status_code=409, detail={"code": "project_exists", "project_id": row[0] if row else None}
    ) from err


def _framing_values(f: Framing | None) -> tuple[Any, ...]:
    """Framing column values to store; without a framing: no centre, one panel, 20% overlap."""
    if f is None:
        return (None, None, None, 1, 1, 20.0)
    return tuple(getattr(f, k) for k in _FRAMING)


_OLD = (  # a project's goal rows of one role, before a rewrite
    "SELECT panel, filter_key, binning FROM project_goals WHERE project_id = ? AND role = ?"
)
_DROP = "DELETE FROM project_goals WHERE project_id = ? AND role = ?"  # a role's goal rows
# A rig's optics and camera, ids and names: the Archive's photo place of its production.
_PIECES = """
SELECT r.optics_id, o.name, r.camera_id, k.name FROM rigs AS r
LEFT JOIN instruments AS o ON o.id = r.optics_id LEFT JOIN instruments AS k ON k.id = r.camera_id
WHERE r.id = ?
"""
# Whether a project has star rows.
_HAS_STARS = "SELECT 1 FROM project_goals WHERE project_id = ? AND role = 'stars' LIMIT 1"


def _write_goals(
    conn: sqlite3.Connection, project_id: int, goals: list[GoalIn], role: str = "light"
) -> None:
    """Replaces the rows of one role; a binning not sent stays as the row had it."""
    old = {(panel, key): binning for panel, key, binning in conn.execute(_OLD, (project_id, role))}
    conn.execute(_DROP, (project_id, role))
    rows: dict[tuple[int, str], tuple[Any, ...]] = {}
    for g in goals:
        if g.goal_s is None and g.exposure_s is None:
            continue
        key = (g.panel, answer_key("filter", g.filter))
        binning = g.binning if "binning" in g.model_fields_set else old.get(key)
        rows[key] = (g.goal_s, g.exposure_s, binning)  # the last one written wins
    conn.executemany(
        "INSERT INTO project_goals (project_id, panel, role, filter_key, goal_s, exposure_s,"
        " binning) VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(project_id, p, role, k, *values) for (p, k), values in rows.items()],
    )


def _detail(conn: sqlite3.Connection, project_id: int) -> ProjectDetail:
    """A project's card for the API; 404 `project_not_found`."""
    found = project_read.detail(conn, project_id)
    if found is None:
        raise HTTPException(status_code=404, detail={"code": "project_not_found"})
    return ProjectDetail(**found, picture=_picture(conn, found["catalog_slug"], found["rig_id"]))


def _picture(conn: sqlite3.Connection, slug: str, rig_id: int | None) -> ArchivePreview | None:
    """The Archive's photo of the object made with the rig's optics and camera, if one was put and
    the Archive shows the object: a running project's object lives in Progetti, its place unread."""
    pieces = None if rig_id is None else conn.execute(_PIECES, (rig_id,)).fetchone()
    if pieces is None or not archive.page(conn, limit=1, offset=0, key=slug)[0]:
        return None
    optics_id, optics, camera_id, camera = pieces
    at = previews.of(conn, [slug]).get(("object", slug, optics, camera))
    url = url_of(slug, production_of(optics_id, camera_id))
    return None if at is None else ArchivePreview(url=url, at=at)


@router.get("/projects", response_model=ProjectList)
def project_list(conn: sqlite3.Connection = Depends(get_db)) -> ProjectList:
    """Every project with its group, hours and next night as the round wrote them. `home_site`
    null: no good months, so only running and finished."""
    home = home_site(conn)
    return ProjectList(
        projects=[ProjectRow(**r) for r in project_read.rows(conn)],
        home_site=None if home is None else home.name,
        offers=_offers(conn),
    )


@router.get("/projects/{project_id}", response_model=ProjectDetail)
def project_detail(project_id: int, conn: sqlite3.Connection = Depends(get_db)) -> ProjectDetail:
    """The card: hours per panel and filter, nights with their kind of shooting, good months,
    the three medians. 404 `project_not_found`."""
    return _detail(conn, project_id)


# [C RFC 9110 15.3.2: 201 Created]
@router.post("/projects", response_model=ProjectDetail, status_code=201)
def create_project(
    body: ProjectCreate, conn: sqlite3.Connection = Depends(get_db)
) -> ProjectDetail:
    """A project for an object and a rig of Gear; frames already shot count at once.

    404 `object_not_found`, `rig_not_found`; 422 `moving_object` for a body or a comet;
    409 `project_exists` with its `project_id`, one per object and rig."""
    _object_or_raise(conn, body.catalog_slug)
    key = rig_key_by_id(conn, body.rig_id)
    try:
        with transaction(conn):
            project_id = project_write.insert(
                conn, body.catalog_slug, key, _framing_values(body.framing)
            )
            _write_goals(conn, project_id, body.goals)
            _write_goals(conn, project_id, body.stars, "stars")
            conn.execute(
                "UPDATE projects SET priority = ?, name = ? WHERE id = ?",
                (body.priority, body.name, project_id),
            )
            _follow(conn)
    except sqlite3.IntegrityError as err:
        _exists_or_raise(conn, err, body.catalog_slug, key)
    _ahead(conn)
    return _detail(conn, project_id)


def _edit(conn: sqlite3.Connection, project_id: int, body: ProjectEdit, sent: set[str]) -> None:
    """Inside the transaction. Raising the goal reopens a finished project (planner.md)."""
    if "name" in sent:
        name = body.name
        conn.execute("UPDATE projects SET name = ? WHERE id = ?", (name, project_id))
    if "rig_id" in sent and body.rig_id is not None:
        conn.execute(
            "UPDATE projects SET rig_key = ? WHERE id = ?",
            (rig_key_by_id(conn, body.rig_id), project_id),
        )
    if "framing" in sent:
        sets = ", ".join(f'"{k}" = ?' for k in _FRAMING)
        conn.execute(
            f"UPDATE projects SET {sets} WHERE id = ?",  # noqa: S608 - our column names
            (*_framing_values(body.framing), project_id),
        )
    if body.goals is not None:
        _write_goals(conn, project_id, body.goals)
    for h in body.hours or ():
        project_goals.write_whole(conn, project_id, h.filter_key, h.goal_s)
    if body.stars is not None:
        _write_goals(conn, project_id, body.stars, "stars")
    _turn_stars(conn, project_id, body.stars_on)
    if body.priority is not None:
        conn.execute("UPDATE projects SET priority = ? WHERE id = ?", (body.priority, project_id))
    if body.finished is not None:
        conn.execute(
            "UPDATE projects SET finished_at = ? WHERE id = ?",
            (now_iso() if body.finished else None, project_id),
        )


def _turn_stars(conn: sqlite3.Connection, project_id: int, on: bool | None) -> None:
    """Modifica's "Stelle": off drops the star rows; on with none writes Crea's (planner.md)."""
    if on is None:
        return
    has = conn.execute(_HAS_STARS, (project_id,)).fetchone() is not None
    if not on:
        conn.execute(_DROP, (project_id, "stars"))
    elif not has:
        _write_goals(conn, project_id, proposed_stars(conn, project_id), "stars")


def _reopen_if_raised(conn: sqlite3.Connection, project_id: int, goal_before: float | None) -> None:
    """Reopened, its frames leave the Archive: the derived rows follow again."""
    row = project_read.rows(conn, project_id)[0]
    goal = row["goal_s"]
    raised = goal is not None and (goal_before is None or goal > goal_before)
    if row["finished_at"] and raised and not row["goal_reached"]:  # per filter, as the ring
        conn.execute("UPDATE projects SET finished_at = NULL WHERE id = ?", (project_id,))
        _follow(conn)


@router.patch("/projects/{project_id}", response_model=ProjectDetail)
def edit_project(
    project_id: int, body: ProjectEdit, conn: sqlite3.Connection = Depends(get_db)
) -> ProjectDetail:
    """Goals, filters and exposures always free. A rig or a framing that would drop hours already
    shot asks first: 409 `hours_would_drop` with `lost_s`, counted on the real frames; `confirm`
    saves anyway. 404 `project_not_found`, `rig_not_found`; 409 `project_exists`."""
    _detail(conn, project_id)  # 404
    sent = body.model_fields_set
    try:
        with transaction(conn):
            before = _counted(conn, project_id)
            goal_before = project_read.rows(conn, project_id)[0]["goal_s"]
            _edit(conn, project_id, body, sent)
            _follow(conn)
            after = _counted(conn, project_id)
            lost = sum(s for fid, s in before.items() if fid not in after)
            if lost > 0 and not body.confirm and sent & {"rig_id", "framing"}:
                raise HTTPException(
                    status_code=409, detail={"code": "hours_would_drop", "lost_s": lost}
                )
            if (body.goals is not None or body.hours) and body.finished is None:
                _reopen_if_raised(conn, project_id, goal_before)
    except sqlite3.IntegrityError as err:
        row = conn.execute("SELECT catalog_slug FROM projects WHERE id = ?", (project_id,))
        slug = row.fetchone()[0]
        _exists_or_raise(conn, err, slug, rig_key_by_id(conn, body.rig_id or 0))
    _ahead(conn)
    return _detail(conn, project_id)


@router.delete("/projects/{project_id}", response_model=ProjectDeleted)
def delete_project(project_id: int, conn: sqlite3.Connection = Depends(get_db)) -> ProjectDeleted:
    """The project goes; its frames stay in the archive. Its derived rows go with it (ON DELETE
    CASCADE): a frame belongs to one project, so no other takes it. 404 `project_not_found`."""
    _detail(conn, project_id)  # 404
    with transaction(conn):
        conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        _follow(conn)  # a pair of the first reading is asked again
    return ProjectDeleted(project_id=project_id, deleted=True)


@router.post("/projects/offers/finished", response_model=OffersOut)
def offers_all_finished(conn: sqlite3.Connection = Depends(get_db)) -> OffersOut:
    """Tutti finiti, from the Dashboard or Progetti: every pair still asked stays in the
    Archivio, and the question closes."""
    with transaction(conn):
        project_write.all_finished(conn)
    return _offers(conn)


@router.put("/projects/offers/later", response_model=OffersOut)
def offers_later(body: OffersLater, conn: sqlite3.Connection = Depends(get_db)) -> OffersOut:
    """Decido dopo hides the cards and stops counting in Da confermare; the question stays
    there, closed, until "Riapri" (`later` false)."""
    with transaction(conn):
        config.write(conn, "offers_later_at", now_iso() if body.later else None)
    return _offers(conn)


def _offers(conn: sqlite3.Connection) -> OffersOut:
    """Project offers from the archive: how many wait, and whether they were put off for later."""
    return OffersOut(**project_read.offers_state(conn))
