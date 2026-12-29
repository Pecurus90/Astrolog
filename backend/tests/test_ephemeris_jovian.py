"""The shadows of Jupiter's moons (eventi.md) against the IMCCE's predictions (OPALE, "mutual and
Galilean phenomena", read on 29/12/2026: the middle of each ingress and egress, UTC)."""

import datetime as dt
import math

import numpy as np
import pytest

from astrolog.ephemeris import globe, jovian
from astrolog.ephemeris.jovian import GalileanMoon

IO, EUROPA, GANYMEDE, CALLISTO = GalileanMoon
# moon, ingress, egress
IMCCE = [
    (IO, "2025-11-01T14:21:43", "2025-11-01T16:35:40"),
    (EUROPA, "2025-11-01T15:53:59", "2025-11-01T18:42:38"),
    (IO, "2025-11-03T08:49:58", "2025-11-03T11:03:58"),
    (GANYMEDE, "2025-11-03T14:19:28", "2025-11-03T17:25:46"),
    (CALLISTO, "2025-11-04T07:05:43", "2025-11-04T10:25:24"),
    (EUROPA, "2027-03-03T13:30:14", "2027-03-03T16:23:02"),
    (CALLISTO, "2027-03-05T01:13:17", "2027-03-05T05:55:42"),
    (GANYMEDE, "2027-03-05T20:53:58", "2027-03-06T00:31:47"),
]
# Seconds: the short series is off by hundreds of kilometres for the outer two, which are slow.
TOLERANCE_S = {IO: 10, EUROPA: 15, GANYMEDE: 40, CALLISTO: 90}


@pytest.fixture(scope="module")
def found():
    """The shadows of the days above."""
    spans = [((2025, 11, 1), (2025, 11, 5)), ((2027, 3, 3), (2027, 3, 7))]
    return [
        s
        for a, b in spans
        for s in jovian.shadows(dt.datetime(*a, tzinfo=dt.UTC), dt.datetime(*b, tzinfo=dt.UTC))
    ]


@pytest.mark.parametrize(("moon", "enters", "leaves"), IMCCE)
def test_a_shadow_enters_and_leaves_when_the_imcce_says(found, moon, enters, leaves):
    for name, said in (("enters", enters), ("leaves", leaves)):
        at = dt.datetime.fromisoformat(said + "+00:00")
        off = min(abs((getattr(s, name) - at).total_seconds()) for s in found if s.moon == moon)
        assert off < TOLERANCE_S[moon]


def test_every_shadow_of_the_first_days_and_no_other(found):
    first = [(s.moon, s.enters.isoformat()[:10]) for s in found if s.enters.year == 2025]
    assert first == [
        (IO, "2025-11-01"), (EUROPA, "2025-11-01"), (IO, "2025-11-03"), (GANYMEDE, "2025-11-03"),
        (CALLISTO, "2025-11-04"),
    ]  # fmt: skip


def test_a_shadow_goes_from_one_edge_to_the_other_eastern_first(found):
    """It enters from the east and leaves at the west, each time at the limb or, on the side the
    Sun does not reach, short of it."""
    io = found[0]
    radius = globe.globes("jupiter", [io.enters])[0].diameter_arcsec / 2
    assert io.enters_at[0] < 0 < io.leaves_at[0]
    for place in (io.enters_at, io.leaves_at):
        assert 0.85 * radius < math.hypot(*place) <= 1.001 * radius


def test_the_moon_crosses_after_its_shadow_before_opposition_and_before_it_after(found):
    """Jupiter was at opposition on 10 January 2026 and on 11 February 2027."""
    autumn, spring = (next(s for s in found if s.moon == IO and s.enters.year == y)
                      for y in (2025, 2027))  # fmt: skip
    assert autumn.enters < autumn.moon_enters < autumn.leaves < autumn.moon_leaves
    assert spring.moon_enters < spring.enters < spring.moon_leaves < spring.leaves
    # Io takes a little over two hours
    crossing = (autumn.moon_leaves - autumn.moon_enters).total_seconds() / 3600
    assert crossing == pytest.approx(2.2, abs=0.15)


def test_a_moon_already_off_the_disc_is_not_told(found):
    ganymede = next(s for s in found if s.moon == GANYMEDE and s.enters.year == 2025)
    assert (ganymede.moon_enters, ganymede.moon_leaves) == (None, None)


# fmt: off
# Semi-major axis, thousands of km. [NASA Jovian Satellite Fact Sheet]
@pytest.mark.parametrize(("moon", "axis"),
                         [(IO, 421.8), (EUROPA, 671.1), (GANYMEDE, 1070.4), (CALLISTO, 1882.7)])
# fmt: on
def test_each_moon_keeps_its_distance(moon, axis):
    days = 2461041.5 + np.arange(0, 40, 0.1)
    away = np.linalg.norm(jovian.place_km(moon, days), axis=0) / 1000
    assert away.mean() == pytest.approx(axis, rel=0.003)
    assert (away.max() - away.min()) / axis < 0.025


def test_behind_the_globe_nothing_falls_on_it():
    light = np.array([[1.0], [0.0], [0.0]])
    pole = np.array([[0.0], [0.0], [1.0]])
    before, behind = (jovian._cast(np.array([[x], [0.0], [0.0]]), light, pole) for x in (-4e5, 4e5))
    assert before.inside_km[0] == pytest.approx(71492)
    assert before.spot_km[:, 0] == pytest.approx([-71492, 0, 0])
    assert behind.inside_km[0] < 0


def test_the_flattened_pole_is_nearer():
    light = np.array([[1.0], [0.0], [0.0]])
    pole = np.array([[0.0], [0.0], [1.0]])
    at = np.array([[-4e5], [0.0], [66800.0]])
    assert jovian._cast(at, light, pole).inside_km[0] > 0
    at[2] = 66900
    assert jovian._cast(at, light, pole).inside_km[0] < 0


# From Jupiter's centre on the axes of J2000, km, at two Julian days TT. [Astronomy Engine 2.1.19,
# JupiterMoons, the same short series]
PLACES = {
    2461041.5: {
        IO: (371168.25687, -183911.43685, -81917.41475),
        EUROPA: (82481.51321, -606690.59313, -283893.31790),
        GANYMEDE: (1011871.32649, -316024.35879, -135570.78393),
        CALLISTO: (9867.56289, 1700671.55250, 801681.06673),
    },
    2465000.25: {
        IO: (-351495.80590, -205797.67987, -103929.28197),
        EUROPA: (-655400.00217, -152349.92763, -77235.59342),
        GANYMEDE: (-115399.73190, 960978.67887, 457883.84679),
        CALLISTO: (-1818942.11613, 487331.55938, 202781.05672),
    },
}


@pytest.mark.parametrize("moon", GalileanMoon)
def test_each_moon_is_where_the_series_puts_it(moon):
    places = np.array([at[moon] for at in PLACES.values()])
    off = jovian.place_km(moon, np.array(list(PLACES))).T - places
    assert np.abs(off).max() < 1e-4


TILTED = np.array([[0.6], [0.0], [0.8]])
POLAR = 71492 * (1 - globe.FLATTENING["jupiter"])


def _over_the_edge(spot: np.ndarray) -> float:
    """One on the flattened globe whose pole is `TILTED`, under it inside."""
    high = (spot * TILTED).sum()
    return ((spot**2).sum() - high**2) / 71492**2 + high**2 / POLAR**2


def test_the_shadow_falls_on_the_globe_along_the_light_however_long_its_arrow_is():
    light = np.array([[1.0], [0.2], [-0.1]])
    at = np.array([[-4e5], [-6e4], [5e4]])
    one, three = (jovian._cast(at, light * n, TILTED) for n in (1, 3))
    assert _over_the_edge(one.spot_km) == pytest.approx(1)
    assert np.cross((one.spot_km - at)[:, 0], light[:, 0]) == pytest.approx([0, 0, 0], abs=1e-4)
    # the side the light comes from
    assert (one.spot_km * light).sum() < 0
    assert three.spot_km == pytest.approx(one.spot_km)
    assert three.inside_km == pytest.approx(one.inside_km)


def test_a_shadow_is_seen_as_far_as_the_ground_faces_the_earth():
    """On the flattened globe the ground faces its geographic latitude: 45 degrees around the
    ellipse are 46.9 of it."""
    line, pole = np.array([[-1.0], [0.0], [0.0]]), np.array([[0.0], [0.0], [1.0]])
    j = jovian._Jupiter(line, line, pole, np.array([0.0]))
    half = math.sqrt(0.5)
    spot = np.array([[71492 * half], [0.0], [POLAR * half]])
    faces = 71492 * math.cos(math.atan(71492 / POLAR))
    deep, shallow, missed = (np.array([n]) for n in (7e4, 1e4, -5.0))
    assert jovian._shown(j, jovian._Cast(deep, spot))[0] == pytest.approx(faces)
    assert jovian._shown(j, jovian._Cast(shallow, spot))[0] == 1e4
    assert jovian._shown(j, jovian._Cast(deep, -spot))[0] == pytest.approx(-faces)
    # off the globe there is no ground: the outline decides
    assert jovian._shown(j, jovian._Cast(missed, spot * np.nan))[0] == -5


def test_only_the_shadows_of_the_asked_hours_are_measured(found):
    start = dt.datetime(2025, 11, 1, tzinfo=dt.UTC)
    span = (start, start + dt.timedelta(days=4))
    morning = (start + dt.timedelta(days=2, hours=9), start + dt.timedelta(days=2, hours=10))
    first = [s for s in found if s.enters.year == 2025]
    assert jovian.shadows(*span, [morning]) == [first[2]]
    assert jovian.shadows(*span, []) == []


def test_a_moon_far_behind_its_shadow_is_followed_until_it_leaves():
    """Three months before opposition Ganymede trails its shadow by hours: its crossing is as long
    as the shadow's, and is not cut short."""
    start = dt.datetime(2025, 12, 9, tzinfo=dt.UTC)
    (s,) = (s for s in jovian.shadows(start, start + dt.timedelta(days=1)) if s.moon == GANYMEDE)
    assert s.moon_enters is not None
    assert s.moon_leaves is not None
    assert s.moon_leaves - s.enters > dt.timedelta(hours=6)
    own, shadow = s.moon_leaves - s.moon_enters, s.leaves - s.enters
    assert own / shadow == pytest.approx(1, abs=0.05)


def test_the_search_sees_jupiter_where_it_is_months_later():
    start = dt.datetime(2026, 1, 1, tzinfo=dt.UTC)
    instants, rough = jovian._roughly(start, start + dt.timedelta(days=60.5))
    assert (instants[0], instants[1] - instants[0]) == (start, dt.timedelta(minutes=4))
    assert instants[-1] == start + dt.timedelta(days=60.5, minutes=-4)
    exact = jovian._jupiter(instants[-1:])
    assert rough.tt_jd[-1] == pytest.approx(exact.tt_jd[0], abs=1e-6, rel=0)
    for name in ("from_sun", "from_earth", "pole"):
        assert getattr(rough, name)[:, -1] == pytest.approx(getattr(exact, name)[:, 0], abs=3e-5)
    # the pole barely moves in a century, but it is that of the day. [C IAU WGCCRE 2015]
    ra, dec = math.radians(268.0572), math.radians(64.4958)
    pole = (math.cos(dec) * math.cos(ra), math.cos(dec) * math.sin(ra), math.sin(dec))
    assert exact.pole[:, 0] == pytest.approx(pole, abs=3e-5)


def test_a_graze_the_search_took_for_a_shadow_is_none():
    """An hour of 2 November 2025 with no shadow of Callisto on Jupiter, nor for days."""
    start = dt.datetime(2025, 11, 2, tzinfo=dt.UTC)
    assert jovian._measured(CALLISTO, (start, start + dt.timedelta(hours=1))) is None
