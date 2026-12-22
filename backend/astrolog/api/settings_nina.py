"""Impostazioni > N.I.N.A. (planner.md, "Crea"): the binning each camera starts Crea's rows
with, broadband and narrowband. Kept by camera name; null: as N.I.N.A.'s profile."""

import sqlite3
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..db.transaction import transaction
from ..spine import unfiltered
from .deps import get_db
from .models_projects import Start

router = APIRouter(prefix="/api/v1", tags=["settings"])

# Gear's cameras by name: id, name.
_CAMERAS = "SELECT id, name FROM instruments WHERE kind = 'camera' ORDER BY name, id"
# Every written start: camera name, band, binning.
_STARTS = "SELECT camera, band, binning FROM nina_camera_start"
# Writes one camera's band start, replacing what was there.
_WRITE = (
    "INSERT INTO nina_camera_start (camera, band, binning) VALUES (?, ?, ?)"
    " ON CONFLICT (camera, band) DO UPDATE SET binning = excluded.binning"
)


class CameraStart(BaseModel):
    """A Gear camera's N.I.N.A. starting binning for broadband and narrowband."""

    camera_id: int
    camera_name: str
    colour: bool = Field(
        description="One row, broad: Crea starts every band from it (tavola v93 SezioneServizi:51)."
        " Type unknown: false, both bands."
    )
    broad: Start
    narrow: Start


class CameraStarts(BaseModel):
    """Answer of `/settings/nina/cameras`: every camera's starts that Crea's rows begin from."""

    cameras: list[CameraStart] = Field(description="Every camera of Gear, by name.")


class StartIn(Start):
    """Request writing one camera's start for one band; null clears it."""

    camera_id: int
    band: Literal["broad", "narrow"]


def starts(conn: sqlite3.Connection) -> dict[tuple[str, str], int | None]:
    """(camera name, band) -> binning: the start of Crea's rows."""
    return {(camera, band): binning for camera, band, binning in conn.execute(_STARTS)}


def _list(conn: sqlite3.Connection) -> CameraStarts:
    """Every Gear camera with its broadband and narrowband start, null where nothing is written."""
    found = starts(conn)
    is_colour = unfiltered.colour_reader(conn)  # the card wins over the files' vote
    return CameraStarts(
        cameras=[
            CameraStart(
                camera_id=cid,
                camera_name=name,
                colour=is_colour(name),
                broad=Start(binning=found.get((name, "broad"))),
                narrow=Start(binning=found.get((name, "narrow"))),
            )
            for cid, name in conn.execute(_CAMERAS)
        ]
    )


@router.get("/settings/nina/cameras", response_model=CameraStarts)
def camera_starts(conn: sqlite3.Connection = Depends(get_db)) -> CameraStarts:
    """One row per camera of Gear, broadband and narrowband, null where nothing is written."""
    return _list(conn)


@router.put("/settings/nina/cameras", response_model=CameraStarts)
def write_camera_start(body: StartIn, conn: sqlite3.Connection = Depends(get_db)) -> CameraStarts:
    """Writes one camera's band: a null clears it. 404 `camera_not_found`."""
    row = conn.execute(
        "SELECT name FROM instruments WHERE id = ? AND kind = 'camera'", (body.camera_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "camera_not_found"})
    with transaction(conn):
        conn.execute(_WRITE, (row[0], body.band, body.binning))
    return _list(conn)
