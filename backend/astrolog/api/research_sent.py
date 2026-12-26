"""The Ricerca's sendings over HTTP: what was sent to each agency and what became of it."""

import sqlite3
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..clock import now_iso
from ..db.transaction import transaction
from ..research import checks, published, register, residuals, sent
from .deps import get_db

router = APIRouter(prefix="/api/v1/research/register", tags=["research"])


class AgencyCheck(BaseModel):
    """The last question to an agency."""

    agency: Literal["mpc", "jpl"]
    attempted_at: str | None = Field(description="null: never asked.")
    status: Literal["ok", "refused", "limited", "unreachable", "bad_answer"] | None


class Sendings(BaseModel):
    """What was sent, and the agencies asked of it."""

    codes: list[str] = Field(description="The user's observatory codes.")
    checks: list[AgencyCheck]
    sendings: list[sent.Sending] = Field(description="The last first.")
    unsent: sent.Unsent = Field(description="What the Center was asked of and does not know.")


class SentMeasure(BaseModel):
    """A measure of a sending."""

    id: int
    object_id: int
    name: str
    station: str
    at_utc: str
    state: Literal["provisional", "confirmed", "rejected"]
    published_in: str | None
    said: str | None = Field(description="The agency's words, in English.")


class PublishedIn(BaseModel):
    """Whether the user says a file was published."""

    published: bool


@router.get("/sent", response_model=Sendings)
def read_sent(station: str | None = None, conn: sqlite3.Connection = Depends(get_db)) -> Sendings:
    """What was sent from a station, or from all: to the Minor Planet Center as it says itself, to
    the AAVSO a file each. And what the Center, asked, does not know."""
    said = {a: checks.state(conn, a) for a in (published.AGENCY, residuals.AGENCY)}
    codes = conn.execute("SELECT DISTINCT mpc_code FROM sites ORDER BY mpc_code").fetchall()
    return Sendings(
        codes=[c for (c,) in codes if c is not None],
        checks=[AgencyCheck.model_validate({"agency": a} | s) for a, s in said.items()],
        sendings=sent.sendings(conn, station),
        unsent=sent.unsent(conn, station),
    )


@router.get("/sent/measures", response_model=list[SentMeasure])
def read_sending(
    submission: str, station: str | None = None, conn: sqlite3.Connection = Depends(get_db)
) -> list[SentMeasure]:
    """The measures of a sending to the Minor Planet Center, one by one, from a station or from all;
    none: not known."""
    rows = sent.measures(conn, submission, station)
    return [SentMeasure.model_validate(dict(r)) for r in rows]


@router.put("/files/{file_id}/published", status_code=204)  # [C RFC 9110: no content]
def mark_published(
    file_id: int, body: PublishedIn, conn: sqlite3.Connection = Depends(get_db)
) -> None:
    """The user says a file of the AAVSO's was published there, or takes that back: nobody can be
    asked. 404 `file_not_found`: no such file of the AAVSO's."""
    with transaction(conn):
        done = register.mark(conn, file_id, now_iso() if body.published else None)
    if not done:
        raise HTTPException(status_code=404, detail={"code": "file_not_found"})
