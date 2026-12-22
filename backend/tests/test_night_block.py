"""Il blocco del Piano della notte (piano-della-notte.md, "La linea del tempo", "Conflitti in
rosso", "Totali ed export"; tavola v97 470-506, 674-684): fasce, conto, perche', conflitti, flip,
totali. Numeri e istanti: le parole le scrive la pagina."""

import datetime as dt
from dataclasses import replace
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import numpy as np
import pytest

from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.site_of import Site
from astrolog.spine import night_block, night_compose, night_frame, night_sky
from astrolog.spine.night_compose import Block, Rules
from astrolog.spine.night_setup import NightSetup
from night_bench import M31, M42, progetto, riga, setup

ROMA = ZoneInfo("Europe/Rome")
CASA = Site(1, "Casa", 45.5455, 11.5354, "Europe/Rome", None)


@pytest.fixture
def db(db_path):
    conn = connect(db_path)
    for nome, banda in (("L", "L"), ("R", "R"), ("Ha", "HA")):
        conn.execute(
            "INSERT INTO filters(name, passband, created_at) VALUES(?, ?, 'ora')", (nome, banda)
        )
    yield conn
    conn.close()


def _t(ora, minuti=0, giorno=12):
    return dt.datetime(2026, 12, giorno, ora, minuti, tzinfo=ROMA)


def _cand(db, centro=M31, righe=(("l", 10), ("ha", 10)), giorno="2026-12-12", slug="m-31"):
    _, key = setup(db, camera=f"cam-{slug}")
    p = progetto(db, key, centro, slug=slug)
    for f, ore in righe:
        riga(db, p, f, ore)
    sky = night_sky.night_sky(CASA, night_frame.frame(CASA, giorno, NightSetup()))
    (c,) = night_sky.candidates(db, sky, CASA, key)
    return sky, c


def _blocco(c, da, a, **altro):
    return Block("b", "oggetto", c.project_id, c.panel, da, a, **altro)


def test_a_block_is_cut_where_the_allowed_rows_change(db):
    sky, c = _cand(db)
    tutti = np.ones_like(c.allowed)
    meta = sky.index(_t(21))
    tutti[meta:, 0] = False  # L solo fino alle 21
    c = replace(c, allowed=tutti)
    fasce = night_block.bands(_blocco(c, _t(19), _t(23)), c, sky)
    assert [(f.start, f.end) for f in fasce] == [(_t(19), _t(21)), (_t(21), _t(23))]
    assert [[ln.filter_key for ln, _ in f.rows] for f in fasce] == [["l", "ha"], ["ha"]]


def test_a_stretch_where_nothing_may_shoot_keeps_the_rows_before_it(db):
    sky, c = _cand(db)
    vuoto = np.ones_like(c.allowed)
    vuoto[sky.index(_t(21)) :, :] = False
    c = replace(c, allowed=vuoto)
    (fascia,) = night_block.bands(_blocco(c, _t(19), _t(23)), c, sky)
    assert len(fascia.rows) == 2


def test_frames_per_round_written_for_the_night_win(db):
    sky, c = _cand(db)
    c = replace(c, allowed=np.ones_like(c.allowed))
    b = _blocco(c, _t(19), _t(23), per_round=(("l", 4),))
    (fascia,) = night_block.bands(b, c, sky)
    assert dict((ln.filter_key, n) for ln, n in fascia.rows) == {"l": 4, "ha": 1}


def test_the_count_shoots_round_after_round_until_the_end(db):
    sky, c = _cand(db, righe=(("l", 10),))
    c = replace(c, allowed=np.ones_like(c.allowed), transit=None)
    b = _blocco(c, _t(19), _t(20))
    prefs = config.read(db)
    parti = night_block.bands(b, c, sky)
    assert night_block.count(b, parti, c, Rules.of(NightSetup(), prefs), True).frames == {"l": 12}
    tempi = NightSetup(download_s=10.0, dither_s=20.0)
    conto = night_block.count(b, parti, c, Rules.of(tempi, prefs), True)
    assert conto.frames == {"l": 10}  # 3600 // (300 + 10 + 20)
    assert (conto.downloads, conto.dithers) == (10, 10)


def test_the_flip_costs_its_minutes_when_the_transit_falls_inside(db):
    sky, c = _cand(db, righe=(("l", 10),))
    c = replace(c, allowed=np.ones_like(c.allowed), transit=_t(19, 30))
    b = _blocco(c, _t(19), _t(20))
    prefs = config.read(db)
    conto = night_block.count(
        b, night_block.bands(b, c, sky), c, Rules.of(NightSetup(flip_min=10.0), prefs), True
    )
    assert conto.flip
    assert conto.frames == {"l": 10}  # (3600 - 600) // 300


def test_a_flip_longer_than_the_first_band_eats_into_the_next_one(db):
    """Il flip con l'attesa supera una fascia corta: mai pose negative, il resto lo paga la dopo."""
    sky, c = _cand(db)
    righe = np.ones_like(c.allowed)
    righe[sky.index(_t(19, 5)) :, 0] = False  # L solo nei primi 5 minuti
    righe[: sky.index(_t(19, 5)), 1] = False
    c = replace(c, allowed=righe, transit=_t(19, 30))
    regole = Rules.of(
        NightSetup(flip_min=5.0, flip_pause_min=10.0, flip_after_min=10.0, dither_s=0.0),
        config.read(db),
    )
    b = _blocco(c, _t(19), _t(20))
    conto = night_block.count(b, night_block.bands(b, c, sky), c, regole, False)
    assert conto.frames == {"l": 0, "ha": 7}  # (300 - 1500) -> 0; (3300 - 1200) // 300
    corto = _blocco(c, _t(19, 25), _t(19, 40))
    conto = night_block.count(corto, night_block.bands(corto, c, sky), c, regole, False)
    assert (conto.frames, conto.dithers, conto.downloads) == ({"ha": 0}, 0, 0)


def test_the_flip_in_the_pause_is_said_without_the_flip_s_own_minutes(db):
    """Il profilo manda pausa e minuti dopo, non «Meridian flip»: l'attesa conta lo stesso."""
    sky, c = _cand(db, centro=M42, righe=(("ha", 10),), slug="m-42")
    b = _blocco(c, c.transit - dt.timedelta(hours=1), c.transit + dt.timedelta(minutes=3))
    regole = Rules.of(NightSetup(flip_pause_min=5.0, flip_after_min=6.0), config.read(db))
    assert [x.kind for x in night_block.conflicts(b, c, [], sky, regole)] == ["flip_pause"]


def _fascia(da, secondi, *righe):
    """Una fascia lunga `secondi` con righe (filtro, posa, frame per giro)."""
    lunga = dt.timedelta(seconds=secondi)
    linee = tuple((SimpleNamespace(filter_key=f, exposure_s=s), n) for f, s, n in righe)
    return night_block.Band(da, da + lunga, linee)  # type: ignore[arg-type]


def _conto(fasce, ns=None, *, transita=False, ruota=True):
    b = Block("b", "oggetto", 1, 0, _t(18), _t(22))
    c = SimpleNamespace(transits_in=lambda da, a: transita)
    regole = SimpleNamespace(setup=ns or NightSetup(), prefs=SimpleNamespace(nina_dither_every=2))
    return night_block.count(b, fasce, c, regole, ruota)  # type: ignore[arg-type]


def test_the_count_adds_the_bands_up():
    """Le stesse righe in due fasce si sommano; una fascia di un filtro solo non cambia filtro; una
    senza righe o senza durata non riprende niente."""
    due = (("l", 60.0, 1), ("ha", 60.0, 2))  # a round: 180 s and two changes of 10 s
    fasce = [
        _fascia(_t(18), 1080, *due),  # six rounds only without the changes
        _fascia(_t(19), 600, *due),
        _fascia(_t(20), 10, ("l", 1.0, 1)),
        _fascia(_t(20), 0, ("l", 1.0, 1)),
        _fascia(_t(21), 600),
    ]
    tempi = NightSetup(filter_s=10.0, focus_every_h=2.0, focus_min=1.0)
    conto = _conto(fasce, tempi)
    assert conto.frames == {"l": 5 + 3 + 10, "ha": 10 + 6}
    assert (conto.downloads, conto.dithers) == (15 + 9 + 10, 7 + 4 + 5)
    assert (conto.filter_changes, conto.focuses) == (10 + 6, 2)
    assert _conto(fasce[:1], ruota=False).filter_changes == 0


def test_a_flip_outside_the_block_or_without_minutes_costs_no_frame():
    fascia = _fascia(_t(18), 600, ("l", 60.0, 1))
    assert _conto([fascia], NightSetup(flip_min=5.0)).frames == {"l": 10}
    assert _conto([fascia], NightSetup(flip_min=0.0), transita=True).frames == {"l": 10}


def test_a_block_edge_right_at_the_pause_or_at_the_flip_s_end_is_no_conflict():
    ns = NightSetup(flip_min=5.0, flip_pause_min=10.0, flip_after_min=5.0)
    c = SimpleNamespace(transit=_t(20), transits_in=lambda da, a: True)

    def cade(da, a):
        b = Block("b", "oggetto", 1, 0, da, a)
        return night_block._flip_in_pause(b, c, ns)  # type: ignore[arg-type]

    assert not cade(_t(19, 50), _t(20, 10))  # from the pause to 5 min after plus 5 of flip
    assert cade(_t(19, 51), _t(21))
    assert cade(_t(19), _t(20, 9))


def test_why_the_transit_or_leaving_and_nothing_by_hand(db):
    sky, c = _cand(db, centro=M42, righe=(("l", 10),), slug="m-42")
    prefs = config.read(db)
    t = c.transit
    b = _blocco(c, t - dt.timedelta(hours=1), t + dt.timedelta(hours=1))
    perche = night_block.why(b, night_block.bands(b, c, sky), c, sky, prefs)
    assert [w.kind for w in perche] == ["transit"]
    giu = next(i for i in range(sky.index(t), len(c.up)) if not c.up[i])
    fine = sky.at(giu)
    b = _blocco(c, fine - dt.timedelta(hours=1), fine)
    perche = night_block.why(b, night_block.bands(b, c, sky), c, sky, prefs)
    assert [(w.kind, w.at, w.altitude_deg) for w in perche] == [("setting", fine, 30)]
    mano = replace(b, by_hand=True)
    assert night_block.why(mano, night_block.bands(mano, c, sky), c, sky, prefs) == []


def test_why_the_moon_splits_broad_and_narrow(db):
    sky, c = _cand(db)
    fasce = np.ones_like(c.allowed)
    fasce[sky.index(_t(22)) :, 0] = False
    c = replace(c, allowed=fasce, transit=None)
    b = _blocco(c, _t(19), _t(23))
    perche = night_block.why(b, night_block.bands(b, c, sky), c, sky, config.read(db))
    assert perche[0].kind == "moon_first"
    assert (perche[0].at, perche[0].first, perche[0].then) == (_t(22), ("L", "Ha"), ("Ha",))


def test_conflicts_overlap_below_and_the_flip_in_the_pause(db):
    sky, c = _cand(db, centro=M42, righe=(("ha", 10),), slug="m-42")
    prefs = config.read(db)
    t = c.transit
    b = _blocco(c, t - dt.timedelta(hours=1), t + dt.timedelta(minutes=3))
    altro = replace(b, id="x", start=t)
    tempi = NightSetup(flip_pause_min=10.0, flip_min=5.0)
    tipi = [
        x.kind for x in night_block.conflicts(b, c, [(altro, "M 31")], sky, Rules.of(tempi, prefs))
    ]
    assert tipi == ["overlap", "flip_pause"]
    presto = _blocco(c, _t(19), _t(20))
    (giu,) = night_block.conflicts(presto, c, [], sky, Rules.of(NightSetup(), prefs))
    assert (giu.kind, giu.altitude_deg) == ("below", 30)
    assert giu.at == _t(19)


def test_the_full_moon_near_m42_is_a_broadband_conflict(db):
    sky, c = _cand(db, centro=M42, righe=(("l", 10),), giorno="2026-12-24", slug="m-42")
    b = _blocco(c, _t(23, giorno=24), _t(1, giorno=25))
    fasce = night_block.bands(b, c, sky)
    (luna,) = night_block.moon_conflict(c, fasce, sky, config.read(db))
    assert luna.moon_deg < luna.need_deg


def test_a_narrowband_band_has_no_moon_conflict(db):
    """La Luna in banda larga e' un conflitto solo dove la fascia riprende righe larghe: il
    blocco con solo Ha nella sua fascia non e' rosso anche se il progetto ha L (PN par. 5)."""
    sky, c = _cand(db, centro=M42, righe=(("l", 10), ("ha", 10)), giorno="2026-12-24", slug="m-42")
    b = _blocco(c, _t(23, giorno=24), _t(1, giorno=25))
    solo_ha = [
        replace(x, rows=tuple(r for r in x.rows if r[0].filter_key == "ha"))
        for x in night_block.bands(b, c, sky)
    ]
    assert night_block.moon_conflict(c, solo_ha, sky, config.read(db)) == []


def test_totals_count_only_the_dark_and_never_go_below_zero():
    """Conti esatti su una notte finta: il buio e' solo la fascia scura, il libero non e'
    negativo, flat senza minuti scritti non costano, una notte senza buio e' tutta zero."""
    lo = dt.datetime(2026, 12, 12, 17, 0, tzinfo=dt.UTC)
    ora = dt.timedelta(hours=1)
    bande = (
        SimpleNamespace(starts_at=lo, ends_at=lo + ora, kind=SimpleNamespace(value="nautical")),
        SimpleNamespace(
            starts_at=lo + ora, ends_at=lo + 3 * ora, kind=SimpleNamespace(value="dark")
        ),
    )
    frame = SimpleNamespace(
        start=SimpleNamespace(at=lo), end=SimpleNamespace(at=lo + 3 * ora), bands=bande, flats=None
    )
    t = SimpleNamespace(start_min=0, change_min=0, close_min=0)
    ns = SimpleNamespace(flat_on=True, flat_min=None)
    tot = night_block.totals([], SimpleNamespace(frame=frame), t, ns, 3)
    assert tot == night_block.Totals(7200, 0, 0, 7200, True)  # piano vuoto: libero = buio
    pieno = SimpleNamespace(start_min=300, change_min=0, close_min=0)
    assert night_block.totals([], SimpleNamespace(frame=frame), pieno, ns, 3).overhead_s == 0
    blocco = SimpleNamespace(start=lo, end=lo + ora)
    assert night_block.totals([blocco], SimpleNamespace(frame=frame), pieno, ns, 3).free_s == 0
    for buio in (
        SimpleNamespace(start=None, end=None),
        SimpleNamespace(start=frame.start, end=None),
    ):
        vuoto = night_block.totals([], SimpleNamespace(frame=buio), t, ns, 3)
        assert vuoto == night_block.Totals(0, 0, 0, 0, True)


def test_totals_split_the_night(db):
    sky, c = _cand(db)
    tempi = NightSetup(cool_min=10.0, slew_min=5.0, park_min=2.0, flat_on=True, flat_min=3.0)
    t = night_compose.timing(tempi)
    b = _blocco(c, _t(19), _t(21))
    tot = night_block.totals([b], sky, t, tempi, filters_used=2)
    notte = (sky.frame.end.at - sky.frame.start.at).total_seconds()
    assert tot.planned_s == 7200
    assert tot.overhead_s == (10 + 5 + 2 + 2 * 3) * 60
    assert tot.free_s == round(tot.dark_s - 7200 - tot.overhead_s)
    assert 0 < tot.dark_s < notte
    assert tot.flat


def test_totals_count_one_change_per_block(db):
    sky, c = _cand(db)
    tempi = NightSetup(cool_min=10.0, slew_min=5.0, park_min=2.0, flat_on=False)
    t = night_compose.timing(tempi)
    blocchi = [_blocco(c, _t(19), _t(20)), _blocco(c, _t(20), _t(21))]
    assert night_block.totals(blocchi, sky, t, tempi, 1).overhead_s == (10 + 2 * 5 + 2) * 60


def _riga(chiave, posa, resto):
    return night_sky.Line(chiave, chiave.upper(), "broad", posa, 1, resto, 0.0, resto)  # type: ignore[arg-type]


def test_a_band_holds_the_rows_left_to_shoot_and_those_written_for_the_night():
    """Per giro: L 3 pose, R 6 -> 1 e 2; Ha senza niente da fare resta fuori, se non e'
    scritto per la notte; scritto come il progetto non e' cambiato."""
    righe = [_riga("l", 100.0, 300.0), _riga("r", 100.0, 600.0), _riga("ha", 100.0, 0.0)]
    b = Block("b", "oggetto", 1, 0, _t(19), _t(20))
    fila, cambiate = night_block._with_rounds(righe, b)
    assert ([(ln.filter_key, k) for ln, k in fila], cambiate) == ([("l", 1), ("r", 2)], set())
    scritti = replace(b, per_round=(("r", 2), ("ha", 1)))
    fila, cambiate = night_block._with_rounds(righe, scritti)
    assert [(ln.filter_key, k) for ln, k in fila] == [("l", 1), ("r", 2), ("ha", 1)]
    assert cambiate == set()
    _, cambiate = night_block._with_rounds(righe, replace(b, per_round=(("r", 3),)))
    assert cambiate == {"r"}


def test_flats_at_the_end_cost_only_when_taken_and_not_on_the_dawn_sky():
    tempi = NightSetup(flat_on=True, flat_min=5.0)
    senza = SimpleNamespace(flats=None)
    alba = SimpleNamespace(flats=SimpleNamespace(start=_t(7, giorno=13)))
    mancata = SimpleNamespace(flats=SimpleNamespace(start=None))
    assert night_block.end_flats_min(tempi, senza, 2) == 10.0  # type: ignore[arg-type]
    assert night_block.end_flats_min(tempi, mancata, 2) == 10.0  # type: ignore[arg-type]
    assert night_block.end_flats_min(tempi, alba, 2) == 0.0  # type: ignore[arg-type]
    for ns in (NightSetup(flat_on=False, flat_min=5.0), NightSetup(flat_on=True)):
        assert night_block.end_flats_min(ns, senza, 2) == 0.0  # type: ignore[arg-type]


def test_bands_of_a_block_off_the_grid_start_and_end_at_its_own_edges(db):
    sky, c = _cand(db)
    da, a = _t(19, 2), _t(21, 2)
    s = sky.index(da)
    assert sky.at(s) != da and sky.at(sky.index(a)) != a
    tutti = np.ones_like(c.allowed)
    tutti[s, 0] = False  # L only from the second cell
    fasce = night_block.bands(_blocco(c, da, a), replace(c, allowed=tutti), sky)
    assert [(f.start, f.end) for f in fasce] == [(da, sky.at(s + 1)), (sky.at(s + 1), a)]
    assert [[ln.filter_key for ln, _ in f.rows] for f in fasce] == [["ha"], ["l", "ha"]]


def test_the_moon_counts_only_above_its_floor(db, monkeypatch):
    sky, c = _cand(db)
    prefs = config.read(db)
    tutta = len(sky.instants)
    alta = float(sky.moon_alt.max())
    regola = config.moon_rule(prefs)
    monkeypatch.setattr(config, "moon_rule", lambda _p: replace(regola, floor_deg=alta))
    assert night_block.moon_nearest_deg(c, 0, tutta, sky, prefs) is None
