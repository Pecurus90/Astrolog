"""When a satellite crosses the Sun or the Moon near a site, and where the line on the ground is
(contract: docs/domini/eventi.md). SGP4 on the orbit CelesTrak publishes."""

import dataclasses
import datetime as dt
import math
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal, get_args

import numpy as np
from skyfield.api import EarthSatellite, wgs84
from skyfield.framelib import itrs

from ..units import ARCSEC_PER_DEG
from . import EARTH_KM, EARTH_POLAR_KM, bodies
from .globe import RADIUS_KM, seen_radius_deg
from .horizon import FULL_TURN
from .sky_plane import apart_deg, dot, offset_arcsec, unit
from .target import above

Disc = Literal["sun", "moon"]
DISCS: tuple[Disc, ...] = get_args(Disc)  # what a satellite is seen against


class Satellite(StrEnum):
    """The three worth a picture, by their catalogue number at CelesTrak."""

    ISS = "25544"
    TIANGONG = "48274"
    HUBBLE = "20580"


# Largest side, metres: the truss, the solar wings, the tube.
# [C NASA, Space Station Facts and Figures; english.www.gov.cn, Wentian; NASA, Hubble]
SIZE_M = {Satellite.ISS: 109.0, Satellite.TIANGONG: 55.0, Satellite.HUBBLE: 13.2}
# Seconds between two samples while the passes are searched, and inside one.
_SEARCH_S, _PASS_S = 30, 1  # [T]
# Around the closest instant: how many seconds, and how finely; a crossing lasts about one.
_NEAR_S, _FINE_S = 6.0, 0.01  # [T]
# The line on the map: how far from the site it is drawn, and in how many places at most. [T]
_TRACK_KM, _TRACK_POINTS = 400.0, 61
# Decimals of a place on the map: a metre.
_PLACE_DECIMALS = 5  # [T]
# How long around its nearest instant it is followed, and how finely; it runs over 7 km a second.
_TRACK_S, _TRACK_STEP_S = 80.0, 0.2  # [T]
# Rounds of the ground point's own parallax on the Moon: the first leaves metres.
_ROUNDS = 3  # [T]


@dataclass(frozen=True, slots=True)
class TrackPoint:
    """The strip at one instant: the centre line and the two edges, latitude and longitude."""

    line: tuple[float, float]
    left: tuple[float, float]  # of the way it goes
    right: tuple[float, float]


@dataclass(frozen=True, slots=True)
class Transit:
    """A satellite before a disc from a site, or beside it. Arcsec from the disc's middle go West
    and South, as the picture is drawn."""

    satellite: Satellite
    disc: Disc
    at: dt.datetime  # nearest the middle of the disc, from the site
    enters: dt.datetime | None  # None: from the site it passes beside
    leaves: dt.datetime | None
    altitude_deg: float
    range_km: float
    size_arcsec: float
    nearest: tuple[float, float]
    heading: tuple[float, float]  # which way it goes, length one
    line_km: float  # from the site to the centre line
    line_bearing_deg: float  # towards the line, from North through East
    strip_km: float  # the width from which it touches the disc
    longest_s: float  # through the middle of the disc
    track: tuple[TrackPoint, ...] = ()  # in the order it goes


@dataclass(frozen=True, slots=True)
class _Seen:
    """A satellite and a disc from a site, by instant; unit vectors on the sky's axes."""

    satellite: np.ndarray
    body: np.ndarray
    north: np.ndarray
    range_km: np.ndarray
    disc_deg: np.ndarray  # radius
    ground: np.ndarray  # from the site to the centre line's point, km East, North, up
    towards: np.ndarray  # the disc from there, same axes

    @property
    def apart(self) -> np.ndarray:
        """Degrees between the two."""
        return apart_deg(self.satellite, self.body)


def _down(place: np.ndarray, line: np.ndarray, height_km: float) -> np.ndarray:
    """From a satellite against a direction to the ellipsoid at a height, Earth-fixed km; not a
    number where the line misses the Earth, or the Earth is on the disc's side."""
    wide, tall = EARTH_KM + height_km, EARTH_POLAR_KM + height_km
    sphere = np.array([1, 1, wide / tall])[:, None]
    p, d = place * sphere, -line * sphere
    a, b, c = dot(d, d), dot(p, d), dot(p, p) - wide**2
    with np.errstate(invalid="ignore"):
        away = (-b - np.sqrt(b * b - a * c)) / a
        return place - line * np.where(away > 0, away, np.nan)


class _Watch:
    """One satellite over one site."""

    def __init__(
        self, orbit: EarthSatellite, site: tuple[float, float], height_m: float | None
    ) -> None:
        """The orbit, the place and its axes: East, North, up."""
        self.orbit = orbit
        self.site = site
        self.height_km = (height_m or 0) / 1000
        self.place = wgs84.latlon(*site, elevation_m=height_m or 0)
        lat, lon = map(math.radians, site)
        east = (-math.sin(lon), math.cos(lon), 0)
        up = (math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat))
        self.local = np.array([east, np.cross(up, east), up])  # Earth-fixed to East, North, up

    def altitude(self, instants: Sequence[dt.datetime]) -> np.ndarray:
        """Degrees of the satellite over the site."""
        t = bodies.as_times(instants)
        return np.asarray((self.orbit - self.place).at(t).altaz()[0].degrees)

    def ground_place(self, there: np.ndarray) -> tuple[float, float]:
        """Latitude and longitude of a ground point, given in km East, North and up from here."""
        x, y, z = np.asarray(self.place.itrs_xyz.km) + there @ self.local
        # on the ellipsoid itself: the height above it moves this by less than a metre
        lat = math.atan2(z * (EARTH_KM / EARTH_POLAR_KM) ** 2, math.hypot(x, y))
        place = math.degrees(lat), math.degrees(math.atan2(y, x))
        return round(place[0], _PLACE_DECIMALS), round(place[1], _PLACE_DECIMALS)

    def seen(self, disc: Disc, instants: Sequence[dt.datetime]) -> _Seen:
        """Both from the site, and the ground point from which they line up."""
        t = bodies.as_times(instants)
        satellite = np.asarray(self.orbit.at(t).position.km)
        here = np.asarray(self.place.at(t).position.km)
        body = np.asarray(bodies.observed(disc, instants, self.site).position.km)
        turn = np.asarray(itrs.rotation_at(t))
        above, centre = (np.einsum("ijt,jt->it", turn, v) for v in (satellite, here + body))
        fixed = np.asarray(self.place.itrs_xyz.km)[:, None]
        ground = np.broadcast_to(fixed, above.shape)
        for _ in range(_ROUNDS):
            ground = _down(above, unit(centre - ground), self.height_km)
        return _Seen(
            satellite=unit(satellite - here),
            body=unit(body),
            north=np.asarray(t.M)[2],
            range_km=np.linalg.norm(satellite - here, axis=0),
            disc_deg=seen_radius_deg(RADIUS_KM[disc], np.linalg.norm(body, axis=0)),
            ground=self.local @ (ground - fixed),
            towards=self.local @ unit(centre - ground),
        )


def _passes(watch: _Watch, start: dt.datetime, end: dt.datetime) -> Iterator[list[dt.datetime]]:
    """Every stretch the satellite is up, second by second, a search step more on each side."""
    count = int((end - start).total_seconds() // _SEARCH_S)
    up = watch.altitude([start + dt.timedelta(seconds=_SEARCH_S * i) for i in range(count)]) > 0
    edges = np.flatnonzero(np.diff(np.concatenate([[0], up.astype(int), [0]])))
    for a, b in edges.reshape(-1, 2).tolist():
        first = start + dt.timedelta(seconds=_SEARCH_S * (a - 1))
        yield [first + dt.timedelta(seconds=s) for s in range(0, _SEARCH_S * (b - a + 1), _PASS_S)]


def _to_the_edge(seen: _Seen, i: int) -> np.ndarray:
    """From the centre line to the left edge of the strip, km East and North: the cone of the disc
    through the satellite, cut by the ground into an ellipse, measured across the track."""
    # a disc on the horizon: the line just before or after misses the Earth
    before, after = (j if np.isfinite(seen.ground[0, j]) else i for j in (i - 1, i + 1))
    way = seen.ground[:2, after] - seen.ground[:2, before]
    across = np.array([-way[1], way[0]]) / np.linalg.norm(way)
    ground, towards = seen.ground[:, i], seen.towards[:, i]
    # the satellite from there: on the way to the disc, at its known distance from the site
    lean = float(ground @ towards)
    range_km = math.sqrt(lean**2 - float(ground @ ground) + seen.range_km[i] ** 2) - lean
    east, north, up = towards
    up += (east, north) @ seen.ground[:2, i] / EARTH_KM  # over the horizon there, not at the site
    # the ellipse is drawn out by 1/sin of the altitude, towards the disc
    along = (across @ (east, north)) ** 2 / (east**2 + north**2)
    radius = range_km * math.tan(math.radians(seen.disc_deg[i]))
    return across * radius * math.sqrt(along / up**2 + 1 - along)


def _strip_km(seen: _Seen, i: int) -> float:
    """How wide the ground is from which the satellite touches the disc."""
    return float(2 * np.linalg.norm(_to_the_edge(seen, i)))


def _track(watch: _Watch, disc: Disc, around: dt.datetime) -> tuple[TrackPoint, ...]:
    """The strip near the site, from where the line comes within reach to where it leaves it."""
    count = round(_TRACK_S / _TRACK_STEP_S)
    steps = range(-count, count + 1)
    seen = watch.seen(disc, [around + dt.timedelta(seconds=_TRACK_STEP_S * i) for i in steps])
    # not a number where the line misses the Earth: far as well
    far = np.flatnonzero(~(np.linalg.norm(seen.ground, axis=0) <= _TRACK_KM))
    first = max([1, *(far[far < count] + 1).tolist()])
    last = min([2 * count - 1, *(far[far > count] - 1).tolist()])
    points = []
    for i in np.unique(np.linspace(first, last, _TRACK_POINTS).round().astype(int)).tolist():
        middle, edge = seen.ground[:, i], np.append(_to_the_edge(seen, i), 0)
        if np.linalg.norm(edge) > _TRACK_KM:  # the disc is setting there: no strip to stand in
            continue
        places = (watch.ground_place(p) for p in (middle, middle + edge, middle - edge))
        points.append(TrackPoint(*places))
    return tuple(points)


def _finely(around: dt.datetime) -> list[dt.datetime]:
    """The hundredths of a second around an instant."""
    count = round(_NEAR_S / _FINE_S)
    return [around + dt.timedelta(seconds=_FINE_S * i) for i in range(-count, count + 1)]


def _transit(
    watch: _Watch, satellite: Satellite, disc: Disc, near_disc: dt.datetime, near_site: dt.datetime
) -> Transit:
    """The transit whose satellite is nearest the disc at one instant and whose line is nearest the
    site at another, both known to the second: far from the line they are seconds apart."""
    instants = _finely(near_disc)
    seen, line = watch.seen(disc, instants), watch.seen(disc, _finely(near_site))
    gap = np.linalg.norm(line.ground, axis=0)
    i = int(np.clip(np.argmin(seen.apart), 1, len(instants) - 2))
    near = int(np.clip(np.nanargmin(gap), 1, len(instants) - 2))
    places = offset_arcsec(seen.body, seen.north, seen.satellite)
    step = places[:, i + 1] - places[:, i - 1]
    moved = float(np.linalg.norm(step))
    crossed = above(instants, (seen.disc_deg - seen.apart).tolist())
    (altitude,) = bodies.body_altitudes(disc, [instants[i]], *watch.site)
    size = math.degrees(SIZE_M[satellite] / 1000 / seen.range_km[i]) * ARCSEC_PER_DEG
    return Transit(
        satellite=satellite,
        disc=disc,
        at=instants[i],
        enters=crossed[0][0] if crossed else None,
        leaves=crossed[-1][1] if crossed else None,
        altitude_deg=altitude,
        range_km=float(seen.range_km[i]),
        size_arcsec=size,
        nearest=(float(places[0, i]), float(places[1, i])),
        heading=(float(step[0] / moved), float(step[1] / moved)),
        line_km=float(gap[near]),
        line_bearing_deg=math.degrees(math.atan2(line.ground[0, near], line.ground[1, near]))
        % FULL_TURN,
        strip_km=_strip_km(line, near),
        longest_s=float(2 * seen.disc_deg[i] * ARCSEC_PER_DEG / moved * 2 * _FINE_S),
    )


def _may_come_within(ground: np.ndarray, km: float) -> bool:
    """Whether the line, between two samples or at one, may be that near the site. Where it meets
    the ground or leaves it, it runs hundreds of km in a second: always."""
    gap = np.linalg.norm(ground, axis=0)
    step = np.linalg.norm(np.diff(ground), axis=0)
    reach = np.fmin(gap[1:], gap[:-1]) - np.nan_to_num(step, nan=np.inf)
    return bool((reach <= km).any())


def transits(
    satellite: Satellite,
    omm: Mapping[str, str],
    where: tuple[float, float, float | None],
    span: tuple[dt.datetime, dt.datetime],
    within_km: float,
) -> list[Transit]:
    """Those whose centre line passes within a distance from the site (latitude, longitude East,
    metres), in time order. `span` in UTC."""
    watch = _Watch(bodies.satellite(omm), where[:2], where[2])
    found = []
    for instants in _passes(watch, *span):
        for disc in DISCS:
            if max(bodies.body_altitudes(disc, [instants[0], instants[-1]], *where[:2])) <= 0:
                continue
            seen = watch.seen(disc, instants)
            if not _may_come_within(seen.ground, within_km):  # the measure below decides
                continue
            gap = np.linalg.norm(seen.ground, axis=0)
            nearest = instants[int(np.argmin(seen.apart))], instants[int(np.nanargmin(gap))]
            one = _transit(watch, satellite, disc, *nearest)
            if one.altitude_deg > 0 and one.line_km <= within_km:
                track = _track(watch, disc, nearest[1])
                found.append(dataclasses.replace(one, track=track))
    return sorted(found, key=lambda t: t.at)
