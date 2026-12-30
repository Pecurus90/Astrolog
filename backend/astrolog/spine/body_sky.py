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
from ..ephemeris import RISESET_DEG, bodies, globe, jovian, sun, target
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
BY_DAY = frozenset({"sun", "mercury", "venus"})
# [D sistema-solare.md] The Sun has a best hour every day: there is no other night to wait for.
_ANY_ALTITUDE = frozenset({"sun"})


@dataclass(frozen=True, slots=True)
class Moment:
    """An instant in the site's zone, the altitude then and the seeing at that altitude."""

    at: dt.datetime
    altitude_deg: float
    seeing_arcsec: float | None


@dataclass(frozen=True, slots=True)
class Best:
    """The best moment ahead and the unbroken stretch around it; `low`: under the lowest usable
    altitude, said of the Sun alone."""

    moment: Moment
    starts_at: dt.datetime
    ends_at: dt.datetime
    low: bool = False


@dataclass(frozen=True, slots=True)
class Day:
    """A night by the date it starts on, or a day: `best` None, never up enough; `highest` where it
    gets while the sky is good for it, past hours too, None: never over the horizon then."""

    starts_on: str
    best: Moment | None
    highest: Moment | None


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
class MoonStretch:
    """A moon of Jupiter over it, behind it or in its shadow, or its shadow over it, in whole
    minutes; `go_at`: the first of them Jupiter can be shot at."""

    moon: jovian.GalileanMoon
    kind: jovian.Crossing
    starts_at: dt.datetime
    ends_at: dt.datetime
    go_at: dt.datetime


@dataclass(frozen=True, slots=True)
class BodySky:
    """A body from the site at an instant and after it."""

    altitude_deg: float
    azimuth_deg: float
    best: Best | None
    highest: Moment | None
    seeing_state: SeeingState
    days: list[Day]
    curve: list[CurvePoint]
    bands: list[sun.SkyBand]
    passages: list[Passage]
    moons: list[MoonStretch]


class _Window(NamedTuple):
    """A night or a day of the site: its date there, its start and its end in UTC."""

    date: str
    start: dt.datetime
    end: dt.datetime


def _windows(body: Body, at: dt.datetime) -> list[_Window]:
    """`DAYS` of them, the one holding `at` first; `at` in the site's zone, or a day of the clock
    change would be an hour off."""
    first = at.date() if body in BY_DAY else dt.date.fromisoformat(night_of(at))
    zone = str(at.tzinfo)
    out = []
    for i in range(DAYS):
        day = first + dt.timedelta(days=i)
        if body in BY_DAY:
            edges = [dt.datetime.combine(day + dt.timedelta(days=k), dt.time(), at.tzinfo)
                     for k in (0, 1)]  # fmt: skip
        else:
            edges = [night_window((day + dt.timedelta(days=k)).isoformat(), zone)[0]
                     for k in (0, 1)]  # fmt: skip
        out.append(_Window(day.isoformat(), *(e.astimezone(dt.UTC) for e in edges)))
    return out


@dataclass(frozen=True, slots=True)
class Samples:
    """The whole stretch the answer reads: UTC instants, and an array each."""

    instants: list[dt.datetime]
    altitude: np.ndarray
    floor: np.ndarray
    margin: np.ndarray  # over 0 where it can be shot
    seen: np.ndarray  # over 0 where the site sees it, however low, and the sky is good for it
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

    def can(self, i: int) -> bool:
        """Whether it can be shot at the i-th sample."""
        return bool(self.margin[i] > 0)

    def usable(self, lo: dt.datetime, hi: dt.datetime) -> np.ndarray:
        """The samples between the two where it can be shot."""
        inside = np.array([lo <= t < hi for t in self.instants])
        return np.flatnonzero(inside & (self.margin > 0))

    def highest(self, lo: dt.datetime, hi: dt.datetime) -> int | None:
        """The sample where it is highest among those where the site sees it, however low."""
        inside = np.array([lo <= t < hi for t in self.instants])
        up = np.flatnonzero(inside & (self.seen > 0))
        return int(up[np.argmax(self.altitude[up])]) if len(up) else None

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


def samples(
    body: Body,
    site: Site,
    lowest_deg: int,
    hours: Mapping[dt.datetime, float],
    span: tuple[dt.datetime, dt.datetime],
) -> Samples:
    """One pass on the ephemeris for the curve, the best moment and the days."""
    span_h = (span[1] - span[0]) / dt.timedelta(hours=1)
    instants = night_grid(span[0], hours=span_h, step_min=_STEP_MIN)
    altitude, azimuth = _site_altaz(body, instants, site)
    sun_alt = _site_altaz("sun", instants, site)[0]
    edge = np.zeros(len(instants))
    if site.horizon is not None:
        edge = np.maximum(edge, horizon_many(site.horizon, azimuth))
    room = np.full(len(instants), np.inf)  # how far from what hides it: a roof, the day
    if site.ceiling is not None:
        room = np.minimum(room, horizon_many(site.ceiling, azimuth) - altitude)
    if body not in BY_DAY:
        room = np.minimum(room, RISESET_DEG - sun_alt)
    floor = np.maximum(edge, float(lowest_deg))
    margin, seen = (np.minimum(altitude - low, room) for low in (floor, edge))
    seeing = _seeing(hours, instants, altitude)
    return Samples(instants, altitude, floor, margin, seen, sun_alt, seeing)


def _forecast(conn: sqlite3.Connection, site: Site, first: str) -> dict[dt.datetime, float]:
    """Every hour of seeing the windows may read: their nights, and the one before `first`, whose
    morning belongs to a day that starts at midnight."""
    out = {}
    for k in range(-1, DAYS):
        night = dt.date.fromisoformat(first) + dt.timedelta(days=k)
        for h in forecast_hours(conn, site.id, night.isoformat()):
            if h.get("seeing_arcsec") is not None:
                out[dt.datetime.fromisoformat(h["at"])] = h["seeing_arcsec"]
    return out


def _best(s: Samples, at: dt.datetime, zone: dt.tzinfo, *, low: bool) -> Best | None:
    """The best of the 24 hours after `at`, in UTC, and the stretch around it from `at` on. `low`:
    never up enough, the highest point stands for it."""
    i, margin, under = s.best(at, at + _LOOK_AHEAD), s.margin, False
    if i is None and low:
        i, margin, under = s.highest(at, at + _LOOK_AHEAD), s.seen, True
    if i is None:
        return None
    here = s.instants[i]
    starts, ends = next(t for t in target.above(s.instants, margin.tolist()) if t[1] >= here)
    return Best(
        s.moment(i, zone), max(starts, at).astimezone(zone), ends.astimezone(zone), low=under
    )


def red_spot(prefs: Preferences) -> globe.RedSpot:
    """Where the Red Spot is, as the Impostazioni say it."""
    return globe.RedSpot(
        prefs.planner_spot_deg,
        dt.date.fromisoformat(prefs.planner_spot_on),
        prefs.planner_spot_drift / 100,
    )


def _passages(s: Samples, w: _Window, prefs: Preferences, zone: dt.tzinfo) -> list[Passage]:
    """The Red Spot's in the window, each at its nearest sample's altitude."""
    out = []
    for at in globe.red_spot_passages(red_spot(prefs), w.start, w.end):
        i = round((at - s.instants[0]) / dt.timedelta(minutes=_STEP_MIN))
        out.append(Passage(at.astimezone(zone), float(s.altitude[i]), s.can(i)))
    return out


# The step of the hours a moon is told by.
_MINUTE = dt.timedelta(minutes=1)


def _minute_from(at: dt.datetime) -> dt.datetime:
    """The first whole minute not before an instant."""
    down = at.replace(second=0, microsecond=0)
    return down if down == at else down + _MINUTE


def _moons(s: Samples, w: _Window, zone: dt.tzinfo) -> list[MoonStretch]:
    """What Jupiter's moons do in the window while it can be shot. The minutes are the ones wholly
    inside, so the hour a line says is one the picture shows it at."""
    usable = target.intersect(target.above(s.instants, s.margin.tolist()), [(w.start, w.end)])
    out = []
    for p in jovian.passages(w.start, w.end):
        first, last = _minute_from(p.starts), p.ends.replace(second=0, microsecond=0)
        for clear in target.intersect([(first, last)], usable)[:1]:
            go = _minute_from(clear[0])
            if go <= clear[1]:
                times = (t.astimezone(zone) for t in (first, last, go))
                out.append(MoonStretch(p.moon, p.kind, *times))
    return out


def _day(s: Samples, w: _Window, at: dt.datetime, zone: dt.tzinfo, *, low: bool) -> Day:
    """The best of what is left of a window from `at` on; `low` as in `_best`."""
    lo = max(w.start, at)
    # how high it gets is the whole day's: past the top it did rise
    best, top = s.best(lo, w.end), s.highest(w.start, w.end)
    if best is None and low:
        best = s.highest(lo, w.end)
    return Day(
        w.date,
        None if best is None else s.moment(best, zone),
        None if top is None else s.moment(top, zone),
    )


def sky(conn: sqlite3.Connection, site: Site, body: Body, at: dt.datetime) -> BodySky:
    """What the page shows of a body at `at`; the site must have its zone."""
    prefs = config.read(conn)
    zone = zoneinfo.ZoneInfo(str(site.timezone))
    windows = _windows(body, at.astimezone(zone))
    at = at.astimezone(dt.UTC)  # hours are summed here: the site's clock may repeat or skip one
    hours = _forecast(conn, site, windows[0].date)
    s = samples(body, site, prefs.planner_solar_alt_deg, hours, (windows[0].start, windows[-1].end))
    low = body in _ANY_ALTITUDE
    best = _best(s, at, zone, low=low)
    top = s.highest(at, at + _LOOK_AHEAD)
    drawn = [i for i, t in enumerate(s.instants) if t <= windows[0].end][::_CURVE_EVERY]
    altitude, azimuth = _site_altaz(body, [at], site)
    lit = drawn[-1] + 1
    return BodySky(
        altitude_deg=float(altitude[0]),
        azimuth_deg=float(azimuth[0]),
        best=best,
        highest=None if top is None else s.moment(top, zone),
        seeing_state=_seeing_state(prefs, s, at),
        days=[_day(s, w, at, zone, low=low) for w in windows],
        curve=[CurvePoint(s.moment(i, zone), float(s.floor[i]), s.can(i)) for i in drawn],
        bands=sun.bands_of(s.instants[:lit], s.sun[:lit].tolist(), zone),
        passages=_passages(s, windows[0], prefs, zone) if body == "jupiter" else [],
        moons=_moons(s, windows[0], zone) if body == "jupiter" else [],
    )


def _seeing_state(prefs: Preferences, s: Samples, at: dt.datetime) -> SeeingState:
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
