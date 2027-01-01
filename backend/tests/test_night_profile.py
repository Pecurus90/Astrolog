"""I valori del profilo di N.I.N.A. mandati dal plugin in `nina` (notte-col-plugin.md par. 5, passo
44.4.2.3): tenuti per setup, l'ultimo vince; flip in sola lettura, gli altri «automatico»."""

import datetime as dt
from dataclasses import replace
from types import SimpleNamespace

import pytest

from astrolog.db.connect import connect
from astrolog.spine import backup, night_block, night_plan, night_setup, rigs
from astrolog.spine.night_compose import Block
from astrolog.spine.night_setup import NightSetup, Profile
from astrolog.vocab.instruments import InstrumentKind
from group_bench import luogo
from night_bench import M31, NGC7000, progetto, riga, setup

ADESSO = "2026-12-12T15:00:00.000Z"
PIANO = "/api/v1/stanotte/piano"
PAGINA = "/api/v1/stanotte/piano/pagina"
# Cio' che il plugin manda (il suo PlanRequest.cs), oltre a luogo e filtri.
NINA = {
    "flip_pausa_prima_min": 5,
    "flip_minuti_dopo": 6,
    "flip_minuti_max": 10,
    "af_passi_iniziali": 4,
    "af_posa_s": 10,
    "risoluzione_posa_s": 30,
    "guida_assestamento_s": 12,
    "pannello": True,
    "camera_temperatura_c": -10,
    "camera_raffreddamento_min": 8,
    "camera_riscaldamento_min": 2.5,
}
# NEO, comete e guida: automatici anche prima di ogni richiesta del plugin.
SENZA_PROFILO = {"field_pct": 80, "streak_px": 4, "guide_loss_pct": 30}
AUTOMATICI = {
    "focus_s": 90.0,  # (2 x 4 + 1) x 10 s
    "slew_s": 60.0,  # 2 x 30 s
    "dither_s": 12,
    "cool_s": 480,
    "warm_s": 150.0,
    "winter_temp_c": -10,
    "spring_temp_c": -10,
    "summer_temp_c": -10,
    "autumn_temp_c": -10,
}


@pytest.fixture
def app(client_vuoto, db_path, monkeypatch):
    monkeypatch.setattr("astrolog.api.night_plan.now_iso", lambda: ADESSO)
    monkeypatch.setattr("astrolog.spine.night_plan.now_iso", lambda: ADESSO)
    conn = connect(db_path)
    conn.execute("INSERT INTO filters(name, passband, created_at) VALUES('L', 'L', 'ora')")
    luogo(conn)
    yield client_vuoto, conn
    conn.close()


def test_the_gear_of_the_profile_is_kept_for_the_exposures(app):
    """Passo 46.13.6: cio' che N.I.N.A. non sa arriva null, zero o -1, e vale non detto."""
    client, conn = app
    rig, key = setup(conn)
    progetto(conn, key, M31)
    pezzi = {"focale_mm": 560, "rapporto_focale": 5.4, "pixel_um": 3.76, "camera_bit": 16,
             "camera_gain": 0, "camera_offset": 10, "camera_e_adu": 0.25}  # fmt: skip
    assert client.post(PIANO, json={"setup_id": rig, "nina": pezzi}).status_code == 200
    p = night_setup.read_profile(conn, key)
    letti = (p.focal_mm, p.focal_ratio, p.pixel_um, p.camera_bit, p.camera_gain, p.camera_e_adu)
    assert letti == (560, 5.4, 3.76, 16, 0, 0.25)
    niente = {"focale_mm": 0, "rapporto_focale": 0, "pixel_um": -1, "camera_bit": 0,
              "camera_gain": -1, "camera_offset": -1, "camera_e_adu": None}  # fmt: skip
    assert client.post(PIANO, json={"setup_id": rig, "nina": niente}).status_code == 200
    p = night_setup.read_profile(conn, key)
    letti = (p.focal_mm, p.focal_ratio, p.pixel_um, p.camera_bit, p.camera_gain, p.camera_e_adu)
    assert letti == (None,) * 6


def _raffredda(conn):
    conn.execute("UPDATE instruments SET cooled = 1 WHERE kind = 'camera'")


def test_an_ask_with_the_profile_fills_the_card(app):
    client, conn = app
    rig, key = setup(conn)
    progetto(conn, key, M31)
    notte = f"/api/v1/settings/setup/{rig}/night"
    prima = client.get(notte).json()
    assert (prima["from_profile"], prima["auto"]) == ({}, SENZA_PROFILO)
    assert client.post(PIANO, json={"setup_id": rig, "nina": NINA}).status_code == 200
    dopo = client.get(notte).json()
    flip = {"flip_pause_min": 5, "flip_after_min": 6, "flip_max_min": 10}
    assert dopo["from_profile"] == {**flip, "flat_panel": True}
    assert dopo["auto"] == AUTOMATICI | SENZA_PROFILO
    assert dopo["focus_s"] is None  # written by nobody: the automatic stays beside it
    scritta = client.put(notte, json={"focus_s": 180}).json()
    assert (scritta["focus_s"], scritta["auto"]) == (180, AUTOMATICI | SENZA_PROFILO)


def test_the_plan_runs_on_the_automatic_times_and_a_written_one_wins(app):
    client, conn = app
    rig, key = setup(conn)
    _raffredda(conn)
    riga(conn, progetto(conn, key, M31), "l", 20)
    corpo = {"setup_id": rig}
    prima = client.post(PAGINA, json=corpo).json()["missing_times"]
    assert {"slew_s", "focus_s", "dither_s", "cool_s", "warm_s"} <= set(prima)
    client.post(PIANO, json={**corpo, "nina": NINA})
    pagina = client.post(PAGINA, json=corpo).json()
    dopo = pagina["missing_times"]
    assert set(prima) - set(dopo) == {"slew_s", "focus_s", "dither_s", "cool_s", "warm_s"}
    passi = {s["step"]: s["s"] for p in pagina["parts"] for s in p["steps"]}
    assert (passi["slew"], passi["focus"], passi["cool"]) == (60, 90, 480)
    assert pagina["blocks"][0]["count"]["dither"]["s"] == 12
    night_setup.write(conn, key, {"focus_s": 240.0, "dither_s": 0.0, "flip_pause_min": 99.0})
    ns = night_setup.for_the_night(conn, key)
    assert (ns.focus_s, ns.dither_s, ns.slew_s) == (240.0, 0.0, 60.0)
    assert ns.flip_pause_min == 5  # the flip is the profile's, whatever was written before


def test_the_last_ask_wins_a_null_clears_and_a_missing_key_keeps(app):
    client, conn = app
    rig, key = setup(conn)
    progetto(conn, key, M31)
    corpo = {"setup_id": rig}
    client.post(PIANO, json={**corpo, "nina": NINA})
    client.post(
        PIANO,
        json={
            **corpo,
            "nina": {"af_posa_s": None, "flip_minuti_max": 12, "flip_minuti_dopo": None},
        },
    )
    p = night_setup.read_profile(conn, key)
    ns = night_setup.read(conn, key)
    assert (p.focus_exposure_s, p.focus_steps) == (None, 4)
    assert (ns.flip_max_min, ns.flip_after_min) == (10, 6)  # the flip only whole
    assert "focus_s" not in night_setup.automatic(p, cooled=True)
    client.post(PIANO, json={**corpo, "nina": {"pannello": None}})  # the panel's last word stays
    client.post(PIANO, json=corpo)
    assert night_setup.read_profile(conn, key) == p
    assert p.panel_said is True
    assert night_setup.read(conn, key).flat_panel is True


def test_a_profile_value_that_cannot_be_a_time_is_not_said_and_the_plan_is_made(app):
    client, conn = app
    rig, key = setup(conn)
    progetto(conn, key, M31)
    storto = {"flip_minuti_dopo": -1, "af_passi_iniziali": 4.5, "camera_temperatura_c": -15.5}
    r = client.post(PIANO, json={"setup_id": rig, "nina": storto})
    assert r.status_code == 200
    p = night_setup.read_profile(conn, key)
    assert (p.flip_said, p.focus_steps, p.camera_temp_c) == (None, 4.5, -15.5)


@pytest.mark.parametrize(("detto", "tenuto"), [(-1.0, None), (0.0, 0.0), (0.5, 0.5)])
def test_only_a_negative_time_is_not_said(app, detto, tenuto):
    _, conn = app
    _, key = setup(conn)
    night_setup.write_profile(conn, key, {"guide_settle_s": detto})
    assert night_setup.read_profile(conn, key).guide_settle_s == tenuto


def test_a_camera_not_known_to_cool_has_no_cooling_automatic(app):
    """La carta non promette un raffreddamento che il piano non fa (Issue #168)."""
    client, conn = app
    rig, key = setup(conn)
    progetto(conn, key, M31)
    conn.execute("UPDATE instruments SET cooled = NULL WHERE kind = 'camera'")
    client.post(PIANO, json={"setup_id": rig, "nina": NINA})
    auto = client.get(f"/api/v1/settings/setup/{rig}/night").json()["auto"]
    assert set(auto) == {"focus_s", "slew_s", "dither_s", *SENZA_PROFILO}


def test_before_any_ask_the_flip_is_the_written_one(app):
    _, conn = app
    _, key = setup(conn)
    night_setup.write(conn, key, {"flip_pause_min": 7.0})
    assert night_setup.for_the_night(conn, key).flip_pause_min == 7.0
    ns, p = night_setup.read(conn, key), night_setup.read_profile(conn, key)
    assert night_setup.from_profile(ns, p) == {}  # the user's own: still written on the card


def test_an_unwritten_season_stays_the_profile_s_in_the_plan(app):
    """La temperatura automatica si vede nella carta; nel piano resta null, quella del profilo."""
    client, conn = app
    rig, key = setup(conn)
    _raffredda(conn)
    riga(conn, progetto(conn, key, M31), "l", 20)
    piano = client.post(PIANO, json={"setup_id": rig, "nina": NINA}).json()
    assert piano["notte"]["camera"] == {
        "temperatura_c": None,
        "raffreddamento_min": 8,
        "riscaldamento_min": 3,
    }


def test_a_plan_composed_before_the_profile_keeps_room_for_the_changes(app):
    """La pagina compone il piano coi tempi a zero; la prima richiesta porta il profilo e il cambio
    cresce: nel piano del plugin un blocco non comincia dentro quello prima."""
    client, conn = app
    rig, key = setup(conn)
    for centro, slug in ((NGC7000, "ngc-7000"), (M31, "m-31")):
        riga(conn, progetto(conn, key, centro, slug=slug), "l", 20)
    assert len(client.post(PAGINA, json={"setup_id": rig}).json()["blocks"]) == 2
    blocchi = client.post(PIANO, json={"setup_id": rig, "nina": NINA}).json()["blocchi"]
    assert len(blocchi) == 2
    a, z = (dt.datetime.fromisoformat(blocchi[i][k]) for i, k in ((0, "fine"), (1, "inizio")))
    assert a <= z


def _ora(h, m=0):
    return dt.datetime(2026, 12, 12, h, m, tzinfo=dt.UTC)


def test_the_grown_change_leaves_a_hand_s_block_and_an_overlap_alone(monkeypatch):
    griglia = [_ora(18) + dt.timedelta(minutes=5 * i) for i in range(60)]
    cielo = SimpleNamespace(
        at=lambda i: griglia[i],
        index_from=lambda t: next(i for i, g in enumerate(griglia) if g >= t),
    )
    n = SimpleNamespace(
        sky=cielo,
        timing=SimpleNamespace(change_s=180.0),
        candidate=lambda b: b,
        kind="deepsky",
    )
    monkeypatch.setattr(night_plan.night_compose, "bounds", lambda sky, t: (0, 59))
    primo = Block("a", "oggetto", 1, 0, _ora(18), _ora(19))
    attaccato = Block("b", "oggetto", 2, 0, _ora(19), _ora(20))
    sopra = Block("c", "oggetto", 3, 0, _ora(18, 30), _ora(20))

    def vivi(*blocchi):
        return night_plan.live(n, night_plan.Saved(blocchi, None, ADESSO, None))[0]

    assert vivi(primo, attaccato) == [primo, replace(attaccato, start=_ora(19, 5))]
    a_mano = replace(attaccato, by_hand=True)
    assert vivi(primo, a_mano) == [primo, a_mano]
    assert vivi(primo, sopra) == [primo, sopra]  # the page says the overlap
    giusto = replace(attaccato, start=_ora(19, 3))  # it starts as the change ends
    assert vivi(primo, giusto) == [primo, giusto]


@pytest.mark.parametrize(
    ("tempi", "secondi"),
    [
        (NightSetup(), None),
        (NightSetup(flip_s=240.0), 240.0),
        (NightSetup(flip_s=240.0, flip_pause_min=0.0, flip_after_min=6.0), 240.0),
        (NightSetup(flip_s=240.0, flip_pause_min=5.0, flip_after_min=6.0), 900.0),
        (NightSetup(flip_pause_min=5.0), 300.0),
    ],
)
def test_the_flip_costs_its_wait_once(tempi, secondi):
    """Doc N.I.N.A., Automated Meridian Flip: con la pausa le pose si fermano a meridiano - pausa e
    riprendono dopo il flip, che parte a meridiano + minuti dopo; senza pausa non si aspetta."""
    assert night_block.flip_lost_s(tempi) == secondi


def test_the_profile_follows_a_renamed_camera_and_the_backup(app):
    _, conn = app
    _, key = setup(conn)
    night_setup.write_profile(
        conn,
        key,
        {"flip_pause_min": 5.0, "flip_after_min": 5.0, "flip_max_min": 9.0, "flat_panel": True},
    )
    data = backup.collect(conn, this_machine=True)
    conn.execute("DELETE FROM rig_profile")
    backup.restore(conn, data)
    atteso = Profile(flip_said=True, panel_said=True)
    assert night_setup.read_profile(conn, key) == atteso
    rigs.follow_piece(conn, InstrumentKind.CAMERA, "ASI2600MM", "ZWO ASI2600MM Pro")
    nuova = "Esprit 100|ZWO ASI2600MM Pro|550.0"
    assert night_setup.read_profile(conn, nuova) == atteso


def test_the_steps_a_setup_does_not_have_last_zero(app):
    """Senza ruota niente cambio filtro, senza raffreddamento niente attese: anche se scritti."""
    _, conn = app
    scritti = {"filter_s": 5.0, "cool_s": 600.0, "warm_s": 300.0, "slew_s": 40.0}
    rig, senza = setup(conn, ruota=None, camera="EOS 700D", ottica="Newton 200")
    conn.execute("UPDATE instruments SET cooled = 0 WHERE name = 'EOS 700D'")
    rigs.declare_no_wheel(conn, rig)
    _, con = setup(conn)
    for key in (senza, con):
        night_setup.write(conn, key, scritti)
    ns = night_setup.for_the_night(conn, senza)
    assert (ns.filter_s, ns.cool_s, ns.warm_s, ns.slew_s) == (0.0, 0.0, 0.0, 40.0)
    ns = night_setup.for_the_night(conn, con)
    assert (ns.filter_s, ns.cool_s, ns.warm_s, ns.slew_s) == (5.0, 600.0, 300.0, 40.0)
    assert night_setup.cools(conn, "nessuno|nessuna|1.0") is False
