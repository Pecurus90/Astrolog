"""The Planner's Solar system over HTTP (docs/domini/sistema-solare.md): a body at an instant."""

import datetime as dt
import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import AwareDatetime

from ..clock import now_iso, parse_iso, seconds_between
from ..db import config
from ..db.config import Preferences
from ..ephemeris import RISESET_DEG, bodies, globe
from ..ephemeris.bodies import Body
from ..site_of import Site, home_site
from ..spine import body_sky
from ..spine.planner_list import SkyState
from ..weather import judge
from .deps import get_db
from .models_planner_body import (
    BodyAltitude,
    BodyBest,
    BodyCurvePoint,
    BodyDay,
    BodyFace,
    BodyHere,
    BodyMoment,
    BodySeason,
    BodySeeing,
    PlannerBody,
)
from .tonight_sky import sky_band

router = APIRouter(prefix="/api/v1", tags=["planner"])

# Degrees between a central meridian and the Sun's colongitude: 0 when it rises on the middle.
# [C Meeus, Astronomical Algorithms, 2nd ed., ch. 53]
_QUARTER = 90
# Further than this from the ephemeris' edges every sample of the answer is inside it.
_MARGIN = dt.timedelta(days=body_sky.DAYS + 2)  # [T]


def _minute(at: dt.datetime) -> str:
    """ISO to the minute, with its offset."""
    return at.isoformat(timespec="minutes")


def _moment(m: body_sky.Moment) -> BodyMoment:
    """An instant with the Meteo's word for its seeing."""
    arcsec = m.seeing_arcsec
    seeing = None
    if arcsec is not None:  # a number always has its word
        level = judge.level(judge.SCALES[judge.Measure.SEEING], arcsec)
        seeing = BodySeeing(arcsec=arcsec, level=level)  # pyright: ignore[reportArgumentType]
    return BodyMoment(at=_minute(m.at), altitude_deg=m.altitude_deg, seeing=seeing)


def _face(body: Body, at: dt.datetime, site: Site, prefs: Preferences) -> BodyFace:
    """From the site: the Moon's parallax moves its libration by up to a degree."""
    place = (site.latitude, site.longitude)
    g = globe.globes(body, [at], place)[0]
    jupiter = body == "jupiter"
    return BodyFace(
        distance_au=g.distance_au,
        distance_km=g.distance_km(),
        diameter_arcsec=g.diameter_arcsec,
        flattening=globe.FLATTENING[body],
        lit_pct=g.lit_fraction * 100,
        elongation_deg=g.elongation_deg,
        meridian_deg=g.meridian_deg,
        latitude_deg=g.latitude_deg,
        axis_deg=g.axis_deg,
        sun_meridian_deg=g.sun_meridian_deg,
        sun_latitude_deg=g.sun_latitude_deg,
        bright_limb_deg=g.bright_limb_deg,
        colongitude_deg=(_QUARTER - g.sun_meridian_deg) % 360 if body == "moon" else None,
        second_system_deg=globe.jupiter_second_system([at], place)[0] if jupiter else None,
        red_spot_deg=body_sky.red_spot(prefs).at(at) % 360 if jupiter else None,
    )


def _season(body: Body, at: dt.datetime, zone: dt.tzinfo | None) -> BodySeason | None:
    """The next one with the body's size and phase that day."""
    season = globe.next_event(body, at)
    if season is None:
        return None
    then = globe.globes(body, [season.at])[0]
    return BodySeason(
        kind=season.kind,
        at=_minute(season.at.astimezone(zone)),
        elongation_deg=season.elongation_deg,
        diameter_arcsec=then.diameter_arcsec,
        lit_pct=then.lit_fraction * 100,
    )


def _best(best: body_sky.Best | None) -> BodyBest | None:
    """The best moment and its stretch, minutes counted."""
    if best is None:
        return None
    return BodyBest(
        moment=_moment(best.moment),
        starts_at=_minute(best.starts_at),
        ends_at=_minute(best.ends_at),
        minutes=round(seconds_between(best.starts_at, best.ends_at) / 60),
    )


def _here(s: body_sky.BodySky, body: Body, prefs: Preferences, sun_deg: float) -> BodyHere:
    """The body in the site's sky."""
    return BodyHere(
        altitude_deg=s.altitude_deg,
        azimuth_deg=s.azimuth_deg,
        corrector=body != "sun" and 0 < s.altitude_deg < prefs.planner_adc_deg,
        daylight=sun_deg > RISESET_DEG,
        best=_best(s.best),
        seeing_state=s.seeing_state,
        days=[BodyDay(date=date, best=None if m is None else _moment(m)) for date, m in s.days],
        curve=[
            BodyCurvePoint(
                at=_minute(p.moment.at),
                altitude_deg=p.moment.altitude_deg,
                floor_deg=p.floor_deg,
                usable=p.usable,
                seeing_arcsec=p.moment.seeing_arcsec,
            )
            for p in s.curve
        ],
        bands=[sky_band(b) for b in s.bands],
        red_spot=s.passages,
    )


@router.get("/planner/bodies/{body}", response_model=PlannerBody)
def planner_body(
    body: Body,
    at: Annotated[
        AwareDatetime | None, Query(description="The instant, with its offset; without it, now.")
    ] = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> PlannerBody:
    """The Sun, the Moon or a planet from the home site at an instant: how it looks, how high it is
    through its night, the best moment of the next 24 hours, the days that follow, the next
    opposition or elongation. A calculation on the gesture's instant, nothing written.
    422 `out_of_ephemeris`: an instant the planets are not known at."""
    now = at if at is not None else parse_iso(now_iso())
    assert now is not None  # our own clock's text reads back
    if not (bodies.covers(now) and all(bodies.covers(now + d) for d in (-_MARGIN, _MARGIN))):
        raise HTTPException(status_code=422, detail={"code": "out_of_ephemeris"})
    prefs, home = config.read(conn), home_site(conn)
    if home is None or home.timezone is None:
        return PlannerBody(
            state=SkyState.NO_SITE, body=body, at=None, site=None if home is None else home.name,
            timezone=None, min_altitude_deg=prefs.planner_solar_alt_deg, bodies=[], face=None,
            season=None, here=None,
        )  # fmt: skip
    sky = body_sky.sky(conn, home, body, now)
    zone = sky.curve[0].moment.at.tzinfo
    altitudes = body_sky.altitudes_now(home, now)
    return PlannerBody(
        state=SkyState.READY,
        body=body,
        at=_minute(now.astimezone(zone)),
        site=home.name,
        timezone=home.timezone,
        min_altitude_deg=prefs.planner_solar_alt_deg,
        bodies=[
            BodyAltitude(key=k, altitude_deg=a, usable=a >= prefs.planner_solar_alt_deg)
            for k, a in altitudes.items()
        ],
        face=_face(body, now, home, prefs),
        season=_season(body, now, zone),
        here=_here(sky, body, prefs, altitudes["sun"]),
    )
