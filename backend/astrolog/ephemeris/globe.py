"""The face a body shows (contract: docs/domini/sistema-solare.md): size, phase, axis, central
meridian and the Sun over it; the Red Spot's passages; the next oppositions or elongations."""

import datetime as dt
import math
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from enum import StrEnum

import numpy as np
from skyfield.constants import AU_KM, C_AUDAY
from skyfield.framelib import ecliptic_frame

from ..units import ARCSEC_PER_DEG
from . import bodies
from .bodies import Body
from .grid import between
from .horizon import FULL_TURN
from .sky_plane import dot, sky_angle, unit

# Equatorial radii, km. [C IAU WGCCRE 2015, Archinal et al. 2018, table 4; NAIF pck00011.tpc]
RADIUS_KM: dict[Body, float] = {
    "sun": 695700, "moon": 1737.4, "mercury": 2440.53, "venus": 6051.8, "mars": 3396.19,
    "jupiter": 71492, "saturn": 60268, "uranus": 25559, "neptune": 24764,
}  # fmt: skip
# How much shorter the polar radius is, as a fraction of the equatorial. [C as above]
FLATTENING: dict[Body, float] = {
    "sun": 0, "moon": 0, "mercury": 1 - 2438.26 / 2440.53, "venus": 0,
    "mars": 1 - 3376.20 / 3396.19, "jupiter": 1 - 66854 / 71492, "saturn": 1 - 54364 / 60268,
    "uranus": 1 - 24973 / 25559, "neptune": 1 - 24341 / 24764,
}  # fmt: skip

# Pole's right ascension and declination, then the prime meridian: value at J2000 and rate, a
# century for the pole and a day for the meridian. [C IAU WGCCRE 2015, tables 1-2; the Moon 2009]
_SPIN: dict[Body, tuple[float, float, float, float, float, float]] = {
    "sun": (286.13, 0, 63.87, 0, 84.176, 14.1844),
    "moon": (269.9949, 0.0031, 66.5392, 0.0130, 38.3213, 13.17635815),
    "mercury": (281.0103, -0.0328, 61.4155, -0.0049, 329.5988, 6.1385108),
    "venus": (272.76, 0, 67.16, 0, 160.20, -1.4813688),
    "mars": (317.269202, -0.10927547, 54.432516, -0.05827105, 176.049863, 350.891982443297),
    "jupiter": (268.056595, -0.006499, 64.495303, 0.002413, 284.95, 870.5360000),
    "saturn": (40.589, -0.036, 83.537, -0.004, 38.90, 810.7939024),
    "uranus": (257.311, 0, -15.175, 0, 203.81, -501.1600928),
    "neptune": (299.36, 0, 43.46, 0, 249.978, 541.1397757),
}
# The Moon's terms: angle at J2000 and its rate a day, then the sine, cosine and sine they weigh
# in the three above. [C IAU WGCCRE 2009, table 2, E1-E13]
_MOON_TERMS = np.array([
    (125.045, -0.0529921, -3.8787, 1.5419, 3.5610), (250.089, -0.1059842, -0.1204, 0.0239, 0.1208),
    (260.008, 13.0120009, 0.0700, -0.0278, -0.0642), (176.625, 13.3407154, -0.0172, 0.0068, 0.0158),
    (357.529, 0.9856003, 0, 0, 0.0252), (311.589, 26.4057084, 0.0072, -0.0029, -0.0066),
    (134.963, 13.0649930, 0, 0.0009, -0.0047), (276.617, 0.3287146, 0, 0, -0.0046),
    (34.226, 1.7484877, 0, 0, 0.0028), (15.134, -0.1589763, -0.0052, 0.0008, 0.0052),
    (119.743, 0.0036096, 0, 0, 0.0040), (239.961, 0.1643573, 0, 0, 0.0019),
    (25.053, 12.9590088, 0.0043, -0.0009, -0.0044),
])  # fmt: skip
# The largest long-period terms of Mars and Neptune, same columns with the rate a century: the
# others stay under 0.001 degrees. [C IAU WGCCRE 2015, tables 1-2]
_SLOW_TERMS: dict[Body, tuple[tuple[float, float, float, float, float], ...]] = {
    "mars": ((79.398797, 0.5042615, 0.419057, 0, 0), (166.325722, 0.5042615, 0, 1.591274, 0),
             (95.391654, 0.5042615, 0, 0, 0.584542)),
    "neptune": ((357.85, 52.316, 0.70, -0.51, -0.48),),
}  # fmt: skip
# Longitudes grow westward where the body turns eastward, so the central meridian grows in time;
# the Sun's and the Moon's grow eastward. [C IAU WGCCRE 2015, planetographic longitude]
_WESTWARD = frozenset({"mercury", "mars", "jupiter", "saturn", "neptune"})
# Jupiter's System II, the belts' and the Red Spot's: meridian at J2000 and rate a day.
# [C IAU WGCCRE 2015, table 1, note on Jupiter's systems I and II]
_SECOND_SYSTEM = (43.3, 870.270)
# Julian day of the epoch the rotations start from.
J2000_JD = 2451545.0  # [C IAU: the epoch J2000.0]
# Days of a Julian century, the unit of the pole's drift.
_CENTURY_DAYS = 36525  # [C IAU]
# Days of the month the Red Spot's drift is given in: a twelfth of the Julian year.
_MONTH_DAYS = 365.25 / 12  # [C IAU]

# Inside our orbit: they never reach opposition.
_INNER = frozenset({"mercury", "venus"})
# Days from one opposition to the next, or between two elongations on the same side.
# [C NASA Planetary Fact Sheet, synodic periods]
_SYNODIC_DAYS: dict[Body, float] = {
    "mercury": 115.9, "venus": 583.9, "mars": 779.9, "jupiter": 398.9, "saturn": 378.1,
    "uranus": 369.7, "neptune": 367.5,
}  # fmt: skip


@dataclass(frozen=True, slots=True)
class Globe:
    """A body's face at an instant. Longitudes as its maps count them; angles on the sky from the
    north of date through east; `elongation_deg` negative before dawn, positive after sunset."""

    distance_au: float
    diameter_arcsec: float
    lit_fraction: float
    elongation_deg: float
    meridian_deg: float
    latitude_deg: float
    axis_deg: float
    sun_meridian_deg: float
    sun_latitude_deg: float
    bright_limb_deg: float

    def distance_km(self) -> float:
        """The same distance in kilometres."""
        return self.distance_au * AU_KM


def pole_and_meridian(body: Body, days: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The pole as unit vectors (3 by instant) and the prime meridian in degrees, `days` of TDB
    from J2000 at the body."""
    ra0, ra1, dec0, dec1, w0, w1 = _SPIN[body]
    centuries = days / _CENTURY_DAYS
    ra, dec, w = ra0 + ra1 * centuries, dec0 + dec1 * centuries, w0 + w1 * days
    terms, clock = (_MOON_TERMS, days) if body == "moon" else (_SLOW_TERMS.get(body, ()), centuries)
    for start, rate, in_ra, in_dec, in_w in terms:
        angle = np.radians(start + rate * clock)
        ra = ra + in_ra * np.sin(angle)
        dec = dec + in_dec * np.cos(angle)
        w = w + in_w * np.sin(angle)
    ra, dec = np.radians(ra), np.radians(dec)
    pole = np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])
    return pole, w


def _overhead(
    pole: np.ndarray, w: np.ndarray, towards: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Where on the body `towards` stands overhead: longitude eastward and centric latitude."""
    node = unit(np.stack([-pole[1], pole[0], np.zeros_like(w)]))
    lon = np.degrees(np.arctan2(dot(towards, np.cross(pole, node, axis=0)), dot(towards, node)))
    return (lon - w) % 360, np.degrees(np.arcsin(dot(towards, pole)))


def _signed(degrees: np.ndarray) -> np.ndarray:
    """Over -180, up to 180."""
    return 180 - (180 - degrees) % 360


def _elongations(
    body: Body, instants: Sequence[dt.datetime], site: tuple[float, float] | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """Ecliptic longitude from the Sun (-180 to 180) and separation, degrees."""
    seen, sun = bodies.observed(body, instants, site), bodies.observed("sun", instants, site)
    lon = [b.frame_latlon(ecliptic_frame)[1].degrees for b in (seen, sun)]
    return _signed(np.asarray(lon[0]) - np.asarray(lon[1])), np.asarray(
        seen.separation_from(sun).degrees
    )


@dataclass(frozen=True, slots=True)
class _Seen:
    """A body as its light left it: place in au and distance, days of TDB from J2000 there, and the
    north of date as unit vectors."""

    place: np.ndarray
    distance: np.ndarray
    days: np.ndarray
    north: np.ndarray


def _seen(body: Body, instants: Sequence[dt.datetime], site: tuple[float, float] | None) -> _Seen:
    """Light time in, aberration not: 20" at most, under a hundredth of a degree on the body."""
    at = bodies.astrometric(body, instants, site)
    t = at.t
    assert t is not None  # Skyfield types it as if it could be missing
    place = np.asarray(at.position.au)
    distance = np.linalg.norm(place, axis=0)
    days = np.asarray(t.tdb) - J2000_JD - distance / C_AUDAY
    return _Seen(place, distance, days, np.asarray(t.M)[2])


def seen_radius_deg(radius_km: float, away_km: np.ndarray | float) -> np.ndarray:
    """The apparent radius of a sphere from a distance, both in km: every page's."""
    return np.degrees(np.arcsin(radius_km / away_km))


def diameter_arcsec(radius_km: float, away_km: np.ndarray | float) -> np.ndarray:
    """How wide a sphere is seen from a distance, limb to limb."""
    return 2 * seen_radius_deg(radius_km, away_km) * ARCSEC_PER_DEG


def globes(
    body: Body, instants: Sequence[dt.datetime], site: tuple[float, float] | None = None
) -> list[Globe]:
    """From the site when given, else from the Earth's centre: for the Moon a degree of libration
    and almost 2% of the diameter. The body is seen as it was when its light left."""
    if not instants:
        return []
    seen = _seen(body, instants, site)
    pole, w = pole_and_meridian(body, seen.days)
    line = seen.place / seen.distance
    lon, lat = _overhead(pole, w, -line)
    to_sun = np.asarray(bodies.astrometric("sun", instants, site).position.au) - seen.place
    if body == "sun":
        # it lights itself: its own face stands in for the Sun's place over it
        sun_lon, sun_lat, lit = lon, lat, np.ones_like(lon)
        limb, elongation = np.zeros_like(lon), np.zeros_like(lon)
    else:
        to_sun = unit(to_sun)
        sun_lon, sun_lat = _overhead(pole, w, to_sun)
        lit = (1 + dot(-line, to_sun)) / 2
        limb = sky_angle(line, seen.north, to_sun)
        ahead, apart = _elongations(body, instants, site)
        elongation = np.copysign(apart, ahead)
    axis = sky_angle(line, seen.north, pole)
    diameter = diameter_arcsec(RADIUS_KM[body], seen.distance * AU_KM)
    way = -1 if body in _WESTWARD else 1
    columns = (seen.distance, diameter, lit, elongation, way * lon % 360, lat, axis,
               way * sun_lon % 360, sun_lat, limb)  # fmt: skip
    return [Globe(*row) for row in np.stack(columns, axis=1).tolist()]


def place_on_disc(g: Globe, x_arcsec: float, y_arcsec: float) -> tuple[float, float] | None:
    """Latitude and longitude eastward, up to 180 either way, under a point of the sky given in
    arcsec from the disc's middle, West and South; for the Moon and the Sun. None off it."""
    p, b = math.radians(g.axis_deg), math.radians(g.latitude_deg)
    radius = g.diameter_arcsec / 2
    # turned until the body's north is up, West on the right
    right = (x_arcsec * math.cos(p) - y_arcsec * math.sin(p)) / radius
    up = (-x_arcsec * math.sin(p) - y_arcsec * math.cos(p)) / radius
    toward = 1 - right * right - up * up
    if not toward >= 0:  # past the limb, or not a number
        return None
    near = math.sqrt(toward)
    lat = math.asin(up * math.cos(b) + near * math.sin(b))
    lon = math.degrees(math.atan2(right, near * math.cos(b) - up * math.sin(b)))
    return math.degrees(lat), float(_signed(np.asarray(g.meridian_deg + lon)))


def point_of_place(g: Globe, latitude_deg: float, longitude_deg: float) -> tuple[float, float]:
    """`place_on_disc` the other way: arcsec West and South of the disc's middle. A place gone
    behind the limb is on the limb, on its side."""
    p, b = math.radians(g.axis_deg), math.radians(g.latitude_deg)
    lat, lon = math.radians(latitude_deg), math.radians(longitude_deg - g.meridian_deg)
    right = math.cos(lat) * math.sin(lon)
    up = math.sin(lat) * math.cos(b) - math.cos(lat) * math.cos(lon) * math.sin(b)
    toward = math.sin(lat) * math.sin(b) + math.cos(lat) * math.cos(lon) * math.cos(b)
    # one in front of the limb; behind it, what brings the place to the limb
    scale = g.diameter_arcsec / 2 / math.hypot(right, up, max(toward, 0))
    x = right * math.cos(p) - up * math.sin(p)
    y = -right * math.sin(p) - up * math.cos(p)
    return x * scale, y * scale


def height_over(place: tuple[float, float], overhead: tuple[float, float]) -> float:
    """How high something stands over a place of a globe, degrees, from where it is overhead; both
    as latitude and longitude. The Sun and the Earth over the Moon: far enough to be directions."""
    (lat, lon), (high_lat, high_lon) = (map(math.radians, p) for p in (place, overhead))
    sine = math.sin(lat) * math.sin(high_lat)
    sine += math.cos(lat) * math.cos(high_lat) * math.cos(high_lon - lon)
    return math.degrees(math.asin(min(1.0, max(-1.0, sine))))


def jupiter_second_system(
    instants: Sequence[dt.datetime], site: tuple[float, float] | None = None
) -> list[float]:
    """Jupiter's central meridian in System II, the one the Red Spot is given in; degrees."""
    seen = _seen("jupiter", instants, site)
    pole, _ = pole_and_meridian("jupiter", seen.days)
    lon, _ = _overhead(pole, _SECOND_SYSTEM[0] + _SECOND_SYSTEM[1] * seen.days, -unit(seen.place))
    return (-lon % 360).tolist()


@dataclass(frozen=True, slots=True)
class RedSpot:
    """Where the Red Spot was measured, System II, and how fast it drifts westward."""

    longitude_deg: float
    on: dt.date
    drift_deg_month: float

    def at(self, instant: dt.datetime) -> float:
        """Its longitude at an instant, from midnight UTC of the day it was measured."""
        measured = dt.datetime.combine(self.on, dt.time(), dt.UTC)
        months = (instant - measured) / dt.timedelta(days=_MONTH_DAYS)
        return self.longitude_deg + self.drift_deg_month * months


def red_spot_passages(spot: RedSpot, start: dt.datetime, end: dt.datetime) -> list[dt.datetime]:
    """When it crosses the central meridian between two instants in UTC, to a few seconds."""
    rate = _SECOND_SYSTEM[1]
    away = (spot.at(start) - jupiter_second_system([start])[0]) % FULL_TURN
    out = []
    while (at := start + dt.timedelta(days=away / rate)) <= end:
        # the rate leaves out drift and Earth's motion: one step on the true meridian closes it
        off = float(_signed(np.asarray(spot.at(at) - jupiter_second_system([at])[0])))
        out.append(at + dt.timedelta(days=off / rate))
        away += FULL_TURN
    return [p for p in out if start <= p <= end]


def eastward(body: Body, longitude_deg: float) -> float:
    """A longitude of the body's maps counted eastward, up to 180 either way."""
    east = -longitude_deg if body in _WESTWARD else longitude_deg
    return float(_signed(np.asarray(east)))


def rotation_h(body: Body) -> float:
    """Hours a body takes to turn once among the stars, whichever way it turns."""
    return 360 / abs(_SPIN[body][5]) * 24


class SeasonKind(StrEnum):
    """What a planet's best season is called: opposition outside our orbit, elongation inside."""

    OPPOSITION = "opposition"
    ELONGATION = "elongation"


@dataclass(frozen=True, slots=True)
class Season:
    """An opposition, or a greatest elongation, with its elongation from the Sun."""

    kind: SeasonKind
    at: dt.datetime
    elongation_deg: float


def _tops(days: Sequence[dt.datetime], ahead: np.ndarray, apart: np.ndarray) -> Iterator[Season]:
    """The greatest elongations among daily samples, each on the parabola of the three around it."""
    rising = np.diff(apart) > 0
    for i in (np.flatnonzero(rising[:-1] & ~rising[1:]) + 1).tolist():
        low, mid, high = apart[i - 1 : i + 2]
        shift = (low - high) / (2 * (low - 2 * mid + high))
        at = days[i] + dt.timedelta(days=float(shift))
        yield Season(SeasonKind.ELONGATION, at, float(math.copysign(mid, ahead[i])))


def _oppositions(
    days: Sequence[dt.datetime], ahead: np.ndarray, apart: np.ndarray
) -> Iterator[Season]:
    """Where an outer planet, slower than the Sun, falls through 180 degrees from it."""
    past = ahead % 360 - 180
    for i in np.flatnonzero(np.diff(np.sign(past)) < 0).tolist():
        at = between(days[i], days[i + 1], float(past[i] / (past[i] - past[i + 1])))
        yield Season(SeasonKind.OPPOSITION, at, float(apart[i]))


def seasons(body: Body, after: dt.datetime, count: int) -> list[Season]:
    """The next `count`, fewer where the ephemeris ends; none for the Sun and the Moon. From the
    Earth's centre."""
    if body not in _SYNODIC_DAYS:
        return []
    # the first may be a whole turn away, and Mars' turns are uneven: one more
    turns = math.ceil((count + 1) * _SYNODIC_DAYS[body])
    # a top needs a sample before it: from the day before, or one a few hours away is lost
    days = [after + dt.timedelta(days=d) for d in range(-1, turns)]
    days = [d for d in days if bodies.covers(d)]
    ahead, apart = _elongations(body, days)
    found = _tops(days, ahead, apart) if body in _INNER else _oppositions(days, ahead, apart)
    return [s for s in found if s.at >= after][:count]
