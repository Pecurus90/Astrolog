"""Eclipses from a site (eventi.md) against NASA and the USNO, read on 29/12/2026. Their UT is from
a delta T foreseen years ahead (74 s in 2026), ours from the measured one (69 s): the five seconds
between them are theirs, and are taken off here."""

import datetime as dt

import numpy as np
import pytest

from astrolog.ephemeris import bodies, eclipses
from astrolog.ephemeris.eclipses import Contact, EclipseKind

UTC = dt.UTC
SUN_2026 = (dt.datetime(2026, 8, 1, tzinfo=UTC), dt.datetime(2026, 8, 20, tzinfo=UTC))
SUN_2027 = (dt.datetime(2027, 7, 25, tzinfo=UTC), dt.datetime(2027, 8, 10, tzinfo=UTC))
P1, U1, U2, MAX, U3, U4, P4 = Contact
# site, magnitude, altitude at the maximum, contacts: USNO, Solar Eclipse Computer
USNO = [
    ((45.5, 11.5), 0.926, 0.3, {U1: "17:27:15.3", MAX: "18:19:44.0"}),
    ((40.4, -3.683), 0.999, 7.2, {U1: "17:36:44.0", MAX: "18:32:19.5"}),
    ((42.35, -3.7), 1.014, 8.2, {U1: "17:33:18.3", U2: "18:28:19.5", MAX: "18:29:11.8",
                                 U3: "18:30:06.0"}),
]  # fmt: skip
# NASA's Javascript Solar Eclipse Explorer on Espenak's elements: near the edge of totality, where
# the USNO's own lunar radius lengthens it by seconds, and 2 August 2027
NASA_2026 = [
    ((64.15, -21.85), 1.001, 24.5, {U1: "16:47:13.6", U2: "17:48:20.6", MAX: "17:48:46.4",
                                    U3: "17:49:12.1", U4: "18:47:36.9"}),
]  # fmt: skip
NASA_2027 = [
    ((45.5, 11.5), 0.675, 51.4, {U1: "08:04:39.2", MAX: "09:11:05.5", U4: "10:20:33.5"}),
    ((25.683, 32.65), 1.035, 81.8, {U1: "08:40:14.5", U2: "10:02:05.0", MAX: "10:05:15.3",
                                    U3: "10:08:25.3", U4: "11:26:31.7"}),
    ((36.533, -6.283), 1.007, 37.4, {U1: "07:40:42.6", U2: "08:45:22.9", MAX: "08:46:48.9",
                                     U3: "08:48:15.5", U4: "09:59:32.7"}),
]  # fmt: skip
# Espenak, eclipse.gsfc.nasa.gov/LEplot: delta T, kind, umbral magnitude, contacts
MOON = [
    ("2026-03-03", 75, EclipseKind.TOTAL, 1.1507, {
        P1: "08:44:22", U1: "09:50:00", U2: "11:04:26", MAX: "11:33:37", U3: "12:02:45",
        U4: "13:17:10", P4: "14:22:59"}),
    ("2026-08-28", 75, EclipseKind.PARTIAL, 0.9299, {
        P1: "01:23:55", U1: "02:33:48", MAX: "04:12:49", U4: "05:51:55", P4: "07:01:41"}),
    ("2028-12-31", 77, EclipseKind.TOTAL, 1.2463, {
        P1: "14:03:49", U1: "15:07:35", U2: "16:16:19", MAX: "16:51:58", U3: "17:27:40",
        U4: "18:36:24", P4: "19:40:02"}),
]  # fmt: skip
MEASURED_DELTA_T = 69.1


def _late(eclipse, day: str, said: dict, delta_t: float) -> dict:
    """Seconds each contact comes after the published one, delta T aside."""
    ours = {m.contact: m.at for m in eclipse.moments}
    return {
        c: (ours[c] - dt.datetime.fromisoformat(f"{day}T{at}+00:00")).total_seconds()
        - (delta_t - MEASURED_DELTA_T)
        for c, at in said.items()
    }


@pytest.mark.parametrize(
    ("site", "magnitude", "altitude", "said", "span", "delta_t"),
    [(*row, SUN_2026, 74.0) for row in USNO]
    + [(*row, SUN_2026, 71.4) for row in NASA_2026]
    + [(*row, SUN_2027, 71.7) for row in NASA_2027],
)
def test_the_sun_is_eclipsed_when_and_as_much_as_published(
    site, magnitude, altitude, said, span, delta_t
):
    (e,) = (e for e in eclipses.eclipses(span[0], span[1], site) if e.body == "sun")
    late = _late(e, e.at.date().isoformat(), said, delta_t)
    assert {c: s for c, s in late.items() if abs(s) > 4} == {}
    assert e.magnitude == pytest.approx(magnitude, abs=0.0015)
    top = next(m for m in e.moments if m.contact == MAX)
    assert top.altitude_deg == pytest.approx(altitude, abs=0.1)
    assert e.kind == (EclipseKind.TOTAL if magnitude > 1 else EclipseKind.PARTIAL)
    assert set(said) <= {m.contact for m in e.moments}
    assert e.penumbra_arcsec is None


@pytest.mark.parametrize(("day", "delta_t", "kind", "magnitude", "said"), MOON)
def test_the_moon_enters_the_shadow_when_espenak_says(day, delta_t, kind, magnitude, said):
    noon = dt.datetime.fromisoformat(day + "T12:00:00+00:00")
    span = (noon - dt.timedelta(days=4), noon + dt.timedelta(days=4))
    found = [e for lon in (0, 180) for e in eclipses.eclipses(*span, (0, lon)) if e.body == "moon"]
    for e in found:
        late = _late(e, day, said, delta_t)
        assert {c: s for c, s in late.items() if abs(s) > 3} == {}
        assert {m.contact for m in e.moments} == set(said)
        assert (e.kind, e.magnitude) == (kind, pytest.approx(magnitude, abs=0.0005))
    assert found


def test_a_ring_when_the_moon_is_too_small():
    """6 February 2027, annular in Argentina and Uruguay (NASA, SE2027Feb06A)."""
    span = (dt.datetime(2027, 2, 1, tzinfo=UTC), dt.datetime(2027, 2, 12, tzinfo=UTC))
    (e,) = (e for e in eclipses.eclipses(*span, (-31.3, -48.5)) if e.body == "sun")
    assert e.kind == EclipseKind.ANNULAR
    assert e.cover_arcsec < e.disc_arcsec
    # the drawing: the Moon inside the Sun
    x, y = e.cover
    assert (x * x + y * y) ** 0.5 + e.cover_arcsec < e.disc_arcsec


def test_a_faint_one_is_measured_by_the_penumbra():
    """20-21 February 2027, penumbral 0.927 (Espenak, LEcat5: LE2027Feb20N)."""
    span = (dt.datetime(2027, 2, 15, tzinfo=UTC), dt.datetime(2027, 2, 25, tzinfo=UTC))
    (e,) = (e for e in eclipses.eclipses(*span, (45.5, 11.5)) if e.body == "moon")
    assert e.kind == EclipseKind.PENUMBRAL
    assert e.magnitude == pytest.approx(0.927, abs=0.001)
    assert [m.contact for m in e.moments] == [P1, MAX, P4]


def test_an_eclipse_on_the_other_side_of_the_earth_is_not_told():
    assert not [e for e in eclipses.eclipses(*SUN_2026, (-35.0, 150.0)) if e.body == "sun"]


def test_north_of_the_path_the_moon_covers_the_suns_southern_side():
    """12 August 2026: totality crosses Spain, northern Italy is beyond it. IMCCE puts the two
    middles 169 arcsec apart at the maximum."""
    (e,) = (e for e in eclipses.eclipses(*SUN_2026, (45.5, 11.5)) if e.body == "sun")
    _, south = e.cover
    assert south > 0
    assert (e.cover[0] ** 2 + south**2) ** 0.5 == pytest.approx(169, abs=3)
    overlap = (e.cover_arcsec + e.disc_arcsec - (e.cover[0] ** 2 + south**2) ** 0.5) / 2
    assert overlap / e.disc_arcsec == pytest.approx(e.magnitude, abs=0.001)


def test_the_penumbra_is_wider_than_the_umbra_by_the_whole_sun():
    """3 March 2026: the Sun's own diameter that day, 32.3 arcmin, lies between the two edges."""
    span = (dt.datetime(2026, 3, 1, tzinfo=UTC), dt.datetime(2026, 3, 5, tzinfo=UTC))
    (e,) = (e for e in eclipses.eclipses(*span, (0, 180)) if e.body == "moon")
    assert e.penumbra_arcsec is not None
    assert e.penumbra_arcsec - e.cover_arcsec == pytest.approx(32.3 * 60, abs=4)


@pytest.mark.parametrize("bottom", [-0.4, 2.3, 4.4])
def test_the_bottom_of_a_curve_is_found_between_its_samples_and_at_its_ends(bottom):
    """The three samples nearest the bottom are on a parabola, the others are not."""
    first = min(max(round(bottom) - 1, 0), 2)
    curve = np.array([100.0 + i for i in range(5)])
    curve[first : first + 3] = [(i - bottom) ** 2 for i in range(first, first + 3)]
    assert eclipses._lowest(curve) == pytest.approx(bottom)


def test_a_moon_just_risen_at_the_very_end_is_an_eclipse_of_that_place():
    """28 August 2026, seen from the equator: the last contact is under half a degree up."""
    span = (dt.datetime(2026, 8, 26, tzinfo=UTC), dt.datetime(2026, 8, 30, tzinfo=UTC))
    (whole,) = (e for e in eclipses.eclipses(*span, (0, 0)) if e.body == "moon")
    end = whole.moments[-1].at
    east = np.arange(150, 200, 0.4).tolist()
    altitudes = [bodies.body_altitudes("moon", [end], 0, lon)[0] for lon in east]
    lon = next(x for x, a in zip(east, altitudes, strict=True) if 0 < a < 0.5)
    (e,) = (e for e in eclipses.eclipses(*span, (0, lon)) if e.body == "moon")
    assert [m.altitude_deg > 0 for m in e.moments] == [False] * 4 + [True]
