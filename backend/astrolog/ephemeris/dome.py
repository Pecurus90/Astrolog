"""What the sky dome moves through a night (carta.md, "La cupola"): how the whole sky turns over a
site, and where the Sun, the Moon and the planets stand among the stars."""

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass
from typing import get_args

import numpy as np
from scipy.spatial.transform import Rotation  # pyright: ignore[reportMissingTypeStubs]
from skyfield.api import wgs84

from . import DOME_STEP_MIN, bodies
from .grid import night_grid

# [T] decimals kept: a turn to 0.02", a place to 0.4".
_TURN_DIGITS, _PLACE_DIGITS = 7, 4
# Skyfield's north, east, up as the dome's east, up, south: right-handed, as a rotation must be.
_TO_DOME = np.array([[0, 1, 0], [0, 0, 1], [-1, 0, 0]])

type Turn = tuple[float, float, float, float]
# Right ascensions and declinations, one per instant: degrees on the axes of the J2000 catalogue.
type Track = tuple[list[float], list[float]]


@dataclass(frozen=True, slots=True)
class DomeNight:
    """A night of the dome: instants in UTC, the sky's turn at each, the bodies' tracks."""

    instants: list[dt.datetime]
    turns: list[Turn]
    tracks: dict[bodies.Body, Track]


def _turns(instants: Sequence[dt.datetime], latitude: float, longitude: float) -> list[Turn]:
    """At each instant the unit quaternion x, y, z, w that brings a J2000 direction (x to 0 h,
    y to 6 h, z to the pole) to east, up, south. Aberration, 20", stays out."""
    neu = np.asarray(wgs84.latlon(latitude, longitude).rotation_at(bodies.as_times(instants)))
    quats = Rotation.from_matrix(_TO_DOME @ neu.transpose(2, 0, 1)).as_quat()
    # q and -q are one turn: each takes the sign near the one before, or it goes the long way
    near = np.sign(np.sum(quats[1:] * quats[:-1], axis=1))
    quats[1:] *= np.cumprod(near)[:, None]
    return [tuple(q) for q in np.round(quats, _TURN_DIGITS).tolist()]


def _track(
    body: bodies.Body, instants: Sequence[dt.datetime], latitude: float, longitude: float
) -> Track:
    """The apparent place from the site, so that the sky's turn puts it at its true altitude and
    azimuth."""
    ra, dec, _ = bodies.observed(body, instants, (latitude, longitude)).radec()
    return (
        np.round(np.asarray(ra._degrees), _PLACE_DIGITS).tolist(),
        np.round(np.asarray(dec.degrees), _PLACE_DIGITS).tolist(),
    )


def night(start: dt.datetime, latitude: float, longitude: float, hours: float) -> DomeNight:
    """From `start` for `hours`, both ends included, every `DOME_STEP_MIN` minutes."""
    instants = night_grid(start, hours=hours, step_min=DOME_STEP_MIN)
    return DomeNight(
        instants=instants,
        turns=_turns(instants, latitude, longitude),
        tracks={b: _track(b, instants, latitude, longitude) for b in get_args(bodies.Body)},
    )
