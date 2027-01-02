"""The Planner's Solar system over HTTP (docs/domini/sistema-solare.md): a body at an instant."""

import datetime as dt
import sqlite3
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import AwareDatetime

from ..clock import now_iso, parse_iso, seconds_between
from ..db import config
from ..db.config import Preferences
from ..ephemeris import RISESET_DEG, bodies, globe, jovian
from ..ephemeris.bodies import Body
from ..site_of import Site, home_site, tonight_at, tonight_ends
from ..spine import body_frame, body_sky
from ..spine.body_frame import Disc, Mosaic, Optics, Panels
from ..spine.planner_list import SkyState
from ..spine.planner_setups import Setup
from ..units import ARCSEC_PER_DEG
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
    BodyTonight,
    PlannerBody,
    PlannerBodySeasons,
)
from .models_planner_body_frame import (
    BodyFilter,
    BodyFrameIn,
    PlannerBodyFrame,
)
from .planner import asked_setups
from .tonight_sky import sky_band

router = APIRouter(prefix="/api/v1", tags=["planner"])

# Degrees between a central meridian and the Sun's colongitude: 0 when it rises on the middle.
# [C Meeus, Astronomical Algorithms, 2nd ed., ch. 53]
_QUARTER = 90
# How many seasons in a row: Jupiter is back at the same height after 12, a turn of the Sun.
# [C NASA Planetary Fact Sheet: Jupiter's year is 11.9 of ours]
_SEASONS = 12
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


def _maybe(m: body_sky.Moment | None) -> BodyMoment | None:
    """The same, or none."""
    return None if m is None else _moment(m)


def _face(body: Body, at: dt.datetime, site: Site, prefs: Preferences) -> BodyFace:
    """From the site: the Moon's parallax moves its libration by up to a degree."""
    place = (site.latitude, site.longitude)
    g = globe.globes(body, [at], place)[0]
    second = spot = None
    moons = []
    east = globe.eastward(body, g.meridian_deg)
    if body == "jupiter":
        second = globe.jupiter_second_system([at], place)[0]
        spot = body_sky.red_spot(prefs).at(at) % 360
        east = globe.eastward(body, second - spot)
        moons = jovian.moons_at(at)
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
        second_system_deg=second,
        red_spot_deg=spot,
        map_east_deg=east,
        moons=moons,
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
        low=best.low,
    )


def _here(s: body_sky.BodySky, body: Body, prefs: Preferences, sun_deg: float) -> BodyHere:
    """The body in the site's sky."""
    return BodyHere(
        altitude_deg=s.altitude_deg,
        azimuth_deg=s.azimuth_deg,
        corrector=body != "sun" and 0 < s.altitude_deg < prefs.planner_adc_deg,
        daylight=sun_deg > RISESET_DEG,
        best=_best(s.best),
        highest=_maybe(s.highest),
        seeing_state=s.seeing_state,
        days=[
            BodyDay(date=d.starts_on, best=_maybe(d.best), highest=_maybe(d.highest))
            for d in s.days
        ],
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
        moons=s.moons,
    )


def asked_instant(at: dt.datetime | None) -> dt.datetime:
    """The instant asked, or now; 422 `out_of_ephemeris`."""
    now = at if at is not None else parse_iso(now_iso())
    assert now is not None  # our own clock's text reads back
    # the instant first: past the calendar's ends a sum is an error
    if not (bodies.covers(now) and bodies.covers(now - _MARGIN) and bodies.covers(now + _MARGIN)):
        raise HTTPException(status_code=422, detail={"code": "out_of_ephemeris"})
    return now


@router.get("/planner/bodies/{body}", response_model=PlannerBody)
def planner_body(
    body: Body,
    at: Annotated[
        AwareDatetime | None, Query(description="The instant, with its offset; without it, now.")
    ] = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> PlannerBody:
    """The Sun, the Moon or a planet from the home site at an instant: how it looks, how high it is
    through its night, the best moment of the next 24 hours, the days that follow. A
    calculation on the gesture's instant, nothing written.
    422 `out_of_ephemeris`: an instant the planets are not known at."""
    now = asked_instant(at)
    prefs, home = config.read(conn), home_site(conn)
    if home is None or home.timezone is None:
        return PlannerBody(
            state=SkyState.NO_SITE, body=body, at=None, site=None if home is None else home.name,
            timezone=None, min_altitude_deg=prefs.planner_solar_alt_deg, bodies=[], face=None,
            here=None, tonight=None,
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
        here=_here(sky, body, prefs, altitudes["sun"]),
        tonight=_tonight(home),
    )


def _tonight(home: Site) -> BodyTonight | None:
    """Tonight by the clock, not by the instant asked."""
    night = tonight_at(home, now_iso())
    if night is None:
        return None
    return BodyTonight(night=night, ends_at=tonight_ends(home, night).isoformat())


@router.get("/planner/bodies/{body}/seasons", response_model=PlannerBodySeasons)
def planner_body_seasons(
    body: Body, conn: sqlite3.Connection = Depends(get_db)
) -> PlannerBodySeasons:
    """A planet's next oppositions, or greatest elongations, from now: how wide it is then and how
    high it gets from the home site. A calculation on the instant of asking, nothing written.
    409 `no_site`: no home site or no time zone."""
    now, home = asked_instant(None), home_site(conn)
    if home is None or home.timezone is None:
        raise HTTPException(status_code=409, detail={"code": "no_site"})
    zone, lowest = ZoneInfo(home.timezone), config.read(conn).planner_solar_alt_deg
    found = globe.seasons(body, now, _SEASONS)
    place = (home.latitude, home.longitude)
    tops = bodies.culminations(body, [s.at for s in found], *place)
    # at the minute written and from the site, as the page after the click: the same digits
    tops = [top.replace(second=0, microsecond=0) for top in tops]
    faces = globe.globes(body, tops, place)
    heights = bodies.body_altitudes(body, tops, *place) if tops else []
    return PlannerBodySeasons(
        min_altitude_deg=lowest,
        seasons=[
            BodySeason(
                kind=s.kind,
                at=_minute(s.at.astimezone(zone)),
                elongation_deg=face.elongation_deg,
                diameter_arcsec=face.diameter_arcsec,
                lit_pct=face.lit_fraction * 100,
                top_at=_minute(top.astimezone(zone)),
                top_altitude_deg=altitude,
                usable=altitude >= lowest,
            )
            for s, face, top, altitude in zip(found, faces, tops, heights, strict=True)
        ],
    )


# The bodies wide enough for a mosaic, and near enough for a pixel in kilometres.
WIDE = frozenset({"sun", "moon"})


def _optics(s: Setup) -> Optics:
    """A Planner's setup as a body needs it, in arcsec."""
    return Optics(
        focal_mm=s.focal_mm,
        scale_arcsec_px=s.scale_arcsec_px,
        width_arcsec=s.width_deg * ARCSEC_PER_DEG,
        height_arcsec=s.height_deg * ARCSEC_PER_DEG,
        ratio=s.focal_ratio,
    )


def _mosaic(optics: Optics, body: Body, g: globe.Globe, asked: BodyFrameIn) -> Panels:
    """The panels asked for, over the disc as it is lit."""
    return body_frame.mosaic(
        optics,
        body,
        Disc(g.diameter_arcsec, g.lit_fraction, g.bright_limb_deg),
        Mosaic(asked.mosaic.zone, asked.mosaic.overlap_pct, asked.rotation_deg),
    )


@router.post("/planner/bodies/{body}/frame", response_model=PlannerBodyFrame)
def planner_body_frame(
    body: Body, asked: BodyFrameIn, conn: sqlite3.Connection = Depends(get_db)
) -> PlannerBodyFrame:
    """The body in the field of a setup at an instant: whether it fits, how it is sampled for a
    filter, how long a video may last, the panels of the Moon and of the Sun. A calculation on the
    gesture's input, nothing written. 404 `no_rig`; 409 `no_field`: the rig lacks its field or
    scale; 409 `no_site`; 422 `out_of_ephemeris`."""
    now, home = asked_instant(asked.at), home_site(conn)
    if home is None:
        raise HTTPException(status_code=409, detail={"code": "no_site"})
    (setup,) = asked_setups(conn, asked.trial, [] if asked.rig_id is None else [asked.rig_id])
    bare = _optics(setup)
    optics = bare.with_factor(asked.factor)
    g = globe.globes(body, [now], (home.latitude, home.longitude))[0]
    wide = body in WIDE
    return PlannerBodyFrame(
        rig_id=setup.rig_id,
        name=setup.name,
        focal_mm=optics.focal_mm,
        pixel_um=optics.pixel_um,
        focal_ratio=optics.ratio,
        scale_arcsec_px=optics.scale_arcsec_px,
        width_arcsec=optics.width_arcsec,
        height_arcsec=optics.height_arcsec,
        field=body_frame.field(optics, asked.rotation_deg),
        diameter_px=g.diameter_arcsec / optics.scale_arcsec_px,
        fits=body_frame.fits(optics, body, g.diameter_arcsec),
        critical=body_frame.reached_ratio(optics, bare.ratio, asked.filter),
        longest_clip_s=body_frame.longest_clip_s(body, g.diameter_arcsec, optics.scale_arcsec_px),
        km_per_px=body_frame.km_per_px(optics.scale_arcsec_px, g.distance_km()) if wide else None,
        mosaic=_mosaic(optics, body, g, asked) if wide else None,
        filters=[BodyFilter(key=k, wavelength_nm=nm) for k, nm in body_frame.WAVELENGTH_NM.items()],
    )
