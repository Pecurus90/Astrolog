"""The orbit of an object of the register over HTTP, and the Solar system around it."""

import sqlite3
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query

from ..orbits.fetch import Outcome
from ..research import elements
from ..research.elements import ObjectOrbit
from .deps import get_db

router = APIRouter(prefix="/api/v1/research/register", tags=["research"])

# What a step in time is: the same number of days whatever the month.
MONTH = timedelta(days=30)  # [P the board's]
# How many steps away from today at most: the planets are known that far, and no farther.
MONTHS_MOST = 600  # [T] fifty years


def _exists(conn: sqlite3.Connection, object_id: int) -> None:
    """404 `object_not_found` when there is no such object."""
    if conn.execute("SELECT 1 FROM register_objects WHERE id = ?", (object_id,)).fetchone() is None:
        raise HTTPException(status_code=404, detail={"code": "object_not_found"})


@router.get("/objects/{object_id}/orbit", response_model=ObjectOrbit)
def read_orbit(
    object_id: int,
    months: int = Query(0, ge=-MONTHS_MOST, le=MONTHS_MOST),
    conn: sqlite3.Connection = Depends(get_db),
) -> ObjectOrbit:
    """The orbit of an asteroid or a comet, and the Solar system seen from the north of the ecliptic
    now, or so many months of thirty days from now. `state` says why there is none; `view` is null
    also where the planets are not known. 404 `object_not_found`."""
    _exists(conn, object_id)
    return elements.of(conn, object_id, datetime.now(UTC) + months * MONTH)


@router.post("/objects/{object_id}/orbit", response_model=ObjectOrbit)
def ask_orbit(object_id: int, conn: sqlite3.Connection = Depends(get_db)) -> ObjectOrbit:
    """Asks the JPL now for the orbit of an object never asked. 404 `object_not_found`; 503 with
    why not: `refused`, `limited`, `unreachable`, `bad_answer`, `busy`: asked already."""
    _exists(conn, object_id)
    now = datetime.now(UTC)
    said = elements.ask_now(conn, object_id, now)
    if said != Outcome.OK:
        raise HTTPException(status_code=503, detail={"code": said})
    return elements.of(conn, object_id, now)
