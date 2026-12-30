"""The Planner's events over HTTP (docs/domini/eventi.md): read as the round wrote them."""

import sqlite3
from datetime import UTC, datetime

from fastapi import APIRouter, Depends

from ..db import config
from ..orbits import satellites
from ..site_of import home_site
from ..spine.planner_list import SkyState
from . import sky_events
from .deps import get_db
from .models_planner_events import (
    EventClouds,
    ListedEvent,
    PlannerEvents,
    SatelliteOrbits,
    SkyEvent,
)

router = APIRouter(prefix="/api/v1", tags=["planner"])

# The events in time order.
_EVENTS = "SELECT event_json, cloud_pct, cloud_level FROM sky_events ORDER BY at, id"


def _listed(row: sqlite3.Row) -> ListedEvent:
    """An event as written, with its clouds."""
    clouds = None
    if row["cloud_pct"] is not None:
        clouds = EventClouds(cloud_pct=row["cloud_pct"], level=row["cloud_level"])
    event = SkyEvent.model_validate_json(row["event_json"])
    return ListedEvent(**event.model_dump(), clouds=clouds)


@router.get("/planner/events", response_model=PlannerEvents)
def planner_events(conn: sqlite3.Connection = Depends(get_db)) -> PlannerEvents:
    """The events of the home site: the past week, the satellites for two weeks, the shadows on
    Jupiter for a year, the rest for three. Always 200: `state` says why the list is empty."""
    home = home_site(conn)
    here = None if home is None else sky_events.place_of(home)
    written = "SELECT part, until FROM sky_events_written WHERE place = ?"
    until = dict(conn.execute(written, (here,)).fetchall())
    state = SkyState.READY if len(until) == len(sky_events.Part) else SkyState.PENDING
    if home is None or not home.timezone:
        home, state, until = None, SkyState.NO_SITE, {}
    ready = state == SkyState.READY
    status, kept = satellites.last_round(conn)
    far = until.get(sky_events.Part.SKY)
    return PlannerEvents(
        state=state,
        site=None if home is None else home.name,
        timezone=None if home is None else home.timezone,
        place=None if home is None else (home.latitude, home.longitude),
        min_altitude_deg=config.read(conn).planner_solar_alt_deg,
        satellites_until=until.get(sky_events.Part.SATELLITES),
        until=far,
        shadows_until=None if far is None else sky_events.shadows_until(far),
        orbits=SatelliteOrbits(status=status, kept=kept, source="CelesTrak"),
        events=[_listed(r) for r in conn.execute(_EVENTS)] if ready else [],
    )


@router.post("/planner/events/refresh", response_model=PlannerEvents)
def refresh_planner_events(conn: sqlite3.Connection = Depends(get_db)) -> PlannerEvents:
    """Asks CelesTrak for the orbits again, at most once every two hours as they ask, and rewrites
    what changed. Always 200: `orbits.status` says how it went."""
    now = datetime.now(UTC)
    satellites.step(conn, now, forced=True)
    sky_events.step(conn, home_site(conn), now)
    conn.commit()
    return planner_events(conn)
