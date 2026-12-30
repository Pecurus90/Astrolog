"""Jupiter's moons (eventi.md, sistema-solare.md) against the IMCCE's predictions (OPALE, "mutual
and Galilean phenomena", read on 29 and 30/12/2026: the middle of each ingress and egress, UTC)."""

import datetime as dt
import math

import numpy as np
import pytest

from astrolog.ephemeris import globe, jovian
from astrolog.ephemeris.jovian import Crossing, GalileanMoon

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
    half = math.sqrt(0.5)
    spot = np.array([[71492 * half], [0.0], [POLAR * half]])
    faces = 71492 * (1 - math.sin(math.atan(71492 / POLAR)))
    deep, shallow, missed = (np.array([n]) for n in (7e4, 1e4, -5.0))
    assert jovian._shown(jovian._Cast(deep, spot), pole, line)[0] == pytest.approx(faces)
    assert jovian._shown(jovian._Cast(shallow, spot), pole, line)[0] == 1e4
    assert jovian._shown(jovian._Cast(deep, -spot), pole, line)[0] == pytest.approx(-faces)
    # off the globe there is no ground: the outline decides
    assert jovian._shown(jovian._Cast(missed, spot * np.nan), pole, line)[0] == -5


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
    assert s.enters_at[0] < 0 < s.leaves_at[0]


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


FRONT, BEHIND, ECLIPSED, SHADOW = Crossing
# moon, what it does, from, to: an edge the IMCCE does not list is None, there the moon goes from
# the shadow behind the globe, or out of it
SEEN = [
    (IO, FRONT, "2025-11-01T15:35:05", "2025-11-01T17:49:44"),
    (EUROPA, FRONT, "2025-11-01T18:25:40", "2025-11-01T21:16:15"),
    (IO, ECLIPSED, "2025-11-02T11:35:48", None),
    (IO, BEHIND, None, "2025-11-02T15:08:16"),
    (EUROPA, ECLIPSED, "2025-11-03T10:23:49", None),
    (EUROPA, BEHIND, None, "2025-11-03T15:40:07"),
    (GANYMEDE, FRONT, "2025-11-03T19:14:33", "2025-11-03T22:29:46"),
    (CALLISTO, FRONT, "2025-11-04T18:29:59", "2025-11-04T22:20:10"),
    (GANYMEDE, ECLIPSED, "2025-11-07T04:07:51", "2025-11-07T07:17:23"),
    (GANYMEDE, BEHIND, "2025-11-07T09:00:31", "2025-11-07T12:19:04"),
    (GANYMEDE, BEHIND, "2027-03-02T04:58:36", None),
    (GANYMEDE, ECLIPSED, None, "2027-03-02T10:31:47"),
    (EUROPA, FRONT, "2027-03-03T12:30:12", "2027-03-03T15:22:35"),
    (IO, BEHIND, "2027-03-04T03:58:49", None),
    (IO, ECLIPSED, None, "2027-03-04T06:48:02"),
    (CALLISTO, FRONT, "2027-03-04T20:19:20", "2027-03-05T00:58:09"),
    (GANYMEDE, FRONT, "2027-03-05T18:42:32", "2027-03-05T22:19:29"),
]


@pytest.fixture(scope="module")
def seen():
    """Everything the moons do in the days above."""
    spans = [((2025, 11, 1), (2025, 11, 8)), ((2027, 3, 2), (2027, 3, 7))]
    return [
        p
        for a, b in spans
        for p in jovian.passages(dt.datetime(*a, tzinfo=dt.UTC), dt.datetime(*b, tzinfo=dt.UTC))
    ]


@pytest.mark.parametrize(("moon", "kind", "starts", "ends"), SEEN)
def test_a_moon_passes_when_the_imcce_says(seen, moon, kind, starts, ends):
    for name, said in (("starts", starts), ("ends", ends)):
        if said is None:
            continue
        at = dt.datetime.fromisoformat(said + "+00:00")
        off = min(
            abs((getattr(p, name) - at).total_seconds())
            for p in seen
            if (p.moon, p.kind) == (moon, kind)
        )
        assert off < TOLERANCE_S[moon]


def test_an_eclipse_ends_where_the_moon_goes_behind(seen):
    dark = next(p for p in seen if (p.moon, p.kind) == (IO, ECLIPSED))
    behind = next(p for p in seen if (p.moon, p.kind) == (IO, BEHIND))
    assert abs(behind.starts - dark.ends) < dt.timedelta(seconds=1)
    assert [p.starts for p in seen[:9]] == sorted(p.starts for p in seen[:9])


def test_the_shadows_are_the_ones_of_the_events(found, seen):
    cast = [p for p in seen if p.kind == SHADOW]
    for s in found:
        (p,) = (
            p for p in cast if p.moon == s.moon and abs(p.starts - s.enters) < dt.timedelta(hours=1)
        )
        # the samples fall elsewhere: half of one
        assert abs((p.starts - s.enters).total_seconds()) < jovian._FINE_S / 2
        assert abs((p.ends - s.leaves).total_seconds()) < jovian._FINE_S / 2


def test_a_passage_begun_before_the_asked_hours_is_whole():
    """Callisto over Jupiter on 4 November 2025, asked from the middle of it for an hour."""
    middle = dt.datetime(2025, 11, 4, 20, tzinfo=dt.UTC)
    got = jovian.passages(middle, middle + dt.timedelta(hours=1))
    (callisto,) = (p for p in got if p.moon == CALLISTO)
    assert callisto.kind == FRONT
    assert callisto.starts < middle - dt.timedelta(hours=1)
    assert callisto.ends > middle + dt.timedelta(hours=2)
    assert all(p.starts < middle + dt.timedelta(hours=1) and p.ends > middle for p in got)


# West and South of Jupiter's middle and the diameter, arcsec, from the Earth's centre. [JPL
# Horizons, quantities 6 and 13, read on 30/12/2026: its X and Y go East and North]
HORIZONS = {
    "2025-11-01T15:00": {
        IO: (-28.978, 9.116, 1.0403), EUROPA: (-64.204, 17.284, 0.8888),
        GANYMEDE: (-274.829, 55.431, 1.4945), CALLISTO: (-491.862, 107.478, 1.3711),
    },
    "2027-02-11T23:00": {
        IO: (34.989, -14.460, 1.1574), EUROPA: (36.333, -10.525, 0.9870),
        GANYMEDE: (-131.741, 49.026, 1.6661), CALLISTO: (-556.893, 212.537, 1.5236),
    },
    "2027-03-03T14:00": {
        IO: (97.505, -36.836, 1.1394), EUROPA: (-0.127, -3.111, 0.9739),
        GANYMEDE: (-283.401, 106.926, 1.6371), CALLISTO: (-274.019, 96.315, 1.5044),
    },
}  # fmt: skip


@pytest.mark.parametrize("instant", HORIZONS)
def test_the_four_are_where_horizons_puts_them(instant):
    then = jovian.moons_at(dt.datetime.fromisoformat(instant + "+00:00"))
    assert {m.moon for m in then} == set(GalileanMoon)
    assert [m.place[0] for m in then] == sorted(m.place[0] for m in then)
    for m in then:
        west, south, wide = HORIZONS[instant][m.moon]
        assert m.place == pytest.approx((west, south), abs=0.3)
        assert m.diameter_arcsec == pytest.approx(wide, rel=0.006)


def _io(instant):
    return next(m for m in jovian.moons_at(instant) if m.moon == IO)


def test_what_each_does_at_an_instant_is_what_its_passages_say(seen):
    """Io of 2 November 2025 in the shadow, then behind; Europa over Jupiter with its shadow."""
    first = [p for p in seen if p.starts.year == 2025]
    for p in first:
        if p.ends - p.starts < dt.timedelta(minutes=2):
            continue
        m = next(m for m in jovian.moons_at(p.starts + (p.ends - p.starts) / 2) if m.moon == p.moon)
        if p.kind == SHADOW:
            assert m.shadow is not None
        else:
            assert m.doing == p.kind
    before = _io(dt.datetime(2025, 11, 2, 11, tzinfo=dt.UTC))
    assert (before.doing, before.shadow) == (None, None)


def test_the_shadow_at_an_instant_is_on_its_way_over_the_disc(found):
    s = found[0]
    io = _io(s.enters + (s.leaves - s.enters) / 2)
    assert io.shadow is not None
    middle = [(a + b) / 2 for a, b in zip(s.enters_at, s.leaves_at, strict=True)]
    # its way is almost straight, and the ground's slope takes some of its pace
    assert io.shadow == pytest.approx(middle, abs=4)
    inside = _io(s.enters + dt.timedelta(seconds=30))
    assert inside.shadow == pytest.approx(s.enters_at, abs=0.5)


def test_a_stretch_is_measured_with_the_slowest_crossing_on_each_side():
    start = dt.datetime(2025, 11, 2, tzinfo=dt.UTC)
    instants = jovian._finely(start, start + dt.timedelta(hours=1))
    assert (instants[0], instants[-1]) == (
        start - dt.timedelta(hours=5), start + dt.timedelta(hours=6),
    )  # fmt: skip
    assert instants[1] - instants[0] == dt.timedelta(seconds=30)
