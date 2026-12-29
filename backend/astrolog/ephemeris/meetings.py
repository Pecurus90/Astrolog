"""Bodies that come close in the sky (contract: docs/domini/eventi.md): the nearest instant of two,
and the planets the Moon hides from a site."""

import datetime as dt
import itertools
import math
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

import numpy as np

from ..units import SECONDS_PER_HOUR
from . import EARTH_KM, bodies, globe, in_field
from .bodies import Body
from .eclipses import MOON_K
from .sky_plane import apart_deg, offset_arcsec, sky_angle, unit
from .target import above

# The Moon crosses half a degree an hour, two planets a degree a day: hours between samples.
_MOON_STEP_H, _PLANET_STEP_H = 1, 6  # [T]
# How far from the Earth's centre's nearest instant a site may have its own: the Moon's parallax
# is a degree, two hours of its way, and half an occultation more.
_AROUND_H, _STEP_S = 3, 20  # [T]
# Under this from the Earth's centre some site may see the Moon over the planet: its parallax, up to
# 61.5', and its radius, up to 16.8'. [C Meeus ch. 55 and 47: the Moon at its nearest]
_REACH_DEG = 1.31

# The Moon first, then the planets.
_PLANETS = in_field.FIELD_BODIES[1:]


@dataclass(frozen=True, slots=True)
class Meeting:
    """Two bodies at their nearest, from the Earth's centre."""

    first: Body
    second: Body
    at: dt.datetime
    apart_deg: float


@dataclass(frozen=True, slots=True)
class LimbPassage:
    """The middle of a planet behind the Moon's edge, or out of it."""

    at: dt.datetime
    altitude_deg: float
    lit: bool  # at the Moon's bright edge
    place: tuple[float, float]  # arcsec West and South of the Moon's middle


@dataclass(frozen=True, slots=True)
class Occultation:
    """A planet hidden by the Moon, from a site."""

    planet: Body
    vanishes: LimbPassage
    returns: LimbPassage
    planet_arcsec: float


def _grid(start: dt.datetime, end: dt.datetime, step: dt.timedelta) -> list[dt.datetime]:
    """From one instant to past the other."""
    return [start + step * i for i in range(math.ceil((end - start) / step) + 1)]


def _seen(
    body: Body, instants: Sequence[dt.datetime], site: tuple[float, float] | None = None
) -> np.ndarray:
    """Unit vectors to a body, apparent."""
    return unit(np.asarray(bodies.observed(body, instants, site).position.au))


def _nearest(
    pair: tuple[Body, Body], instants: Sequence[dt.datetime], apart: np.ndarray, within_deg: float
) -> Iterator[Meeting]:
    """Each bottom of the distance, closed by its square: that one bends as a parabola to zero."""
    for i in (np.flatnonzero((apart[1:-1] < apart[:-2]) & (apart[1:-1] <= apart[2:])) + 1).tolist():
        low, mid, high = apart[i - 1 : i + 2] ** 2
        shift = (low - high) / (2 * (low - 2 * mid + high))
        least = math.sqrt(max(mid - (low - high) * shift / 4, 0))
        if least <= within_deg:
            at = instants[i] + (instants[1] - instants[0]) * float(shift)
            yield Meeting(*pair, at, least)


def meetings(
    start: dt.datetime, end: dt.datetime, within_deg: float, *, moon_only: bool = False
) -> list[Meeting]:
    """The Moon with a planet and two planets, nearer than a limit, in time order."""
    found: list[Meeting] = []
    hourly = _grid(start, end, dt.timedelta(hours=_MOON_STEP_H))
    moon = _seen("moon", hourly)
    for planet in _PLANETS:
        apart = apart_deg(moon, _seen(planet, hourly))
        found += _nearest(("moon", planet), hourly, apart, within_deg)
    if not moon_only:
        slow = _grid(start, end, dt.timedelta(hours=_PLANET_STEP_H))
        seen = {p: _seen(p, slow) for p in _PLANETS}
        for a, b in itertools.combinations(_PLANETS, 2):
            found += _nearest((a, b), slow, apart_deg(seen[a], seen[b]), within_deg)
    return sorted(found, key=lambda m: m.at)


def _behind(planet: Body, around: dt.datetime, site: tuple[float, float]) -> Occultation | None:
    """The planet behind the Moon near an instant, or None: from here it passes beside."""
    half = _AROUND_H * SECONDS_PER_HOUR // _STEP_S
    instants = [around + dt.timedelta(seconds=_STEP_S * i) for i in range(-half, half + 1)]
    moon_km = np.asarray(bodies.observed("moon", instants, site).position.km)
    moon, behind = unit(moon_km), _seen(planet, instants, site)
    radius = np.degrees(np.arcsin(MOON_K * EARTH_KM / np.linalg.norm(moon_km, axis=0)))
    spans = above(instants, (radius - apart_deg(moon, behind)).tolist())
    if not spans:
        return None
    ends = spans[0]
    line, there = _seen("moon", ends, site), _seen(planet, ends, site)
    north = np.asarray(bodies.as_times(ends).M)[2]
    altitudes = bodies.body_altitudes(planet, ends, *site)
    places, angles = offset_arcsec(line, north, there), sky_angle(line, north, there)
    faces = globe.globes("moon", ends, site)
    vanishes, returns = (
        LimbPassage(
            at=ends[k],
            altitude_deg=altitudes[k],
            # the bright edge is the half turn around the point that faces the Sun
            lit=math.cos(math.radians(float(angles[k]) - faces[k].bright_limb_deg)) > 0,
            place=(float(places[0, k]), float(places[1, k])),
        )
        for k in (0, 1)
    )
    size = globe.globes(planet, ends[:1])[0].diameter_arcsec
    return Occultation(planet, vanishes, returns, size)


def occultations(
    start: dt.datetime, end: dt.datetime, site: tuple[float, float]
) -> list[Occultation]:
    """The planets the Moon hides with one of the two passages over the horizon, in time order."""
    found = (
        _behind(m.second, m.at, site) for m in meetings(start, end, _REACH_DEG, moon_only=True)
    )
    return [o for o in found if o and max(o.vanishes.altitude_deg, o.returns.altitude_deg) > 0]
