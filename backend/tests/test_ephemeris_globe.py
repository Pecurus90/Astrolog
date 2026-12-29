"""How the nine bodies show their face, against JPL Horizons (observer tables, quantities 10, 13,
14, 15, 17, 20, 23; read on 29/12/2026) and the worked examples of Meeus."""

import datetime as dt
import math
from dataclasses import astuple

import numpy as np
import pytest
from skyfield.framelib import ecliptic_frame

from astrolog.ephemeris import bodies, globe

# body, instant UTC, lit %, diameter ", centre longitude and latitude, Sun's longitude and
# latitude, axis position angle, distance au, elongation (+ evening, - morning)
HORIZONS = [
    ("sun", "2026-03-03T00", 100.0, 1935.501, 215.8458, -7.2372, None, None, 338.016, 0.991197, 0),
    ("sun", "2026-10-01T00", 100.0, 1915.922, 294.3603, 6.7343, None, None, 25.9392, 1.001326, 0),
    ("sun", "2028-01-15T18", 100.0, 1950.407, 189.7317, -4.5544, None, None, 355.2281, 0.983622, 0),
    ("moon", "2026-06-20T06", 32.8257, 1893.306, 7.4427, 0.7826, 117.5601, 1.3703, 20.4428,
     0.00253052, 69.7747),
    ("moon", "2026-10-01T00", 77.8852, 1939.459, 358.8046, -6.6603, 302.8306, -0.9844, 348.6238,
     0.00247030, -123.7767),
    ("moon", "2028-01-15T18", 82.2259, 1969.604, 3.8102, 4.6146, 314.1170, -0.1869, 21.4928,
     0.00243250, -130.0176),
    ("mercury", "2026-06-20T06", 30.0869, 8.977842, 346.5759, 6.1847, 232.9624, -0.0104, 6.5232,
     0.749621, 23.9405),
    ("mercury", "2027-02-19T12", 1.0142, 10.51219, 189.6083, -10.6648, 5.0111, 0.0279, 338.5889,
     0.640208, -4.1038),
    ("venus", "2026-10-01T00", 15.0554, 48.00205, 307.5345, 8.2851, 83.0069, 2.3765, 19.6777,
     0.347660, 31.2793),
    ("venus", "2027-02-19T12", 69.8919, 16.35339, 227.1562, -1.1257, 160.5903, -0.7387, 353.4676,
     1.020485, -42.1649),
    ("mars", "2026-06-20T06", 95.6368, 4.382531, 43.6821, -12.4894, 67.3575, -20.7973, 322.0425,
     2.136961, -35.0988),
    ("mars", "2027-02-19T12", 99.9465, 13.81419, 339.0291, 20.3955, 339.6931, 22.9963, 10.5943,
     0.677948, -175.5301),
    ("jupiter", "2026-03-03T00", 99.3624, 42.57459, 163.5819, 1.6298, 154.4217, 1.4068, 7.8344,
     4.630594, 122.7829),
    ("jupiter", "2028-01-15T18", 99.3502, 40.24185, 239.0270, -2.3590, 248.2665, -1.8156, 25.5277,
     4.899020, -117.604),
    ("saturn", "2026-10-01T00", 99.9982, 19.70007, 270.5633, -9.2738, 271.0509, -9.3741, 3.2058,
     8.436234, -175.3817),
    ("saturn", "2028-01-15T18", 99.7206, 17.85846, 69.5319, -14.6329, 63.8186, -17.5125, 2.3271,
     9.306201, 86.39),
    ("uranus", "2026-10-01T00", 99.9526, 3.731637, 31.0823, 76.0568, 26.5611, 73.9634, 291.3893,
     18.887488, -122.3128),
    ("uranus", "2027-02-19T12", 99.9352, 3.6385, 17.4496, 72.8355, 22.1858, 75.3207, 283.8384,
     19.370963, 91.1298),
    ("neptune", "2026-10-01T00", 99.9998, 2.36452, 64.2130, -19.5571, 64.0311, -19.5435, 316.2593,
     28.880692, 174.8252),
    ("neptune", "2028-01-15T18", 99.9764, 2.260811, 101.5135, -19.1173, 99.7895, -18.4517, 315.8672,
     30.205515, 69.0354),
]  # fmt: skip


def _at(text: str) -> dt.datetime:
    return dt.datetime.fromisoformat(text + ":00").replace(tzinfo=dt.UTC)


def _apart(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


def _graphic(body: globe.bodies.Body, centric: float) -> float:
    """Horizons gives planetodetic latitudes: on a flattened globe they are not the centric."""
    ratio = 1 - globe.FLATTENING[body]
    return math.degrees(math.atan(math.tan(math.radians(centric)) / ratio**2))


@pytest.mark.parametrize("row", HORIZONS, ids=lambda r: f"{r[0]}-{r[1]}")
def test_each_body_shows_the_face_horizons_says(row):
    body, when, lit, diameter, lon, lat, sun_lon, sun_lat, axis, distance, elongation = row
    g = globe.globes(body, [_at(when)])[0]
    # the Moon's IAU 2009 series is an approximation of its true libration: 0.05 degrees
    tolerance = 0.05 if body == "moon" else 0.02
    assert g.distance_au == pytest.approx(distance, rel=2e-6)
    assert g.diameter_arcsec == pytest.approx(diameter, rel=1e-4)
    assert g.lit_fraction * 100 == pytest.approx(lit, abs=0.02)
    assert _apart(g.meridian_deg, lon) < tolerance
    assert _graphic(body, g.latitude_deg) == pytest.approx(lat, abs=tolerance)
    assert _apart(g.axis_deg, axis) < tolerance
    if sun_lon is not None:
        assert _apart(g.sun_meridian_deg, sun_lon) < tolerance
        assert _graphic(body, g.sun_latitude_deg) == pytest.approx(sun_lat, abs=tolerance)
        # Horizons counts the angle, ours is signed; near 180 the two skies' sides may swap
        assert abs(g.elongation_deg) == pytest.approx(abs(elongation), abs=0.02)
        assert np.sign(g.elongation_deg) == np.sign(elongation)
    else:
        assert g.elongation_deg == 0


def test_the_moon_from_a_site_is_not_the_moon_from_the_centre_of_the_earth():
    """Greenwich, Horizons `000@399`: the parallax moves the libration by half a degree and more,
    and the disc is larger than from the Earth's centre."""
    g = globe.globes("moon", [_at("2026-10-01T00")], (51.4773207, 0.0))[0]
    assert g.diameter_arcsec == pytest.approx(1962.801, abs=0.3)
    assert _apart(g.meridian_deg, 359.178871) < 0.05
    assert g.latitude_deg == pytest.approx(-6.045959, abs=0.05)
    assert _apart(g.axis_deg, 348.8160) < 0.05


@pytest.mark.parametrize(
    ("body", "when", "expected"),
    [
        # Position angle of the bright limb, Horizons quantity 16 (SN.ang)
        ("moon", "2026-10-01T00", 75.32),
        ("moon", "2026-06-20T06", 292.19),
        ("venus", "2026-10-01T00", 301.27),
        ("mars", "2026-06-20T06", 75.09),
    ],
)
def test_the_bright_limb_faces_the_sun(body, when, expected):
    assert _apart(globe.globes(body, [_at(when)])[0].bright_limb_deg, expected) < 0.05


def test_jupiter_second_system_is_the_one_of_meeus():
    """Chapter 43, 1992 December 16, 0h UT: 72.79 as github.com/soniakeys/meeus computes it. Meeus
    adds the phase, ours is the middle of the whole disc: before opposition, that much less."""
    instant = dt.datetime(1992, 12, 16, tzinfo=dt.UTC)
    phase = math.degrees(1 - globe.globes("jupiter", [instant])[0].lit_fraction)
    assert globe.jupiter_second_system([instant])[0] + phase == pytest.approx(72.79, abs=0.15)


@pytest.mark.parametrize(
    ("body", "when", "meridian", "latitude", "axis"),
    [
        # Meeus, 2nd ed., 53.a: optical and physical libration, 1992 April 12, 0h TD
        ("moon", dt.datetime(1992, 4, 12, tzinfo=dt.UTC), 358.79, 4.17, 15.08),
        # Meeus, 2nd ed., 29.a: 1992 October 13, 0h UT
        ("sun", dt.datetime(1992, 10, 13, tzinfo=dt.UTC), 238.63, 5.99, 26.27),
        # Meeus, 2nd ed., 42.a: 1992 November 9, 0h UT
        ("mars", dt.datetime(1992, 11, 9, tzinfo=dt.UTC), 111.55, 12.44, 347.64),
    ],
)
def test_the_worked_examples_of_meeus(body, when, meridian, latitude, axis):
    g = globe.globes(body, [when])[0]
    assert _apart(g.meridian_deg, meridian) < 0.15
    assert _graphic(body, g.latitude_deg) == pytest.approx(latitude, abs=0.15)
    assert _apart(g.axis_deg, axis) < 0.15


def test_the_red_spot_drifts_from_the_day_it_was_measured():
    spot = globe.RedSpot(longitude_deg=91, on=dt.date(2026, 6, 1), drift_deg_month=1.75)
    assert spot.at(dt.datetime(2026, 6, 1, tzinfo=dt.UTC)) == pytest.approx(91)
    year = spot.at(dt.datetime(2027, 6, 1, tzinfo=dt.UTC))
    assert year == pytest.approx(91 + 12 * 1.75, abs=0.05)


def test_the_red_spot_crosses_the_meridian_when_the_second_system_reaches_it():
    spot = globe.RedSpot(longitude_deg=91, on=dt.date(2026, 6, 1), drift_deg_month=1.75)
    start = dt.datetime(2027, 2, 11, 12, tzinfo=dt.UTC)
    passages = globe.red_spot_passages(spot, start, start + dt.timedelta(hours=24))
    assert 2 <= len(passages) <= 3
    for p in passages:
        assert start <= p <= start + dt.timedelta(hours=24)
        assert _apart(globe.jupiter_second_system([p])[0], spot.at(p)) < 0.05
    gaps = [b - a for a, b in zip(passages, passages[1:], strict=False)]
    assert all(dt.timedelta(hours=9, minutes=50) < g < dt.timedelta(hours=10) for g in gaps)


@pytest.mark.parametrize(
    ("body", "after", "kind", "day", "elongation"),
    [
        # Horizons: the elongation is largest on these days
        ("mars", "2026-12-29T00", "opposition", dt.date(2027, 2, 19), None),
        ("jupiter", "2026-12-29T00", "opposition", dt.date(2027, 2, 11), None),
        ("saturn", "2026-12-29T00", "opposition", dt.date(2027, 10, 18), None),
        ("venus", "2026-12-29T00", "elongation", dt.date(2027, 1, 3), -47.0),
    ],
)
def test_the_next_best_season_of_a_planet(body, after, kind, day, elongation):
    event = globe.next_event(body, _at(after))
    assert event is not None
    assert event.kind == kind
    assert abs((event.at.date() - day).days) <= 1
    if elongation is not None:
        assert event.elongation_deg == pytest.approx(elongation, abs=0.2)


@pytest.mark.parametrize("body", ["mercury", "venus"])
def test_a_greatest_elongation_hours_away_is_still_the_next(body):
    """The top is found among daily samples: one before the first would be lost."""
    top = globe.next_event(body, _at("2026-12-29T00"))
    assert top is not None
    for hours in (18, 11, 6, 1):
        event = globe.next_event(body, top.at - dt.timedelta(hours=hours))
        assert event is not None
        assert abs(event.at - top.at) < dt.timedelta(minutes=30)
    after = globe.next_event(body, top.at + dt.timedelta(hours=1))
    assert after is not None
    assert after.at - top.at > dt.timedelta(days=20)


def test_every_passage_of_the_red_spot_is_found_wherever_the_search_starts():
    """Ventisette ore da ogni ora del giorno: nessun passaggio perso agli estremi, ne' doppio."""
    spot = globe.RedSpot(longitude_deg=91, on=dt.date(2026, 6, 1), drift_deg_month=1.75)
    turn = dt.timedelta(hours=9, minutes=56)
    for hour in range(24):
        start = dt.datetime(2027, 2, 11, tzinfo=dt.UTC) + dt.timedelta(hours=hour)
        end = start + dt.timedelta(hours=27)
        found = globe.red_spot_passages(spot, start, end)
        assert found[0] - start < turn and end - found[-1] < turn
        assert len(found) in (2, 3)
        assert all(
            abs(b - a - turn) < dt.timedelta(minutes=2)
            for a, b in zip(found, found[1:], strict=False)
        )


def test_the_moon_and_the_sun_have_no_opposition_to_wait_for():
    assert globe.next_event("moon", _at("2026-12-29T00")) is None
    assert globe.next_event("sun", _at("2026-12-29T00")) is None


@pytest.mark.parametrize("body", ["mars", "jupiter", "saturn", "uranus", "neptune"])
def test_an_opposition_is_the_instant_the_longitudes_are_half_a_turn_apart(body):
    event = globe.next_event(body, _at("2026-12-29T00"))
    assert event is not None
    ahead, apart = globe._elongations(body, [event.at])
    assert abs(ahead[0]) == pytest.approx(180, abs=0.01)
    # the sample of the day before: at most a degree of the Sun's motion away
    assert event.elongation_deg == pytest.approx(apart[0], abs=1.2)


def test_past_the_ephemeris_there_is_no_next_season():
    """DE421 ends in October 2053: two years before, the search would run off it."""
    assert globe.next_event("jupiter", _at("2052-06-01T00")) is None


def test_many_instants_answer_as_one_by_one():
    instants = [_at("2026-10-01T00"), _at("2027-02-19T12"), _at("2028-01-15T18")]
    for body in ("moon", "mars", "sun"):
        together = np.array([astuple(g) for g in globe.globes(body, instants)])
        alone = np.array([astuple(globe.globes(body, [t])[0]) for t in instants])
        assert together == pytest.approx(alone)


def test_the_site_moves_the_elongation_and_not_the_sun_over_the_moon():
    """Horizons `000@399`: from Greenwich the Moon is 123.4391 degrees from the Sun."""
    site, instant = (51.4773207, 0.0), _at("2026-10-01T00")
    here = globe.globes("moon", [instant], site)[0]
    centre = globe.globes("moon", [instant])[0]
    assert here.elongation_deg == pytest.approx(-123.4391, abs=0.02)
    assert here.sun_meridian_deg == pytest.approx(centre.sun_meridian_deg, abs=1e-4)
    seen = bodies.observed("moon", [instant], site)
    sun = bodies.observed("sun", [instant], site)
    assert -here.elongation_deg == pytest.approx(seen.separation_from(sun).degrees[0], abs=1e-7)
    ahead, _ = globe._elongations("moon", [instant], site)
    lon = [b.frame_latlon(ecliptic_frame)[1].degrees[0] for b in (seen, sun)]
    assert ahead[0] == pytest.approx((lon[0] - lon[1] + 180) % 360 - 180, abs=1e-7)
    jupiter = globe.jupiter_second_system
    assert 0 < abs(jupiter([instant], site)[0] - jupiter([instant])[0]) < 0.01


def test_an_angle_is_signed_from_minus_to_plus_half_a_turn():
    angles = np.array([0, 10, -10, 180, 190, -190, 350, 725])
    assert globe._signed(angles).tolist() == [0, 10, -10, 180, -170, 170, -10, 5]


def test_the_distance_is_told_in_kilometres_too():
    g = globe.globes("moon", [_at("2026-10-01T00")])[0]
    assert g.distance_km() == pytest.approx(0.00247030450157 * 149597870.7, rel=1e-5)


def test_no_instants_no_globes():
    assert globe.globes("mars", []) == []
