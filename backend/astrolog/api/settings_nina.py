"""Impostazioni > N.I.N.A. (planner.md, "Crea"): gain, offset and binning each camera starts
Crea's rows with, broadband and narrowband. Kept by camera name; null: as N.I.N.A.'s profile."""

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
# Every written start: camera name, band, gain, offset, binning.
_STARTS = 'SELECT camera, band, gain, "offset", binning FROM nina_camera_start'
# Writes one camera's band start whole, replacing what was there.
_WRITE = (
    'INSERT INTO nina_camera_start (camera, band, gain, "offset", binning) VALUES (?, ?, ?, ?, ?)'
    " ON CONFLICT (camera, band) DO UPDATE SET gain = excluded.gain,"
    ' "offset" = excluded."offset", binning = excluded.binning'
)
_FIELDS = ("gain", "offset", "binning")  # the numbers a camera's band start holds


class CameraStart(BaseModel):
    """A Gear camera's N.I.N.A. starting gain, offset, binning for broadband and narrowband."""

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
    """Request writing one camera's start for one band whole; a null field clears it."""

    camera_id: int
    band: Literal["broad", "narrow"]


def starts(conn: sqlite3.Connection) -> dict[tuple[str, str], dict]:
    """(camera name, band) -> gain, offset, binning: the start of Crea's rows."""
    return {(r[0], r[1]): dict(zip(_FIELDS, r[2:], strict=True)) for r in conn.execute(_STARTS)}


def _list(conn: sqlite3.Connection) -> CameraStarts:
    """Every Gear camera with its broadband and narrowband start, null where nothing is written."""
    found = starts(conn)
    empty = dict.fromkeys(_FIELDS)
    is_colour = unfiltered.colour_reader(conn)  # the card wins over the files' vote
    return CameraStarts(
        cameras=[
            CameraStart(
                camera_id=cid,
                camera_name=name,
                colour=is_colour(name),
                broad=Start(**found.get((name, "broad"), empty)),
                narrow=Start(**found.get((name, "narrow"), empty)),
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
    """Writes one camera's band whole: a null clears it. 404 `camera_not_found`."""
    row = conn.execute(
        "SELECT name FROM instruments WHERE id = ? AND kind = 'camera'", (body.camera_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "camera_not_found"})
    with transaction(conn):
        conn.execute(_WRITE, (row[0], body.band, body.gain, body.offset, body.binning))
    return _list(conn)
