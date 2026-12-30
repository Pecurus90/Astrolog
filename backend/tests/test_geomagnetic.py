"""The magnetic latitude of a place and the Kp that shows it the aurora (sole.md, "L'aurora")."""

import pytest

from astrolog.ephemeris import geomagnetic


def test_the_pole_is_at_ninety_and_its_opposite_at_minus_ninety():
    lat, lon = geomagnetic.POLE
    assert geomagnetic.latitude(lat, lon) == pytest.approx(90, abs=1e-4)
    assert geomagnetic.latitude(-lat, lon + 180) == pytest.approx(-90, abs=1e-4)


@pytest.mark.parametrize(
    ("place", "magnetic"),
    [
        ((45.5, 11.5), 45.7),  # Vicenza
        ((44.0, -121.0), 49.6),  # Oregon, that NOAA puts at about 50
        ((69.65, 18.96), 67.5),  # Tromso
        ((-42.9, 147.3), -49.5),  # Hobart
    ],
)
def test_the_magnetic_latitude_of_known_places(place, magnetic):
    assert geomagnetic.latitude(*place) == pytest.approx(magnetic, abs=0.05)


@pytest.mark.parametrize(
    ("magnetic", "kp"),
    [
        (39.99, None),
        (0, None),
        (40, 9),  # G5
        (44.99, 9),
        (45, 8),  # G4
        (49.99, 8),
        (50, 7),  # G3
        (55, 6),  # G2, and the oval's edge
        (55.99, 6),
        (56, 5),  # from here on the oval is nearer than the storms' table
        (60, 3),
        (62.1, 2),
        (66, 0),
        (80, 0),
        (-49.5, 8),  # the south as the north
    ],
)
def test_the_kp_that_shows_the_aurora(magnetic, kp):
    assert geomagnetic.kp_for_aurora(magnetic) == kp
