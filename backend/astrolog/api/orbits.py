"""The MPC's orbits in Impostazioni (step 41.4): the switch is `orbits_auto` in the settings; here
what the last download did, the "download now", and the round that downloads once a month."""

import logging
import sqlite3
import threading
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from starlette.datastructures import State

from ..db.connect import connect
from ..db.paths import cache_dir
from ..db.transaction import transaction
from ..orbits import fetch
from ..research import circulars, elements, lists, moving, others, published, ranking, residuals
from ..research.known_lists import LISTS
from ..spine import stages
from ..spine.stages import StageName
from ..units import SECONDS_PER_HOUR
from . import work
from .deps import get_db

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["settings"])

# [T] the round looks once an hour: a month's wait does not need a finer clock
TICK_S = float(SECONDS_PER_HOUR)


class OrbitsOut(BaseModel):
    """The comet and asteroid orbits copy: auto download, last and next try, counts, source."""

    enabled: bool = Field(description="`orbits_auto` is on: the app downloads by itself.")
    status: str | None = Field(
        description="How the last download went: ok, refused, limited, unreachable, bad_answer; "
        "None if there was none."
    )
    attempted_at: str | None = Field(description="The last try, UTC with the Z.")
    succeeded_at: str | None = Field(description="The last download that went through.")
    next_at: str | None = Field(
        description="When the round downloads again, if the switch stays on: a month after a "
        "success, a day after a failure."
    )
    comets: int = Field(description="Comets in the local copy.")
    asteroids: int = Field(description="Asteroids in the local copy (Pluto among them).")
    source: str = Field(description="Who the orbits come from, for the credit.")


_READ = "SELECT * FROM minor_bodies_fetch WHERE id = 1"  # the last orbits download's row


def _out(conn: sqlite3.Connection) -> OrbitsOut:
    """The orbits' state for the API: switch, last download, next one, bodies in the local copy."""
    row = conn.execute(_READ).fetchone()
    last = dict(row) if row else {}
    return OrbitsOut(
        enabled=fetch.enabled(conn),
        status=last.get("status"),
        attempted_at=last.get("attempted_at"),
        succeeded_at=last.get("succeeded_at"),
        next_at=last.get("next_at"),
        comets=last.get("comets", 0),
        asteroids=last.get("asteroids", 0),
        source="Minor Planet Center",
    )


@router.get("/orbits", response_model=OrbitsOut)
def read_orbits(conn: sqlite3.Connection = Depends(get_db)) -> OrbitsOut:
    """The state of the local copy of the orbits, as the last round wrote it. Always 200."""
    return _out(conn)


# [C RFC 9110 15.3.3: 202 Accepted, the work runs after the answer]
@router.post("/orbits/refresh", response_model=OrbitsOut, status_code=202)
def refresh_orbits(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> OrbitsOut:
    """Asks the round to download now, without waiting for the month: 202, the download runs
    behind (95 MB). 409 `orbits_off` while `orbits_auto` is off: the app downloads only what
    the user turned on."""
    if not fetch.enabled(conn):
        raise HTTPException(status_code=409, detail={"code": "orbits_off"})
    wake(request.app.state, forced=True)
    return _out(conn)


def wake(state: State, *, forced: bool = False) -> None:
    """The switch turned on, or "download now": the round does not wait for its hour."""
    if forced:
        state.orbits_forced.set()
    state.orbits_wake.set()


def scheduler(state: State, stop_event: threading.Event) -> None:
    """Background loop of the orbits download: a round, then an hour or a wake, until stop."""
    while not stop_event.is_set():
        forced = state.orbits_forced.is_set()
        state.orbits_forced.clear()
        try:
            round_once(state, forced=forced)
        except Exception:
            log.exception("orbite: il giro e' caduto")
        if forced:
            state.orbits_forced.clear()  # a second press during this round: already fresh
        state.orbits_wake.wait(TICK_S)
        state.orbits_wake.clear()


def round_once(state: State, *, forced: bool = False) -> int | None:
    """New or changed orbits send back every frame identify has passed: a comet may now be in
    their field. What the Ricerca once asked for is read again in the same round."""
    conn = connect(state.db_path)
    try:
        now = datetime.now(UTC)
        for what in LISTS.values():
            lists.step(conn, what, now)
        moving.step(conn, now)
        published.step(conn, now)
        residuals.step(conn, now)
        others.step(conn, now)
        circulars.step(conn, now)
        ranking.step(conn, now)
        elements.step(conn, now)
        changed = fetch.step(conn, cache_dir(), now, forced=forced)
        if changed:
            with transaction(conn):
                stages.invalidate(
                    conn, stages.passed_by(conn, StageName.IDENTIFY), StageName.IDENTIFY
                )
    finally:
        conn.close()
    if changed:
        work.after(state, [StageName.IDENTIFY])
    return changed
