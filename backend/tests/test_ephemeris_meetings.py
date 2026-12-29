"""Bodies that come close (eventi.md) against the IMCCE (OPALE, least elongations and occultations,
read on 29/12/2026) and the BAA's table of the Saturn of 4 January 2025, made with Occult."""

import datetime as dt
import math

import numpy as np
import pytest

from astrolog.ephemeris import bodies, globe, meetings

UTC = dt.UTC
# two bodies, instant, degrees apart, from the Earth's centre
IMCCE = [
    ("venus", "jupiter", "2025-08-12T06:39:11", 0.86051),
    ("venus", "jupiter", "2026-06-09T19:48:14", 1.60802),
    ("mercury", "venus", "2027-08-11T06:26:18", 0.50997),
    ("moon", "venus", "2026-11-07T10:42:51", 0.95123),
    ("moon", "jupiter", "2026-10-06T10:23:39", 0.15813),
    ("moon", "jupiter", "2027-03-19T09:25:58", 0.86847),
]
SATURN = (dt.datetime(2025, 1, 3, tzinfo=UTC), dt.datetime(2025, 1, 5, tzinfo=UTC))
VENUS = (dt.datetime(2025, 9, 18, tzinfo=UTC), dt.datetime(2025, 9, 21, tzinfo=UTC))
LONDON, PARIS, HILLS = (51.5, -0.1167), (48.8364, 2.3364), (45.5, 11.5)
# From the first to the last contact of the planet's disc at each limb: its middle falls between.
OPALE = [
    (SATURN, "saturn", LONDON, ("17:20:56", "17:21:32"), ("18:30:08", "18:30:43")),
    (SATURN, "saturn", HILLS, ("17:36:50", "17:37:32"), ("18:34:34", "18:35:14")),
    (VENUS, "venus", PARIS, ("12:02:28", "12:02:59"), ("13:20:21", "13:20:49")),
    (VENUS, "venus", HILLS, ("12:18:12", "12:18:41"), ("13:33:07", "13:33:33")),
]


def _at(text: str) -> dt.datetime:
    """An instant in UTC."""
    return dt.datetime.fromisoformat(text + "+00:00")


@pytest.mark.parametrize(("first", "second", "at", "apart"), IMCCE)
def test_two_bodies_are_nearest_when_the_imcce_says(first, second, at, apart):
    said = _at(at)
    around = (said - dt.timedelta(days=3), said + dt.timedelta(days=2.3))
    (m,) = (m for m in meetings.meetings(*around, 2) if (m.first, m.second) == (first, second))
    # two planets drift apart by seconds of arc in an hour: the instant is softer than the distance
    assert abs((m.at - said).total_seconds()) < (3 if first == "moon" else 90)
    assert m.apart_deg == pytest.approx(apart, abs=0.0002)


def test_only_nearer_than_the_limit_and_in_order():
    span = (dt.datetime(2026, 9, 1, tzinfo=UTC), dt.datetime(2026, 12, 1, tzinfo=UTC))
    wide, narrow = meetings.meetings(*span, 2), meetings.meetings(*span, 1)
    assert [m.at for m in wide] == sorted(m.at for m in wide)
    assert narrow == [m for m in wide if m.apart_deg <= 1]
    assert 0 < len(narrow) < len(wide)
    assert all(span[0] <= m.at <= span[1] for m in wide)
    planets = [m for m in meetings.meetings(*span, 2, moon_only=True) if m.first != "moon"]
    assert planets == []


@pytest.mark.parametrize(("span", "planet", "site", "vanishes", "returns"), OPALE)
def test_a_planet_vanishes_and_returns_between_its_contacts(span, planet, site, vanishes, returns):
    (o,) = (o for o in meetings.occultations(span[0], span[1], site) if o.planet == planet)
    for passage, said in ((o.vanishes, vanishes), (o.returns, returns)):
        day = passage.at.date().isoformat()
        first, last = (_at(f"{day}T{t}") for t in said)
        assert first < passage.at < last
        assert abs((passage.at - (first + (last - first) / 2)).total_seconds()) < 3


def test_saturn_over_london_as_the_baa_foresaw():
    """17:21:07 and 18:30:20, altitudes 29 and 24; the place inside London is not said."""
    (o,) = meetings.occultations(*SATURN, LONDON)
    assert abs((o.vanishes.at - _at("2025-01-04T17:21:07")).total_seconds()) < 10
    assert abs((o.returns.at - _at("2025-01-04T18:30:20")).total_seconds()) < 10
    assert round(o.vanishes.altitude_deg) == 29
    assert round(o.returns.altitude_deg) in (23, 24)


def test_a_growing_moon_hides_with_its_dark_edge_and_a_waning_one_with_the_bright():
    (saturn,) = meetings.occultations(*SATURN, HILLS)
    assert (saturn.vanishes.lit, saturn.returns.lit) == (False, True)
    (venus,) = meetings.occultations(*VENUS, HILLS)
    assert (venus.vanishes.lit, venus.returns.lit) == (True, False)


def test_it_vanishes_at_the_moons_eastern_edge_and_returns_at_the_western():
    (o,) = meetings.occultations(*SATURN, HILLS)
    assert o.vanishes.place[0] < 0 < o.returns.place[0]
    for passage in (o.vanishes, o.returns):
        assert 880 < math.hypot(*passage.place) < 1010  # the Moon's radius
    assert o.planet_arcsec == pytest.approx(16.5, abs=0.1)


def test_every_occultation_of_five_years_from_one_place():
    """IMCCE from 45.5 N, 11.5 E; Neptune was not asked there."""
    span = (dt.datetime(2024, 1, 1, tzinfo=UTC), dt.datetime(2028, 12, 31, tzinfo=UTC))
    found = [(o.planet, o.vanishes.at.date().isoformat())
             for o in meetings.occultations(*span, HILLS) if o.planet != "neptune"]  # fmt: skip
    assert found == [
        ("saturn", "2024-08-21"), ("mars", "2024-12-18"), ("saturn", "2025-01-04"),
        ("venus", "2025-09-19"), ("venus", "2026-09-14"), ("venus", "2028-05-25"),
    ]  # fmt: skip


def test_where_the_moon_passes_beside_there_is_no_occultation():
    assert meetings.occultations(*SATURN, (-35.0, 150.0)) == []


def test_the_samples_go_past_the_end():
    hour = dt.timedelta(hours=1)
    start = SATURN[0]
    assert meetings._grid(start, start + 2.5 * hour, hour) == [start + i * hour for i in range(4)]


@pytest.mark.parametrize("least", [0.1, 0])
@pytest.mark.parametrize("bottom", [2.3, 2.5, 3.0])
def test_the_nearest_instant_is_between_the_samples(bottom, least):
    """A straight course past a point: the square of its distance is a parabola. At 2.5 two samples
    are as near, and it is one meeting."""
    hour = dt.timedelta(hours=1)
    instants = [SATURN[0] + i * hour for i in range(6)]
    apart = np.array([math.hypot(0.2 * (i - bottom), least) for i in range(6)])
    pair: tuple[bodies.Body, bodies.Body] = ("venus", "mars")
    (m,) = meetings._nearest(pair, instants, apart, 0.15)
    assert (m.first, m.second) == ("venus", "mars")
    assert (m.at - instants[0]) / hour == pytest.approx(bottom, abs=1e-6)
    assert m.apart_deg == pytest.approx(least, abs=1e-6)


@pytest.mark.parametrize("span", [SATURN, VENUS])
def test_a_planet_vanishes_on_the_edge_seen_from_the_site(span):
    """The Moon's radius then, from there: the planet's own parallax is seconds of arc."""
    for site in (LONDON, HILLS, (28.0, -16.0)):
        for o in meetings.occultations(span[0], span[1], site):
            for p in (o.vanishes, o.returns):
                radius = globe.globes("moon", [p.at], site)[0].diameter_arcsec / 2
                # the edge of the eclipses, k = 0.2725076, over the mean 1737.4 km
                edge = radius * 0.2725076 * 6378.137 / 1737.4
                assert math.hypot(*p.place) == pytest.approx(edge, abs=0.1)


def test_the_bright_edge_is_the_one_seen_from_the_site(monkeypatch):
    asked, real = [], globe.globes

    def spied(body, instants, site=None):
        asked.append((body, site))
        return real(body, instants, site)

    monkeypatch.setattr(meetings.globe, "globes", spied)
    meetings.occultations(*SATURN, HILLS)
    assert ("moon", HILLS) in asked
