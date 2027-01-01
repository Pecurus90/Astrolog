"""Le visite alle variabili lente (passo 44.6.5, ricerca.md): chi aspetta, quando torna, i frame,
il posto nella notte, la pagina e il plugin."""

import datetime as dt
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from astrolog.db.connect import connect
from astrolog.site_of import home_site
from astrolog.spine import (
    announced_arrival,
    night_plan,
    research_plan,
    research_search,
    research_view,
    research_visits,
    research_words,
)
from astrolog.spine import research_events as events
from astrolog.spine import research_moving as events_moving
from astrolog.spine.night_view import planned
from group_bench import luogo
from test_api_night_plan import PIANO
from test_research_events import CIRCOMPOLARE, GIORNO, MEZZANOTTE, _jd, _stella
from test_research_events import _setup as _setup_con
from test_research_tonight import _posa

ORA = dt.timedelta(hours=1)
MIN = dt.timedelta(minutes=1)
RICERCA = "/api/v1/research/tonight"
MEZZOGIORNO = dt.datetime(2026, 12, 24, 11, tzinfo=dt.UTC)


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    yield c
    c.close()


@pytest.fixture
def client(client_vuoto, monkeypatch):
    """L'app nel pomeriggio della notte del 24."""
    for modulo in ("api", "spine"):
        monkeypatch.setattr(f"astrolog.{modulo}.night_plan.now_iso", lambda: "2026-12-24T16:00:00Z")
    return client_vuoto


def _setup(db, *filtri, **notte):
    """Il setup con un V: senza filtro una stella rossa non si misura."""
    return _setup_con(db, *(filtri or (("V", "G"),)), **notte)


def _mira(db, nome="R Leo", *, dove=CIRCOMPOLARE, periodo=320.0, fase=0.0, **altro):
    """Una Mira a quella frazione del suo ciclo, a mezzogiorno del 24."""
    riga = {
        "kind": "variabile", "name": nome, "t0_jd": _jd(MEZZOGIORNO) - (10 + fase) * periodo,
        "period_d": periodo, "ra_deg": dove[0], "dec_deg": dove[1], "mag_max": 11.0,
        "mag_min": 15.0, "type": "M",
    } | altro  # fmt: skip
    return db.execute(
        f"INSERT INTO periodic_stars ({', '.join(riga)})"  # noqa: S608 - nostre colonne
        f" VALUES ({', '.join(':' + k for k in riga)})",
        riga,
    ).lastrowid


def _notte(db, key, giorno=GIORNO):
    return night_plan.research(db, key, home_site(db), giorno)


def _visite(db, key, giorno=GIORNO):
    return [c.name for c in _notte(db, key, giorno).candidates if c.visit]


def _fatta(db, nome, sera):
    db.execute("INSERT INTO research_done VALUES ('variabile', ?, 'x', ?)", (nome, sera))


@pytest.mark.parametrize("fase, mag", [(0.0, 11.0), (0.25, 13.0), (0.5, 15.0), (0.75, 13.0)])
def test_where_its_cycle_puts_it(db, fase, mag):
    _mira(db, fase=fase)
    (r,) = events.stars(db, "variabile")
    chiara, attesa, debole = research_visits.tonight(r, MEZZOGIORNO)
    assert attesa == pytest.approx(mag, abs=0.01)
    assert chiara <= attesa <= debole


@pytest.mark.parametrize(
    "cicli, chiara, debole",
    [
        (0, 11.812, 14.188),  # massimo appena visto: poco piu' di una magnitudine per parte
        (2, 11.442, 14.558),
        (625, 11.0, 15.0),  # tre quarti di ciclo: tutta l'escursione
    ],
)
def test_the_older_the_maximum_the_wider_the_night_s_range(db, cicli, chiara, debole):
    """Un quarto di ciclo dopo il massimo, a mag 13; il cammino casuale cresce con la radice."""
    _mira(db, periodo=100.0, mag_max=11.0, mag_min=15.0)
    db.execute("UPDATE periodic_stars SET t0_jd = ?", (_jd(MEZZOGIORNO) - (cicli + 0.25) * 100,))
    (r,) = events.stars(db, "variabile")
    prima, attesa, dopo = research_visits.tonight(r, MEZZOGIORNO)
    assert attesa == pytest.approx(13, abs=1e-6)
    assert (prima, dopo) == pytest.approx((chiara, debole), abs=0.001)


def test_a_visit_is_three_frames_in_whole_steps_of_the_grid(db):
    _, key = _setup(db, download_s=10)
    _mira(db)
    (c,) = _notte(db, key).candidates
    v = c.visit
    assert (v.exposure_s, v.length, v.computed) == (60, 5 * MIN, False)
    assert not research_visits.guided(v, v.exposure_s)
    assert (v.type, v.period_d, v.magnitudes, v.cadence_days, v.last) == (
        "M", 320.0, (11.0, 15.0), 10, None,
    )  # fmt: skip


def test_long_frames_take_more_steps_and_the_guide(db, monkeypatch):
    _, key = _setup(db)
    _mira(db, fase=0.5)
    luce = events.research_exposure.Reach(full_s=1.0, snr_1s=1e9, fwhm_px=3.0)
    luce = replace(luce, snr_1s=30 * 10 ** (0.4 * 12))  # debole: serve tutta
    monkeypatch.setattr(events.research_exposure, "reach", lambda *_: luce)
    (c,) = _notte(db, key).candidates
    assert (c.visit.exposure_s, c.visit.length) == (300, 15 * MIN)
    assert research_visits.guided(c.visit, c.visit.exposure_s) and c.visit.computed


@pytest.mark.parametrize(
    "mag, posa", [(9.5, None), (10.5, 15), (11.0, 20), (12.0, 60), (15.5, 60), (17.0, None)]
)
def test_without_measured_frames_the_cards_give_the_exposure(db, mag, posa):
    """Piu' chiara vuole meno, oltre il minuto non si va."""
    _, key = _setup(db)
    db.execute("UPDATE instruments SET e_per_adu = 0.5 WHERE kind = 'camera'")
    _mira(db, mag_max=mag, mag_min=mag)
    assert [c.visit.exposure_s for c in _notte(db, key).candidates] == (
        [] if posa is None else [posa]
    )


def test_the_exposure_spares_the_brightest_it_may_be_and_measures_where_it_should_be(
    db, monkeypatch
):
    """Una Mira non tiene il passo: non satura se e' avanti; il lato debole non la esclude."""
    _, key = _setup(db)
    chiesti = []
    monkeypatch.setattr(
        events.research_exposure,
        "start_exposure",
        lambda r, chiara, debole, s, stacked: chiesti.append((round(chiara, 1), round(debole, 1))),
    )
    for fase in (0.25, 0.0, 0.5):
        db.execute("DELETE FROM periodic_stars")
        _mira(db, fase=fase)
        assert _visite(db, key) == []
    assert chiesti == [(11.0, 13.0), (11.0, 11.0), (13.6, 15.0)]


def test_a_star_comes_back_when_its_cadence_has_passed(db):
    """Ogni dieci giorni: ripresa il 15 torna il 25; quella di stanotte resta nel suo piano."""
    _, key = _setup(db)
    _mira(db)
    _fatta(db, "R Leo", "2026-12-15")
    assert _visite(db, key) == []
    assert _visite(db, key, "2026-12-25") == ["R Leo"]
    _fatta(db, "R Leo", "2026-12-25")
    assert _visite(db, key, "2026-12-25") == ["R Leo"]
    assert _visite(db, key, "2026-12-26") == []


def test_who_is_followed_first_by_how_late_then_who_changes_the_most(db):
    _, key = _setup(db)
    for nome, campi in {
        "cambia poco": {"mag_min": 12.5},
        "cambia molto": {"mag_min": 17.0},
        "in ritardo": {},
        "appena": {"mag_min": 17.0},
    }.items():
        _mira(db, nome, **campi)
    _fatta(db, "in ritardo", "2026-11-24")
    _fatta(db, "appena", "2026-12-14")
    assert _visite(db, key) == ["in ritardo", "appena", "cambia molto", "cambia poco"]
    v = [c.visit for c in _notte(db, key).candidates]
    assert (v[0].last, v[0].late, v[1].late, v[2].late) == ("2026-11-24", 3, 1, 1)


def test_a_plan_takes_everyone_followed_and_five_new_ones(db):
    _, key = _setup(db)
    for k in range(7):
        _mira(db, f"nuova {k}")
        _mira(db, f"seguita {k}")
        _fatta(db, f"seguita {k}", "2026-12-01")
    n = _notte(db, key)
    assert len(n.offered) == 14
    presi = [c.name for c in n.automatic]
    assert [x for x in presi if x.startswith("nuova")] == [f"nuova {k}" for k in range(5)]
    assert len(presi) == 12
    blocchi = n.fill(n.automatic, [])
    assert len(blocchi) == 12
    for a, b in zip(blocchi, blocchi[1:], strict=False):
        assert b.start - a.end >= 6 * MIN


VELOCE = {"type": "HADS", "period_d": 0.1, "mag_max": 10.0, "mag_min": 10.5}  # 2 h 24


def test_a_fast_one_asks_for_a_whole_cycle_with_the_guide(db):
    """Un ciclo intero ha un massimo a qualunque ora cominci; 100 punti, quindi 87 s l'uno."""
    _, key = _setup(db, download_s=10)
    _mira(db, "veloce", **VELOCE)
    (c,) = _notte(db, key).candidates
    v = c.visit
    assert (v.length, v.exposure_s, v.most_s) == (145 * MIN, 60, 77)
    assert (v.tonight, v.cadence_days) == (None, 730)
    assert research_visits.guided(v, v.exposure_s)


def test_a_slow_camera_shortens_the_frames_of_a_short_cycle(db):
    """Cento punti in 58 minuti: 34 s l'uno, 20 dei quali di scaricamento."""
    _, key = _setup(db, download_s=20)
    _mira(db, "breve", **VELOCE | {"period_d": 0.04})
    (c,) = _notte(db, key).candidates
    assert (c.visit.exposure_s, c.visit.most_s) == (10, 16)


def test_a_fast_one_is_exposed_for_all_its_range_and_its_curve(db, monkeypatch):
    _, key = _setup(db)
    _mira(db, "veloce", **VELOCE)
    chiesti = []
    monkeypatch.setattr(
        events.research_exposure, "start_exposure", lambda r, *cosa, soft: chiesti.append(cosa)
    )
    assert _visite(db, key) == []
    luce = events.research_exposure.Reach(full_s=1.0, snr_1s=1e9, fwhm_px=3.0)
    monkeypatch.setattr(events.research_exposure, "reach", lambda *_: luce)
    assert _visite(db, key) == []
    assert chiesti == [(10.0, 10.5, pytest.approx(4320))] * 2


def test_a_fast_one_too_bright_for_the_setup_stays_out(db):
    """Senza frame misurati valgono le schede anche per una serie."""
    _, key = _setup(db)
    db.execute("UPDATE instruments SET e_per_adu = 1 WHERE kind = 'camera'")
    _mira(db, "chiara", type="HADS", periodo=0.1, mag_max=7.0, mag_min=7.4)
    _mira(db, "giusta", type="HADS", periodo=0.1, mag_max=10.0, mag_min=10.5)
    assert [c.name for c in _notte(db, key).candidates] == ["giusta"]


@pytest.mark.parametrize("periodo, secondi", [(0.6, 300), (0.3, 260), (0.25, 216)])
def test_a_series_around_a_maximum_has_a_hundred_points_a_cycle_or_fifty(db, periodo, secondi):
    """260 minuti: di un ciclo di 14 ore sono 30 punti: per un massimo se ne vogliono 50."""
    _, key = _setup(db)
    _rr(db, "RR", MEZZANOTTE, period_d=periodo)
    (c,) = _notte(db, key).candidates
    assert c.visit.most_s == secondi


@pytest.mark.parametrize(
    "ruota, attese",
    [
        (((("IR-Cut", "OSC_UVIR"),)), {"cefeide": "IR-Cut"}),
        ((("IR-Cut", "OSC_UVIR"), ("B", "B")), {"cefeide": "IR-Cut", "Mira": "B", "SRB": "B"}),
        ((("L", "L"),), {"cefeide": "L"}),
        ((("L", "L"), ("B", "B")), {"cefeide": "L", "Mira": "B", "SRB": "B"}),
        ((("L", "L"), ("G", "G"), ("B", "B")), {"cefeide": "L", "Mira": "G", "SRB": "G"}),
        ((("L", "L"), ("V", "V")), {"cefeide": "V", "Mira": "V", "SRB": "V"}),
        ((("L", "L"), ("R", "R"), ("Ic", "Ic")), {"cefeide": "L", "Mira": "Ic", "SRB": "Ic"}),
    ],
)
def test_a_red_star_is_never_shot_without_a_filter(db, ruota, attese):
    """AAVSO 8.3: su una stella rossa la luce intera da' una misura sbagliata."""
    _, key = _setup(db, *ruota)
    _mira(db, "Mira")
    _mira(db, "SRB", type="SRB", periodo=100.0)
    _mira(db, "cefeide", type="DCEP", period_d=5.4, mag_max=11.0, mag_min=11.8)
    assert {c.name: c.lines[0].filter_name for c in _notte(db, key).candidates} == attese


@pytest.mark.parametrize("mono", [True, False, None])
def test_a_setup_without_filters_and_its_wheel_by_its_camera(db, monkeypatch, mono):
    """Senza ruota ne' filtri si riprende a luce intera: una rossa mai, se la camera e' mono."""
    chiesti = []
    nudo = SimpleNamespace(mono=mono, filters=())
    monkeypatch.setattr(events, "rig_filters", lambda *_: nudo)
    monkeypatch.setattr(events.rig_wheel, "matrix", lambda *_: None)
    monkeypatch.setattr(events.rig_wheel, "names", lambda _, *cosa: chiesti.append(cosa))
    rossa = events.series_filter(db, 1, "k", False, order=events.RED_STAR)
    assert (rossa is None) == (mono is True)
    assert events.series_filter(db, 1, "k", False).name == ""
    events.series_filter(db, 1, "k", True)
    assert chiesti == [("k", mono is False, None)]


def test_slow_and_fast_come_in_turn(db):
    _, key = _setup(db)
    for k in range(3):
        _mira(db, f"lenta {k}")
    _mira(db, "veloce", **VELOCE)
    _mira(db, "cefeide", type="DCEP", period_d=5.4, mag_max=11.0, mag_min=11.8)
    _mira(db, "rv", type="RVA", period_d=80.0, mag_max=11.0, mag_min=12.0)
    _rr(db, "RR", MEZZANOTTE)
    attese = ["lenta 0", "rv", "veloce", "RR", "lenta 1", "cefeide", "lenta 2"]
    assert _visite(db, key) == attese


def test_a_fast_one_is_done_only_when_its_cycle_is_covered(db):
    rig, key = _setup(db)
    _mira(db, "veloce", **VELOCE)
    (b,) = night_plan.opened(db, _notte(db, key)).blocks
    meta = {"block": "variabile", "object_name": "veloce", "setup_id": rig, "exposure_s": 300.0}

    def fatta():
        return db.execute("SELECT COUNT(*) FROM research_done").fetchone()[0]

    for k in range(26):  # 2 h 10 su 2 h 25: ancora meno di nove decimi
        announced_arrival.arrive(db, _posa(b.start + 5 * k * MIN, id=str(k), **meta))
    assert fatta() == 0
    announced_arrival.arrive(db, _posa(b.start + 130 * MIN, id="ultima", **meta))
    assert fatta() == 1


RR = {"type": "RRAB", "period_d": 0.6, "mag_max": 10.5, "mag_min": 11.5}


def _rr(db, nome, quando, **altro):
    """Una RR Lyrae col massimo a quell'ora, visto dalla Terra."""
    riga = events.stars(db, "variabile")
    chi = _mira(db, nome, **RR | altro)
    (r,) = [x for x in events.stars(db, "variabile") if x["id"] == chi]
    luce = float(events._seen_from_earth([r], MEZZANOTTE)[0])
    db.execute("UPDATE periodic_stars SET t0_jd = ? WHERE id = ?", (_jd(quando) - luce - 6, chi))
    assert len(riga) == len(events.stars(db, "variabile")) - 1
    return chi


def test_an_rr_lyrae_is_shot_around_its_maximum_and_nowhere_else(db):
    """Un'ora e 24 di errore per parte, un'ora di salita prima, mezz'ora dopo."""
    _, key = _setup(db)
    _rr(db, "RR", MEZZANOTTE)
    n = _notte(db, key)
    (c,) = n.candidates
    v = c.visit
    assert abs(v.peak - MEZZANOTTE) < dt.timedelta(seconds=1)
    assert (v.tonight, v.cadence_days, v.length) == (None, 730, 260 * MIN)
    (b,) = n.fill(n.automatic, [])
    assert b.start in (MEZZANOTTE - 145 * MIN, MEZZANOTTE - 144 * MIN)
    assert b.end >= MEZZANOTTE + 114 * MIN
    spostato = replace(b, start=b.start + 5 * MIN, end=b.end + 5 * MIN)
    assert events_moving.held(n.sky, c, b) == b and events_moving.held(n.sky, c, spostato) is None
    assert research_visits.guided(v, v.exposure_s)


def test_the_series_wants_every_cell_of_its_block_and_no_other(db):
    _, key = _setup(db)
    _rr(db, "RR", MEZZANOTTE)
    n = _notte(db, key)
    (c,) = n.candidates
    (r,) = events.stars(db, "variabile")
    giuste = c.allowed[:, 0]
    celle = np.flatnonzero(giuste)
    assert len(celle) == 260 // 5 + 1
    nudo = replace(c.visit, peak=None)
    trovata, sole = research_visits._around(nudo, giuste, r, n.sky, c.alt)
    assert (trovata, sole.tolist()) == (c.visit, giuste.tolist())
    for k in (celle[0], celle[-1]):
        senza = giuste.copy()
        senza[k] = False
        assert research_visits._around(nudo, senza, r, n.sky, c.alt)[0] is None
    (v,) = research_view.page(n, night_plan.opened(db, n))["visits"]
    assert abs(dt.datetime.fromisoformat(v["peak"]) - MEZZANOTTE) < 1 * MIN


def test_an_rr_lyrae_whose_maximum_does_not_fit_whole_stays_out(db):
    _, key = _setup(db)
    n = _notte(db, key)
    buio = np.flatnonzero(events.night_of(n.sky, n.site, n.rules).dark)
    primo, ultimo = n.sky.at(int(buio[0])), n.sky.at(int(buio[-1]))
    for nome, quando in {
        "presto": primo + 140 * MIN, "tardi": ultimo - 110 * MIN,
        "prima": primo + 150 * MIN, "dopo": ultimo - 120 * MIN,
    }.items():  # fmt: skip
        _rr(db, nome, quando)
    assert sorted(_visite(db, key)) == ["dopo", "prima"]


def test_of_two_maxima_the_highest_one(db):
    """Periodo di sei ore, stella che culmina a mezzanotte e un quarto: vince il massimo vicino."""
    _, key = _setup(db)
    _rr(db, "corta", MEZZANOTTE - 3 * ORA, type="RRC", period_d=0.25, dove=(88.0, 70.0))
    (c,) = _notte(db, key).candidates
    alto = max((MEZZANOTTE - 3 * ORA, MEZZANOTTE + 3 * ORA), key=lambda t: -abs(t - c.transit))
    assert abs(c.visit.peak - alto) < 5 * MIN


def test_an_rr_lyrae_chooses_its_hour_before_those_that_have_many(db):
    _, key = _setup(db)
    for k in range(5):
        _mira(db, f"lenta {k}", mag_min=17.0)
    _rr(db, "RR", MEZZANOTTE)
    n = _notte(db, key)
    assert [c.name for c in n.candidates][:2] == ["lenta 0", "RR"]
    blocchi = n.fill(n.automatic, [])
    assert "RR" in [n.candidate(b).name for b in blocchi]
    assert len(blocchi) == 5


def test_a_star_low_all_night_or_up_too_little_is_not_there(db):
    _, key = _setup(db)
    _mira(db, "bassa", dove=(88.0, -30.0))
    _mira(db, "alta", dove=(88.0, 50.0))
    assert _visite(db, key) == ["alta"]


@pytest.mark.parametrize(
    "ruota, gap",
    [((("L", "L"),), None), ((("Ha", "HA"),), events.Gap.NO_FILTER)],
)
def test_what_a_setup_lacks_is_said(db, ruota, gap):
    _, key = _setup(db, *ruota)
    assert _notte(db, key).visit_gap == events.Gap.NO_LIST
    _mira(db)
    assert _notte(db, key).visit_gap == gap


def test_a_night_without_room_has_no_visit(db):
    _, key = _setup(db, cool_s=120000)
    _mira(db)
    assert (_visite(db, key), _notte(db, key).visit_gap) == ([], None)


def test_a_candidate_is_the_star_s_sky_inside_the_setup_s_night(db):
    """Cinque ore per raffreddare la camera: la stella e' gia' alta, il primo blocco no."""
    _, key = _setup(db, cool_s=18000)
    _mira(db, dove=(88.0, 20.0))
    n = _notte(db, key)
    (c,) = n.candidates
    notte = events.night_of(n.sky, n.site, n.rules)
    dentro = np.zeros(len(n.sky.instants), dtype=bool)
    dentro[slice(*notte.edges)] = True
    assert (c.up & notte.dark & ~dentro).any() and (~c.up & notte.dark & dentro).any()
    assert (c.allowed[:, 0] == (c.up & notte.dark & dentro)).all()
    assert (c.walled.any(), c.roofed.any(), c.stars) == (False, False, ())
    assert (c.panel, c.panel_count, c.closes) == (0, 1, False)
    assert c.alt[n.sky.index(c.transit)] == pytest.approx(c.alt.max(), abs=0.1)


def test_a_block_as_long_as_the_star_s_night_does_not_fit_one_step_less_does(db):
    _, key = _setup(db)
    _mira(db, dove=(88.0, 20.0))
    (c,) = _notte(db, key).candidates
    passi = int(np.count_nonzero(c.allowed))
    db.execute("DELETE FROM periodic_stars")
    for nome, k in (("intera", passi), ("un passo meno", passi - 1)):
        periodo = (k * 5 - 1) / 1440
        _mira(db, nome, dove=(88.0, 20.0), **VELOCE | {"period_d": periodo})
    assert _visite(db, key) == ["un passo meno"]


def test_the_setup_s_own_frames_in_its_filter_give_the_exposure(db, monkeypatch):
    rig, key = _setup(db, download_s=45)
    _mira(db, "troppo debole", mag_max=17.0, mag_min=19.0)
    _mira(db)
    chiesti = []
    monkeypatch.setattr(events.research_exposure, "reach", lambda _, *cosa: chiesti.append(cosa))
    (c,) = _notte(db, key).candidates  # la prima non si fa, la seconda si'
    assert chiesti == [(rig, "V")] * 2  # per le rosse e per le altre
    assert c.visit.length == 10 * MIN  # tre volte 60 s piu' 45 di scaricamento
    luce = events.research_exposure.Reach(full_s=1.0, snr_1s=1e9, fwhm_px=3.0)
    monkeypatch.setattr(events.research_exposure, "reach", lambda *_: luce)
    n = _notte(db, key)
    (b, *_) = research_view.page(n, night_plan.opened(db, n))["visit_blocks"]
    assert (b["exposure_from"], b["binning"]) == ("frames", 1)
    monkeypatch.setattr(events.research_exposure, "reach", lambda *_: replace(luce, fwhm_px=8.0))
    n = _notte(db, key)
    (b, *_) = research_view.page(n, night_plan.opened(db, n))["visit_blocks"]
    assert b["binning"] == 2


def test_a_visit_takes_the_hours_a_minimum_leaves(db):
    _, key = _setup(db)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    _mira(db)
    n = _notte(db, key)
    blocchi = n.fill(n.automatic, [])
    assert sorted(b.kind for b in blocchi) == ["minimo", "variabile"]
    assert n.fill(n.offered, blocchi) == blocchi  # una visita a stella


@pytest.mark.parametrize(
    "passi, resta", [(-3, True), (-2, True), (-1, False), (0, False), (1, False), (2, True)]
)
def test_a_saved_visit_keeps_a_change_from_each_side_of_the_others(db, passi, resta):
    """Cinque minuti di cambio e blocchi di cinque: due passi bastano giusti, uno no."""
    _, key = _setup(db)
    _mira(db, "ferma")
    _mira(db, "mossa")
    n = _notte(db, key)
    b, x = sorted(n.fill(n.offered, []), key=lambda b: b.project_id)
    da = MEZZANOTTE + passi * 5 * MIN
    b = replace(b, start=MEZZANOTTE, end=MEZZANOTTE + 5 * MIN)
    x = replace(x, start=da, end=da + 5 * MIN)
    vivi, tolti = research_plan.live(n.sky, n.candidates, [b, x], 300)
    assert (x in vivi, x in tolti, b in vivi) == (resta, not resta, True)


def test_three_frames_make_a_visit_done_and_it_keeps_its_block(db):
    rig, key = _setup(db)
    _mira(db)
    n = _notte(db, key)
    (b,) = night_plan.opened(db, n).blocks
    meta = {"block": "variabile", "object_name": "R Leo", "setup_id": rig, "exposure_s": 60.0}
    for k in range(3):
        assert db.execute("SELECT COUNT(*) FROM research_done").fetchone()[0] == 0
        announced_arrival.arrive(db, _posa(b.start + k * MIN, id=str(k), **meta))
    fatte = [tuple(r) for r in db.execute("SELECT kind, name, night_date FROM research_done")]
    assert fatte == [("variabile", "R Leo", GIORNO)]
    n = _notte(db, key)
    vivi, tolti = night_plan.live(n, night_plan.load(db, n.key))
    assert ([x.id for x in vivi], tolti) == ([b.id], [])


def test_the_page_says_who_is_due_and_what_is_planned(db):
    _, key = _setup(db)
    chi = _mira(db, fase=0.25)
    _fatta(db, "R Leo", "2026-12-01")
    n = _notte(db, key)
    p = research_view.page(n, night_plan.opened(db, n))
    (v,), (b,) = p["visits"], p["visit_blocks"]
    comune = {
        "kind": "variabile", "star_id": chi, "name": "R Leo", "type": "M", "period_d": 320.0,
        "mag_max": 11.0, "mag_min": 15.0, "peak": None, "cadence_days": 10, "last": "2026-12-01",
    }  # fmt: skip
    for x in (v, b):
        assert {k: x[k] for k in comune} == comune
        assert (x["tonight"]["bright"], x["tonight"]["faint"]) == (11.0, 15.0)
    assert (v["planned"], v["room"], b["exposure_s"], b["exposure_from"]) == (
        True, False, 60, "start",
    )  # fmt: skip
    assert (p["visit_gap"], p["visits_dropped"], p["dropped"], p["moving_dropped"]) == (
        None,
        0,
        0,
        0,
    )
    assert (p["blocks"], p["moving_blocks"]) == ([], [])


def test_a_saved_visit_no_longer_due_is_counted_apart(db):
    _, key = _setup(db)
    _mira(db)
    n = _notte(db, key)
    piano = night_plan.opened(db, n)
    _fatta(db, "R Leo", "2026-12-23")
    dopo = _notte(db, key)
    p = research_view.page(dopo, piano)
    assert (p["visits_dropped"], p["dropped"], p["moving_dropped"]) == (1, 0, 0)
    _, tolti = planned(dopo, piano)
    muta = replace(
        dopo, gap=events.Gap.NOT_ASKED, transit_gap=events.Gap.NOT_ASKED,
        moving_gap=research_words.moving.Gap.NOT_ASKED, campaign_gap=events.Gap.NOT_ASKED,
        supernova_gap=events.Gap.NOT_ASKED,
    )  # fmt: skip
    assert research_words.warnings(muta, [], tolti) == [
        "Niente variabili: stanotte nessuna aspetta una visita da questo setup.",
        "Blocchi tolti: 1, variabili che non sono piu' da riprendere.",
    ]


def test_the_words_for_the_variables(db):
    _, key = _setup(db)
    n = _notte(db, key)

    def dice(**campi):
        return research_words._no_visit(replace(n, **campi))

    assert dice() == ["Manca l'elenco delle variabili: scaricalo in AstroLog, Ricerca."]
    assert dice(visit_gap=events.Gap.NOT_ASKED) == []
    assert dice(visit_gap=events.Gap.NO_FILTER) == [
        "Niente variabili: serve un filtro V, L, G, B, R o I nella ruota del setup."
    ]
    assert "da confermare in Attrezzatura" in dice(visit_gap=events.Gap.WAITING)[0]
    _mira(db)
    assert research_words._no_visit(_notte(db, key)) == []


def test_the_page_drags_a_visit_and_the_plugin_gets_it(client, db):
    rig, _ = _setup(db)
    _mira(db)
    db.commit()

    def chiedi(**altro):
        r = client.post(RICERCA, json={"setup_id": rig, "night_id": GIORNO, **altro})
        return r.json() if r.status_code == 200 else r.json()["detail"]["code"]

    (b,) = chiedi()["visit_blocks"]
    dopo = (dt.datetime.fromisoformat(b["start"]) + 2 * ORA).isoformat()
    (mosso,) = chiedi(action="put", block_id=b["id"], start=dopo)["visit_blocks"]
    assert dt.datetime.fromisoformat(mosso["start"]) == dt.datetime.fromisoformat(dopo)
    (corto,) = chiedi(action="exposure", block_id=b["id"], exposure_s=20)["visit_blocks"]
    assert (corto["exposure_s"], corto["exposure_from"]) == (20, "hand")
    assert corto["exposure_most_s"] == 100  # tre frame nei cinque minuti del blocco
    assert chiedi(action="exposure", block_id=b["id"], exposure_s=101) == "bad_exposure"
    assert chiedi(action="remove", block_id=b["id"])["visit_blocks"] == []
    di_nuovo = {"action": "add", "kind": "variabile", "star_id": b["star_id"]}
    assert len(chiedi(**di_nuovo)["visit_blocks"]) == 1
    assert chiedi(action="redo", kinds=["minimo"])["visit_blocks"] == []
    assert len(chiedi(action="redo", kinds=["variabile"])["visit_blocks"]) == 1

    casa = {"lat": 45.5455, "lon": 11.5354}
    chiesta = {"setup_id": rig, "notte": "ricerca", "night_id": GIORNO, "nina": casa}
    piano = client.post(PIANO, json={**chiesta, "tipi": ["variabile"]}).json()
    (v,) = piano["blocchi"]
    assert (v["tipo"], v["nome"], v["guida"], v["flip"]) == ("variabile", "R Leo", False, False)
    assert "preparazione" not in v
    assert v["progetto_id"] is None
    assert not any("ariabil" in a for a in piano["avvisi"])

    (b,) = chiedi()["visit_blocks"]
    for posa, guida in ((61, True), (60, False)):  # la posa mandata decide, anche a mano
        chiedi(action="exposure", block_id=b["id"], exposure_s=posa)
        (v,) = client.post(PIANO, json={**chiesta, "tipi": ["variabile"]}).json()["blocchi"]
        assert (v["fasce"][0]["righe"][0]["posa_s"], v["guida"]) == (posa, guida)


def test_the_plugin_guides_a_whole_cycle(client, db):
    rig, _ = _setup(db)
    _mira(db, "veloce", **VELOCE)
    db.commit()
    casa = {"lat": 45.5455, "lon": 11.5354}
    chiesta = {"setup_id": rig, "notte": "ricerca", "night_id": GIORNO, "nina": casa}
    (v,) = client.post(PIANO, json={**chiesta, "tipi": ["variabile"]}).json()["blocchi"]
    assert (v["tipo"], v["guida"], v["flip"]) == ("variabile", True, False)
    assert (v["posa_max_s"], v["sfocare"]) == (87, False)
    assert v["preparazione"] < v["inizio"]


def test_a_magnitude_is_the_same_a_cycle_later(db):
    _mira(db, fase=0.3)
    (r,) = events.stars(db, "variabile")
    poi = MEZZOGIORNO + dt.timedelta(days=320)
    assert research_visits.tonight(r, MEZZOGIORNO)[1] == pytest.approx(
        research_visits.tonight(r, poi)[1], abs=1e-6
    )


@pytest.mark.parametrize("scritto", ["omi Cet", "omicron cet", "Mira", "\u03bf Cet"])
def test_a_variable_is_found_however_written(db, scritto):
    _mira(db, "omi Cet")
    _mira(db, "khi Cyg")
    assert research_search.star_named(db, scritto)["name"] == "omi Cet"
    for chi in ("chi Cyg", "khi cyg", "\u03c7 Cyg"):
        assert research_search.star_named(db, chi)["name"] == "khi Cyg"


@pytest.mark.parametrize(
    "scritto, nome",
    [
        ("theta Aps", "tet Aps"),
        ("θ Aps", "tet Aps"),
        ("tet Aps", "tet Aps"),
        ("ξ Cyg", "ksi Cyg"),
        ("XI Cyg", "XI Cyg"),
    ],
)
def test_a_greek_letter_is_found_as_the_catalogue_shortens_it(db, scritto, nome):
    """XI Cyg e' un'altra stella, non la lettera greca."""
    for stella in ("tet Aps", "ksi Cyg", "XI Cyg"):
        _mira(db, stella)
    assert research_search.star_named(db, scritto)["name"] == nome


def test_a_name_says_whether_the_star_is_due_or_when_it_comes_back(db):
    _, key = _setup(db)
    chi = _mira(db)
    _mira(db, "bassa", dove=(88.0, -30.0))
    vuoto = night_plan.Saved((), None, "x", None)

    def cerca(nome="R Leo"):
        r = research_search.search(db, _notte(db, key), vuoto, nome)
        assert (r["kind"], r["name"], r["tonight"], r["miss"], r["next"]) == (
            "variabile", nome, None, None, None,
        )  # fmt: skip
        return r["done"], r["due"], r["back"]

    assert cerca() == (None, chi, None)
    assert cerca("bassa") == (None, None, None)
    _fatta(db, "R Leo", "2026-12-14")
    assert cerca() == ("2026-12-14", chi, None)
    _fatta(db, "R Leo", "2026-12-15")
    assert cerca() == ("2026-12-15", None, "2026-12-25")
    _fatta(db, "bassa", "2026-12-14")
    assert cerca("bassa") == ("2026-12-14", None, None)
