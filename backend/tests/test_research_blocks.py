"""I blocchi di NEO e comete (passo 44.6.8, ricerca.md): la posa dalla scia, la durata dal campo,
il posto nella notte accanto ai minimi, il blocco salvato. Oggetti inventati, percorso fermo."""

import datetime as dt
import json
from dataclasses import replace

import pytest

from astrolog.clock import iso_z
from astrolog.db.connect import connect
from astrolog.site_of import home_site
from astrolog.spine import gear_numbers, night_plan, night_setup, night_view, rigs
from astrolog.spine import research_events as minima
from astrolog.spine import research_moving as moving
from group_bench import luogo
from test_research_events import CIRCOMPOLARE, GIORNO, MEZZANOTTE, _setup, _stella

ORA = dt.timedelta(hours=1)
MIN = dt.timedelta(minutes=1)
# La camera del banco (3,76 um) a 550 mm: 1,41 secondi d'arco per pixel, lato corto 1,63 gradi.
SCALA = 1.41


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    yield c
    c.close()


def _percorso(dove, moto=2.0, mag=16.0, sigma=None, ore=range(-12, 13)):
    ra, dec = dove
    return [[iso_z(MEZZANOTTE + h * ORA), ra, dec, mag, moto, sigma] for h in ore]


def _oggetto(db, nome="2026 AB1", *, kind="neo", source="mpc", dove=CIRCOMPOLARE, wanted=None,
             incerto=None, percorso=None, **altro):  # fmt: skip
    casa = home_site(db).id
    db.execute(
        "INSERT OR IGNORE INTO moving_targets_fetch (site_id, attempted_at, status, next_at)"
        " VALUES (?, 'x', 'ok', 'x')",
        (casa,),
    )
    return db.execute(
        "INSERT INTO moving_targets"
        " (site_id, kind, source, name, title, sigma_arcsec, wanted, path_json)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (casa, kind, source, nome, nome, incerto, wanted,
         json.dumps(percorso or _percorso(dove, **altro))),
    ).lastrowid  # fmt: skip


def _notte(db, key, giorno=GIORNO):
    return night_plan.research(db, key, home_site(db), giorno)


def _solo(db, key):
    (c,) = _notte(db, key).candidates
    return c


@pytest.mark.parametrize(
    "moto, posa",
    [
        (2.0, 60),  # la scia darebbe di piu': senza frame misurati un minuto al massimo
        (10.0, 33),  # 4 px da 1,41" in 10"/min
        (0.0, 60),
        (200.0, 1),
    ],
)
def test_the_frame_ends_before_the_object_trails_six_arcseconds(db, moto, posa):
    _, key = _setup(db)
    _oggetto(db, moto=moto)
    m = _solo(db, key).moving
    assert (m.streak_px, m.exposure_s, m.computed) == (4, posa, False)


def test_an_object_too_fast_for_a_second_is_left_out(db):
    _, key = _setup(db, slew_s=0, focus_s=0)  # resta nel campo sei minuti: conta la posa
    _oggetto(db, moto=350.0)
    assert _notte(db, key).candidates == ()


def test_with_measured_frames_the_star_s_width_is_the_streak(db, monkeypatch):
    _, key = _setup(db)
    _oggetto(db, moto=1.0)
    portata = moving.Reach(full_s=1.0, snr_1s=1e8, fwhm_px=2.5)
    monkeypatch.setattr(moving.research_exposure, "reach", lambda *a: portata)
    m = _solo(db, key).moving
    assert (m.streak_px, m.exposure_s, m.computed) == (2, 169, True)
    monkeypatch.setattr(moving.research_exposure, "reach", lambda *a: replace(portata, fwhm_px=9))
    c = _solo(db, key)
    assert (c.moving.exposure_s, c.lines[0].binning) == (300, 2)  # 4 px: ma mai oltre cinque minuti


@pytest.mark.parametrize(
    "moto, incerto, minuti",
    [
        (2.0, None, 60),
        (50.0, None, 40),  # 2347" di mezzo campo utile in 46,9 minuti, 6 di cambio
        (50.0, 500.0, 45),  # due deviazioni tolgono 1000": 20,9 minuti, due volte col cambio
        (50.0, 950.0, None),
        (2.0, 1200.0, None),  # potrebbe essere fuori dal campo
    ],
)
def test_the_block_ends_before_the_object_leaves_the_field(db, moto, incerto, minuti):
    _, key = _setup(db)
    _oggetto(db, moto=moto, incerto=incerto)
    trovati = _notte(db, key).candidates
    assert [c.moving.length for c in trovati] == ([] if minuti is None else [minuti * MIN])


def test_the_change_is_taken_off_the_field_s_minutes(db):
    """2347" a 31,5"/min sono 74,5 minuti; 50 di cambio ne lasciano 24,5: venti in celle intere."""
    _, key = _setup(db, slew_s=2820)
    _oggetto(db, moto=31.5)
    assert _solo(db, key).moving.length == 20 * MIN


def test_the_path_s_own_uncertainty_counts_when_it_is_the_larger(db):
    _, key = _setup(db)
    _oggetto(db, incerto=10.0, percorso=_percorso(CIRCOMPOLARE, sigma=80.0))
    assert _solo(db, key).moving.sigma_arcsec == 80


@pytest.mark.parametrize("mag, entra", [(18.0, True), (18.1, False), (None, False)])
def test_without_measured_frames_only_the_brighter_ones(db, mag, entra):
    _, key = _setup(db)
    _oggetto(db, mag=mag)
    assert bool(_notte(db, key).candidates) is entra


def test_with_measured_frames_the_setup_s_own_limit(db, monkeypatch):
    """Tre posizioni nel blocco, ognuna con segnale cinque volte il rumore."""
    _, key = _setup(db)
    _oggetto(db, mag=20.0, moto=2.0)
    m = _con_portata(db, key, monkeypatch, 1e8).moving
    frame = int(m.length.total_seconds() // (m.exposure_s + 45 / m.dither_every))
    soglia = 5 * 10**8 / (frame * m.exposure_s / 3) ** 0.5
    assert _con_portata(db, key, monkeypatch, soglia * 1.01) is not None
    assert _con_portata(db, key, monkeypatch, soglia * 0.99) is None


def _con_portata(db, key, monkeypatch, snr):
    portata = moving.Reach(full_s=1.0, snr_1s=snr, fwhm_px=9.0)
    monkeypatch.setattr(moving.research_exposure, "reach", lambda *a: portata)
    return next(iter(_notte(db, key).candidates), None)


def test_tonight_s_magnitude_counts_not_the_week_s(db):
    _, key = _setup(db)
    settimana = [
        *_percorso(CIRCOMPOLARE, mag=17.0),
        *_percorso(CIRCOMPOLARE, mag=12.0, ore=range(60, 70)),
    ]
    _oggetto(db, percorso=settimana)
    assert _solo(db, key).moving.magnitude == 17


def test_only_the_hours_the_mpc_gives_are_used(db):
    """Le ore che l'MPC salta (sotto l'orizzonte, di giorno) non si inventano."""
    _, key = _setup(db)
    _oggetto(
        db, percorso=[*_percorso(CIRCOMPOLARE, ore=(-4, -3)), *_percorso(CIRCOMPOLARE, ore=(2, 3))]
    )
    n = _notte(db, key)
    (c,) = n.candidates
    ore = [n.sky.at(k) - MEZZANOTTE for k in c.allowed[:, 0].nonzero()[0]]
    assert (min(ore), max(ore)) == (-4 * ORA, 3 * ORA)
    assert not [t for t in ore if -3 * ORA < t < 2 * ORA]


def test_the_place_crosses_the_zero_of_the_right_ascension(db):
    _, key = _setup(db)
    percorso = _percorso((359.0, 80.0), ore=range(-12, 1)) + _percorso(
        (1.0, 80.0), ore=range(1, 13)
    )
    _oggetto(db, percorso=percorso)
    n = _notte(db, key)
    m = n.candidates[0].moving
    k = n.sky.index(MEZZANOTTE + ORA / 2)
    assert min(m.ra[k], 360 - m.ra[k]) < 0.01
    assert m.dec[k] == pytest.approx(80, abs=0.01)


def test_an_object_near_the_moon_waits_until_she_sets(db):
    _, key = _setup(db)
    n = _notte(db, key)
    k = n.sky.index(MEZZANOTTE)
    luna = (float(n.sky.moon_ra[k]), float(n.sky.moon_dec[k]))
    _oggetto(db, "VICINO", dove=luna)
    assert _notte(db, key).candidates == ()
    _oggetto(db, "LONTANO", dove=((luna[0] + 40) % 360, luna[1]))
    assert [c.name for c in _notte(db, key).candidates] == ["LONTANO"]
    db.execute("INSERT INTO config (key, value, updated_at) VALUES ('research_moon_deg', '0', 'x')")
    assert len(_notte(db, key).candidates) == 2  # il limite lo sceglie l'utente


def test_who_needs_observations_comes_first_then_who_sets_first(db):
    _, key = _setup(db)
    _oggetto(db, "TARDI", wanted=0)
    _oggetto(db, "PRESTO", wanted=0, percorso=_percorso(CIRCOMPOLARE, ore=range(-6, 0)))
    _oggetto(db, "UTILE", wanted=1)
    _oggetto(db, "NUOVO", source="neocp", percorso=_percorso(CIRCOMPOLARE, ore=range(-6, 2)))
    _oggetto(db, "29P", kind="cometa", percorso=_percorso(CIRCOMPOLARE, ore=range(-6, 1)))
    assert [c.name for c in _notte(db, key).candidates] == [
        "NUOVO", "UTILE", "PRESTO", "29P", "TARDI",
    ]  # fmt: skip


def test_why_no_moving_object_was_looked_for(db):
    rig, key = _setup(db, ("Ha", "HA"))
    assert _notte(db, key).moving_gap == moving.Gap.NO_LIST
    _oggetto(db)
    assert _notte(db, key).moving_gap == moving.Gap.NO_FILTER
    db.execute("UPDATE filters SET passband = 'L'")
    assert _notte(db, key).moving_gap is None
    db.execute("UPDATE rigs SET focal_mm = NULL")
    gear_numbers.write(db)
    chiave = rigs.key_of(db, rig)
    night_setup.write(db, chiave, {"slew_s": 180})
    assert _notte(db, chiave).moving_gap == moving.Gap.NO_FIELD


def test_the_clear_filter_wins_over_v(db):
    _, key = _setup(db, ("V", "OTHER"), ("Luminanza", "L"))
    _oggetto(db)
    assert _solo(db, key).lines[0].filter_name == "Luminanza"


# ------------------------------------------------------------------------ il posto nella notte


def _insieme(db):
    """Un minimo a mezzanotte e due oggetti che si muovono."""
    _, key = _setup(db)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    _oggetto(db, "2026 AB1")
    _oggetto(db, "29P", kind="cometa")
    return key


def test_the_minima_keep_their_hour_and_the_others_take_what_is_left(db):
    n = _notte(db, _insieme(db))
    blocchi = n.fill(n.offered, [])
    assert sorted(b.kind for b in blocchi) == ["cometa", "minimo", "neo"]
    minimo = next(b for b in blocchi if b.kind == "minimo")
    assert minimo == minima.block_of(n.candidates[0])
    cambio = dt.timedelta(seconds=n.timing.change_s)
    for prima, dopo in zip(blocchi, blocchi[1:], strict=False):
        assert prima.end + cambio <= dopo.start
    assert n.fill(n.offered, blocchi) == blocchi  # "Completa" non raddoppia nessuno


def test_each_takes_its_highest_free_hour(db):
    _, key = _setup(db, flip_pause_min=None, flip_max_min=None)
    _oggetto(db, dove=(88.0, 50.0))  # al meridiano verso mezzanotte
    n = _notte(db, key)
    (c,) = n.candidates
    (b,) = n.fill(n.offered, [])
    assert b.end <= c.transit or b.start - dt.timedelta(seconds=n.timing.change_s) >= c.transit
    assert min(abs(c.transit - b.end), abs(b.start - c.transit)) <= 12 * MIN


def test_a_block_and_its_change_stay_clear_of_the_flip(db):
    _, key = _setup(db, flip_pause_min=30, flip_max_min=30)
    _oggetto(db, dove=(88.0, 50.0))
    n = _notte(db, key)
    (c,) = n.candidates
    (b,) = n.fill(n.offered, [])
    prima = b.end <= c.transit - 30 * MIN
    assert prima or b.start - dt.timedelta(seconds=n.timing.change_s) >= c.transit + 30 * MIN


def test_a_saved_block_stays_at_its_hour_while_the_path_allows_it(db):
    n = _notte(db, _insieme(db))
    blocchi = n.fill(n.offered, [])
    salvato = night_plan.Saved(tuple(blocchi), None, "ora", None)
    assert night_plan.live(n, salvato) == (blocchi, [])
    # piu' veloce di ieri: il blocco si accorcia, l'ora resta
    db.execute(
        "UPDATE moving_targets SET path_json = ? WHERE name = '2026 AB1'",
        (json.dumps(_percorso(CIRCOMPOLARE, moto=50.0)),),
    )
    neo = next(b for b in blocchi if b.kind == "neo")
    tenuti, tolti = night_plan.live(_notte(db, n.rig_key), salvato)
    assert replace(neo, end=neo.start + 40 * MIN) in tenuti and not tolti
    # uscito dalla lista: il suo blocco cade, gli altri restano
    db.execute("DELETE FROM moving_targets WHERE name = '2026 AB1'")
    tenuti, tolti = night_plan.live(_notte(db, n.rig_key), salvato)
    assert (tolti, neo in tenuti, len(tenuti)) == ([neo], False, 2)


def test_when_a_minimum_grows_over_it_the_moving_one_goes(db):
    n = _notte(db, _insieme(db))
    evento = minima.block_of(n.candidates[0])
    neo = next(c for c in n.candidates if c.kind == "neo")
    sopra = night_plan.Block("neo.x", "neo", neo.project_id, 0, evento.start, evento.start + ORA)
    salvato = night_plan.Saved((sopra, evento), None, "ora", None)
    assert night_plan.live(n, salvato) == ([evento], [sopra])


def _chiedi(db, n, azione, **campi):
    return night_plan.act(db, n, night_plan.Action(azione), night_plan.Ask(**campi)).blocks


def test_a_moving_object_is_dragged_whole_and_a_minimum_never(db):
    n = _notte(db, _insieme(db))
    blocchi = _chiedi(db, n, "redo")
    neo, minimo = (next(b for b in blocchi if b.kind == k) for k in ("neo", "minimo"))
    altri = [b for b in blocchi if b is not neo]
    libero = max(altri, key=lambda b: b.end).end + 2 * ORA
    spostato = _chiedi(db, n, "put", block_id=neo.id, start=libero, end=libero)
    nuovo = next(b for b in spostato if b.kind == "neo")
    assert (nuovo.end - nuovo.start, nuovo.by_hand) == (neo.end - neo.start, True)
    assert abs(nuovo.start - libero) <= 8 * MIN
    for blocco, inizio, codice in (
        (neo, minimo.start, "no_room"),
        (neo, MEZZANOTTE + 11 * ORA, "not_up"),
        (neo, None, "bad_span"),
        (minimo, libero, "fixed_hour"),
    ):
        with pytest.raises(night_plan.PlanError) as detto:
            _chiedi(db, n, "put", block_id=blocco.id, start=inizio)
        assert detto.value.code == codice


def test_only_the_kinds_ticked_are_placed(db):
    """Tolta la spunta alle binarie, «Rifai» da' la notte a NEO e comete; «Completa» non toglie."""
    n = _notte(db, _insieme(db))

    def tipi(azione, *scelti):
        return sorted(b.kind for b in _chiedi(db, n, azione, kinds=scelti))

    assert tipi("redo", "neo", "cometa") == ["cometa", "neo"]
    assert tipi("complete", "minimo") == ["cometa", "minimo", "neo"]
    assert tipi("redo", "minimo") == ["minimo"]
    assert tipi("redo") == []


def test_the_exposure_by_hand_never_trails(db):
    _, key = _setup(db)
    _oggetto(db, moto=10.0)
    n = _notte(db, key)
    (b,) = _chiedi(db, n, "redo")
    assert _chiedi(db, n, "exposure", block_id=b.id, exposure_s=33)[0].exposure_s is None
    assert _chiedi(db, n, "exposure", block_id=b.id, exposure_s=20)[0].exposure_s == 20
    with pytest.raises(night_plan.PlanError, match="bad_exposure"):
        _chiedi(db, n, "exposure", block_id=b.id, exposure_s=34)


@pytest.mark.parametrize(
    "dopo, posa",
    [
        ("UPDATE rig_night SET streak_px = 2", 16),
        ("UPDATE moving_targets SET path_json = replace(path_json, '10.0', '20.0')", 42),
        ("UPDATE rig_night SET streak_px = 20", 80),
    ],
)
def test_a_saved_exposure_by_hand_follows_the_streak_of_today(db, dopo, posa):
    """Scritta quando valeva: scesa la scia ammessa o salito il moto, il plugin ne ha una minore."""
    _, key = _setup(db, streak_px=10)
    _oggetto(db, moto=10.0)
    n = _notte(db, key)
    (b,) = _chiedi(db, n, "redo")
    (b,) = _chiedi(db, n, "exposure", block_id=b.id, exposure_s=80)
    db.execute(dopo)
    salvato = night_plan.Saved((b,), None, "ora", None)
    (p,), _ = night_view.planned(_notte(db, key), salvato)
    assert p.cand.lines[0].exposure_s == posa


def test_a_slow_one_may_be_exposed_by_hand_until_three_frames_fit(db):
    """Senza frame misurati l'app si ferma a un minuto, ma la mano puo' andare oltre."""
    _, key = _setup(db)
    _oggetto(db, moto=0.1)
    m = _solo(db, key).moving
    assert (m.exposure_s, m.most_s) == (60, 1200)


def test_the_download_takes_its_part_of_the_three_frames(db):
    _, key = _setup(db, download_s=20)
    _oggetto(db, moto=0.1)
    assert _solo(db, key).moving.most_s == 1180


def test_an_exposure_by_hand_leaves_the_undo_of_the_last_fill(db):
    _, key = _setup(db)
    _oggetto(db)
    n = _notte(db, key)
    (b,) = _chiedi(db, n, "redo")
    _chiedi(db, n, "remove", block_id=b.id)
    (b,) = _chiedi(db, n, "complete")
    _chiedi(db, n, "exposure", block_id=b.id, exposure_s=20)
    assert _chiedi(db, n, "revert") == ()


def test_added_by_name_the_kind_says_which(db):
    """La stella 1 e il NEO 1 hanno lo stesso numero."""
    n = _notte(db, _insieme(db))
    stella, neo = n.candidates[0], next(c for c in n.candidates if c.kind == "neo")
    assert stella.project_id == neo.project_id
    (b,) = _chiedi(db, n, "add", project_id=neo.project_id, kind="neo")
    assert (b.kind, b.by_hand) == ("neo", True)
    with pytest.raises(night_plan.PlanError, match="in_plan"):
        _chiedi(db, n, "add", project_id=neo.project_id, kind="neo")
