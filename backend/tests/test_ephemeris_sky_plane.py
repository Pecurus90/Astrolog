"""Angles and places on the sky around a direction (sky_plane.py)."""

import math

import numpy as np
import pytest

from astrolog.ephemeris.sky_plane import apart_deg, offset_arcsec, sky_angle, unit


def _towards(ra_deg: float, dec_deg: float) -> np.ndarray:
    """A direction, one column."""
    ra, dec = math.radians(ra_deg), math.radians(dec_deg)
    return np.array([[math.cos(dec) * math.cos(ra)], [math.cos(dec) * math.sin(ra)],
                     [math.sin(dec)]])  # fmt: skip


POLE = np.array([[0.0], [0.0], [1.0]])


@pytest.mark.parametrize(
    ("step", "angle"),
    [((0, 0.01), 0), ((0.01, 0), 90), ((0, -0.01), 180), ((-0.01, 0), 270), ((0.01, 0.01), 45)],
)
def test_an_angle_goes_from_the_north_through_the_east(step, angle):
    """Around a point of the equator, where a step in right ascension is as long as one north."""
    line = _towards(200, 0)
    got = sky_angle(line, POLE, _towards(200 + step[0], step[1]))
    assert got[0] == pytest.approx(angle, abs=0.01)


def test_the_angle_and_the_place_agree_away_from_the_equator():
    line, star = _towards(80, 50), _towards(80.4, 50.1)
    angle = math.radians(sky_angle(line, POLE, star)[0])
    away = apart_deg(line, star)[0] * 3600
    west, south = offset_arcsec(line, POLE, star)[:, 0]
    assert (west, south) == pytest.approx((-away * math.sin(angle), -away * math.cos(angle)))
    # the haversine of the two points
    assert away == pytest.approx(992.26, abs=0.01)


def test_two_opposite_directions_are_half_a_turn_apart():
    """Rounding leaves half this chord a hair over one."""
    line = unit(np.array([[-0.5], [-6.5], [-6.5]]))
    assert np.linalg.norm(line * 2, axis=0)[0] / 2 > 1
    assert apart_deg(line, -line)[0] == pytest.approx(180)
