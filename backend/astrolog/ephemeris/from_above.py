"""The Solar system seen from the north of the ecliptic, in scale: where the planets and a body are
at an instant, and the piece of its orbit each is on."""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from ..units import ARCSEC_PER_DEG
from . import bodies, kepler, minor
from .mpc import Orbit

type Vector = NDArray[np.float64]  # x, y, z

# The planets, from the Sun outwards.
PLANETS = ("mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune")
# How many points an orbit is drawn with.
POINTS = 120  # [T] a corner of three degrees, not seen at a card's width
# The frame never closes nearer than the orbit of Mars, nor for an orbit's sake farther than
# Jupiter's: a comet of ten thousand years would leave the planets on one dot.
NEAREST_AU, FARTHEST_AU = 1.9, 5.6  # [P the board's]
# What is left around them.
MARGIN = 1.08  # [P the board's]
# An orbit that goes out of the frame is drawn as far as so many times its half.
BEYOND = 2.0  # [T] past the corners of a card half again as wide as high
# A planet is named when its orbit is at least this part of the frame's half.
NAMED_FROM = 0.17  # [P the board's: forty of its 235 units]
# Minutes in a day.
_MINUTES_A_DAY = 1440  # [U]


@dataclass(frozen=True, slots=True)
class Drawn:
    """A body and its orbit, in halves of the frame from the Sun: x to the equinox, y north."""

    key: str  # a planet's name, or the body's
    x: float
    y: float
    named: bool  # it has room for its name
    path: Sequence[Sequence[float]]  # x, y
    closed: bool  # the whole orbit is there


@dataclass(frozen=True, slots=True)
class FromAbove:
    """The Solar system at an instant around a body."""

    half_au: float  # from the Sun to the frame's edge, up or down
    body: Drawn
    planets: Sequence[Drawn]
    sun_au: float
    earth_au: float
    sky_arcsec_min: float  # how fast it moves on the sky from the Earth's centre


def _flat(v: Vector) -> Vector:
    """From ICRS axes to the ecliptic's."""
    return minor.ECLIPTIC @ v


def conic(r: Vector, v: Vector, reach_au: float) -> tuple[Vector, bool]:
    """The points of the orbit of a body with this place and speed, (n, 3), as far as `reach_au`;
    and whether that is all of it. [C Vallado 2013, Algorithm 9: elements from a state]"""
    dist = float(np.linalg.norm(r))
    h = np.cross(r, v)
    ecc = np.cross(v, h) / kepler.MU_SUN - r / dist
    e = float(np.linalg.norm(ecc))
    p = float(h @ h) / kepler.MU_SUN
    to_perihelion = ecc / e
    ahead = np.cross(h / np.linalg.norm(h), to_perihelion)
    if e < 1 and p / (1 - e) <= reach_au:
        a = p / (1 - e**2)
        at = np.arange(POINTS) * 2 * np.pi / POINTS
        x, y = a * (np.cos(at) - e), a * math.sqrt(1 - e**2) * np.sin(at)
        return np.outer(x, to_perihelion) + np.outer(y, ahead), True
    edge = math.acos((p / reach_au - 1) / e)
    at = np.linspace(-edge, edge, POINTS)
    far = p / (1 + e * np.cos(at))
    return np.outer(far * np.cos(at), to_perihelion) + np.outer(far * np.sin(at), ahead), False


def _aphelion(orbit: Orbit) -> float:
    """The farthest an orbit goes from the Sun; an open one, no end."""
    return orbit.q_au * (1 + orbit.e) / (1 - orbit.e) if orbit.e < 1 else math.inf


def seen(orbit: Orbit, t_jd: float) -> FromAbove:
    """The body of an orbit among the planets at an instant, a TT Julian day inside DE421."""
    r, v = minor.heliocentric(orbit, t_jd)
    around = {p: bodies.heliocentric(p, t_jd) for p in PLANETS}
    earth, earth_v = around["earth"]
    sun_au = float(np.linalg.norm(r))
    half = MARGIN * max(NEAREST_AU, min(_aphelion(orbit), FARTHEST_AU), sun_au)
    from_earth, passing = r - earth, v - earth_v
    earth_au = float(np.linalg.norm(from_earth))
    turn = float(np.linalg.norm(np.cross(from_earth, passing))) / earth_au**2  # radians a day
    inside = [p for p, (place, _) in around.items() if np.abs(_flat(place)[:2]).max() <= half]
    return FromAbove(
        half, _drawn(orbit.designation, r, v, half),
        [_drawn(p, *around[p], half) for p in inside],
        sun_au, earth_au, math.degrees(turn) * ARCSEC_PER_DEG / _MINUTES_A_DAY,
    )  # fmt: skip


def _drawn(key: str, r: Vector, v: Vector, half_au: float) -> Drawn:
    """A body in the frame."""
    path, closed = conic(r, v, BEYOND * half_au)
    x, y, _ = _flat(r) / half_au
    points = np.round((path @ minor.ECLIPTIC.T)[:, :2] / half_au, 4).tolist()
    room = float(np.linalg.norm(r)) / half_au >= NAMED_FROM
    return Drawn(key, float(x), float(y), room, points, closed)
