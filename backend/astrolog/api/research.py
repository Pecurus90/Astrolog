"""The list of eclipsing binaries the Ricerca nights plan from (piano-della-notte.md, "Ricerca"):
what the last download did, and the download the user asks for."""

import sqlite3
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..research import binaries
from .deps import get_db

router = APIRouter(prefix="/api/v1/research", tags=["night plan"])


class BinariesOut(BaseModel):
    """The local copy of the eclipsing binaries: last and next try, how many, source."""

    status: Literal["ok", "refused", "limited", "unreachable", "bad_answer"] | None = Field(
        description="How the last download went; null: never asked, nothing to plan minima from."
    )
    attempted_at: str | None = Field(description="The last try, UTC with the Z.")
    succeeded_at: str | None = Field(description="The last download that went through.")
    next_at: str | None = Field(
        description="When the app downloads again by itself: a month after a success, a day after "
        "a failure."
    )
    stars: int = Field(description="Stars in the local copy: a failed download leaves them.")
    source: str = Field(description="Who the list comes from, for the credit.")


# The last download's row, the only one.
_READ = "SELECT status, attempted_at, succeeded_at, next_at, stars FROM binaries_fetch"


def _out(conn: sqlite3.Connection) -> BinariesOut:
    """The copy's state as the last round wrote it."""
    row = conn.execute(_READ).fetchone()
    last = dict(row) if row else dict.fromkeys(("status", "attempted_at", "succeeded_at"))
    return BinariesOut.model_validate(
        {"next_at": None, "stars": 0, **last, "source": binaries.SOURCE}
    )


@router.get("/binaries", response_model=BinariesOut)
def read_binaries(conn: sqlite3.Connection = Depends(get_db)) -> BinariesOut:
    """The state of the local copy of the eclipsing binaries. Always 200."""
    return _out(conn)


@router.post("/binaries/refresh", response_model=BinariesOut)
def refresh_binaries(conn: sqlite3.Connection = Depends(get_db)) -> BinariesOut:
    """Downloads the list now (1.4 MB, some ten seconds) and answers with how it went: 200 also
    when a service does not answer, `status` says why. From here on the app reads it again every
    month by itself."""
    binaries.refresh(conn, datetime.now(UTC))
    return _out(conn)
