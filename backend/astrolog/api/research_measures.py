"""The Ricerca's measures over HTTP: the places with their residuals, the brightness by series."""

import sqlite3
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from ..research import by_measure, checks, residuals
from ..research.by_measure import Asked
from .deps import get_db

router = APIRouter(prefix="/api/v1/research/register", tags=["research"])


class MeasuredPlace(BaseModel):
    """A place measured, and how far it is from where the orbit puts the object."""

    id: int
    object_id: int
    name: str
    station: str
    at_utc: str
    ra_deg: float
    dec_deg: float
    mag: float | None
    band: str | None
    state: Literal["provisional", "confirmed", "rejected"]
    published_in: str | None
    residual_arcsec: float | None = Field(description="null: the orbit was not asked yet.")
    residual_ra: float | None = Field(description="Its part in right ascension, along the sky.")
    residual_dec: float | None
    others_arcsec: float | None = Field(
        description="From the other observatories' measures of those days; null: too few of them."
    )
    their_measures: int = Field(description="How many of theirs there are.")
    their_stations: int
    far: bool = Field(description="Over an arcsecond from the others; from the orbit without them.")


class ResidualsCheck(BaseModel):
    """The last question to JPL Horizons."""

    attempted_at: str | None = Field(description="null: never asked.")
    status: Literal["ok", "refused", "limited", "unreachable", "bad_answer"] | None


class MeasuredPlaces(BaseModel):
    """The places of a station, an object, a year."""

    years: list[int] = Field(description="All those measured, the newest first.")
    places: list[MeasuredPlace] = Field(description="The newest first, five thousand at most.")
    dots: list[by_measure.TargetDot] = Field(
        description="Those judged, on the target, in arcseconds."
    )
    shown_arcsec: float = Field(description="From the centre of the target to its edge.")
    summary: residuals.ResidualsSummary | None = Field(
        description="null: fewer than three to judge."
    )
    unsure: int = Field(description="Left out: the orbit itself is not sure to an arcsecond.")
    check: ResidualsCheck


class MeasuredSeries(BaseModel):
    """The brightness of a station, an object, a year, by night and band."""

    years: list[int]
    series: list[by_measure.LightSeries] = Field(description="The newest night first.")


def asked(
    station: str | None = None,
    object_id: int | None = None,
    year: int | None = Query(None, ge=1, le=9999),  # [C ISO 8601: a year is four figures]
) -> Asked:
    """Which measures the page asks for; what is not said, all."""
    return Asked(station, object_id, year)


def _place(r: dict, x: residuals.Residual | None) -> MeasuredPlace:
    """A place as the answer writes it."""
    row = r | {"ra_deg": r["seen_ra"], "dec_deg": r["seen_dec"]}
    far = {
        "residual_arcsec": None, "residual_ra": None, "residual_dec": None, "others_arcsec": None,
        "far": False,
    }  # fmt: skip
    if x is not None:
        orbit = by_measure.from_orbit(r)
        far = {
            "residual_arcsec": orbit.size, "residual_ra": orbit.ra, "residual_dec": orbit.dec,
            "others_arcsec": x.size if x.others else None, "far": by_measure.far(x),
        }  # fmt: skip
    return MeasuredPlace.model_validate(row | far)


@router.get("/measures/places", response_model=MeasuredPlaces)
def read_places(
    which: Asked = Depends(asked), conn: sqlite3.Connection = Depends(get_db)
) -> MeasuredPlaces:
    """The places measured with their distance from the orbit of JPL Horizons and from the other
    observatories' measures of those days, and what they say together, the others
    first: how much they spread, where they lean, how late the clock is."""
    rows = by_measure.places(conn, which)
    good = by_measure.judged(rows)
    unsure = sum(x is not None and x.unsure > residuals.UNSURE for _, x in rows)
    return MeasuredPlaces(
        years=by_measure.years(conn),
        places=[_place(r, x) for r, x in rows],
        dots=by_measure.target(good),
        shown_arcsec=by_measure.SHOWN,
        summary=residuals.summary([x for _, x in good]),
        unsure=unsure,
        check=ResidualsCheck.model_validate(checks.state(conn, residuals.AGENCY)),
    )


@router.get("/measures/series", response_model=MeasuredSeries)
def read_series(
    which: Asked = Depends(asked), conn: sqlite3.Connection = Depends(get_db)
) -> MeasuredSeries:
    """The brightness measured, a series for each object, night and band."""
    return MeasuredSeries(years=by_measure.years(conn), series=by_measure.series(conn, which))


@router.post("/measures/residuals", response_model=ResidualsCheck)
def ask_residuals(conn: sqlite3.Connection = Depends(get_db)) -> ResidualsCheck:
    """Asks JPL Horizons now for the measures without a residual, those of an object not asked of
    in the last day: 200 also when it does not answer, `status` says why. Nothing is asked while
    another round goes on, nor for six hours after a refusal."""
    residuals.ask_now(conn, datetime.now(UTC))
    return ResidualsCheck.model_validate(checks.state(conn, residuals.AGENCY))
