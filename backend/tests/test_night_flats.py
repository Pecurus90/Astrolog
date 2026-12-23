"""Flat al cielo all'alba (notte-col-plugin.md par. 6, `flat_cielo`; passo 44.4.5): quando il Sole
sale all'altezza del setup, dove si punta, quali filtri e quanti, la fine della notte tagliata."""

import datetime as dt
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from astrolog.site_of import Site
from astrolog.spine import night_answer, night_block, night_flats, night_frame
from astrolog.spine.night_flats import FlatMiss
from astrolog.spine.night_setup import EndEvent, NightSetup
from astrolog.spine.night_sky import Line
from astrolog.vocab.filters import MoonBand

ROMA = ZoneInfo("Europe/Rome")
UTC = dt.UTC
CASA = Site(1, "Casa", 45.5455, 11.5354, "Europe/Rome", None)
OSLO = Site(3, "Oslo", 59.91, 10.75, "Europe/Oslo", None)
TROMSO = Site(4, "Tromso", 69.65, 18.96, "Europe/Oslo", None)
T0 = dt.datetime(2026, 12, 13, 4, 0, tzinfo=UTC)


def _ora(t: dt.datetime) -> str:
    return t.astimezone(ROMA).strftime("%H:%M")


def _ogni_ora(*alts: float) -> list[dt.datetime]:
    return [T0 + dt.timedelta(hours=i) for i in range(len(alts))]


# --- il Sole all'altezza del setup -------------------------------------------------------------


def test_the_flats_start_at_the_last_rise_through_the_setup_s_altitude():
    """Due salite (buio spezzato lontano dal mezzogiorno solare): vale l'ultima, l'alba."""
    alts = (-5.0, -15.0, -5.0, -15.0, -20.0, -15.0, -5.0)
    t = night_flats.rise(_ogni_ora(*alts), alts, -10.0, None)
    assert t == T0 + dt.timedelta(hours=5, minutes=30)


def test_a_sun_never_below_or_never_above_the_altitude_says_which():
    alts = (5.0, -6.0, 5.0)
    assert night_flats.rise(_ogni_ora(*alts), alts, -10.0, None) == FlatMiss.NEVER_BELOW
    alts = (-20.0, -3.0, -20.0)
    assert night_flats.rise(_ogni_ora(*alts), alts, -2.0, None) == FlatMiss.NEVER_ABOVE


def test_a_rise_before_the_night_s_start_is_no_flats():
    alts = (-15.0, -5.0)
    avvio = T0 + dt.timedelta(hours=1)
    assert night_flats.rise(_ogni_ora(*alts), alts, -10.0, avvio) == FlatMiss.BEFORE_START
    a_mezz_ora = T0 + dt.timedelta(minutes=30)  # the rise at the start itself: no night before it
    assert night_flats.rise(_ogni_ora(*alts), alts, -10.0, a_mezz_ora) == FlatMiss.BEFORE_START
    prima = T0 + dt.timedelta(minutes=29)
    assert night_flats.rise(_ogni_ora(*alts), alts, -10.0, prima) == a_mezz_ora


def test_a_sun_touching_the_altitude_from_above_never_goes_below_it():
    alts = (5.0, -10.0, 5.0)
    assert night_flats.rise(_ogni_ora(*alts), alts, -10.0, None) == FlatMiss.NEVER_BELOW


def test_the_window_points_opposite_the_sun_to_a_tenth_of_a_degree():
    alts = (-15.0, -5.0)
    istanti = _ogni_ora(*alts)
    f = night_flats.sky_flats(
        istanti, alts, -10.0, None, T0 + 2 * dt.timedelta(hours=1), (45.5, 11.5)
    )
    (sole,) = night_flats.bodies.body_azimuths("sun", [f.start], 45.5, 11.5)
    assert f.azimuth_deg == round((sole + 180) % 360, 1)
    assert f.azimuth_deg != round(f.azimuth_deg)  # a tenth kept, not a whole degree
    assert (f.start, f.end, f.miss) == (
        T0 + dt.timedelta(minutes=30),
        istanti[0] + 2 * dt.timedelta(hours=1),
        None,
    )
    avvio = T0 + dt.timedelta(hours=1)
    assert night_flats.sky_flats(
        istanti, alts, -10.0, avvio, T0, (45.5, 11.5)
    ) == night_flats.SkyFlats(-10.0, None, None, 0.0, FlatMiss.BEFORE_START)


# --- la notte vera ------------------------------------------------------------------------------


def test_without_sky_flats_nothing_changes():
    f = night_frame.frame(CASA, "2026-12-12", NightSetup())
    assert f.flats is None
    assert not f.end.flat_cut


def test_sky_flats_cut_the_civil_dawn_and_point_away_from_the_sun():
    base = night_frame.frame(CASA, "2026-12-12", NightSetup())
    f = night_frame.frame(CASA, "2026-12-12", NightSetup(), -10.0)
    assert f.flats.miss is None
    # Sole a -10 al mattino del 13/12 a 45.5 N ~06:50, alba civile ~07:10, levata ~07:45
    assert "06:35" < _ora(f.flats.start) < "07:00"
    assert f.end.at == f.flats.start < base.end.at
    assert f.end.flat_cut
    assert f.end.event == EndEvent.CIVIL
    assert "07:30" < _ora(f.flats.end) < "08:00"
    assert 280 < f.flats.azimuth_deg < 320  # Sole a SE all'alba d'inverno: si punta a NW


def test_an_end_already_before_the_flats_is_not_moved():
    ns = NightSetup(end_event=EndEvent.ASTRONOMICAL, end_offset_min=0)
    base = night_frame.frame(CASA, "2026-12-12", ns)
    f = night_frame.frame(CASA, "2026-12-12", ns, -10.0)
    assert f.end == base.end
    assert f.flats.start > f.end.at


def test_an_end_at_the_flats_own_altitude_is_not_cut():
    """Fine all'alba nautica e flat a -12: stesso istante, la fine non si sposta."""
    ns = NightSetup(end_event=EndEvent.NAUTICAL, end_offset_min=0)
    f = night_frame.frame(CASA, "2026-12-12", ns, -12.0)
    assert f.flats.start == f.end.at
    assert not f.end.flat_cut


def test_a_night_starting_after_the_dawn_has_no_flats():
    f = night_frame.frame(CASA, "2026-12-12", NightSetup(start_offset_min=900), -10.0)
    assert f.flats.miss == FlatMiss.BEFORE_START


def test_without_a_sunrise_the_flats_run_to_the_window_s_end():
    """Tromso a dicembre: il Sole sale a -5 ma non sorge, i flat durano fino a mezzogiorno."""
    f = night_frame.frame(TROMSO, "2026-12-21", NightSetup(), -5.0)
    assert f.flats.miss is None
    assert f.flats.end == f.window_start + dt.timedelta(hours=f.hours)
    assert f.flats.start < f.flats.end


def test_oslo_in_june_never_reaches_minus_ten_and_tromso_in_december_never_rises_to_minus_two():
    f = night_frame.frame(OSLO, "2026-06-21", NightSetup(), -10.0)
    assert f.flats.miss == FlatMiss.NEVER_BELOW
    assert not f.end.flat_cut
    f = night_frame.frame(TROMSO, "2026-12-21", NightSetup(), -2.0)
    assert f.flats.miss == FlatMiss.NEVER_ABOVE


def test_the_night_in_progress_runs_until_its_uncut_end():
    """Durante i flat la notte e' ancora quella: `night_of` non sente il taglio."""
    flat = dt.datetime(2026, 12, 13, 7, 0, tzinfo=ROMA)
    assert night_frame.night_of(CASA, flat, NightSetup()) == "2026-12-12"


# --- il campo del piano -------------------------------------------------------------------------


def _riga(key: str, band: MoonBand, shown: int, binning: int = 1) -> Line:
    return Line(key, key.upper(), band, 300.0, binning, 3600.0, 0.0, 3600.0, shown)


HA = _riga("ha", MoonBand.NARROW, 4)
L = _riga("l", MoonBand.BROAD, 0)
R2 = _riga("r", MoonBand.BROAD, 1, binning=2)
OIII = _riga("oiii", MoonBand.OIII, 5)


def _blocco(*righe: Line) -> SimpleNamespace:
    return SimpleNamespace(bands=[SimpleNamespace(rows=[(x, 3) for x in righe])])


def _notte(flat_min: float | None = None, minuti: int = 30, miss: FlatMiss | None = None):
    start = dt.datetime(2026, 12, 13, 5, 50, tzinfo=UTC)
    flats = night_flats.SkyFlats(-10.0, start, start + dt.timedelta(minutes=minuti), 301.2, miss)
    return SimpleNamespace(
        setup=SimpleNamespace(flat_min=flat_min),
        sky=SimpleNamespace(frame=SimpleNamespace(flats=flats)),
    )


def test_the_series_puts_broad_filters_first_once_each_with_their_binning():
    blocchi = [_blocco(HA, L), _blocco(OIII, R2, HA)]
    campo = night_answer._flat_sky(_notte(), blocchi, True)
    assert campo == {
        "sole_deg": -10.0,
        "altezza_deg": 80.0,
        "azimut_deg": 301.2,
        "serie": [
            {"filtro": "L", "binning": 1},
            {"filtro": "R", "binning": 2},
            {"filtro": "HA", "binning": 1},
            {"filtro": "OIII", "binning": 1},
        ],
    }


def test_only_the_filters_that_fit_the_setup_s_minutes_and_always_one():
    blocchi = [_blocco(L, R2, HA, OIII)]

    def quanti(flat_min):
        return len(night_answer._flat_sky(_notte(flat_min), blocchi, True)["serie"])

    assert (quanti(None), quanti(0), quanti(10), quanti(14), quanti(60)) == (4, 4, 3, 2, 1)


def test_without_a_wheel_one_entry_per_binning_and_no_filter():
    campo = night_answer._flat_sky(_notte(), [_blocco(L, HA, R2)], False)
    assert campo["serie"] == [{"binning": 1}, {"binning": 2}]


def test_no_blocks_or_no_flats_tonight_is_no_field():
    assert night_answer._flat_sky(_notte(), [], True) is None
    assert night_answer._flat_sky(_notte(miss=FlatMiss.NEVER_BELOW), [_blocco(L)], True) is None
    nessuno = SimpleNamespace(setup=None, sky=SimpleNamespace(frame=SimpleNamespace(flats=None)))
    assert night_answer._flat_sky(nessuno, [_blocco(L)], True) is None


def test_the_warnings_say_the_cut_and_why_no_flats_in_short():
    def avvisi(miss, cut, deg=-10.0):
        start = None if miss else T0
        flats = night_flats.SkyFlats(deg, start, start, 0.0, miss)
        frame = SimpleNamespace(flats=flats, end=SimpleNamespace(flat_cut=cut))
        return night_answer._flat_warnings(SimpleNamespace(sky=SimpleNamespace(frame=frame)))

    assert avvisi(None, True) == ["Fine anticipata: flat al cielo, Sole a -10°."]
    assert avvisi(None, False) == []
    assert avvisi(FlatMiss.NEVER_BELOW, False, -7.5) == [
        "Niente flat al cielo: Sole mai sotto -7,5°."
    ]
    assert avvisi(FlatMiss.NEVER_ABOVE, False) == ["Niente flat al cielo: Sole mai sopra -10°."]
    assert avvisi(FlatMiss.COVERED, False) == [
        "Niente flat al cielo: il cielo opposto al Sole sta dietro gli ostacoli del sito."
    ]
    assert avvisi(FlatMiss.BEFORE_START, False) == [
        "Niente flat al cielo: Sole a -10° prima dell'avvio."
    ]


def test_sky_flats_take_no_time_inside_the_night():
    """Con i flat al cielo i flat stanno dopo la fine: non tolgono tempo libero."""
    lo = dt.datetime(2026, 12, 12, 17, 0, tzinfo=UTC)
    hi = lo + dt.timedelta(hours=10)

    def libero(flats):
        buio = SimpleNamespace(starts_at=lo, ends_at=hi, kind=SimpleNamespace(value="dark"))
        frame = SimpleNamespace(
            start=SimpleNamespace(at=lo), end=SimpleNamespace(at=hi), bands=(buio,), flats=flats
        )
        t = SimpleNamespace(start_min=0, change_min=0, close_min=0)
        ns = SimpleNamespace(flat_on=True, flat_min=10.0)
        blocco = SimpleNamespace(start=lo, end=lo + dt.timedelta(hours=1))
        return night_block.totals([blocco], SimpleNamespace(frame=frame), t, ns, 3).free_s

    cielo = night_flats.SkyFlats(-10.0, hi, hi, 0.0, None)
    assert libero(None) == 9 * 3600 - 30 * 60
    assert libero(cielo) == 9 * 3600
