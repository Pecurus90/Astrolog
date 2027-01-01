"""I bordi dei blocchi di NEO e comete (passo 44.6.8): cosa porta un candidato, l'ultimo valore che
entra e il primo che non entra."""

import datetime as dt
import json
from dataclasses import replace

import numpy as np
import pytest

from astrolog.clock import iso_z
from astrolog.db.connect import connect
from astrolog.spine import (
    gear_numbers,
    night_plan,
    night_setup,
    research_plan,
    rig_wheel,
    rigs,
)
from astrolog.spine import research_events as minima
from astrolog.spine import research_moving as moving
from astrolog.spine.night_view import planned
from group_bench import luogo
from test_research_blocks import MIN, ORA, _insieme, _notte, _oggetto, _percorso, _solo
from test_research_events import CIRCOMPOLARE, MEZZANOTTE, _setup

ATTIMO = dt.timedelta(seconds=1)


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    yield c
    c.close()


def test_a_candidate_says_all_of_the_object(db, monkeypatch):
    rig, key = _setup(db)
    veloce_di_giorno = [
        *_percorso(CIRCOMPOLARE, moto=9.0, ore=(-12, -11, -10)),
        *_percorso(CIRCOMPOLARE, moto=3.0, ore=range(-6, 7)),
    ]
    _oggetto(db, "29P", kind="cometa", percorso=veloce_di_giorno)
    chieste = []

    def portata(_, *chi):
        chieste.append(chi)

    monkeypatch.setattr(moving.research_exposure, "reach", portata)
    n = _notte(db, key)
    (c,) = n.candidates
    assert chieste == [(rig, "L")]
    assert (c.kind, c.name, c.panel, c.panel_count) == ("cometa", "29P", 0, 1)
    assert (c.stars, c.closes) == ((), False)
    assert (c.ra_deg, c.dec_deg) == (pytest.approx(300), pytest.approx(80))
    celle = len(n.sky.instants)
    assert [len(x) for x in (c.up, c.walled, c.roofed, c.alt)] == [celle] * 4
    assert c.up.all() and not c.walled.any() and not c.roofed.any()
    m = c.moving
    assert (m.title, m.source, m.rate_arcsec_min, m.wanted) == ("29P", "mpc", 3, None)
    assert (c.lines[0].exposure_s, c.lines[0].goal_s) == (60, 3600)


def test_where_it_moves_the_block_has_the_place_of_its_middle(db):
    _, key = _setup(db)
    in_moto = [
        [iso_z(MEZZANOTTE + h * ORA), 300.0 + h, 80.0 - h / 10, 16.0, 2.0, None]
        for h in range(-12, 13)
    ]
    _oggetto(db, percorso=in_moto)
    n = _notte(db, key)
    (c,) = n.candidates
    blocco = night_plan.Block("neo.1", "neo", c.project_id, 0, MEZZANOTTE, MEZZANOTTE + ORA)
    ((p,), _) = planned(n, night_plan.Saved((blocco,), None, "", ""))
    assert p.cand.ra_deg == pytest.approx(300.5, abs=0.02)
    assert p.cand.dec_deg == pytest.approx(79.95, abs=0.01)
    # il candidato, senza blocco, sta dov'e' piu' alto
    k = max(c.allowed[:, 0].nonzero()[0], key=lambda k: c.alt[k])
    assert (c.ra_deg, c.dec_deg) == (c.moving.ra[k], c.moving.dec[k])


def test_the_last_usable_hour_orders_even_after_a_gap(db):
    _, key = _setup(db)
    a_pezzi = [*_percorso(CIRCOMPOLARE, ore=range(-6, -1)), *_percorso(CIRCOMPOLARE, ore=(2,))]
    _oggetto(db, "DOPO", percorso=a_pezzi)
    _oggetto(db, "PRIMA", percorso=_percorso(CIRCOMPOLARE, ore=range(-6, 1)))
    assert [c.name for c in _notte(db, key).candidates] == ["PRIMA", "DOPO"]


def test_a_coarse_scale_still_trails_one_pixel(db):
    rig, _ = _setup(db)
    db.execute("UPDATE rigs SET focal_mm = 100")
    gear_numbers.write(db)
    key = rigs.key_of(db, rig)
    night_setup.write(db, key, {"slew_s": 180})
    _oggetto(db)
    assert _solo(db, key).moving.streak_px == 1


def test_the_edges_of_frame_and_block(db, monkeypatch):
    rig, key = _setup(db, slew_s=0, focus_s=0)
    s = moving.rig_setup(db, rig)
    meta = min(s.width_deg, s.height_deg) * 3600 * 0.8 / 2
    dato = _oggetto(db)

    def con(moto, incerto=None):
        db.execute(
            "UPDATE moving_targets SET sigma_arcsec = ?, path_json = ? WHERE id = ?",
            (incerto, json.dumps(_percorso(CIRCOMPOLARE, moto=moto)), dato),
        )
        return [c.moving for c in _notte(db, key).candidates]

    assert con(4 * s.scale_arcsec_px * 60)[0].exposure_s == 1  # un secondo giusto entra
    assert con(meta / 45 * (1 - 1e-9))[0].length == 45 * MIN  # niente incertezza inventata
    portata = moving.Reach(full_s=1.0, snr_1s=1e9, fwhm_px=9.0)
    monkeypatch.setattr(moving.research_exposure, "reach", lambda *a: portata)
    (m,) = con(1.0, (meta - 16) / 2)
    # due blocchi di tre frame da cinque minuti, giusti
    assert (m.exposure_s, m.parts, m.length) == (300, 2, 30 * MIN)
    night_setup.write(db, key, {"slew_s": 0, "focus_s": 0, "download_s": 1})
    assert con(1.0, (meta - 16) / 2) == []  # con lo scaricamento sono due


def test_the_setup_s_own_streak_and_field_win(db):
    _, key = _setup(db, slew_s=0, focus_s=0, streak_px=2, field_pct=40)
    _oggetto(db, moto=50.0)
    m = _solo(db, key).moving
    # meta' scia, meta' campo: 1173" a 50"/min sono 23 minuti, due volte
    assert (m.streak_px, m.exposure_s, m.length) == (2, 3, 45 * MIN)


def test_what_the_two_empty_fields_stand_for(db, monkeypatch):
    rig, key = _setup(db)
    assert moving.automatic(db, rig, key) == {"field_pct": 80, "streak_px": 4}
    chieste = []

    def portata(_, *chi):
        chieste.append(chi)
        return moving.Reach(full_s=1.0, snr_1s=1.0, fwhm_px=2.9)

    monkeypatch.setattr(moving.research_exposure, "reach", portata)
    assert moving.automatic(db, rig, key) == {"field_pct": 80, "streak_px": 2}
    assert chieste == [(rig, "L")]
    db.execute("UPDATE filters SET passband = 'HA'")  # senza filtro adatto niente frame misurati
    assert moving.automatic(db, rig, key)["streak_px"] == 4
    db.execute("UPDATE rigs SET focal_mm = NULL")
    gear_numbers.write(db)
    assert moving.automatic(db, rig, rigs.key_of(db, rig)) == {"field_pct": 80}


def test_only_a_filter_in_the_wheel_gives_the_automatic_streak(client_vuoto, db, monkeypatch):
    rig, key = _setup(db, ("L", "L"))
    rig_wheel.from_nina(db, key, ["Ha"], "ora")  # L non e' nella ruota di N.I.N.A.
    db.commit()
    portata = moving.Reach(full_s=1.0, snr_1s=1.0, fwhm_px=2.9)
    monkeypatch.setattr(moving.research_exposure, "reach", lambda *a: portata)
    via = f"/api/v1/settings/setup/{rig}/night"
    assert client_vuoto.get(via).json()["auto"]["streak_px"] == 4
    rig_wheel.from_nina(db, key, ["L", "Ha"], "ora")
    db.commit()
    assert client_vuoto.get(via).json()["auto"]["streak_px"] == 2


def test_the_clear_filter_s_frames_give_the_automatic_streak(client_vuoto, db, monkeypatch):
    rig, key = _setup(db, ("V", "OTHER"), ("Luminanza", "L"))
    db.commit()
    chieste = []
    monkeypatch.setattr(
        moving.research_exposure, "reach", lambda c, *chi: chieste.append(chi) or None
    )
    filtri, scelta = [], moving.series_filter
    monkeypatch.setattr(
        moving, "series_filter", lambda c, *chi: filtri.append(chi) or scelta(c, *chi)
    )
    client_vuoto.get(f"/api/v1/settings/setup/{rig}/night")
    assert chieste == [(rig, "Luminanza")]
    rigs.declare_no_wheel(db, rig)
    db.commit()
    client_vuoto.get(f"/api/v1/settings/setup/{rig}/night")
    assert filtri == [(rig, key, True, moving.CLEAR_FIRST), (rig, key, False, moving.CLEAR_FIRST)]


def test_five_times_the_noise_is_enough():
    portata = moving.Reach(full_s=1.0, snr_1s=5.0, fwhm_px=3.0)
    assert not moving._too_faint(0.0, portata, 3.0)


def test_a_block_may_start_where_every_cell_of_its_own_is_usable():
    ok = np.array([1, 1, 1, 0, 1, 1], dtype=bool)
    assert moving._starts(ok, 1).tolist() == [True, True, False, False, True, False]
    assert moving._starts(ok, 2).tolist() == [True, False, False, False, False, False]
    assert not moving._starts(np.ones(3, dtype=bool), 3).any()
    assert moving._starts(np.ones(4, dtype=bool), 3).tolist() == [True, False, False, False]


def test_blocks_may_touch_the_change_and_the_flip_but_not_cross_them(db):
    _, key = _setup(db, flip_pause_min=5, flip_max_min=10)
    _oggetto(db, dove=(88.0, 50.0))
    n = _notte(db, key)
    (c,) = n.candidates
    cambio = dt.timedelta(seconds=n.timing.change_s)

    def libero(inizio, fine, *altri):
        return moving.clear(inizio, fine, c, altri, n.rules)

    prima, dopo = c.transit - 5 * MIN, c.transit + 10 * MIN
    assert libero(prima - ORA, prima) and not libero(prima - ORA, prima + ATTIMO)
    assert libero(dopo + cambio, dopo + ORA)
    assert not libero(dopo + cambio - ATTIMO, dopo + ORA)
    altro = night_plan.Block("x", "neo", 9, 0, prima - 5 * ORA, prima - 4 * ORA)
    assert libero(altro.end + cambio, altro.end + ORA, altro)
    assert not libero(altro.end + cambio - ATTIMO, altro.end + ORA, altro)
    assert libero(altro.start - ORA, altro.start - cambio, altro)
    assert not libero(altro.start - ORA, altro.start - cambio + ATTIMO, altro)


def test_a_saved_block_beside_a_minimum_keeps_the_change(db):
    n = _notte(db, _insieme(db))
    evento = minima.block_of(n.candidates[0])
    neo = next(c for c in n.candidates if c.kind == "neo")
    cambio = dt.timedelta(seconds=n.timing.change_s)

    def resta(inizio):
        b = night_plan.Block("neo.x", "neo", neo.project_id, 0, inizio, inizio + ORA)
        return b in night_plan.live(n, night_plan.Saved((evento, b), None, "", ""))[0]

    assert resta(evento.end + cambio) and not resta(evento.end + cambio - ATTIMO)
    prima = evento.start - cambio - ORA
    assert resta(prima) and not resta(prima + ATTIMO)


def test_the_two_kinds_are_filled_and_found_again_together(db):
    n = _notte(db, _insieme(db))
    blocchi = research_plan.fill(n.sky, n.offered, [], n.rules)
    assert [b.start for b in blocchi] == sorted(b.start for b in blocchi)
    assert {b.kind for b in blocchi} == {"minimo", "neo", "cometa"}
    cambio = n.timing.change_s
    assert research_plan.live(n.sky, n.candidates, blocchi, cambio) == (blocchi, [])
    # in qualunque ordine siano salvati, tornano per ora
    girati = blocchi[::-1]
    assert research_plan.live(n.sky, n.candidates, girati, cambio) == (blocchi, [])
    ignoto = replace(blocchi[0], id="x", project_id=99)
    assert research_plan.live(n.sky, n.candidates, [ignoto], cambio) == ([], [ignoto])


def test_a_saved_block_is_held_up_to_its_last_usable_cell(db):
    _, key = _setup(db)
    _oggetto(db, percorso=_percorso(CIRCOMPOLARE, ore=range(-6, 1)))
    n = _notte(db, key)
    (c,) = n.candidates
    b = night_plan.Block("neo.1", "neo", c.project_id, 0, MEZZANOTTE - ORA, MEZZANOTTE)
    assert moving.held(n.sky, c, b) == b
    tardi = replace(b, start=b.start + 5 * MIN, end=b.end + 5 * MIN)
    assert moving.held(n.sky, c, tardi) is None


def test_complete_places_who_is_missing_beside_who_is_there(db):
    n = _notte(db, _insieme(db))
    primo = next(c for c in n.offered if c.moving)
    tenuti = [b for b in n.fill(n.offered, []) if b.kind == primo.kind]
    assert tenuti[0].id == f"{primo.kind}.{primo.project_id}"
    assert {b.kind for b in n.fill(n.offered, tenuti)} == {"minimo", "neo", "cometa"}
