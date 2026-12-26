"""The Ricerca at a glance over HTTP: how much was measured, the agencies' news, the nights."""

import sqlite3

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..db.transaction import transaction
from ..research import checks, overview, published
from ..research.statistics import qualities
from .deps import get_db
from .research_register import RegisterObject, object_out

router = APIRouter(prefix="/api/v1/research/register", tags=["research"])


class RegisterOverview(BaseModel):
    """The register at a glance."""

    counts: overview.RegisterCounts
    news: list[overview.AgencyNews] = Field(description="The last first.")
    checked_at: str | None = Field(description="The last question to the Center; null: never.")
    nights: list[overview.MeasuredNight] = Field(description="The last first, a row a station.")
    watched: list[RegisterObject] = Field(description="To be observed, the pressing first.")


@router.get("/overview", response_model=RegisterOverview)
def read_overview(
    station: str | None = None, conn: sqlite3.Connection = Depends(get_db)
) -> RegisterOverview:
    """How much was measured from a station or from all and what became of it, the agencies' news,
    the last nights, the objects to be observed. What the user took out of the counts is
    left out, but of the last."""
    seen = overview.overview(conn, station)
    return RegisterOverview(
        counts=seen.counts,
        news=list(seen.news),
        checked_at=checks.state(conn, published.AGENCY)["attempted_at"],
        nights=list(seen.nights),
        watched=[object_out(o, qualities(conn, station, o.id).get(o.id)) for o in seen.watched],
    )


class NewsRead(BaseModel):
    """Which news the user has seen."""

    up_to: str = Field(description="The `at` of the last one shown.")
    station: str | None = Field(description="The station they were of; null: all.")


@router.put("/news/read", status_code=204)  # [C RFC 9110: no content]
def read_news(body: NewsRead, conn: sqlite3.Connection = Depends(get_db)) -> None:
    """The user has seen the news shown: what came meanwhile, or from another station, stays new."""
    with transaction(conn):
        overview.news_read(conn, body.up_to, body.station)
