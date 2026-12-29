"""Projects of the Solar system over HTTP (docs/domini/sistema-solare.md, "Salvato in Progetti"):
apart from `/projects`, which counts frames, hours and good months."""

import datetime as dt
import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import AwareDatetime

from ..db.transaction import transaction
from ..ephemeris import globe
from ..ephemeris.bodies import Body
from ..site_of import home_site
from ..spine import solar_projects
from ..spine.solar_projects import Choices, Pinned, SolarProject
from .deps import get_db
from .models_planner_body_frame import BodyMosaicIn
from .models_projects import ProjectDeleted
from .models_solar_projects import (
    SolarMosaic,
    SolarProjectDetail,
    SolarProjectEdit,
    SolarProjectIn,
    SolarProjectList,
    SolarProjectRow,
)
from .planner_body import WIDE, asked_instant
from .rig_key import rig_key_by_id

router = APIRouter(prefix="/api/v1", tags=["projects"])


def _face(conn: sqlite3.Connection, body: Body, at: dt.datetime | None) -> globe.Globe:
    """The disc a zone is drawn on, from home as the Planner shows it; without a home, from the
    middle of the Earth."""
    home = home_site(conn)
    place = None if home is None else (home.latitude, home.longitude)
    return globe.globes(body, [asked_instant(at)], place)[0]


def _pinned(
    conn: sqlite3.Connection, asked: SolarProjectIn, mosaic: BodyMosaicIn | None
) -> Pinned | None:
    """The zone held to the body; 422 `empty_zone` for a zone without a side."""
    zone = None if mosaic is None else mosaic.zone
    if zone is None:
        return None
    if zone.x0 == zone.x1 or zone.y0 == zone.y1:
        raise HTTPException(status_code=422, detail={"code": "empty_zone"})
    return solar_projects.pin(asked.body, _face(conn, asked.body, asked.at), zone)


def _choices(
    conn: sqlite3.Connection, asked: SolarProjectIn, kept: Pinned | None = None
) -> Choices:
    """What is asked, by stable keys; a planet takes no mosaic. `kept`: the zone already saved,
    instead of the one asked."""
    mosaic = asked.mosaic if asked.body in WIDE else None
    return Choices(
        body=asked.body,
        rig_key=rig_key_by_id(conn, asked.rig_id),
        factor=asked.factor,
        filter=asked.filter,
        rotation_deg=asked.rotation_deg,
        overlap_pct=None if mosaic is None else mosaic.overlap_pct,
        zone=kept if kept and mosaic else _pinned(conn, asked, mosaic),
    )


def _row(p: SolarProject) -> SolarProjectRow:
    """A project as Progetti lists it."""
    c = p.choices
    mosaic = None
    if c.overlap_pct is not None:
        mosaic = SolarMosaic(
            overlap_pct=c.overlap_pct, whole=c.zone is None, place=solar_projects.place_name(c)
        )
    return SolarProjectRow(
        id=p.id,
        body=c.body,
        rig_id=p.rig_id,
        rig_title=p.rig_title,
        factor=c.factor,
        filter=c.filter,
        rotation_deg=c.rotation_deg,
        mosaic=mosaic,
        created_at=p.created_at,
    )


def _one(conn: sqlite3.Connection, project_id: int) -> SolarProject:
    """404 `project_not_found`."""
    found = solar_projects.rows(conn, project_id)
    if not found:
        raise HTTPException(status_code=404, detail={"code": "project_not_found"})
    return found[0]


def _detail(
    conn: sqlite3.Connection, project_id: int, at: dt.datetime | None
) -> SolarProjectDetail:
    """A project with its zone where it is on the disc at that instant."""
    p = _one(conn, project_id)
    c = p.choices
    zone = None
    if c.zone is not None:
        zone = solar_projects.unpin(c.body, _face(conn, c.body, at), c.zone)
    return SolarProjectDetail(**_row(p).model_dump(), zone=zone)


def _alone_or_raise(
    conn: sqlite3.Connection, choices: Choices, project_id: int | None = None
) -> None:
    """409 `project_exists` with its id: the same choices are the same project."""
    found = solar_projects.same(conn, choices)
    if found is not None and found != project_id:
        raise HTTPException(status_code=409, detail={"code": "project_exists", "project_id": found})


@router.get("/solar-projects", response_model=SolarProjectList)
def solar_project_list(conn: sqlite3.Connection = Depends(get_db)) -> SolarProjectList:
    """The Moon, the Sun and the planets saved from the Planner, last made first."""
    return SolarProjectList(projects=[_row(p) for p in solar_projects.rows(conn)])


@router.get("/solar-projects/{project_id}", response_model=SolarProjectDetail)
def solar_project_detail(
    project_id: int,
    at: Annotated[AwareDatetime | None, Query(description="The instant; without it, now.")] = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> SolarProjectDetail:
    """One project, as the Planner opens it: a zone follows its place on the Moon, or on the Sun's
    disc, to where it is at that instant. 404 `project_not_found`; 422 `out_of_ephemeris`."""
    return _detail(conn, project_id, at)


# [C RFC 9110 15.3.2: 201 Created]
@router.post("/solar-projects", response_model=SolarProjectDetail, status_code=201)
def create_solar_project(
    asked: SolarProjectIn, conn: sqlite3.Connection = Depends(get_db)
) -> SolarProjectDetail:
    """Salva come progetto. 404 `rig_not_found`; 409 `project_exists` with its `project_id`: the
    same choices are there; 422 `empty_zone`, `out_of_ephemeris`."""
    choices = _choices(conn, asked)
    with transaction(conn):
        _alone_or_raise(conn, choices)
        project_id = solar_projects.insert(conn, choices)
    return _detail(conn, project_id, asked.at)


@router.put("/solar-projects/{project_id}", response_model=SolarProjectDetail)
def replace_solar_project(
    project_id: int, asked: SolarProjectEdit, conn: sqlite3.Connection = Depends(get_db)
) -> SolarProjectDetail:
    """Aggiorna il progetto: every choice, as the Planner shows it now. 404 `project_not_found`,
    `rig_not_found`; 409 `project_exists`: another project has these choices; 422 as creating."""
    old = _one(conn, project_id).choices
    kept = old.zone if asked.same_zone and old.body == asked.body else None
    choices = _choices(conn, asked, kept)
    with transaction(conn):
        _alone_or_raise(conn, choices, project_id)
        solar_projects.update(conn, project_id, choices)
    return _detail(conn, project_id, asked.at)


@router.delete("/solar-projects/{project_id}", response_model=ProjectDeleted)
def delete_solar_project(
    project_id: int, conn: sqlite3.Connection = Depends(get_db)
) -> ProjectDeleted:
    """The project goes; nothing else changes. 404 `project_not_found`."""
    _one(conn, project_id)
    with transaction(conn):
        solar_projects.delete(conn, project_id)
    return ProjectDeleted(project_id=project_id, deleted=True)
