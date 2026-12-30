"""A satellite before the Sun and the Moon (eventi.md), against a transit that was photographed: the
ISS over the Sun and Venus from Stupava on 8 June 2004 (T. Fly, SeeSat-L June 2004, 0287; ESA)."""

import datetime as dt
import itertools
import math
import types

import numpy as np
import pytest

from astrolog.ephemeris import bodies, satellites
from astrolog.ephemeris.satellites import Satellite
from astrolog.ephemeris.sky_plane import apart_deg, offset_arcsec

# The orbit of that morning, NORAD's (celestrak.org/NORAD/archives, zarya.zip), as an OMM.
OMM = {
    "OBJECT_NAME": "ISS (ZARYA)", "OBJECT_ID": "1998-067A", "EPOCH": "2004-06-08T08:19:43.999872",
    "MEAN_MOTION": "15.68812729", "ECCENTRICITY": ".00055", "INCLINATION": "51.6332",
    "RA_OF_ASC_NODE": "10.8038", "ARG_OF_PERICENTER": "206.3688", "MEAN_ANOMALY": "151.6668",
    "EPHEMERIS_TYPE": "0", "CLASSIFICATION_TYPE": "U", "NORAD_CAT_ID": "25544",
    "ELEMENT_SET_NO": "948", "REV_AT_EPOCH": "31692", "BSTAR": ".13154E-3",
    "MEAN_MOTION_DOT": ".1483E-3", "MEAN_MOTION_DDOT": "0",
}  # fmt: skip
# The one of 29 December 2026, as CelesTrak gave it.
OMM_2026 = OMM | {
    "EPOCH": "2026-12-29T10:36:28.315296", "MEAN_MOTION": "15.50043346", "ECCENTRICITY": ".0006433",
    "INCLINATION": "51.6327", "RA_OF_ASC_NODE": "53.6515", "ARG_OF_PERICENTER": "180.3438",
    "MEAN_ANOMALY": "179.7547", "ELEMENT_SET_NO": "999", "REV_AT_EPOCH": "60202",
    "BSTAR": ".10797E-3", "MEAN_MOTION_DOT": ".5721E-4",
}  # fmt: skip
TIANGONG_2026 = OMM | {
    "NORAD_CAT_ID": "48274", "EPOCH": "2026-12-29T01:26:55.416768", "MEAN_MOTION": "15.59512228",
    "ECCENTRICITY": ".00062069", "INCLINATION": "41.4677", "RA_OF_ASC_NODE": "217.7273",
    "ARG_OF_PERICENTER": "163.4251", "MEAN_ANOMALY": "196.6791", "ELEMENT_SET_NO": "999",
    "REV_AT_EPOCH": "32360", "BSTAR": ".12295199E-3", "MEAN_MOTION_DOT": ".972E-4",
}  # fmt: skip
STUPAVA = (48.2579, 17.0272, 208.0)
MORNING = dt.datetime(2004, 6, 8, 9, tzinfo=dt.UTC)


def _found(where=STUPAVA, within_km=80.0, hours=2.0):
    """The transits of that morning from a place."""
    span = (MORNING, MORNING + dt.timedelta(hours=hours))
    return satellites.transits(Satellite.ISS, OMM, where, span, within_km)


def _seconds(t: satellites.Transit) -> float:
    """How long it is on the disc."""
    assert t.enters is not None
    assert t.leaves is not None
    return (t.leaves - t.enters).total_seconds()


def _moved(north_km: float, east_km: float):
    """Stupava, some kilometres away."""
    lat, lon, height = STUPAVA
    turn = 111.32 * math.cos(math.radians(lat))
    return lat + north_km / 111.2, lon + east_km / turn, height


def test_the_transit_photographed_in_2004_is_found_to_the_tenth_of_a_second():
    (t,) = _found()
    assert t.disc == "sun"
    # ESO's caption says 10:09:18 UT
    seen = dt.datetime(2004, 6, 8, 10, 9, 18, tzinfo=dt.UTC)
    assert abs((t.at - seen).total_seconds()) < 0.3
    assert _seconds(t) == pytest.approx(0.406, abs=0.01)
    assert t.altitude_deg == pytest.approx(63.2, abs=0.2)
    assert t.range_km == pytest.approx(411.6, abs=0.5)
    assert math.hypot(*t.nearest) == pytest.approx(9.43 * 60, abs=3)


def test_the_iss_passed_over_venus_that_day():
    """Venus was on the Sun too: her disc, 58 arcsec wide, was crossed."""
    (t,) = _found()
    assert t.enters is not None
    instants = [t.enters + dt.timedelta(seconds=0.005 * i) for i in range(82)]
    sun, venus = (
        np.asarray(bodies.observed(b, instants, STUPAVA[:2]).position.au) for b in ("sun", "venus")
    )
    sun, venus = sun / np.linalg.norm(sun, axis=0), venus / np.linalg.norm(venus, axis=0)
    north = np.asarray(bodies.as_times(instants).M)[2]
    planet = offset_arcsec(sun, north, venus)
    way = np.array([(i - t.at).total_seconds() for i in instants])
    speed = 2 * 945 / t.longest_s
    track = np.array(t.nearest)[:, None] + np.array(t.heading)[:, None] * way * speed
    assert np.linalg.norm(track - planet, axis=0).min() < 29


def test_the_time_to_cross_the_whole_disc_is_the_one_of_the_line():
    (t,) = _found()
    line = _moved(
        t.line_km * math.cos(math.radians(t.line_bearing_deg)),
        t.line_km * math.sin(math.radians(t.line_bearing_deg)),
    )
    (on_line,) = _found(line)
    assert on_line.line_km < 0.05
    assert math.hypot(*on_line.nearest) < 20
    crossing = _seconds(on_line)
    assert crossing == pytest.approx(on_line.longest_s, abs=0.01)
    assert t.longest_s == pytest.approx(crossing, abs=0.01)


@pytest.mark.parametrize(("share", "inside"), [(0.45, True), (0.55, False)])
def test_the_strip_is_where_the_disc_is_touched(share, inside):
    """From the line, sideways: under half the strip the disc is crossed, over it is missed."""
    (t,) = _found()
    away = t.strip_km * share
    bearing = math.radians(t.line_bearing_deg)
    # past the line, on its other side
    far = t.line_km + away
    (seen,) = _found(_moved(far * math.cos(bearing), far * math.sin(bearing)))
    assert (seen.enters is not None) is inside
    assert (seen.leaves is not None) is inside
    assert seen.line_km == pytest.approx(away, abs=0.05)
    turned = (seen.line_bearing_deg - t.line_bearing_deg) % 360
    assert turned == pytest.approx(180, abs=2)


def _km(a, b):
    """East and north kilometres from a place to another, near Stupava."""
    turn = 111.32 * math.cos(math.radians(STUPAVA[0]))
    return (b[1] - a[1]) * turn, (b[0] - a[0]) * 111.2


def test_the_strip_on_the_map_is_the_one_measured():
    (t,) = _found()
    assert 50 <= len(t.track) <= 61
    # the line passes where it was measured to pass, and its edges are half the strip away
    away = min(
        abs(ax * by - ay * bx) / math.hypot(bx - ax, by - ay)
        for (ax, ay), (bx, by) in (
            (_km(STUPAVA, p.line), _km(STUPAVA, q.line)) for p, q in itertools.pairwise(t.track)
        )
        if min(math.hypot(ax, ay), math.hypot(bx, by)) < 30
    )
    assert away == pytest.approx(t.line_km, abs=0.2)  # the lines of the map are straight
    middle = min(t.track, key=lambda p: math.hypot(*_km(STUPAVA, p.line)))
    for edge in (middle.left, middle.right):
        assert math.hypot(*_km(middle.line, edge)) == pytest.approx(t.strip_km / 2, rel=0.01)
    # both ends as far as the map draws it
    for end in (t.track[0], t.track[-1]):
        assert 380 < math.hypot(*_km(STUPAVA, end.line)) < 410


def test_who_stands_on_the_map_s_line_sees_it_through_the_middle_and_on_an_edge_grazing():
    """In the middle of the map as at its ends, 400 km from the site."""
    (t,) = _found()
    for p in (t.track[0], t.track[len(t.track) // 2], t.track[-1]):
        (on_line,) = _found((*p.line, STUPAVA[2]))
        assert on_line.line_km < 0.05
        for edge in (p.left, p.right):
            (on_edge,) = _found((*edge, STUPAVA[2]))
            assert math.hypot(*on_edge.nearest) == pytest.approx(945, rel=0.01)


@pytest.mark.parametrize(("half_km", "drawn"), [(399.0, True), (401.0, False)])
def test_a_strip_wider_than_the_map_is_not_drawn(monkeypatch, half_km, drawn):
    """The disc on the horizon there: its cone runs along the ground."""
    monkeypatch.setattr(satellites, "_to_the_edge", lambda seen, i: np.array([half_km, 0.0]))
    (t,) = _found()
    assert bool(t.track) is drawn


def test_with_the_sun_low_the_edges_of_the_map_graze_it_too():
    """10 January 2027, the Sun at 15 degrees: the ground leans to it, and so do the edges."""
    start = dt.datetime(2027, 1, 10, 8, tzinfo=dt.UTC)
    span = (start, start + dt.timedelta(hours=2))

    def seen_from(place):
        where = (*place, 100.0)
        (t,) = satellites.transits(Satellite.TIANGONG, TIANGONG_2026, where, span, 80.0)
        return t

    t = seen_from((45.5, 11.5))
    for p in (t.track[0], t.track[-1]):
        for edge in (p.left, p.right):
            assert math.hypot(*seen_from(edge).nearest) == pytest.approx(
                975, rel=0.03
            )  # 300 m of 11 km


class _Line:
    """A line that goes east at an even speed, right over the site at the middle instant."""

    def __init__(self, km_s):
        self.km_s = km_s

    def seen(self, disc, instants):
        middle = instants[0] + dt.timedelta(seconds=80)
        x = [self.km_s * round((t - middle).total_seconds(), 1) for t in instants]
        return types.SimpleNamespace(ground=np.array([x, np.zeros(len(x)), np.zeros(len(x))]))

    def ground_place(self, there):
        assert there[2] == 0
        return round(float(there[0]), 6), float(there[1])


def _drawn(monkeypatch, km_s, half_km=lambda i: 5.0):
    monkeypatch.setattr(satellites, "_to_the_edge", lambda seen, i: np.array([0.0, half_km(i)]))
    return satellites._track(_Line(km_s), "sun", MORNING)


def test_the_map_draws_the_line_from_where_it_comes_near_to_where_it_goes(monkeypatch):
    track = _drawn(monkeypatch, 10)
    assert len(track) == 61
    assert (track[0].line, track[-1].line) == ((-400, 0), (400, 0))
    assert {(p.left[1], p.right[1]) for p in track} == {(5, -5)}


def test_a_slow_line_is_drawn_as_long_as_it_is_followed(monkeypatch):
    # one sample less at each end: the way there needs a neighbour on both sides
    track = _drawn(monkeypatch, 1)
    assert (track[0].line[0], track[-1].line[0]) == (-79.8, 79.8)


def test_only_where_the_strip_is_too_wide_it_is_not_drawn(monkeypatch):
    assert len(_drawn(monkeypatch, 10, lambda i: 400.0)) == 61
    track = _drawn(monkeypatch, 10, lambda i: 401.0 if i < 400 else 5.0)
    assert (track[0].line[0], track[-1].line[0]) == (0, 400)


def test_the_left_of_the_strip_is_the_left_of_the_way():
    (t,) = _found()
    p, q = t.track[10], t.track[11]
    (wx, wy), (lx, ly) = _km(p.line, q.line), _km(p.line, p.left)
    assert wx * ly - wy * lx > 0


def test_how_far_the_line_is_decides_what_is_told():
    (t,) = _found()
    assert _found(within_km=t.line_km - 0.1) == []
    assert len(_found(within_km=t.line_km + 0.1)) == 1


def test_a_station_under_the_horizon_of_the_sun_is_no_transit():
    """The night after: the ISS passes, the Sun is under the ground."""
    night = dt.datetime(2004, 6, 8, 21, tzinfo=dt.UTC)
    span = (night, night + dt.timedelta(hours=5))
    found = satellites.transits(Satellite.ISS, OMM, STUPAVA, span, 5000)
    assert all(t.disc == "moon" and t.altitude_deg > 0 for t in found)


def test_a_station_on_the_other_side_of_the_sky_is_no_transit():
    """Cagliari, 9 January 2027: the Moon sets in the west while the ISS rises, 44 degrees away at
    the least; the line through both comes to the ground from under it."""
    evening = dt.datetime(2027, 1, 9, 17, tzinfo=dt.UTC)
    span = (evening, evening + dt.timedelta(hours=1))
    assert satellites.transits(Satellite.ISS, OMM_2026, (39.2, 9.1, 10), span, 80) == []


@pytest.mark.parametrize(("satellite", "omm", "where", "evening", "strip_km"), [
    (Satellite.ISS, OMM_2026, (48.2, 16.4, 170), dt.datetime(2027, 1, 11, 18, 30), 22.2),
    (Satellite.TIANGONG, TIANGONG_2026, (-17.7, 178, 10), dt.datetime(2027, 1, 8, 6, 30), 97.4),
])  # fmt: skip
def test_a_disc_on_the_horizon_still_has_a_strip(satellite, omm, where, evening, strip_km):
    """The Moon setting in Vienna, the Sun in Fiji: a moment later the line misses the Earth. The
    disc is missed too, so the site is outside the strip."""
    start = evening.replace(tzinfo=dt.UTC)
    (t,) = satellites.transits(satellite, omm, where, (start, start + dt.timedelta(hours=1)), 80)
    assert 0 < t.altitude_deg < 0.1
    assert t.strip_km == pytest.approx(strip_km, abs=0.5)
    assert t.enters is None
    assert t.line_km > t.strip_km / 2
    # on the map the strip ends where the disc sets, and is never wider than what is drawn
    assert 1 < len(t.track) < 61
    turn = 111.32 * math.cos(math.radians(where[0]))
    for p in t.track:
        east = (p.left[1] - p.right[1] + 180) % 360 - 180  # across the 180th meridian as well
        assert math.hypot(east * turn, (p.left[0] - p.right[0]) * 111.2) <= 2 * 405


def test_a_place_in_the_picture_goes_west_and_south():
    line = np.array([[1.0], [0.0], [0.0]])
    north = np.array([[0.0], [0.0], [1.0]])
    step = math.radians(1 / 3600)
    east_and_north = np.array([[1.0], [step], [step]])
    east_and_north /= np.linalg.norm(east_and_north)
    assert offset_arcsec(line, north, east_and_north)[:, 0] == pytest.approx([-1, -1], abs=1e-6)
    assert offset_arcsec(line, north, line)[:, 0] == pytest.approx([0, 0])


def test_the_distance_keeps_its_length_far_from_the_middle():
    line = np.array([[1.0], [0.0], [0.0]])
    north = np.array([[0.0], [0.0], [1.0]])
    far = np.array([[math.cos(1.0)], [math.sin(1.0)], [0.0]])
    assert apart_deg(line, far)[0] == pytest.approx(math.degrees(1.0))
    assert offset_arcsec(line, north, far)[0, 0] == pytest.approx(-math.degrees(1.0) * 3600)


def test_the_size_is_the_longest_side_at_its_distance():
    (t,) = _found()
    assert t.size_arcsec == pytest.approx(109 / 411_550 * 206_265, abs=0.05)


def test_a_pass_is_the_stretch_over_the_horizon_and_a_step_more_each_side():
    watch = satellites._Watch(bodies.satellite(OMM), STUPAVA[:2], STUPAVA[2])
    passes = list(satellites._passes(watch, MORNING, MORNING + dt.timedelta(hours=8)))
    assert len(passes) >= 3
    second, step = dt.timedelta(seconds=1), dt.timedelta(seconds=30)
    for p in passes:
        assert p[1] - p[0] == second
        assert len(p) % 30 == 0
        ends = [p[0], p[0] + step, p[-1] + second - step, p[-1] + second]
        assert (watch.altitude(ends) > 0).tolist() == [False, True, True, False]


@pytest.mark.parametrize("late", [-10, 10])
def test_a_nearest_instant_at_the_end_of_the_look_is_its_last_with_a_neighbour(late):
    """Where a satellite sets still drawing near, the nearest instant is the last looked at."""
    (t,) = _found()
    assert t.satellite == Satellite.ISS
    watch = satellites._Watch(bodies.satellite(OMM), STUPAVA[:2], STUPAVA[2])
    around = t.at + dt.timedelta(seconds=late)
    far = satellites._transit(watch, Satellite.ISS, "sun", around, around)
    edge = around - dt.timedelta(seconds=math.copysign(5.99, late))
    assert far.at == edge
    ground = watch.seen("sun", [edge]).ground
    assert far.line_km == pytest.approx(np.linalg.norm(ground), abs=0.001)


def _that_day(where, start: str, within_km: float):
    """What the ISS crosses in the half hour after an instant, with the orbit of December 2026."""
    first = dt.datetime.fromisoformat(start + "+00:00")
    span = (first, first + dt.timedelta(minutes=30))
    return satellites.transits(Satellite.ISS, OMM_2026, where, span, within_km)


def test_one_pass_may_cross_both_and_they_come_in_time_order():
    found = _that_day((0, 30, 0), "2027-01-02T04:55:00", 1000)
    assert [t.disc for t in found] == ["moon", "sun"]


def test_a_sun_too_far_does_not_hide_the_moon_of_the_same_pass():
    where, start = (-30, -60, 0), "2027-01-01T13:35:00"
    assert {t.disc for t in _that_day(where, start, 1000)} == {"sun", "moon"}
    assert [t.disc for t in _that_day(where, start, 80)] == ["moon"]


@pytest.mark.parametrize(("east_km", "near"), [
    ([300, 200, 100, 200], True),  # a sample is
    ([300, 120, -120, -300], True),  # between two
    ([260, 220, 180, 170, 300], True),  # or after the last near one
    ([600, 500, 400, 300, 220], False),
    ([math.nan, 250, 280], True),  # it met the ground in that second
    ([280, 250, math.nan], True),  # or left it
    ([math.nan, math.nan, math.nan], False),
])  # fmt: skip
def test_a_line_that_may_come_near_between_two_seconds_is_measured(east_km, near):
    east = np.array(east_km, dtype=float)
    assert satellites._may_come_within(np.stack([east, east * 0, east * 0]), 100) is near


def test_a_disc_that_rises_during_the_pass_is_looked_at():
    (t,) = _that_day((-15, -100, 0), "2027-01-07T11:55:00", 80)
    assert t.disc == "moon"
    assert 0 < t.altitude_deg < 0.5
