"""What stands out on the Moon (sistema-solare.md, "Il terminatore"), against the ALPO's rule and
the crater pages of Wikipedia: colongitude is the longitude, west, where the Sun is rising."""

import dataclasses
import datetime as dt
import math

import pytest
from fastapi import HTTPException

from astrolog.api import planner_globes
from astrolog.catalog import globes
from astrolog.catalog.globes import MoonName
from astrolog.db.connect import connect
from astrolog.ephemeris import globe
from astrolog.spine import moon_terminator
from astrolog.spine.moon_terminator import ReliefKind, standing_out

HOME = (45.0, 11.0)
# First quarter of January 2027.
QUARTER = dt.datetime(2027, 1, 15, 21, tzinfo=dt.UTC)


def _moon(at, site=None):
    return globe.globes("moon", [at], site)[0]


def _colongitude(g):
    return (90 - g.sun_meridian_deg) % 360


def _sun_over(g, latitude, longitude):
    return globe.height_over((latitude, longitude), (g.sun_latitude_deg, g.sun_meridian_deg))


@pytest.mark.parametrize(
    ("at", "colongitude"),
    [
        (dt.datetime(1983, 3, 1, 5, 15, tzinfo=dt.UTC), 109.70),
        (dt.datetime(1983, 3, 17, 5, 57, tzinfo=dt.UTC), 305.00),
    ],
)
def test_the_colongitude_is_the_one_of_the_almanac(at, colongitude):
    """The two worked examples of the ALPO's Lunar Selected Areas handbook, 5th ed., p. 12."""
    assert _colongitude(_moon(at)) == pytest.approx(colongitude, abs=0.1)


@pytest.mark.parametrize(
    ("latitude", "longitude", "sunrise"),
    [
        # en.wikipedia.org: Ptolemaeus "3 at sunrise", Plato "9 at sunrise"
        (-9.2, -1.8, 3),
        (51.6, -9.3, 9),
        # ALPO handbook, p. 13: sunrise C = west longitude, or 360 less the east one
        (9.62, -20.08, 20.08),
        (-11.4, 26.4, 360 - 26.4),
    ],
)
def test_the_sun_rises_on_a_crater_at_its_colongitude(latitude, longitude, sunrise):
    start = dt.datetime(2027, 1, 8, tzinfo=dt.UTC)
    faces = globe.globes("moon", [start + dt.timedelta(hours=h) for h in range(30 * 24)])
    g = min(faces, key=lambda f: abs((_colongitude(f) - sunrise + 180) % 360 - 180))
    # the Sun leans by up to a degree and a half: near the poles it moves the dawn
    assert abs(_sun_over(g, latitude, longitude)) < 2.2
    later = min(faces, key=lambda f: abs((_colongitude(f) - sunrise - 5 + 180) % 360 - 180))
    assert _sun_over(later, latitude, longitude) > _sun_over(g, latitude, longitude)


def test_the_sun_is_overhead_where_it_is_and_down_on_the_other_side():
    assert globe.height_over((10, 20), (10, 20)) == pytest.approx(90)
    assert globe.height_over((-10, -160), (10, 20)) == pytest.approx(-90)
    assert globe.height_over((0, 110), (0, 20)) == pytest.approx(0, abs=1e-9)
    assert globe.height_over((0, 20), (60, 20)) == pytest.approx(30)


def test_at_first_quarter_they_are_along_the_middle_and_the_sun_is_low_and_rising():
    found = standing_out(_moon(QUARTER, HOME))
    assert len(found) == sum(moon_terminator.MOST.values())
    assert [r.kind for r in found] == [ReliefKind.CRATER] * 9 + [ReliefKind.MOUNTAIN] * 4
    for r in found:
        assert 0 < r.sun_deg <= 10
        assert r.morning
        assert math.hypot(*r.place) < 1000
    sizes = [r.diameter_km for r in found if r.kind == ReliefKind.CRATER]
    assert sizes == sorted(sizes, reverse=True)
    assert min(sizes) > 50


def test_after_full_moon_it_is_the_sunset_that_stands_out():
    found = standing_out(_moon(QUARTER + dt.timedelta(days=14), HOME))
    assert found
    assert not any(r.morning for r in found)


def _face(**changes):
    """The Moon with the Sun setting nowhere special: overhead at 90 east, seen straight on."""
    g = _moon(QUARTER)
    straight = {"sun_meridian_deg": 90.0, "sun_latitude_deg": 0.0, "meridian_deg": 0.0,
                "latitude_deg": 0.0, "axis_deg": 0.0}  # fmt: skip
    return dataclasses.replace(g, **(straight | changes))


@pytest.mark.parametrize(
    ("name", "longitude", "there"),
    [
        ("Crater", 0.1, True),
        ("Crater", -0.1, False),  # still in the dark
        ("Crater", 9.9, True),
        ("Crater", 10.1, False),  # the Sun is already high
        ("Mare Nubium", 5, False),
        ("Sinus Medii", 5, False),
        ("Reiner Gamma", 5, False),  # IAU: an albedo feature, a bright patch on flat ground
        ("Mons Pico", 5, True),
        ("Promontorium Laplace", 5, True),
    ],
)
def test_only_reliefs_with_the_sun_low_are_told(monkeypatch, name, longitude, there):
    monkeypatch.setattr(globes, "moon_names", lambda: (MoonName(name, 0.0, longitude, 50.0),))
    found = standing_out(_face())
    assert [r.name for r in found] == ([name] if there else [])
    if there:
        assert found[0].sun_deg == pytest.approx(longitude, abs=1e-6)


@pytest.mark.parametrize(("longitude", "there"), [(74.9, True), (75.1, False)])
def test_near_the_limb_a_crater_is_a_line_and_is_left_out(monkeypatch, longitude, there):
    monkeypatch.setattr(globes, "moon_names", lambda: (MoonName("C", 0.0, longitude, 50.0),))
    assert bool(standing_out(_face(sun_meridian_deg=longitude + 85))) is there


def test_every_name_that_begins_as_a_mountain_is_one():
    """Mont Blanc is the only one the IAU writes in French."""
    mountains = [n.name for n in globes.moon_names() if n.name.startswith("Mon")]
    odd = [n for n in mountains if moon_terminator._kind(n) != ReliefKind.MOUNTAIN]
    assert "Mont Blanc" in mountains
    assert not [n for n in odd if " " in n]


@pytest.mark.parametrize(("sun", "morning"), [(145.0, True), (-25.0, False)])
def test_it_is_morning_where_the_sun_is_still_to_the_east(monkeypatch, sun, morning):
    monkeypatch.setattr(globes, "moon_names", lambda: (MoonName("C", 0.0, 60.0, 50.0),))
    (r,) = standing_out(_face(sun_meridian_deg=sun % 360))
    assert r.morning is morning


def test_the_size_is_the_share_of_the_disc(monkeypatch):
    monkeypatch.setattr(globes, "moon_names", lambda: (MoonName("C", 0.0, 5.0, 1737.4),))
    (r,) = standing_out(_face())
    assert r.size_arcsec == pytest.approx(_face().diameter_arcsec / 2)


def test_the_page_reads_them_with_where_they_are(db_path):
    conn = connect(db_path)
    with pytest.raises(HTTPException) as nobody:
        planner_globes.planner_moon_terminator(QUARTER, conn)
    assert (nobody.value.status_code, nobody.value.detail) == (409, {"code": "no_site"})
    conn.execute(
        "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', 45.0, 11.0, 'Europe/Rome', 1, 'now')"
    )
    out = planner_globes.planner_moon_terminator(QUARTER, conn)
    assert out.features == standing_out(_moon(QUARTER, HOME))
    assert out.highest_sun_deg == 10
    # the place is the one a click finds
    first = out.features[0]
    named = planner_globes.planner_moon_name(*first.place, QUARTER, conn).feature
    assert named is not None
    conn.close()
