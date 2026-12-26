"""The Ricerca by numbers over HTTP: measures by month and kind, what the residuals depend on."""

import sqlite3

from fastapi import APIRouter, Depends, Query

from ..research.ranking import Standing, standing
from ..research.statistics import RegisterStatistics, statistics
from .deps import get_db

router = APIRouter(prefix="/api/v1/research/register", tags=["research"])


@router.get("/statistics", response_model=RegisterStatistics)
def read_statistics(
    station: str | None = None,
    year: int | None = Query(None, ge=1, le=9999),  # [C ISO 8601: a year is four figures]
    conn: sqlite3.Connection = Depends(get_db),
) -> RegisterStatistics:
    """The numbers of a year, the last measured if none is asked, from a station or from all: the
    measures by month beside those of the year before, by kind, and how the residuals go with the
    magnitude, the altitude, the speed and the night. An object out of the counts is in none."""
    return statistics(conn, station, year)


@router.get("/standing", response_model=Standing)
def read_standing(
    year: int = Query(ge=1, le=9999),  # [C ISO 8601: a year is four figures]
    station: str | None = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> Standing:
    """Where a station, or all the user's, stand among those of their country and of the world, by
    the circulars that name them in a year: the first ones and who is next to them. A null
    `updated_at`: that year is not read yet."""
    return standing(conn, year, station)
