"""The Ricerca by numbers over HTTP: measures by month and kind, what the residuals depend on."""

import sqlite3

from fastapi import APIRouter, Depends, Query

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
