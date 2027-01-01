"""I minimi delle binarie a eclisse di una notte (passo 44.6.2, piano-della-notte.md «Ricerca»):
l'ora prevista vista dalla Terra, il blocco intero, la zona del flip, il filtro, il piano."""

import datetime as dt
from dataclasses import replace

import numpy as np
import pytest
from astropy import units as u
from astropy.coordinates import EarthLocation, SkyCoord
from astropy.time import Time

from astrolog.clock import iso_z
from astrolog.db.connect import connect
from astrolog.ephemeris import bodies
from astrolog.site_of import home_site
from astrolog.spine import (
    night_block,
    night_plan,
    night_setup,
    research_moving,
    research_words,
    rig_filters,
    rig_wheel,
    rigs,
)
from astrolog.spine import research_events as minima
from astrolog.spine.gear_create import create_filter
from astrolog.spine.night_compose import Block
from astrolog.spine.night_light import NightWeather
from astrolog.spine.night_sky import Line, shown
from astrolog.spine.night_view import planned
from astrolog.vocab.filters import MoonBand
from group_bench import luogo
from night_bench import nella_ruota, setup
from test_api_night_plan import ADESSO, PIANO, _istante, _oggetti
from test_api_night_plan import TEMPI as TEMPI_PIENI

GIORNO = "2026-12-24"
TEMPI = {"cool_s": 600, "slew_s": 180, "focus_s": 180, "flip_pause_min": 5, "flip_max_min": 10}
MEZZANOTTE = dt.datetime(2026, 12, 24, 23, 0, tzinfo=dt.UTC)
NON_CHIESTI = research_moving.Gap.NOT_ASKED
SENZA_ALTRI = {
    "moving_gap": NON_CHIESTI,
    "transit_gap": minima.Gap.NOT_ASKED,
    "visit_gap": minima.Gap.NOT_ASKED,
    "campaign_gap": minima.Gap.NOT_ASKED,
    "supernova_gap": minima.Gap.NOT_ASKED,
}
# Al meridiano di Arcugnano a mezzanotte circa, alta: il transito cade nel mezzo del buio.
RA, DEC = 88.0, 50.0
CIRCOMPOLARE = (300.0, 80.0)  # transita di giorno: alta tutta la notte, senza zona del flip


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    yield c
    c.close()


def _setup(db, *filtri, **notte):
    """Un setup mono coi filtri dati (nome, banda) e i tempi della notte."""
    rig, key = setup(db)
    night_setup.write(db, key, TEMPI | notte)
    for n, (nome, banda) in enumerate(filtri or (("L", "L"),)):
        f = db.execute(
            "INSERT INTO filters(name, passband, created_at) VALUES(?, ?, 'ora')", (nome, banda)
        ).lastrowid
        db.execute(
            "INSERT INTO rig_parts(rig_id, kind, position, piece_id, frames)"
            " VALUES(?, 'filter', ?, ?, 0)",
            (rig, n, f),
        )
    return rig, key


def _jd(t):
    return t.timestamp() / 86400 + 2440587.5


def _sole(t):
    """Dalla Terra al Sole, au."""
    return bodies.astrometric("sun", [t]).position.au[:, 0]


def _stella(db, nome, minimo, *, dove=(RA, DEC), eclisse_h=3.0, periodo=5.0, anno=2015, **altro):
    """Una stella col minimo visto dalla Terra a `minimo`, effemeridi esatte."""
    luce = float(
        minima.light_time_d(np.array([dove[0]]), np.array([dove[1]]), _sole(MEZZANOTTE))[0]
    )
    riga = {
        "name": nome,
        "kind": "minimo",
        "t0_jd": _jd(minimo) - luce - 1000 * periodo,
        "t0_err_d": 0.0,
        "period_d": periodo,
        "period_err_d": 0.0,
        "last_year": anno,
        "ra_deg": dove[0],
        "dec_deg": dove[1],
        "type": "EA",
        "mag_max": 10.0,
        "mag_min": 11.0,
        "duration_d": None if eclisse_h is None else eclisse_h / 24,
    } | altro
    return db.execute(
        f"INSERT INTO periodic_stars ({', '.join(riga)})"  # noqa: S608 - nostre colonne
        f" VALUES ({', '.join(':' + k for k in riga)})",
        riga,
    ).lastrowid


def _notte(db, key, giorno=GIORNO):
    return night_plan.research(db, key, home_site(db), giorno)


def _solo(db, key):
    (c,) = _notte(db, key).candidates
    return c.event


def _min(delta):
    return delta.total_seconds() / 60


@pytest.mark.parametrize("dove", [(42.23, 69.63), (270.0, -23.4), (90.0, 23.4), (180.0, 0.0)])
@pytest.mark.parametrize("mese", [3, 6, 12])
def test_the_light_time_from_the_sun_agrees_with_astropy(dove, mese):
    """HJD piu' questo = l'ora della Terra; astropy da' il contrario, dal centro della Terra."""
    t = dt.datetime(2026, mese, 21, 0, 0, tzinfo=dt.UTC)
    nostro = minima.light_time_d(np.array([dove[0]]), np.array([dove[1]]), _sole(t))[0]
    stella = SkyCoord(*dove, unit="deg")
    centro = EarthLocation.from_geocentric(0, 0, 0, unit=u.m)
    loro = Time(t).light_travel_time(stella, "heliocentric", location=centro).to_value(u.day)
    assert nostro == pytest.approx(-loro, abs=1 / 86400)


def test_every_cycle_of_a_short_period_is_predicted_with_its_growing_error(db):
    _stella(db, "corta", MEZZANOTTE, periodo=0.25, eclisse_h=None)
    _stella(db, "incerta", MEZZANOTTE, t0_err_d=0.003, period_err_d=4e-6)
    _stella(db, "fuori", MEZZANOTTE + dt.timedelta(days=2))
    righe = minima.stars(db, minima.MINIMUM)
    ore = dt.timedelta(hours=7)
    p = minima.predicted(righe, MEZZANOTTE - ore, MEZZANOTTE + ore, MEZZANOTTE)
    assert list(p.star) == [0, 0, 0, 1]
    assert list(p.cycle) == [999, 1000, 1001, 1000]
    assert np.allclose((p.at_jd - _jd(MEZZANOTTE)) * 24, [-6, 0, 6, 0], atol=1e-4)
    # a contatto un quarto di periodo per ramo; per l'altra mezza eclisse e due sigma
    assert p.half_d[:3] == pytest.approx([0.25 / 4] * 3)
    assert p.half_d[3] == pytest.approx(1.5 / 24 + 2 * np.hypot(0.003, 1000 * 4e-6))


def test_a_contact_pair_never_takes_under_an_hour_per_branch(db):
    _stella(db, "corta", MEZZANOTTE, periodo=0.1, eclisse_h=None)
    righe = minima.stars(db, minima.MINIMUM)
    p = minima.predicted(righe, MEZZANOTTE, MEZZANOTTE + dt.timedelta(hours=1), MEZZANOTTE)
    assert p.half_d == pytest.approx([1 / 24])


def test_the_block_holds_the_eclipse_and_an_hour_of_base_where_the_night_allows(db):
    _, key = _setup(db)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    e = _solo(db, key)
    assert abs(_min(e.at - MEZZANOTTE)) < 0.02
    assert (_min(e.at - e.first), _min(e.last - e.at)) == (pytest.approx(90), pytest.approx(90))
    assert 150 <= _min(e.at - e.start) < 155 and 150 <= _min(e.end - e.at) < 155
    assert e.flip is False and e.last_year == 2015


def _fine_del_buio(n):
    """L'ultimo istante di buio della notte: li' finisce un blocco, prima della fine del setup."""
    i = n.sky.index(MEZZANOTTE)
    while n.sky.sky[i].value == "dark":
        i += 1
    return n.sky.at(i)


@pytest.mark.parametrize("margine_min, entra", [(125, True), (112, False)])
def test_near_the_end_the_base_shrinks_to_half_an_hour_then_the_star_is_out(db, margine_min, entra):
    """Mezza eclisse 90 minuti: 125 di posto lasciano 35 di base, 112 meno di 30."""
    _, key = _setup(db)
    fine = _fine_del_buio(_notte(db, key))
    _stella(db, "RZ Cas", fine - dt.timedelta(minutes=margine_min), dove=CIRCOMPOLARE)
    n = _notte(db, key)
    assert [c.event.end for c in n.candidates] == ([fine] if entra else [])


def test_a_contact_pair_s_block_is_what_must_be_shot_without_a_base(db):
    """Mai ferma: nessun tratto fuori eclisse da riprendere, il blocco e' mezzo periodo."""
    _, key = _setup(db)
    _stella(db, "W UMa", MEZZANOTTE, dove=CIRCOMPOLARE, periodo=0.4, eclisse_h=None)
    e = _solo(db, key)
    assert 144 <= _min(e.at - e.start) < 149 and 144 <= _min(e.end - e.at) < 149


def test_the_base_never_starts_before_the_setup_is_ready(db):
    """Buio gia' da ore, ma la camera si raffredda ancora: il blocco parte dopo."""
    _, key = _setup(db, cool_s=18000)
    n = _notte(db, key)
    primo = n.sky.at(minima.night_compose.bounds(n.sky, n.timing)[0])
    _stella(db, "RZ Cas", primo + dt.timedelta(minutes=129), dove=CIRCOMPOLARE)
    assert _solo(db, key).start == primo


def test_the_prediction_s_error_widens_what_must_be_shot(db):
    _, key = _setup(db)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE, t0_err_d=20 / 1440)
    e = _solo(db, key)
    assert _min(e.at - e.first) == pytest.approx(130)
    assert _min(e.error) == pytest.approx(20)
    assert _min(e.at - e.start) >= 190


def test_a_short_eclipse_takes_an_hour_per_branch_at_least(db):
    _, key = _setup(db)
    fine = _fine_del_buio(_notte(db, key))
    _stella(db, "corta", fine - dt.timedelta(minutes=55), dove=CIRCOMPOLARE, eclisse_h=0.5)
    assert _notte(db, key).candidates == ()
    db.execute("DELETE FROM periodic_stars")
    _stella(db, "corta", fine - dt.timedelta(minutes=65), dove=CIRCOMPOLARE, eclisse_h=0.5)
    assert _solo(db, key).end == fine


@pytest.mark.parametrize("dove", [(RA, -25.0), (RA + 150, 20.0)])
def test_a_star_low_for_a_part_of_it_stays_out(db, dove):
    _, key = _setup(db)
    _stella(db, "bassa", MEZZANOTTE, dove=dove)
    assert _notte(db, key).candidates == ()


def _transito(db, key):
    """Il transito della stella al meridiano di mezzanotte, da una sua riga di prova."""
    _stella(db, "prova", MEZZANOTTE + dt.timedelta(hours=3), eclisse_h=1.0)
    (c,) = _notte(db, key).candidates
    db.execute("DELETE FROM periodic_stars")
    return c.transit


@pytest.mark.parametrize("verso", [-1, 1])
def test_without_the_flip_the_series_stops_short_of_its_zone(db, verso):
    """Zona: 5 minuti prima del transito, 10 dopo; il cambio (6 minuti) sta fuori anche lui."""
    _, key = _setup(db)
    tr = _transito(db, key)
    # mezza eclisse 60: restano fra 30 e 60 minuti di base dal lato del meridiano
    _stella(db, "RZ Cas", tr + verso * dt.timedelta(minutes=115), eclisse_h=2.0)
    e = _solo(db, key)
    assert e.flip is False
    if verso > 0:
        assert 16 <= _min(e.start - tr) <= 21
        assert _min(e.end - e.at) >= 120
    else:
        assert 5 <= _min(tr - e.end) <= 10
        assert _min(e.at - e.start) >= 120


@pytest.mark.parametrize("verso", [-1, 1])
@pytest.mark.parametrize("minuti, entra", [(95, False), (62, None)])
def test_the_flip_in_the_base_needs_the_setup_s_yes_and_in_the_eclipse_never(
    db, verso, minuti, entra
):
    """A 95 minuti dal transito la zona sta nei 30 di base: solo col Si'; a 62 tocca l'eclisse."""
    _, key = _setup(db)
    tr = _transito(db, key)
    _stella(db, "RZ Cas", tr + verso * dt.timedelta(minutes=minuti), eclisse_h=2.0)
    assert _notte(db, key).candidates == ()
    night_setup.write(db, key, TEMPI | {"research_flip": True})
    con = _notte(db, key).candidates
    assert [c.event.flip for c in con] == ([True] if entra is False else [])


def test_with_the_flip_a_block_clear_of_the_meridian_says_no(db):
    _, key = _setup(db, research_flip=True)
    tr = _transito(db, key)
    _stella(db, "RZ Cas", tr + dt.timedelta(hours=4), eclisse_h=2.0)
    assert _solo(db, key).flip is False


@pytest.mark.parametrize("dal_meridiano_min", [-122, 135.5])
def test_the_flip_at_the_block_s_edge_is_said(db, dal_meridiano_min):
    """La zona a cavallo della fine del blocco, e quella che finisce dentro il cambio di prima."""
    _, key = _setup(db, research_flip=True)
    tr = _transito(db, key)
    _stella(db, "RZ Cas", tr + dt.timedelta(minutes=dal_meridiano_min), eclisse_h=2.0)
    assert _solo(db, key).flip is True


def test_unwritten_flip_numbers_leave_the_meridian_alone(db):
    _, key = _setup(db)
    night_setup.write(db, key, {})
    regole = _notte(db, key).rules
    assert night_block.flip_zone(regole.setup, MEZZANOTTE) == (MEZZANOTTE, MEZZANOTTE)
    assert night_block.flip_zone(regole.setup, None) is None


def test_the_least_followed_first_then_the_highest(db):
    _, key = _setup(db)
    _stella(db, "nota", MEZZANOTTE, dove=CIRCOMPOLARE, anno=2020)
    _stella(db, "bassa", MEZZANOTTE, dove=(300.0, 78.0), anno=2008)
    _stella(db, "alta", MEZZANOTTE, dove=(300.0, 85.0), anno=2008)
    assert [c.name for c in _notte(db, key).candidates] == ["alta", "bassa", "nota"]


@pytest.mark.parametrize(
    "filtri, atteso",
    [
        ((("L", "L"), ("Johnson V", "UNKNOWN"), ("G", "G")), "Johnson V"),
        ((("R", "R"), ("G", "G"), ("L", "L")), "L"),
        ((("R", "R"), ("G", "G"), ("Ha", "HA")), "G"),
        ((("R", "R"), ("B", "B")), "R"),
        ((("L1", "L"), ("L2", "L")), "L1"),
        ((("B", "B"), ("Ha", "HA"), ("UV", "UNKNOWN")), None),
    ],
)
def test_the_series_takes_v_then_clear_then_green_then_red(db, filtri, atteso):
    rig, key = _setup(db, *filtri)
    f = minima.series_filter(db, rig, key, True)
    assert (f and f.name) == atteso


def test_a_filter_n_i_n_a_does_not_have_is_never_chosen(db):
    """Il plugin rifiuta tutta la sequenza per un filtro fuori ruota (ProfileDevices.cs)."""
    rig, key = _setup(db, ("L", "L"), ("R", "R"))
    rig_wheel.from_nina(db, key, ["R", "Ha"], "ora")
    assert rig_filters.read(db, key)
    f = minima.series_filter(db, rig, key, True)
    assert f is not None and f.name == "R"


def test_a_mono_camera_never_takes_the_colour_matrix(db):
    """Anche con un posto vuoto nella ruota, dove una camera a colori riprenderebbe."""
    rig, key = setup(db)
    rig_wheel.from_nina(db, key, ["Open", "Ha"], "ora")
    assert minima.series_filter(db, rig, key, True) is None


def test_a_setup_said_without_wheel_does_not_ask_n_i_n_a_s_places(db):
    """«Senza ruota» vince sui posti detti prima dal profilo: resta il filtro del setup."""
    rig, key = _setup(db, ("L", "L"))
    rig_wheel.from_nina(db, key, ["Ha"], "ora")
    db.execute(
        "INSERT INTO rig_parts(rig_id, kind, position, piece_id, frames)"
        " SELECT ?, 'filter', 9, id, 0 FROM filters WHERE name = 'L'"
        " AND id NOT IN (SELECT piece_id FROM rig_parts WHERE rig_id = ? AND kind = 'filter')",
        (rig, rig),
    )
    assert minima.series_filter(db, rig, key, True) is None
    f = minima.series_filter(db, rig, key, False)
    assert f is not None and f.name == "L"


@pytest.mark.parametrize("nata", [False, True])
@pytest.mark.parametrize(
    "ruota, posto",
    [(("L", "Ha"), "L"), (("Open", "Dual"), "Open"), (("R", "Ha"), None)],
)
def test_a_colour_camera_shoots_through_the_place_with_all_the_light(db, ruota, posto, nata):
    """notte-col-plugin.md par. 6: l'OSC sta su L o Open, mai su R, anche senza un suo frame."""
    rig, key = setup(db, colore=True)
    if nata:
        create_filter(db, "OSC", "OSC", "ora", standard="osc")
    rig_wheel.from_nina(db, key, ruota, "ora")
    f = minima.series_filter(db, rig, key, True)
    assert (f and (f.name, f.passband)) == (posto and ("OSC", "OSC"))
    assert (rig_wheel.names(db, key, True, None) or {}).get("osc") == posto


@pytest.mark.parametrize("banda, atteso", [("L", "OSC"), ("R", None)])
def test_a_colour_camera_s_wheel_written_by_hand_counts_too(db, banda, atteso):
    rig, key = setup(db, colore=True)
    vetri = [create_filter(db, "Mio", banda, "ora"), create_filter(db, "Ha", "HA", "ora")]
    rig_wheel.choose(db, rig, vetri, "ora")
    f = minima.series_filter(db, rig, key, True)
    assert (f and f.name) == atteso


def test_a_filter_of_another_band_called_osc_is_never_the_matrix(db):
    rig, key = setup(db, colore=True)
    create_filter(db, "OSC", "HA", "ora")
    rig_wheel.from_nina(db, key, ["L"], "ora")
    assert minima.series_filter(db, rig, key, True) is None


def test_a_setup_nobody_gave_a_filter_shoots_without_naming_one(db):
    rig, key = setup(db, ruota=None)
    f = minima.series_filter(db, rig, key, False)
    assert f is not None and (f.key, f.name, f.passband) == ("", "", "NONE")
    luogo_ = _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    (c,) = _notte(db, key).candidates
    assert (c.project_id, c.lines[0].filter_key, c.lines[0].filter_name) == (luogo_, "", None)


def test_why_no_minimum_was_looked_for(db):
    _, key = _setup(db, ("Ha", "HA"))
    assert _notte(db, key).gap == minima.Gap.NO_LIST
    _stella(db, "RZ Cas", MEZZANOTTE)
    n = _notte(db, key)
    assert (n.gap, n.candidates) == (minima.Gap.NO_FILTER, ())


def test_the_exposure_of_measured_frames_asks_for_both_magnitudes(db, monkeypatch):
    _, key = _setup(db)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    portata, chieste = minima.research_exposure.Reach(1.0, 1.0, 8.0), []

    def posa(*chiesta):
        chieste.append(chiesta)
        return 42

    monkeypatch.setattr(minima.research_exposure, "reach", lambda *a: portata)
    monkeypatch.setattr(minima.research_exposure, "start_exposure", posa)
    (c,) = _notte(db, key).candidates
    e, riga = c.event, c.lines[0]
    evento_s, blocco_s = ((z - a).total_seconds() for a, z in ((e.first, e.last), (e.start, e.end)))
    assert chieste == [(portata, *e.magnitudes, evento_s, True)]
    assert e.computed is True
    assert riga == Line(
        riga.filter_key, "L", MoonBand.BROAD, 42.0, 2,
        goal_s=blocco_s, done_s=0.0, to_shoot_s=blocco_s, shown=shown("L"), passband="L",
    )  # fmt: skip


def test_a_candidate_carries_its_sky_and_no_star_frames(db):
    _, key = _setup(db)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    n = _notte(db, key)
    (c,) = n.candidates
    celle = len(n.sky.instants)
    assert c.stars == ()
    assert c.up.all() and [len(x) for x in (c.up, c.walled, c.roofed)] == [celle] * 3
    assert not c.walled.any() and not c.roofed.any()  # nessun orizzonte ne' bordo alto scritti
    assert not c.allowed.all() and c.allowed.any()  # alta sempre, ma di giorno non si riprende
    assert (type(c.panel), c.panel_count, c.closes, len(c.alt)) == (int, 1, False, celle)


def test_a_saved_block_holds_its_minimum_edges_in(db):
    n = _notte(db, _tre(db))
    a = n.candidates[0]
    blocco, secondo = minima.block_of(a), dt.timedelta(seconds=1)
    for campo, verso in (("start", 1), ("end", -1)):
        sul_bordo = replace(blocco, **{campo: a.event.at})
        assert minima.live([a], [sul_bordo], 0) == ([blocco], [])
        fuori = replace(blocco, **{campo: a.event.at + verso * secondo})
        assert minima.live([a], [fuori], 0) == ([], [fuori])


def test_the_series_has_one_row_and_no_dither_nor_autofocus(db):
    _, key = _setup(db, dither_s=20, focus_every_h=2)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    n = _notte(db, key)
    (c,) = n.candidates
    (riga,) = c.lines
    assert (riga.exposure_s, riga.binning, riga.filter_name) == (60.0, 1, "L")
    assert (n.setup.dither_s, n.setup.focus_every_h) == (None, None)
    assert not {"dither_s", "focus_every_h"} & set(n.timing.missing)
    assert "download_s" in n.timing.missing
    (b,) = n.fill(n.candidates, [])
    assert (b.kind, b.start, b.end) == ("minimo", c.event.start, c.event.end)
    fasce = minima.night_compose.per_round(c.lines)
    assert fasce == {"l": 1}


def _tre(db):
    """Tre minimi: A e B si toccano, C sta da solo; A e' la meno seguita."""
    _, key = _setup(db)
    _stella(db, "A", MEZZANOTTE - dt.timedelta(hours=2), dove=CIRCOMPOLARE, eclisse_h=1, anno=2001)
    _stella(db, "B", MEZZANOTTE - dt.timedelta(hours=1), dove=(290, 80), eclisse_h=1, anno=2002)
    _stella(db, "C", MEZZANOTTE + dt.timedelta(hours=3), dove=(310, 80), eclisse_h=1, anno=2003)
    return key


def _nomi(n, blocchi):
    return [n.candidate(b).name for b in blocchi]


def test_the_plan_takes_who_fits_whole_in_the_proposals_order(db):
    n = _notte(db, _tre(db))
    assert _nomi(n, n.fill(n.candidates, [])) == ["A", "C"]
    b = next(c for c in n.candidates if c.name == "B")
    assert _nomi(n, n.fill(n.candidates, [minima.block_of(b)])) == ["B", "C"]


@pytest.mark.parametrize("stacco_min, quanti", [(6, 2), (5, 1)])
def test_two_events_keep_the_change_between_them(db, stacco_min, quanti):
    n = _notte(db, _tre(db))
    a, c = n.candidates[0], n.candidates[2]
    dopo = replace(
        c.event,
        start=a.event.end + dt.timedelta(minutes=stacco_min),
        end=a.event.end + dt.timedelta(hours=2),
    )
    vicini = [a, replace(c, event=dopo)]
    assert len(n.fill(vicini, [])) == quanti
    assert len(n.fill(vicini[::-1], [])) == quanti


def _meteo(n, cattive):
    """Una previsione con le celle `cattive` non adatte."""
    male = np.zeros(len(n.sky.instants), dtype=bool)
    male[cattive] = True
    return replace(n.sky, weather=NightWeather(np.full(len(male), 90.0), male, ()))


def test_poor_hours_give_way_and_are_used_only_when_nobody_else_can(db):
    n = _notte(db, _tre(db))
    a = n.candidates[0].event
    prima = n.sky.index(a.start)
    sky = _meteo(n, slice(prima, prima + 1))  # solo A perde la prima cella
    assert _nomi(n, minima.fill(sky, n.candidates, [], n.rules)) == ["B", "C"]
    tutto = _meteo(n, slice(None))
    assert _nomi(n, minima.fill(tutto, n.candidates, [], n.rules)) == ["A", "C"]


def test_a_saved_minimum_follows_the_prediction_and_is_never_cut(db):
    n = _notte(db, _tre(db))
    a, _, c = n.candidates
    vecchio = replace(minima.block_of(a), start=a.event.start - dt.timedelta(minutes=30))
    sparito = Block("minimo.99.1", "minimo", 99, 1, c.event.start, c.event.end)
    saved = night_plan.Saved((vecchio, sparito, minima.block_of(c)), None, "ora", None)
    tenuti, tolti = night_plan.live(n, saved)
    assert tenuti == [minima.block_of(a), minima.block_of(c)]
    assert tolti == [sparito]
    # il cambio cresciuto fino a toccare il secondo: tolto intero, mai accorciato
    secondi = (c.event.start - a.event.end).total_seconds()
    dentro, _ = minima.live(n.candidates, saved.blocks, secondi)
    assert len(dentro) == 2
    dentro, fuori = minima.live(n.candidates, saved.blocks, secondi + 1)
    assert (dentro, fuori) == ([minima.block_of(a)], [sparito, minima.block_of(c)])


def test_the_plugin_is_told_of_an_exposure_not_computed_in_full(db):
    n = replace(_notte(db, _tre(db)), **SENZA_ALTRI)
    blocchi, tolti = planned(n, night_plan.Saved((minima.block_of(n.candidates[0]),), None, "", ""))
    assert research_words.warnings(n, blocchi, tolti) == [
        "Posa dai dati del setup, 60 s al massimo: AstroLog non ha ancora misurato"
        " abbastanza frame di questo setup con quel filtro."
    ]


def test_an_event_is_added_at_its_hour_and_never_dragged(db):
    n = _notte(db, _tre(db))
    a, b, c = n.candidates
    act, ask = night_plan.act, night_plan.Ask
    messo = act(db, n, night_plan.Action.ADD, ask(project_id=b.project_id, panel=b.panel))
    assert messo.blocks == (replace(minima.block_of(b), by_hand=True),)
    with pytest.raises(night_plan.PlanError, match="no_room"):
        act(db, n, night_plan.Action.ADD, ask(project_id=a.project_id, panel=a.panel))
    ora = {"start": c.event.start, "end": c.event.end}
    with pytest.raises(night_plan.PlanError, match="fixed_hour"):
        act(db, n, night_plan.Action.PUT, ask(block_id=messo.blocks[0].id, **ora))
    assert _nomi(n, act(db, n, night_plan.Action.COMPLETE, ask()).blocks) == ["B", "C"]
    assert _nomi(n, act(db, n, night_plan.Action.REDO, ask()).blocks) == ["A", "C"]


def test_the_two_plans_of_a_night_do_not_touch_each_other(db):
    key = _tre(db)
    ricerca, foto = _notte(db, key), night_plan.night(db, key, home_site(db), GIORNO)
    night_plan.for_plugin(db, ricerca)
    assert night_plan.load(db, foto.key) is None
    night_plan.for_plugin(db, foto)
    assert len(night_plan.load(db, ricerca.key).blocks) == 2
    assert night_plan.load(db, foto.key).blocks == ()


def test_a_setup_gone_has_no_minima(db):
    _tre(db)
    n = _notte(db, "Nessuna|Camera|1.0")
    assert (n.candidates, n.gap, n.kind) == ((), None, "ricerca")


def test_a_night_without_dark_has_no_minima(db):
    _, key = _setup(db, cool_s=120000)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    assert _notte(db, key).candidates == ()


def test_the_wheel_said_absent_needs_no_filter_name(db):
    rig, key = _setup(db, ("Ha", "HA"))
    rigs.declare_no_wheel(db, rig)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    n = _notte(db, key)
    assert n.gap == minima.Gap.NO_FILTER  # il vetro montato resta stretto: niente fotometria
    assert iso_z(n.sky.instants[0]).startswith(GIORNO)


@pytest.fixture
def app(client_vuoto, db, monkeypatch):
    """L'app e il suo database, nel pomeriggio della notte del 12."""
    monkeypatch.setattr("astrolog.api.night_plan.now_iso", lambda: ADESSO)
    monkeypatch.setattr("astrolog.spine.night_plan.now_iso", lambda: ADESSO)
    for nome, banda in (("L", "L"), ("Ha", "HA")):
        create_filter(db, nome, banda, "ora")
    return client_vuoto, db


def _minimo(conn, nome="RZ Cas", ora="2026-12-12T23:00:00+00:00", anno=2008):
    """Una binaria sempre alta, col minimo primario all'ora data (a meno della luce, 8 minuti)."""
    return conn.execute(
        "INSERT INTO periodic_stars (kind, name, t0_jd, t0_err_d, period_d, period_err_d,"
        " last_year, ra_deg, dec_deg, type, mag_max, mag_min, duration_d)"
        " VALUES ('minimo', ?, ?, 0, 5, 0, ?, 300, 80, 'EA', 10, 11, 0.125)",
        (nome, _jd(dt.datetime.fromisoformat(ora)) - 5000, anno),
    ).lastrowid


def test_the_plugin_reads_a_research_night(app):
    """notte-col-plugin.md par. 4 e 6: un minimo per blocco, senza progetto, guida e flip sempre
    presenti; anche un setup senza progetti; il piano Deep sky non ha quei campi."""
    client, conn = app
    rig, key = setup(conn)
    night_setup.write(conn, key, TEMPI_PIENI)
    filtro = conn.execute("SELECT id FROM filters WHERE name = 'L'").fetchone()[0]
    conn.execute(
        "INSERT INTO rig_parts(rig_id, kind, position, piece_id, frames)"
        " VALUES(?, 'filter', 0, ?, 0)",
        (rig, filtro),
    )
    _minimo(conn)
    chiesta = {
        "setup_id": rig,
        "notte": "ricerca",
        "nina": {"lat": 45.5455, "lon": 11.5354, "filtri": nella_ruota("L", "Ha")},
    }
    r = client.post(PIANO, json=chiesta)
    assert r.status_code == 200, r.text
    piano = r.json()
    assert piano["blocchi"], piano["avvisi"]
    (b,) = piano["blocchi"]
    assert (b["tipo"], b["nome"], b["progetto_id"]) == ("minimo", "RZ Cas", None)
    assert (b["guida"], b["flip"]) == (True, False)
    assert (b["picco_pct"], b["sfocare"]) == (45, False)
    assert (b["ra_deg"], b["dec_deg"]) == (300, 80)
    (fascia,) = b["fasce"]
    assert fascia["righe"] == [{"posa_s": 60, "binning": 1, "pose_per_giro": 1, "filtro": "L"}]
    durata = _istante(b["fine"]) - _istante(b["inizio"])
    assert dt.timedelta(hours=5) <= durata <= dt.timedelta(hours=5, minutes=10)
    (avviso,) = piano["avvisi"]
    assert avviso.startswith("Posa dai dati del setup, 60 s al massimo")
    assert client.post(PIANO, json={"setup_id": rig}).status_code == 422  # niente progetti
    _oggetti(conn, 1, ottica="Altra", camera="Altra")
    foto = client.post(PIANO, json={}).json()["blocchi"]
    assert foto and not {"guida", "flip"} & set(foto[0])


def test_a_colour_camera_without_an_archive_gets_its_minima_through_l(app):
    """notte-col-plugin.md par. 6: la matrice sul posto L, prima di ogni frame OSC."""
    client, conn = app
    rig, key = setup(conn, colore=True)
    night_setup.write(conn, key, TEMPI_PIENI)
    _minimo(conn)
    casa = {"lat": 45.5455, "lon": 11.5354, "filtri": nella_ruota("L", "Ha")}
    piano = client.post(PIANO, json={"setup_id": rig, "notte": "ricerca", "nina": casa}).json()
    righe = [r for b in piano["blocchi"] for f in b["fasce"] for r in f["righe"]]
    assert [r["filtro"] for r in righe] == ["L"], piano["avvisi"]
    assert not any("ruota" in a for a in piano["avvisi"])


@pytest.mark.parametrize(
    "tipi, blocchi, avvisi",
    [
        (["minimo"], 1, []),
        (["minimo", "minimo"], 1, ["Tipo di Ricerca sconosciuto: minimo."]),
        (
            ["neo", "transito", "variabile"],
            0,
            [
                "Manca l'elenco degli esopianeti: scaricalo in AstroLog, Ricerca.",
                "Manca l'elenco delle variabili: scaricalo in AstroLog, Ricerca.",
                "Mancano NEO e comete: scaricali in AstroLog, Ricerca.",
            ],
        ),
        (
            ["boh", "minimo", "boh"],
            1,
            ["Tipo di Ricerca sconosciuto: boh."],
        ),
        ([], 0, ["Nessun tipo di Ricerca scelto: il piano non ha blocchi."]),
        (
            ["supernova", "campagna"],
            0,
            [
                "Niente campagne AAVSO: serve la chiave del Target Tool, in AstroLog, Impostazioni,"
                " Servizi.",
                "Manca l'elenco delle supernove: scaricalo in AstroLog, Ricerca.",
            ],
        ),
    ],
)
def test_the_research_plan_holds_the_kinds_asked(app, tipi, blocchi, avvisi):
    client, conn = app
    rig, key = setup(conn, ruota=None)
    rigs.declare_no_wheel(conn, rig)
    night_setup.write(conn, key, TEMPI_PIENI)
    _minimo(conn)
    casa = {"lat": 45.5455, "lon": 11.5354}
    chiesta = {"setup_id": rig, "notte": "ricerca", "tipi": tipi, "nina": casa}
    piano = client.post(PIANO, json=chiesta).json()
    assert len(piano["blocchi"]) == blocchi
    assert [a for a in piano["avvisi"] if not a.startswith("Posa dai dati")] == avvisi


@pytest.mark.parametrize("tipi, dice", [(["neo"], False), (["neo", "minimo"], True), (None, True)])
def test_the_lacks_of_the_minima_are_said_only_to_who_asks_for_them(app, tipi, dice):
    client, conn = app
    rig, _ = setup(conn)
    chiesta = {"setup_id": rig, "notte": "ricerca"} | ({} if tipi is None else {"tipi": tipi})
    avvisi = client.post(PIANO, json=chiesta).json()["avvisi"]
    assert any("binarie a eclisse" in a for a in avvisi) is dice


def test_the_kinds_asked_are_the_contract_s_and_the_night_keeps_its_own(db):
    """notte-col-plugin.md par. 4: i sette tipi; senza `tipi` niente cambia."""
    assert list(research_words.KINDS) == [
        "transito", "minimo", "variabile", "campagna", "supernova", "neo", "cometa"
    ]  # fmt: skip
    n = _notte(db, _tre(db))
    saved = night_plan.Saved(tuple(n.fill(n.candidates, [])), None, "ora", None)
    note: list[str] = []
    muta = replace(n, **SENZA_ALTRI)  # mai scaricati, e nessuno li ha chiesti
    assert research_words.asked(n, saved, None, note) == (muta, saved) and note == []
    altra, vuoto = research_words.asked(n, saved, ["neo"], note)
    assert (altra.gap, vuoto.blocks, note) == (minima.Gap.NOT_ASKED, (), [])
    assert research_words.warnings(altra, [], []) == [
        "Mancano NEO e comete: scaricali in AstroLog, Ricerca."
    ]
    persi = [minima.block_of(c) for c in n.candidates[:2]]
    assert research_words.warnings(replace(n, **SENZA_ALTRI), [], persi) == [
        "Blocchi tolti: 2, l'evento non si riprende per intero."
    ]


def test_the_research_plan_says_what_it_lacks_and_what_it_lost(app):
    client, conn = app
    rig, key = setup(conn, ruota=None)
    rigs.declare_no_wheel(conn, rig)
    night_setup.write(conn, key, TEMPI_PIENI)
    casa = {"lat": 45.5455, "lon": 11.5354}
    chiesta = {"setup_id": rig, "notte": "ricerca", "nina": casa}

    def avvisi():
        return client.post(PIANO, json=chiesta).json()["avvisi"]

    assert avvisi() == ["Manca l'elenco delle binarie a eclisse: scaricalo in AstroLog, Ricerca."]
    _minimo(conn, ora="2026-12-12T11:30:00+00:00")
    assert avvisi() == ["Niente minimi: stanotte nessuno si riprende per intero."]
    _minimo(conn, "U Cep")  # il piano vuoto e mai toccato si ricompone
    assert len(client.post(PIANO, json=chiesta).json()["blocchi"]) == 1
    conn.execute("DELETE FROM periodic_stars WHERE name = 'U Cep'")
    assert "Blocchi tolti: 1, l'evento non si riprende per intero." in avvisi()
    conn.execute(
        "INSERT INTO rig_parts(rig_id, kind, position, piece_id, frames)"
        " SELECT ?, 'filter', 0, id, 0 FROM filters WHERE name = 'Ha'",
        (rig,),
    )
    assert "Niente minimi: serve un filtro V, L, G o R nella ruota del setup." in avvisi()


def test_the_plan_says_its_kind_the_ask_s_one(app):
    """Issue #162 (par. 6, `notte.tipo`): sempre quello della richiesta, assente = deepsky. Senza
    l'elenco delle binarie la Ricerca non ha blocchi, lo dice, e non tocca il piano Deep sky."""
    client, conn = app
    rig, _ = _oggetti(conn, 1)
    assert client.post(PIANO, json={"setup_id": rig}).json()["notte"]["tipo"] == "deepsky"
    conn.execute("DELETE FROM night_plans")
    r = client.post(PIANO, json={"setup_id": rig, "notte": "ricerca"})
    assert r.status_code == 200, r.text
    piano = r.json()
    assert (piano["notte"]["tipo"], piano["blocchi"]) == ("ricerca", [])
    assert any(a.startswith("Manca l'elenco delle binarie a eclisse") for a in piano["avvisi"])
    assert [r[0] for r in conn.execute("SELECT kind FROM night_plans")] == ["ricerca"]
    assert client.post(PIANO, json={"setup_id": rig, "notte": "boh"}).status_code == 422
