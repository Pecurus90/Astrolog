"""When a body of the Solar system is best shot from a site (docs/domini/sistema-solare.md): by the
forecast seeing, its height and the site's edges. Computed at the instant asked, never written."""

import datetime as dt
import sqlite3
import zoneinfo
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np

from ..clock import night_of, night_window
from ..db import config
from ..db.config import Preferences
from ..ephemeris import RISESET_DEG, bodies, globe, sun, target
from ..ephemeris.airmass import SEEING_POWER, airmass_of, apparent_altitude
from ..ephemeris.bodies import Body
from ..ephemeris.grid import night_grid
from ..ephemeris.many import horizon_many
from ..site_of import Site
from .planner_setups import SeeingState
from .project_tonight import HALF_HOUR, forecast_hours

_STEP_MIN = 5  # [T] the best instant to five minutes
_CURVE_EVERY = 3  # [T] of the samples above: a point every quarter of an hour
DAYS = 5  # [P docs/domini/sistema-solare.md] the days ahead, the one of the instant first
# How far ahead the best moment is looked for. [P docs/domini/sistema-solare.md]
_LOOK_AHEAD = dt.timedelta(hours=24)
# Shot in full daylight too: their day runs midnight to midnight, or noon would cut it in two.
_BY_DAY = frozenset({"sun", "mercury", "venus"})


@dataclass(frozen=True, slots=True)
class Moment:
    """An instant in the site's zone, the altitude then and the seeing at that altitude."""

    at: dt.datetime
    altitude_deg: float
    seeing_arcsec: float | None


@dataclass(frozen=True, slots=True)
class Best:
    """The best moment ahead and the unbroken stretch around it."""

    moment: Moment
    starts_at: dt.datetime
    ends_at: dt.datetime


# A night by the date it starts on, or a day, and its best moment; None: it is never up enough.
type Day = tuple[str, Moment | None]


@dataclass(frozen=True, slots=True)
class CurvePoint:
    """A sample of the drawn curve: `floor_deg` the lowest usable altitude in that direction."""

    moment: Moment
    floor_deg: float
    usable: bool


@dataclass(frozen=True, slots=True)
class Passage:
    """The Red Spot on Jupiter's central meridian; `usable`: Jupiter can be shot then."""

    at: dt.datetime
    altitude_deg: float
    usable: bool


@dataclass(frozen=True, slots=True)
class BodySky:
    """A body from the site at an instant and after it."""

    altitude_deg: float
    azimuth_deg: float
    best: Best | None
    seeing_state: SeeingState
    days: list[Day]
    curve: list[CurvePoint]
    bands: list[sun.SkyBand]
    passages: list[Passage]


class _Window(NamedTuple):
    """A night or a day of the site: its date there, its start and its end in UTC."""

    date: str
    start: dt.datetime
    end: dt.datetime


def _windows(body: Body, at: dt.datetime) -> list[_Window]:
    """`DAYS` of them, the one holding `at` first; `at` in the site's zone, or a day of the clock
    change would be an hour off."""
    first = at.date() if body in _BY_DAY else dt.date.fromisoformat(night_of(at))
    zone = str(at.tzinfo)
    out = []
    for i in range(DAYS):
        day = first + dt.timedelta(days=i)
        if body in _BY_DAY:
            edges = [dt.datetime.combine(day + dt.timedelta(days=k), dt.time(), at.tzinfo)
                     for k in (0, 1)]  # fmt: skip
        else:
            edges = [night_window((day + dt.timedelta(days=k)).isoformat(), zone)[0]
                     for k in (0, 1)]  # fmt: skip
        out.append(_Window(day.isoformat(), *(e.astimezone(dt.UTC) for e in edges)))
    return out


@dataclass(frozen=True, slots=True)
class _Samples:
    """The whole stretch the answer reads: UTC instants, and an array each."""

    instants: list[dt.datetime]
    altitude: np.ndarray
    floor: np.ndarray
    margin: np.ndarray  # over 0 where it can be shot
    sun: np.ndarray
    seeing: np.ndarray  # nan where not forecast or under the horizon

    def moment(self, i: int, zone: dt.tzinfo | None) -> Moment:
        """The i-th sample, in the site's zone."""
        seeing = float(self.seeing[i])
        return Moment(
            self.instants[i].astimezone(zone),
            float(self.altitude[i]),
            None if np.isnan(seeing) else seeing,
        )

    def usable(self, lo: dt.datetime, hi: dt.datetime) -> np.ndarray:
        """The samples between the two where it can be shot."""
        inside = np.array([lo <= t < hi for t in self.instants])
        return np.flatnonzero(inside & (self.margin > 0))

    def all_forecast(self, usable: np.ndarray) -> bool:
        """Every one has its seeing: half a forecast would choose the hours it covers."""
        return not np.isnan(self.seeing[usable]).any()

    def best(self, lo: dt.datetime, hi: dt.datetime) -> int | None:
        """The sample with the least seeing where every usable one has it, else the highest.
        None: it cannot be shot between the two."""
        usable = self.usable(lo, hi)
        if not len(usable):
            return None
        if self.all_forecast(usable):
            return int(usable[np.argmin(self.seeing[usable])])
        return int(usable[np.argmax(self.altitude[usable])])


def _site_altaz(
    body: Body, instants: Sequence[dt.datetime], site: Site
) -> tuple[np.ndarray, np.ndarray]:
    """Altitude and azimuth in degrees, one per instant."""
    alt, az = bodies.altaz(body, instants, site.latitude, site.longitude)
    return np.asarray(alt), np.asarray(az)


def _seeing(
    hours: Mapping[dt.datetime, float], instants: Sequence[dt.datetime], altitude: np.ndarray
) -> np.ndarray:
    """The nearest hour's forecast, taken as at the zenith, worsened by the air mass."""
    out = np.full(len(instants), np.nan)
    if not hours:
        return out
    known = np.array([t.timestamp() for t in hours])  # a zone's hour may be half of UTC's
    values = list(hours.values())
    for i, t in enumerate(instants):
        gap = np.abs(known - t.timestamp())
        k = int(np.argmin(gap))
        airmass = airmass_of(apparent_altitude(float(altitude[i])))
        if gap[k] <= HALF_HOUR.total_seconds() and airmass is not None:
            out[i] = values[k] * airmass**SEEING_POWER
    return out


def _samples(
    body: Body,
    site: Site,
    lowest_deg: int,
    hours: Mapping[dt.datetime, float],
    span: tuple[dt.datetime, dt.datetime],
) -> _Samples:
    """One pass on the ephemeris for the curve, the best moment and the days."""
    span_h = (span[1] - span[0]) / dt.timedelta(hours=1)
    instants = night_grid(span[0], hours=span_h, step_min=_STEP_MIN)
    altitude, azimuth = _site_altaz(body, instants, site)
    sun_alt = altitude if body == "sun" else _site_altaz("sun", instants, site)[0]
    floor = np.full(len(instants), float(lowest_deg))
    if site.horizon is not None:
        floor = np.maximum(floor, horizon_many(site.horizon, azimuth))
    margin = altitude - floor
    if site.ceiling is not None:
        margin = np.minimum(margin, horizon_many(site.ceiling, azimuth) - altitude)
    if body not in _BY_DAY:
        margin = np.minimum(margin, RISESET_DEG - sun_alt)
    return _Samples(instants, altitude, floor, margin, sun_alt, _seeing(hours, instants, altitude))


def _forecast(
    conn: sqlite3.Connection, site: Site, start: dt.datetime, end: dt.datetime
) -> dict[dt.datetime, float]:
    """The hours of seeing between two instants, by their hour in UTC."""
    day, last = start.date() - dt.timedelta(days=1), end.date()
    out = {}
    while day <= last:
        for h in forecast_hours(conn, site.id, day.isoformat()):
            if h.get("seeing_arcsec") is not None:
                out[dt.datetime.fromisoformat(h["at"]).astimezone(dt.UTC)] = h["seeing_arcsec"]
        day += dt.timedelta(days=1)
    return out


def _best(s: _Samples, at: dt.datetime, zone: dt.tzinfo) -> Best | None:
    """The best of the 24 hours after `at`, in UTC, and the stretch around it from `at` on."""
    i = s.best(at, at + _LOOK_AHEAD)
    if i is None:
        return None
    here = s.instants[i]
    starts, ends = next(
        (lo, hi) for lo, hi in target.above(s.instants, s.margin.tolist()) if lo <= here <= hi
    )
    return Best(s.moment(i, zone), max(starts, at).astimezone(zone), ends.astimezone(zone))


def red_spot(prefs: Preferences) -> globe.RedSpot:
    """Where the Red Spot is, as the Impostazioni say it."""
    return globe.RedSpot(
        prefs.planner_spot_deg,
        dt.date.fromisoformat(prefs.planner_spot_on),
        prefs.planner_spot_drift / 100,
    )


def _passages(s: _Samples, w: _Window, prefs: Preferences, zone: dt.tzinfo) -> list[Passage]:
    """The Red Spot's in the window, each at its nearest sample's altitude."""
    out = []
    for at in globe.red_spot_passages(red_spot(prefs), w.start, w.end):
        i = min(round((at - s.instants[0]) / dt.timedelta(minutes=_STEP_MIN)), len(s.instants) - 1)
        out.append(Passage(at.astimezone(zone), float(s.altitude[i]), bool(s.margin[i] > 0)))
    return out


def sky(conn: sqlite3.Connection, site: Site, body: Body, at: dt.datetime) -> BodySky:
    """What the page shows of a body at `at`; the site must have its zone."""
    prefs = config.read(conn)
    zone = zoneinfo.ZoneInfo(str(site.timezone))
    windows = _windows(body, at.astimezone(zone))
    at = at.astimezone(dt.UTC)  # hours are summed here: the site's clock may repeat or skip one
    end = max(windows[-1].end, at + _LOOK_AHEAD)
    hours = _forecast(conn, site, windows[0].start, end)
    s = _samples(body, site, prefs.planner_solar_alt_deg, hours, (windows[0].start, end))
    best = _best(s, at, zone)
    found = [s.best(max(w.start, at), w.end) for w in windows]
    drawn = [i for i, t in enumerate(s.instants) if t <= windows[0].end][::_CURVE_EVERY]
    altitude, azimuth = _site_altaz(body, [at], site)
    lit = drawn[-1] + 1
    return BodySky(
        altitude_deg=float(altitude[0]),
        azimuth_deg=float(azimuth[0]),
        best=best,
        seeing_state=_seeing_state(prefs, s, at),
        days=[
            (w.date, None if i is None else s.moment(i, zone))
            for w, i in zip(windows, found, strict=True)
        ],
        curve=[
            CurvePoint(s.moment(i, zone), float(s.floor[i]), bool(s.margin[i] > 0)) for i in drawn
        ],
        bands=sun.bands_of(s.instants[:lit], s.sun[:lit].tolist(), zone),
        passages=_passages(s, windows[0], prefs, zone) if body == "jupiter" else [],
    )


def _seeing_state(prefs: Preferences, s: _Samples, at: dt.datetime) -> SeeingState:
    """Whether the seeing chose the best moment, or why not."""
    usable = s.usable(at, at + _LOOK_AHEAD)
    if not len(usable):
        return SeeingState.NOT_VISIBLE
    if s.all_forecast(usable):
        return SeeingState.KNOWN
    return SeeingState.NO_FORECAST if prefs.meteoblue_key else SeeingState.NO_KEY


def altitudes_now(site: Site, at: dt.datetime) -> dict[Body, float]:
    """Every body's altitude at an instant, for the list to choose from."""
    return {b: bodies.body_altitudes(b, [at], site.latitude, site.longitude)[0] for b in bodies.ALL}
