"""Le rotte del Piano della notte (notte-col-plugin.md par. 5, 6; piano-della-notte.md): il piano
che legge il plugin con 1, 2 e 3 oggetti, i 422, il piano salvato e i timbri, le azioni della
pagina."""

import datetime as dt
import json
from dataclasses import replace
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from astrolog.api import night_plan as api_night_plan
from astrolog.api.app import TOKEN_HEADER
from astrolog.clock import iso_z, now_iso
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.site_of import home_site
from astrolog.spine import gear_numbers, night_answer, night_frame, night_plan, night_setup
from astrolog.spine.night_compose import Block
from group_bench import luogo
from night_bench import M31, M42, NGC7000, nella_ruota, progetto, riga, setup

ADESSO = "2026-12-12T15:00:00.000Z"  # pomeriggio a Roma: la notte del 12
PIANO = "/api/v1/stanotte/piano"
PAGINA = "/api/v1/stanotte/piano/pagina"
CHIESTO = "2026-12-12T16:00:00+01:00"  # ADESSO nel fuso del sito, come ogni istante del piano


@pytest.fixture
def app(client_vuoto, db_path, monkeypatch):
    monkeypatch.setattr("astrolog.api.night_plan.now_iso", lambda: ADESSO)
    monkeypatch.setattr("astrolog.spine.night_plan.now_iso", lambda: ADESSO)
    conn = connect(db_path)
    for nome, banda in (("L", "L"), ("R", "R"), ("Ha", "HA")):
        conn.execute(
            "INSERT INTO filters(name, passband, created_at) VALUES(?, ?, 'ora')", (nome, banda)
        )
    luogo(conn)
    yield client_vuoto, conn
    conn.close()


TEMPI = {
    "cool_min": 10,
    "unpark_min": 1,
    "open_min": 0,
    "slew_min": 3,
    "focus_min": 3,
    "park_min": 1,
    "close_min": 0,
    "warm_min": 5,
    "filter_s": 8,
    "dither_s": 20,
    "download_s": 3,
    "focus_every_h": 2,
    "flip_min": 4,
    "flat_min": 5,
}


def _oggetti(conn, quanti, **kw):
    rig, key = setup(conn, **kw)
    night_setup.write(conn, key, TEMPI)
    ids = []
    for centro, slug in ((NGC7000, "ngc-7000"), (M31, "m-31"), (M42, "m-42"))[:quanti]:
        p = progetto(conn, key, centro, slug=slug)
        riga(conn, p, "l", 20)
        riga(conn, p, "ha", 10)
        ids.append(p)
    return rig, ids


def _istante(s):
    t = dt.datetime.fromisoformat(s)
    assert t.utcoffset() is not None  # senza fuso il plugin rifiuta il piano
    return t


@pytest.mark.parametrize("quanti", [1, 2, 3])
def test_the_plugin_reads_a_plan_with_one_two_three_objects(app, quanti):
    client, conn = app
    rig, _ = _oggetti(conn, quanti)
    r = client.post(
        PIANO,
        json={
            "modo": "auto",
            "setup_id": rig,
            "nina": {"lat": 45.5455, "lon": 11.5354, "filtri": nella_ruota("L", "Ha")},
        },
    )
    assert r.status_code == 200, r.text
    piano = r.json()
    blocchi = piano["blocchi"]
    assert len({b["nome"] for b in blocchi}) == quanti
    assert piano["avvisi"] == []
    avvio = dt.datetime.fromisoformat(piano["notte"]["avvio"]["ora_utc"].replace("Z", "+00:00"))
    for b in blocchi:
        fasce = b["fasce"]
        assert fasce and all(f["righe"] for f in fasce)
        assert _istante(fasce[0]["inizio"]) == _istante(b["inizio"]) >= avvio
        assert _istante(fasce[-1]["fine"]) == _istante(b["fine"])
        for a, z in zip(fasce, fasce[1:], strict=False):
            assert a["fine"] == z["inizio"]
        assert all(r["pose_per_giro"] >= 1 and r["binning"] == 1 for f in fasce for r in f["righe"])
    for a, z in zip(blocchi, blocchi[1:], strict=False):
        assert _istante(a["fine"]) <= _istante(z["inizio"])


def test_the_plan_carries_the_night_and_each_block_its_project_stars_too(app):
    """Passo 44.5: il plugin li rimanda con ogni frame; le stelle vanno al loro progetto (D4)."""
    client, conn = app
    rig, key = setup(conn)
    buio = {"start_event": "astronomical", "start_offset_min": -60}
    night_setup.write(conn, key, {**TEMPI, **buio})
    p = progetto(conn, key, M31, slug="m-31")
    riga(conn, p, "l", 20)
    riga(conn, p, "r", 0.1, 10.0, ruolo="stars")
    piano = client.post(PIANO, json={"setup_id": rig}).json()
    assert piano["notte"]["night_id"] == "2026-12-12"
    assert {(b["tipo"], b["progetto_id"]) for b in piano["blocchi"]} == {
        ("stelle", p),
        ("oggetto", p),
    }
    domani = client.post(PIANO, json={"setup_id": rig, "night_id": "2026-12-13"}).json()
    assert domani["notte"]["night_id"] == "2026-12-13"
    ricerca = client.post(PIANO, json={"setup_id": rig, "notte": "ricerca"}).json()
    assert ricerca["notte"]["night_id"] == "2026-12-12"


def test_the_computer_that_asks_is_shown_with_its_setup_and_site(app):
    """ADR 0055: la riga del computer dice setup e sito dell'ultimo piano chiesto."""
    client, conn = app
    rig, _ = _oggetti(conn, 1)
    carta = "/api/v1/settings/nina/computers"
    chiavi = [client.post(carta, json={"name": n}).json()["key"] for n in ("Uno", "Due")]
    assert client.post(PIANO, json={"setup_id": rig}).status_code == 200  # senza chiave: il NAS
    r = client.post(PIANO, json={"setup_id": rig}, headers={TOKEN_HEADER: chiavi[0]})
    assert r.status_code == 200
    uno, due = client.get(carta).json()["computers"]
    nome = client.get("/api/v1/stanotte/setup").json()["setup"][0]["nome"]
    sito = conn.execute("SELECT name FROM sites").fetchone()[0]
    assert (uno["setup"], uno["site"]) == (nome, sito) and uno["heard_at"]
    assert (due["setup"], due["site"], due["heard_at"]) == (None, None, None)


def test_the_plan_says_its_kind_the_ask_s_one(app):
    """Issue #162 (par. 6, `notte.tipo`): sempre quello della richiesta, assente = deepsky. Finche'
    la Ricerca non c'e' (par. 5): niente blocchi, l'avviso, e nessun piano Deep sky salvato."""
    client, conn = app
    rig, _ = _oggetti(conn, 1)
    assert client.post(PIANO, json={"setup_id": rig}).json()["notte"]["tipo"] == "deepsky"
    conn.execute("DELETE FROM night_plans")
    r = client.post(PIANO, json={"setup_id": rig, "notte": "ricerca"})
    assert r.status_code == 200, r.text
    piano = r.json()
    assert (piano["notte"]["tipo"], piano["blocchi"]) == ("ricerca", [])
    assert "La Ricerca non e' ancora pronta in AstroLog." in piano["avvisi"]
    assert conn.execute("SELECT COUNT(*) FROM night_plans").fetchone()[0] == 0
    assert client.post(PIANO, json={"setup_id": rig, "notte": "boh"}).status_code == 422


def test_the_plan_always_says_the_camera_cooling(app):
    client, conn = app
    rig, _ = _oggetti(conn, 1)
    piano = client.post(PIANO, json={"setup_id": rig}).json()
    assert piano["notte"]["camera"] == {
        "temperatura_c": None,  # no season written: the profile's
        "raffreddamento_min": 10,
        "riscaldamento_min": 5,
    }
    scritto = client.put(
        f"/api/v1/settings/setup/{rig}/night",
        json={**TEMPI, "winter_temp_c": -10, "summer_temp_c": -5},
    )
    assert scritto.status_code == 200
    assert scritto.json()["winter_temp_c"] == -10
    for fuori in (-51, 31):  # a typo, not a camera's temperature
        sbagliato = {**TEMPI, "winter_temp_c": fuori}
        assert client.put(f"/api/v1/settings/setup/{rig}/night", json=sbagliato).status_code == 422
    piano = client.post(PIANO, json={"setup_id": rig}).json()
    assert piano["notte"]["camera"]["temperatura_c"] == -10  # 12 December in Rome
    conn.execute(
        "UPDATE instruments SET cooled = 0 WHERE name = 'ASI2600MM'"  # as the card writes it
    )
    assert client.post(PIANO, json={"setup_id": rig}).json()["notte"]["camera"] is None


def test_a_camera_nobody_says_cools_is_left_warm_and_said(app):
    """Issue #168: mai Cool su una reflex; il dubbio si dice (Marco 22/12)."""
    client, conn = app
    rig, _ = _oggetti(conn, 1)
    corpo = {"setup_id": rig, "nina": {"lat": 45.5455, "lon": 11.5354}}
    avviso = "Non so se ASI2600MM raffredda: il piano non la raffredda. Scrivilo in Attrezzatura."
    for raffredda, detto in ((1, []), (0, []), (None, [avviso])):
        conn.execute("UPDATE instruments SET cooled = ? WHERE kind = 'camera'", (raffredda,))
        piano = client.post(PIANO, json=corpo).json()
        assert (piano["notte"]["camera"] is None) == (raffredda != 1)
        assert piano["avvisi"] == detto
    assert "la camera del setup raffredda" in night_answer.cooling_unknown(None)


def test_sky_flats_follow_the_flat_choice_and_the_profile_s_panel(app, monkeypatch):
    client, conn = app
    rig, _ = _oggetti(conn, 1)
    assert client.post(PIANO, json={"setup_id": rig}).json()["flat_cielo"] is None  # flat: no
    notte = f"/api/v1/settings/setup/{rig}/night"
    assert client.put(notte, json={**TEMPI, "flat_on": True}).status_code == 200
    piano = client.post(PIANO, json={"setup_id": rig}).json()
    cielo = piano["flat_cielo"]
    assert cielo["sole_deg"] == -10.0  # not written: the default
    assert cielo["altezza_deg"] == 80.0
    assert [s["filtro"] for s in cielo["serie"]] == ["L", "Ha"]
    assert piano["notte"]["fine"]["evento"] == "civil"
    assert "Fine anticipata: flat al cielo, Sole a -10°." in piano["avvisi"]
    scritto = client.put(notte, json={**TEMPI, "flat_on": True, "sky_flat_sun_deg": -7})
    assert scritto.json()["sky_flat_sun_deg"] == -7
    for fuori in (-21, 0):  # the plugin's range: -20 <= x < 0
        sbagliato = {**TEMPI, "flat_on": True, "sky_flat_sun_deg": fuori}
        assert client.put(notte, json=sbagliato).status_code == 422
    assert client.post(PIANO, json={"setup_id": rig}).json()["flat_cielo"]["sole_deg"] == -7
    pannello = client.post(PIANO, json={"setup_id": rig, "nina": {"pannello": True}}).json()
    assert pannello["flat_cielo"] is None
    assert not any("flat al cielo" in a for a in pannello["avvisi"])
    # the panel is the profile's last word for the setup, also when the ask does not carry it
    assert client.post(PIANO, json={"setup_id": rig}).json()["flat_cielo"] is None
    senza = client.post(PIANO, json={"setup_id": rig, "nina": {"pannello": False}}).json()
    assert senza["flat_cielo"] is not None
    dopo = "2026-12-12T15:05:00.000Z"  # a change after the ask: the emptied plan stays empty
    monkeypatch.setattr("astrolog.spine.night_plan.now_iso", lambda: dopo)
    pagina = client.post(PAGINA, json={"setup_id": rig, "action": "open"}).json()
    for blocco in pagina["blocks"]:  # emptied by hand: no flats, and no word of them
        client.post(PAGINA, json={"setup_id": rig, "action": "remove", "block_id": blocco["id"]})
    vuoto = client.post(PIANO, json={"setup_id": rig}).json()
    assert vuoto["blocchi"] == [], (pagina["blocks"], vuoto["blocchi"])
    assert vuoto["flat_cielo"] is None
    assert not any("flat al cielo" in a for a in vuoto["avvisi"])


def test_without_setup_id_the_only_setup_or_a_422_with_the_list(app):
    client, conn = app
    rig, _ = _oggetti(conn, 1)
    assert client.post(PIANO, json={"modo": "auto"}).status_code == 200
    altro, key = setup(conn, ottica="RedCat 51", camera="ASI533MC", ruota=5)
    riga(conn, progetto(conn, key, M31, slug="m-31-b"), "l", 5)
    r = client.post(PIANO, json={"modo": "auto"})
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "setup_mancante"
    assert {s["id"] for s in r.json()["detail"]["setup"]} == {rig, altro}
    assert client.post(PIANO, json={"setup_id": 999}).json()["detail"]["code"] == "setup_mancante"


def test_far_from_every_site_home_with_a_warning_and_missing_filters_warned(app):
    client, conn = app
    rig, _ = _oggetti(conn, 1)
    for corpo in ({"nina": {"lat": 0, "lon": 0, "filtri": nella_ruota("L", "Ha")}}, {}):
        avvisi = client.post(PIANO, json={"setup_id": rig, **corpo}).json()["avvisi"]
        assert len(avvisi) == 1 and "si usa Casa" in avvisi[0]
    r = client.post(
        PIANO, json={"setup_id": rig, "nina": {"lat": 40.0, "lon": 9.0, "filtri": nella_ruota("L")}}
    )
    avvisi = r.json()["avvisi"]
    assert any("si usa Casa" in a for a in avvisi)
    assert any("Ha" in a and "ruota" in a for a in avvisi)


def test_a_colour_setup_without_wheel_sends_rows_without_filter(app):
    client, conn = app
    rig, key = setup(conn, colore=True, ruota=None, camera="ASI533MC")
    night_setup.write(conn, key, TEMPI)
    riga(conn, progetto(conn, key, M42, slug="m-42"), "osc", 5)
    r = client.post(
        PIANO, json={"setup_id": rig, "nina": {"lat": 45.5455, "lon": 11.5354, "filtri": []}}
    )
    piano = r.json()
    righe = [r for b in piano["blocchi"] for f in b["fasce"] for r in f["righe"]]
    assert righe and all("filtro" not in r for r in righe)
    assert piano["avvisi"] == []


def test_a_mosaic_on_a_setup_without_field_is_one_field_and_says_why(app):
    """Issue #167 (mosaico.md: senza le misure del campo non c'e' pannello): un centro solo, le ore
    di tutto il mosaico, e l'avviso che dice cosa manca (Marco 22/12)."""
    client, conn = app
    rig, key = setup(conn, campo=False)
    night_setup.write(conn, key, TEMPI)
    p = progetto(conn, key, M42, slug="m-42", cols=2, righe=2)
    riga(conn, p, "l", 5)
    dove = {"lat": 45.5455, "lon": 11.5354}
    piano = client.post(PIANO, json={"setup_id": rig, "nina": dove}).json()
    (blocco,) = piano["blocchi"]
    assert (blocco["ra_deg"], blocco["dec_deg"]) == M42
    assert piano["avvisi"] == [
        f"Mosaico di {blocco['nome']} pianificato come campo unico: manca il pixel di ASI2600MM."
        " Scrivilo in Attrezzatura."
    ]
    (saputo,) = client.post(PAGINA, json={"setup_id": rig, "action": "open"}).json()["blocks"]
    assert (saputo["panel"], saputo["panels"]) == (0, 1)


@pytest.mark.parametrize("rotta", ["plugin", "pagina"])
def test_a_saved_plan_follows_the_field_written_or_lost(app, rotta):
    """Issue #167: scritto il pixel che l'avviso chiede, il mosaico torna a pannelli nello stesso
    piano (e viceversa); il blocco dell'altro progetto, messo a mano, non si muove."""
    client, conn = app
    rig, key = setup(conn, campo=False)
    night_setup.write(conn, key, TEMPI)
    altro = progetto(conn, key, M31, slug="m-31")
    riga(conn, altro, "l", 2)
    p = progetto(conn, key, M42, slug="m-42", cols=2)
    riga(conn, p, "l", 3)
    client.post(PIANO, json={"setup_id": rig})

    def pixel(valore):
        conn.execute(
            "UPDATE instruments SET pixel_size_um = ?, width_px = 6248, height_px = 4176"
            " WHERE kind = 'camera'",
            (valore,),
        )
        gear_numbers.write(conn)

    def piano():
        if rotta == "plugin":
            avvisi = client.post(PIANO, json={"setup_id": rig}).json()["avvisi"]
            assert not any("Blocchi tolti" in a for a in avvisi)
        blocchi = client.post(PAGINA, json={"setup_id": rig}).json()["blocks"]
        mio = [b["panel"] for b in blocchi if b["project_id"] == p]
        return mio, [(b["start"], b["end"]) for b in blocchi if b["project_id"] == altro]

    prima, fermo = piano()
    assert prima == [0] and fermo
    pixel(3.76)
    dopo, uguale = piano()
    assert dopo and set(dopo) <= {1, 2} and uguale == fermo
    pixel(None)
    assert piano() == ([0], fermo)


def test_the_first_panel_alone_becomes_the_field_and_a_finished_project_stays_said(app):
    """Il pannello 1 da solo cambia forma come gli altri; un progetto finito non e' un cambio di
    forma: il suo blocco resta fra quelli tolti, con l'avviso."""
    client, conn = app
    rig, key = setup(conn)
    night_setup.write(conn, key, TEMPI)
    p = progetto(conn, key, M42, slug="m-42", cols=2)
    riga(conn, p, "l", 3, pannello=1)
    corpo = {"setup_id": rig}
    assert {b["panel"] for b in client.post(PAGINA, json=corpo).json()["blocks"]} == {1}
    conn.execute("UPDATE instruments SET pixel_size_um = NULL WHERE kind = 'camera'")
    gear_numbers.write(conn)
    assert {b["panel"] for b in client.post(PAGINA, json=corpo).json()["blocks"]} == {0}
    progetto(conn, key, M31, slug="m-31")  # one still open, or the setup has no plan at all
    conn.execute("UPDATE projects SET finished_at = '2026-12-12T10:00:00Z' WHERE id = ?", (p,))
    piano = client.post(PIANO, json=corpo).json()
    assert piano["blocchi"] == [] and any("Blocchi tolti: 1" in a for a in piano["avvisi"])


def test_a_mosaic_with_stars_is_not_composed_again_at_every_opening(app):
    """Il blocco stelle sta sempre sul pannello 0, anche in un mosaico: non e' una forma vecchia."""
    client, conn = app
    rig, key = setup(conn)
    buio = {"start_event": "astronomical", "start_offset_min": -60}
    night_setup.write(conn, key, {**TEMPI, **buio})
    p = progetto(conn, key, M31, slug="m-31", cols=2)
    riga(conn, p, "l", 2)
    riga(conn, p, "r", 0.1, 10.0, ruolo="stars")
    blocchi = client.post(PAGINA, json={"setup_id": rig}).json()["blocks"]
    assert {(b["kind"], b["panel"]) for b in blocchi} >= {("stelle", 0), ("oggetto", 1)}
    data = conn.execute("UPDATE night_plans SET changed_at = 'ieri' RETURNING blocks_json")
    salvato = data.fetchone()[0]
    client.post(PAGINA, json={"setup_id": rig})
    ora = conn.execute("SELECT blocks_json, changed_at FROM night_plans").fetchone()
    assert tuple(ora) == (salvato, "ieri")


def test_a_page_with_nothing_to_plan_saves_nothing_and_is_dated_now(app, monkeypatch):
    _, conn = app
    _, key = setup(conn)
    site = home_site(conn)
    assert site is not None
    monkeypatch.setattr("astrolog.spine.night_plan.now_iso", lambda: "2026-12-12T15:05:00.000Z")
    vuoto = night_plan.opened(conn, night_plan.night(conn, key, site, "2026-12-12"))
    assert vuoto == night_plan.Saved((), None, "2026-12-12T15:05:00.000Z", None)
    assert conn.execute("SELECT COUNT(*) FROM night_plans").fetchone()[0] == 0


def test_undo_gives_back_a_plan_with_today_s_shape(app):
    client, conn = app
    rig, key = setup(conn, campo=False)
    night_setup.write(conn, key, TEMPI)
    p = progetto(conn, key, M42, slug="m-42", cols=2)
    riga(conn, p, "l", 3)
    client.post(PAGINA, json={"setup_id": rig})
    client.post(PAGINA, json={"setup_id": rig, "action": "redo"})
    conn.execute(
        "UPDATE instruments SET pixel_size_um = 3.76, width_px = 6248, height_px = 4176"
        " WHERE kind = 'camera'"
    )
    gear_numbers.write(conn)
    tornato = client.post(PAGINA, json={"setup_id": rig, "action": "revert"}).json()
    assert tornato["blocks"] and all(b["panel"] >= 1 for b in tornato["blocks"])


def test_rows_carry_the_wheel_s_own_filter_names(app):
    """Issue #166 (accordo col plugin 21/12): `filtro` e' il nome della ruota di N.I.N.A. che vuol
    dire lo stesso filtro, carattere per carattere; due posizioni uguali: la prima; nessuna: il
    nome del progetto e l'avviso."""
    client, conn = app
    rig, key = setup(conn)
    night_setup.write(conn, key, {**TEMPI, "flat_on": True})
    for nome, forma, banda in (("Lum", "l", "L"), ("Hα", "ha", "HA")):  # glifo-ok
        conn.execute(
            "INSERT INTO filters(name, standard, passband, created_at) VALUES(?, ?, ?, ?)",
            (nome, forma, banda, now_iso()),
        )
    p = progetto(conn, key, M42, slug="m-42")
    riga(conn, p, "lum", 5)
    riga(conn, p, "hα", 5)  # glifo-ok
    dove = {"lat": 45.5455, "lon": 11.5354}

    def chiesto(filtri):
        corpo = {"setup_id": rig, "nina": {**dove, "filtri": nella_ruota(*filtri)}}
        piano = client.post(PIANO, json=corpo).json()
        righe = {r["filtro"] for b in piano["blocchi"] for f in b["fasce"] for r in f["righe"]}
        cielo = piano["flat_cielo"]
        serie = {s["filtro"] for s in cielo["serie"]} if cielo else set()
        return righe, serie, [a for a in piano["avvisi"] if "ruota" in a]

    assert chiesto(["R", "L", "Ha", "H-alpha"]) == ({"L", "Ha"}, {"L", "Ha"}, [])
    assert chiesto(["H-alpha", "Luminance"]) == ({"Luminance", "H-alpha"},) * 2 + ([],)
    righe, _, avvisi = chiesto(["H-alpha"])
    assert righe == {"Lum", "H-alpha"}
    assert avvisi == ["Il filtro Lum del piano non e' nella ruota del profilo di N.I.N.A."]


def test_a_setup_without_wheel_against_a_profile_with_one_cuts_nothing_for_flats(app):
    """Issue #163 (Marco 21/12): senza ruota in AstroLog e filtri in N.I.N.A. i flat non si
    faranno: l'avviso, niente `flat_cielo`, la fine all'ora scelta; la sequenza c'e' lo stesso."""
    client, conn = app
    rig, key = setup(conn, colore=True, ruota=None, camera="ASI533MC")
    night_setup.write(conn, key, {**TEMPI, "flat_on": True})
    riga(conn, progetto(conn, key, M42, slug="m-42"), "osc", 5)
    dove = {"lat": 45.5455, "lon": 11.5354}
    giusto = client.post(PIANO, json={"setup_id": rig, "nina": {**dove, "filtri": []}}).json()
    assert giusto["flat_cielo"] is not None
    corpo = {"setup_id": rig, "nina": {**dove, "filtri": nella_ruota("L", "Ha")}}
    sbagliato = client.post(PIANO, json=corpo).json()
    assert sbagliato["flat_cielo"] is None
    assert sbagliato["notte"]["fine"]["ora_utc"] > giusto["notte"]["fine"]["ora_utc"]
    avviso = "Il setup scelto in AstroLog non ha ruota portafiltri, N.I.N.A. sì: scegli il setup giusto e rigenera."  # noqa: E501
    assert avviso in sbagliato["avvisi"]
    assert not any("flat al cielo" in a for a in sbagliato["avvisi"])
    assert sbagliato["blocchi"]


def test_stars_without_room_in_the_twilight_are_warned(app):
    client, conn = app
    rig, key = setup(conn)
    buio = {"start_event": "astronomical", "start_offset_min": 0}
    buio |= {"end_event": "astronomical", "end_offset_min": 0}
    night_setup.write(conn, key, {**TEMPI, **buio})
    p = progetto(conn, key, M42, slug="m-42")
    riga(conn, p, "l", 20)
    riga(conn, p, "r", None, posa=30.0, ruolo="stars")
    r = client.post(PIANO, json={"setup_id": rig, "nina": {"lat": 45.5455, "lon": 11.5354}})
    piano = r.json()
    assert {b["tipo"] for b in piano["blocchi"]} == {"oggetto"}
    assert any("stelle" in a.lower() and "crepuscolo" in a for a in piano["avvisi"])


def test_a_past_or_malformed_night_is_refused(app):
    client, conn = app
    rig, _ = _oggetti(conn, 1)
    assert (
        client.post(PIANO, json={"setup_id": rig, "night_id": "2026-12-11"}).json()["detail"][
            "code"
        ]
        == "notte_passata"
    )
    assert (
        client.post(PIANO, json={"setup_id": rig, "night_id": "ieri"}).json()["detail"]["code"]
        == "notte_non_valida"
    )


def test_the_first_ask_saves_the_plan_and_the_page_sees_the_stamp(app):
    client, conn = app
    rig, _ = _oggetti(conn, 2)
    primo = client.post(PIANO, json={"setup_id": rig}).json()
    pagina = client.post(PAGINA, json={"setup_id": rig}).json()
    assert len(pagina["blocks"]) == len(primo["blocchi"])
    assert pagina["requested_at"] == CHIESTO
    assert not pagina["changed_after_request"]
    assert len(pagina["proposals"]) == 2


def _previsione(conn, luce, parola):
    """La previsione della notte del 12 per il sito di casa, dal modello delle Impostazioni."""
    (sito,) = conn.execute("SELECT id FROM sites").fetchone()
    mezzogiorno = dt.datetime(2026, 12, 12, 12, tzinfo=dt.timezone(dt.timedelta(hours=1)))
    ore = [
        {
            "at": (mezzogiorno + dt.timedelta(hours=k)).isoformat(),
            "transparency": luce,
            "verdict": parola,
        }
        for k in range(25)
    ]
    conn.execute(
        "INSERT INTO weather_view(site_id, night_date, model, fetched_at, hours_json, summary_json)"
        " VALUES (?, '2026-12-12', ?, ?, ?, '{}')",
        (sito, config.read(conn).weather_model, ADESSO, json.dumps(ore)),
    )


def test_without_a_forecast_the_page_says_so_and_has_no_hours_of_exposure(app):
    client, conn = app
    rig, _ = _oggetti(conn, 2)
    pagina = client.post(PAGINA, json={"setup_id": rig}).json()
    assert pagina["forecast"] == "no_forecast"
    assert pagina["weather"] == []
    assert {p["exposure_s"] for p in pagina["proposals"]} == {None}
    assert {b["exposure_s"] for p in pagina["proposals"] for b in p["moon_bands"]} == {None}


def test_with_a_forecast_hours_of_exposure_are_weighed_and_the_meteo_row_is_drawn(app):
    """Ore di posa pesate dalla trasparenza (ADR 0034); la riga Meteo, parola per tratto; il
    plugin non riceve il meteo (il meteo non cambia il suo piano)."""
    client, conn = app
    rig, _ = _oggetti(conn, 1)
    chiaro = client.post(PAGINA, json={"setup_id": rig, "action": "redo"}).json()
    _previsione(conn, 50.0, "marginal")
    meta = client.post(PAGINA, json={"setup_id": rig}).json()
    assert meta["forecast"] == "known"
    (tratto,) = meta["weather"]
    assert tratto["verdict"] == "marginal"
    assert _istante(tratto["start"]) == dt.datetime(2026, 12, 12, 10, 30, tzinfo=dt.UTC)
    (p,) = meta["proposals"]
    assert p["exposure_s"] > 0
    assert {b["exposure_s"] for b in p["moon_bands"]} != {None}
    assert meta["blocks"] == chiaro["blocks"]
    piano = client.post(PIANO, json={"setup_id": rig}).json()
    assert "weather" not in piano and "forecast" not in piano


def test_an_empty_first_ask_is_not_frozen_the_next_ask_composes(app):
    client, conn = app
    rig, key = setup(conn)
    night_setup.write(conn, key, TEMPI)
    p = progetto(conn, key, M31, slug="m-31")
    assert client.post(PIANO, json={"setup_id": rig}).json()["blocchi"] == []
    assert client.post(PAGINA, json={"setup_id": rig}).json()["requested_at"] == CHIESTO
    riga(conn, p, "l", 20)  # the project gets something to shoot
    assert client.post(PIANO, json={"setup_id": rig}).json()["blocchi"]


def test_a_plan_emptied_by_hand_stays_empty_for_the_plugin(app):
    client, conn = app
    rig, _ = _oggetti(conn, 1)
    piena = client.post(PAGINA, json={"setup_id": rig, "action": "redo"}).json()
    for b in piena["blocks"]:
        client.post(PAGINA, json={"setup_id": rig, "action": "remove", "block_id": b["id"]})
    assert client.post(PIANO, json={"setup_id": rig}).json()["blocchi"] == []


def test_page_actions_complete_remove_undo_rounds_and_put(app, monkeypatch):
    client, conn = app
    rig, (ngc, m31, m42) = _oggetti(conn, 3)
    piena = client.post(PAGINA, json={"setup_id": rig, "action": "redo"}).json()
    assert piena["revertible"] and piena["blocks"]
    primo = piena["blocks"][0]
    tolto = client.post(
        PAGINA, json={"setup_id": rig, "action": "remove", "block_id": primo["id"]}
    ).json()
    assert len(tolto["blocks"]) == len(piena["blocks"]) - 1
    assert not tolto["revertible"]  # una mano chiude l'Annulla
    assert (
        client.post(PAGINA, json={"setup_id": rig, "action": "revert"}).json()["detail"]["code"]
        == "nothing_to_undo"
    )
    pose = client.post(
        PAGINA,
        json={
            "setup_id": rig,
            "action": "rounds",
            "block_id": tolto["blocks"][0]["id"],
            "filter_key": "l",
            "frames": 4,
        },
    ).json()
    righe = pose["blocks"][0]["bands"][0]["rows"]
    assert {r["filter_key"]: r["per_round"] for r in righe}.get("l") == 4
    messo = client.post(
        PAGINA,
        json={
            "setup_id": rig,
            "action": "put",
            "project_id": m42,
            "start": "2026-12-13T02:02:00+01:00",
            "end": "2026-12-13T02:07:00+01:00",
        },
    ).json()
    nuovo = next(b for b in messo["blocks"] if b["by_hand"])
    assert nuovo["start"] == "2026-12-13T02:00:00+01:00"
    assert nuovo["end"] == "2026-12-13T02:15:00+01:00"  # almeno 15 minuti
    assert nuovo["why"] == []
    monkeypatch.setattr("astrolog.spine.night_plan.now_iso", lambda: "2026-12-12T16:00:00.000Z")
    client.post(PIANO, json={"setup_id": rig})
    letto = client.post(PAGINA, json={"setup_id": rig}).json()
    assert not letto["changed_after_request"]
    monkeypatch.setattr("astrolog.spine.night_plan.now_iso", lambda: "2026-12-12T16:30:00.000Z")
    dopo = client.post(
        PAGINA, json={"setup_id": rig, "action": "remove", "block_id": nuovo["id"]}
    ).json()
    assert dopo["changed_after_request"]
    del ngc, m31


def test_a_finished_project_drops_its_blocks_with_a_warning(app):
    client, conn = app
    rig, (ngc, m31) = _oggetti(conn, 2)
    prima = client.post(PIANO, json={"setup_id": rig}).json()["blocchi"]
    assert {b["nome"] for b in prima} == {"ngc-7000", "m-31"}
    conn.execute("UPDATE projects SET finished_at = 'ieri' WHERE id = ?", (ngc,))
    r = client.post(PIANO, json={"setup_id": rig}).json()
    assert {b["nome"] for b in r["blocchi"]} == {"m-31"}
    assert any("Blocchi tolti" in a for a in r["avvisi"])
    del m31


def test_a_saved_block_past_a_night_end_that_moved_is_cut_or_dropped(app):
    """Issue #156: la fine si sposta dopo il salvataggio (flat al cielo, evento cambiato);
    l'ultimo blocco finisce 2 min prima (par. 5), uno tutto oltre si toglie col suo avviso."""
    client, conn = app
    rig, _ = _oggetti(conn, 1)
    piano = client.post(PIANO, json={"setup_id": rig}).json()
    fine = _istante(piano["notte"]["fine"]["ora_utc"].replace("Z", "+00:00"))
    riga_ = conn.execute("SELECT blocks_json FROM night_plans").fetchone()
    salvati = json.loads(riga_[0])
    ultimo = {**salvati[-1], "end": iso_z(fine + dt.timedelta(minutes=40))}
    oltre = {
        **salvati[-1],
        "id": "oltre",
        "start": iso_z(fine + dt.timedelta(minutes=50)),
        "end": iso_z(fine + dt.timedelta(minutes=90)),
    }
    inizio = dt.datetime.fromisoformat(salvati[0]["start"].replace("Z", "+00:00"))
    # un blocco corto dentro la notte (stelle, progetto quasi finito) resta com'e'
    corto = {**salvati[0], "id": "corto", "end": iso_z(inizio + dt.timedelta(minutes=5))}
    blocchi = [corto, *salvati[:-1], ultimo, oltre]
    conn.execute("UPDATE night_plans SET blocks_json = ?", (json.dumps(blocchi),))
    r = client.post(PIANO, json={"setup_id": rig}).json()
    assert len(r["blocchi"]) == len(salvati) + 1
    ultima_posa = fine - dt.timedelta(minutes=2)  # sulla griglia di 5 min, come la compone `fill`
    assert ultima_posa - dt.timedelta(minutes=5) < _istante(r["blocchi"][-1]["fine"]) <= ultima_posa
    assert any("Blocchi tolti: 1" in a for a in r["avvisi"])
    pagina = client.post(PAGINA, json={"setup_id": rig}).json()
    assert pagina["dropped"] == 1


def _salvato(*blocchi: Block) -> night_plan.Saved:
    return night_plan.Saved(blocchi, None, "ora", None)


def test_live_cuts_at_the_last_frame_and_drops_what_has_no_room_left(monkeypatch):
    """Ultima posa alle 19: uno dentro resta, uno a cavallo si taglia, uno che parte alle 19 e uno
    senza progetto si tolgono; senza fine della notte niente si taglia."""
    istanti = [_ora(18, 0), _ora(19, 0)]
    n = replace(_notte_finta((1, 0, False)), sky=SimpleNamespace(at=istanti.__getitem__))
    dentro = Block("a", "oggetto", 1, 0, _ora(17, 0), _ora(18, 0), by_hand=True)
    cavallo = Block("b", "oggetto", 1, 0, _ora(18, 30), _ora(19, 30))
    alle_19 = Block("c", "oggetto", 1, 0, _ora(19, 0), _ora(19, 30))
    orfano = Block("d", "oggetto", 9, 0, _ora(17, 0), _ora(17, 30))
    monkeypatch.setattr(night_plan.night_compose, "bounds", lambda sky, t: (0, 1))
    tenuti, tolti = night_plan.live(n, _salvato(dentro, cavallo, alle_19, orfano))
    assert tenuti == [dentro, replace(cavallo, end=_ora(19, 0))]
    assert tolti == [alle_19, orfano]
    presto = Block("e", "oggetto", 1, 0, _ora(17, 30), _ora(18, 30))  # the start moved to 18
    assert night_plan.live(n, _salvato(presto)) == ([replace(presto, start=_ora(18, 0))], [])
    monkeypatch.setattr(night_plan.night_compose, "bounds", lambda sky, t: None)
    assert night_plan.live(n, _salvato(cavallo)) == ([cavallo], [])


def test_the_plugin_warnings_say_which_edge_moved_and_why_blocks_went():

    spostato = SimpleNamespace(event="astronomical", asked="nautical")
    frame = SimpleNamespace(start=spostato, end=None)
    n = SimpleNamespace(sky=SimpleNamespace(frame=frame), timing=SimpleNamespace(missing=()))
    assert night_answer._warnings(n, [], ["x"], None) == [  # type: ignore[arg-type]
        "L'evento di avvio non c'e' stanotte: si usa il successivo.",
        "Blocchi tolti: 1, progetto finito, senza ore da riprendere o oltre la fine della notte.",
    ]


def test_the_page_opens_on_the_automatic_plan_saved_and_not_asked(app):
    """Marco 21/12: la pagina e' il passaggio prima di N.I.N.A.; il piano c'e' gia'."""
    client, conn = app
    rig, _ = _oggetti(conn, 2)
    aperto = client.post(PAGINA, json={"setup_id": rig, "action": "open"}).json()
    assert aperto["blocks"]
    assert aperto["requested_at"] is None
    assert not aperto["revertible"]
    di_nuovo = client.post(PAGINA, json={"setup_id": rig}).json()
    assert [b["id"] for b in di_nuovo["blocks"]] == [b["id"] for b in aperto["blocks"]]
    letto = client.post(PIANO, json={"setup_id": rig}).json()["blocchi"]
    assert len(letto) == len(aperto["blocks"])


def test_without_open_projects_the_page_has_the_night_without_a_setup(app):
    """Tavola v100, nessun progetto: la notte c'e' lo stesso (cielo, Luna, asse, fasce), senza
    setup, proposte, blocchi; niente si salva. Anche un setup che non ha progetti."""
    client, conn = app
    for corpo in ({}, {"setup_id": 999}):
        r = client.post(PAGINA, json=corpo)
        assert r.status_code == 200, r.json()
        pagina = r.json()
        assert pagina["setup_id"] is None and pagina["setups"] == []
        assert pagina["blocks"] == [] and pagina["proposals"] == []
        assert pagina["axis"] is not None and pagina["moon"] is not None
        assert pagina["sky_bands"] and pagina["shooting"]
        assert not pagina["can_compose"]
        assert pagina["missing_times"] == []  # no setup: no times to write (collaudo 21/12)
    assert conn.execute("SELECT COUNT(*) FROM night_plans").fetchone()[0] == 0


def test_without_open_projects_the_page_keeps_the_setups_dropdown(app):
    """Tavola v100, nessun progetto: «FRA400 ▾» e «mono · ruota 7 filtri» restano; niente si
    salva, e nessuno chiede i tempi: non c'e' niente da pianificare."""
    client, conn = app
    rig, _ = setup(conn)
    pagina = client.post(PAGINA, json={}).json()
    assert pagina["setup_id"] == rig
    voce = pagina["setups"][0]
    assert (voce["setup_id"], voce["blocks"]) == (rig, None)
    assert voce["name"] and voce["sub_line"]
    assert pagina["has_projects"] is False
    assert pagina["blocks"] == [] and pagina["missing_times"] == []
    assert conn.execute("SELECT COUNT(*) FROM night_plans").fetchone()[0] == 0


def test_the_page_lists_every_setup_with_its_blocks_for_the_night(app):
    """Tavola v100 `set`: «FRA400 · 4 blocchi»; null per un setup senza piano di quella notte."""
    client, conn = app
    rig, _ = _oggetti(conn, 2)
    altro, key = setup(conn, ottica="RedCat 51", camera="ASI533MC", ruota=5)
    riga(conn, progetto(conn, key, M31, slug="m-31-b"), "l", 5)
    primo = client.post(PAGINA, json={"setup_id": rig}).json()
    secondo = client.post(PAGINA, json={"setup_id": altro}).json()
    elenco = {s["setup_id"]: s["blocks"] for s in secondo["setups"]}
    assert elenco[rig] == len(primo["blocks"])
    assert elenco[altro] == len(secondo["blocks"])
    assert {s["setup_id"]: s["blocks"] for s in primo["setups"]}[rig] == len(primo["blocks"])
    assert primo["has_projects"] is True


def test_frames_per_round_stop_at_twenty(app):
    """Tavola v100 `giro`: il + si ferma a 20; il backend rifiuta oltre (bad_rounds)."""
    client, conn = app
    rig, _ = _oggetti(conn, 1)
    blocco = client.post(PAGINA, json={"setup_id": rig}).json()["blocks"][0]
    pagina = client.post(PAGINA, json={"setup_id": rig}).json()
    assert (pagina["rounds_min"], pagina["rounds_max"], pagina["has_dark"]) == (1, 20, True)
    chiesta = {"setup_id": rig, "action": "rounds", "block_id": blocco["id"], "filter_key": "l"}
    assert client.post(PAGINA, json={**chiesta, "frames": 20}).status_code == 200
    r = client.post(PAGINA, json={**chiesta, "frames": 21})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "bad_rounds"


def test_opened_with_nothing_to_shoot_the_plan_is_made_once_there_is(app):
    client, conn = app
    rig, key = setup(conn)
    night_setup.write(conn, key, TEMPI)
    p = progetto(conn, key, M31, slug="m-31")
    assert client.post(PAGINA, json={"setup_id": rig}).json()["blocks"] == []
    riga(conn, p, "l", 20)
    assert client.post(PAGINA, json={"setup_id": rig}).json()["blocks"]


def test_add_places_a_proposal_by_the_rules_and_says_when_it_cannot(app):
    client, conn = app
    rig, (ngc, m31, m42) = _oggetti(conn, 3)
    client.post(PAGINA, json={"setup_id": rig})
    for b in client.post(PAGINA, json={"setup_id": rig}).json()["blocks"]:
        if b["project_id"] == m42:
            client.post(PAGINA, json={"setup_id": rig, "action": "remove", "block_id": b["id"]})
    messo = client.post(PAGINA, json={"setup_id": rig, "action": "add", "project_id": m42}).json()
    nuovo = [b for b in messo["blocks"] if b["project_id"] == m42 and b["kind"] == "oggetto"]
    assert len(nuovo) == 1 and not nuovo[0]["by_hand"]
    assert not messo["revertible"]  # a change by hand, as put and remove
    di_nuovo = client.post(PAGINA, json={"setup_id": rig, "action": "add", "project_id": m42})
    assert di_nuovo.status_code == 422 and di_nuovo.json()["detail"]["code"] == "in_plan"
    ignoto = client.post(PAGINA, json={"setup_id": rig, "action": "add", "project_id": 999})
    assert ignoto.json()["detail"]["code"] == "candidate_not_found"
    del ngc, m31


@pytest.mark.parametrize("gesto", ["add", "put"])
def test_a_mosaic_is_added_or_dropped_as_its_proposal_panel_zero(app, gesto):
    """La pagina ha una proposta per progetto e manda pannello 0: per un mosaico vale il primo
    pannello libero, non `candidate_not_found`."""
    client, conn = app
    rig, key = setup(conn)
    night_setup.write(conn, key, TEMPI)
    p = progetto(conn, key, NGC7000, slug="ngc-7000", cols=2, righe=1)
    riga(conn, p, "l", 1)  # un pannello va solo intero (D9): poche ore
    for b in client.post(PAGINA, json={"setup_id": rig}).json()["blocks"]:
        client.post(PAGINA, json={"setup_id": rig, "action": "remove", "block_id": b["id"]})
    ask = {"setup_id": rig, "action": gesto, "project_id": p, "panel": 0}
    if gesto == "put":
        ask |= {"start": "2026-12-12T19:00:00+01:00", "end": "2026-12-12T20:00:00+01:00"}
    r = client.post(PAGINA, json=ask)
    assert r.status_code == 200, r.json()
    messi = [b for b in r.json()["blocks"] if b["project_id"] == p and b["kind"] == "oggetto"]
    assert messi and all(b["panel"] >= 1 for b in messi)


def _notte_finta(*candidati: tuple[int, int, bool]) -> night_plan.Night:
    """Una notte con solo cio' che serve a `_put`: candidati e cambio di 20 min."""
    regole = SimpleNamespace(timing=SimpleNamespace(change_min=20))
    pannelli = [p for p, k, _ in candidati if k > 0]
    cands = tuple(
        SimpleNamespace(
            project_id=p,
            panel=k,
            stars=(SimpleNamespace(filter_key="l"),) if s else (),
            panel_count=pannelli.count(p) if k else 1,
            lines=(SimpleNamespace(filter_key="l"),),
        )
        for p, k, s in candidati
    )
    return night_plan.Night("r", None, regole, None, cands)  # type: ignore[arg-type]


def _ora(h: int, m: int) -> dt.datetime:
    giorno = 13 if h < 12 else 12
    return dt.datetime(2026, 12, giorno, h, m, tzinfo=dt.UTC)


@pytest.mark.parametrize("pannello", [0, 1])  # oggetto singolo, mosaico
def test_a_star_block_dragged_stays_a_star_block(pannello):
    """Tavola v97 387: un blocco stelle si sposta; resta stelle (D4), anche in un mosaico."""
    stelle = Block("s7", "stelle", 7, 0, _ora(17, 0), _ora(17, 30))
    n = _notte_finta((7, pannello, True))
    ask = night_plan.Ask(block_id="s7", start=_ora(17, 10), end=_ora(17, 40))
    (b,) = night_plan._put(n, [stelle], ask)
    assert (b.kind, b.panel, b.start, b.end) == ("stelle", 0, _ora(17, 10), _ora(17, 40))


def test_stretching_near_a_neighbour_leaves_the_other_edge_still():
    """Tavola v97 392-396: l'aggancio entro 8 min vale solo per lo spostamento."""
    a = Block("7.0.0", "oggetto", 7, 0, _ora(23, 0), _ora(0, 0))
    b = Block("8.0.0", "oggetto", 8, 0, _ora(21, 0), _ora(22, 0))
    n = _notte_finta((7, 0, False), (8, 0, False))
    ask = night_plan.Ask(block_id="7.0.0", start=_ora(22, 25), end=_ora(0, 0))
    messo = next(x for x in night_plan._put(n, [a, b], ask) if x.id == "7.0.0")
    assert (messo.start, messo.end) == (_ora(22, 25), _ora(0, 0))


def test_a_block_dragged_near_a_neighbour_snaps_to_its_change():
    """Tavola v97 392: spostato entro 8 min dal cambio del vicino, vi si aggancia intero."""
    a = Block("7.0.0", "oggetto", 7, 0, _ora(23, 0), _ora(0, 0))
    b = Block("8.0.0", "oggetto", 8, 0, _ora(21, 0), _ora(22, 0))
    n = _notte_finta((7, 0, False), (8, 0, False))
    ask = night_plan.Ask(block_id="7.0.0", start=_ora(22, 25), end=_ora(23, 25))
    messo = next(x for x in night_plan._put(n, [a, b], ask) if x.id == "7.0.0")
    assert (messo.start, messo.end) == (_ora(22, 20), _ora(23, 20))


def _codice(fare) -> str:
    with pytest.raises(night_plan.PlanError) as e:
        fare()
    return e.value.code


@pytest.mark.parametrize(("inizio", "fine"), [(None, _ora(19, 0)), (_ora(18, 0), None)])
def test_a_put_without_start_or_end_is_a_bad_span(inizio, fine):
    n = _notte_finta((1, 0, False))
    ask = night_plan.Ask(project_id=1, start=inizio, end=fine)
    assert _codice(lambda: night_plan._put(n, [], ask)) == "bad_span"


def test_a_dropped_proposal_needs_its_candidate_and_gets_a_new_id():
    """Senza progetto chiesto non si inventa un candidato; trovato, il blocco nuovo ha un id."""
    n = _notte_finta((1, 0, False))
    ora = {"start": _ora(18, 0), "end": _ora(19, 0)}
    assert _codice(lambda: night_plan._put(n, [], night_plan.Ask(**ora))) == "candidate_not_found"
    (b,) = night_plan._put(n, [], night_plan.Ask(project_id=1, **ora))
    assert (b.id, b.key, b.start, b.end, b.by_hand) == ("1.0.m0", (1, 0), *ora.values(), True)


def test_a_mosaic_dropped_whole_takes_its_first_panel_not_planned():
    n = _notte_finta((7, 1, False), (7, 2, False), (7, 3, False))
    ask = night_plan.Ask(project_id=7)

    def blocchi(*pannelli):
        return [Block(f"7.{k}", "oggetto", 7, k, _ora(18, 0), _ora(19, 0)) for k in pannelli]

    assert night_plan._new_panel(n, blocchi(1), ask) == 2
    assert night_plan._new_panel(n, blocchi(1, 3), ask) == 2
    assert night_plan._new_panel(n, blocchi(1, 2, 3), ask) == 1  # all planned: the first


def test_the_asked_candidates_are_the_project_s_panel_or_its_whole_mosaic():
    n = _notte_finta((1, 0, False), (7, 1, False), (7, 2, False))
    assert night_plan._asked(n, night_plan.Ask()) == []  # no project asked, none
    assert [c.panel for c in night_plan._asked(n, night_plan.Ask(project_id=7, panel=2))] == [2]
    assert [c.panel for c in night_plan._asked(n, night_plan.Ask(project_id=7))] == [1, 2]


def test_rounds_of_a_block_gone_or_without_frames_are_refused():
    n = _notte_finta((1, 0, False))
    blocchi = [Block("1.0", "oggetto", 1, 0, _ora(18, 0), _ora(19, 0))]
    via = [Block("9.0", "oggetto", 9, 0, _ora(18, 0), _ora(19, 0))]
    chiesto = {"filter_key": "l", "frames": 3}
    for b, ask in (
        (via, night_plan.Ask(block_id="9.0", **chiesto)),
        (blocchi, night_plan.Ask(block_id="1.0", filter_key="l")),
    ):
        assert _codice(lambda b=b, ask=ask: night_plan._rounds(n, b, ask)) == "bad_rounds"
    (b,) = night_plan._rounds(n, blocchi, night_plan.Ask(block_id="1.0", **chiesto))
    assert b.per_round == (("l", 3),)


def test_a_setup_of_the_dropdown_says_its_line_and_its_saved_blocks(app):
    _, conn = app
    n = SimpleNamespace(site=SimpleNamespace(id=1), sky=SimpleNamespace(frame=SimpleNamespace()))
    n.sky.frame.day = "2026-12-12"
    p = night_setup.Plannable(3, "k", "Esprit", False, 7)
    atteso = {"setup_id": 3, "name": "Esprit", "sub_line": "mono · ruota 7 filtri"}
    assert api_night_plan._blocks_of(conn, p, n) == {**atteso, "blocks": None}  # type: ignore[arg-type]


def test_the_night_asked_is_checked_and_tonight_ends_where_the_setup_ends(app, monkeypatch):
    """Chiamata diretta: la rotta gira su un altro filo, che mutmut non vede. Il setup chiude
    all'alba astronomica: dieci minuti dopo e' gia' la notte seguente, prima dell'alba civile."""
    _, conn = app
    _, key = setup(conn)
    night_setup.write(conn, key, {"end_event": "astronomical", "end_offset_min": 0})
    site = home_site(conn)
    assert site is not None
    fine = night_frame.frame(site, "2026-12-12", night_setup.read(conn, key)).end
    civile = night_frame.frame(site, "2026-12-12", night_setup.NightSetup()).end
    assert fine is not None and civile is not None
    adesso = fine.at + dt.timedelta(minutes=10)
    assert adesso < civile.at
    monkeypatch.setattr("astrolog.api.night_plan.now_iso", lambda: iso_z(adesso))
    n, stanotte = api_night_plan._night(conn, key, site, None)
    assert (stanotte, n.sky.frame.day, n.rig_key) == ("2026-12-13", "2026-12-13", key)
    for sito, giorno, codice in (
        (replace(site, timezone=None), None, "sito_senza_fuso"),
        (site, "2026-13-01", "notte_non_valida"),
        (site, "2026-12-12", "notte_passata"),
    ):
        with pytest.raises(HTTPException) as e:
            api_night_plan._night(conn, key, sito, giorno)
        assert (e.value.status_code, e.value.detail) == (422, {"code": codice})


def test_a_night_takes_sky_flats_unless_told_they_will_not_run(app):
    """Issue #163: la pagina e ogni notte senza indicazione hanno i flat al cielo del setup; solo
    il plugin col setup senza ruota contro N.I.N.A. con la ruota li toglie."""
    client, conn = app
    rig, key = setup(conn)
    night_setup.write(conn, key, {**TEMPI, "flat_on": True})
    riga(conn, progetto(conn, key, M42, slug="m-42"), "l", 5)
    site = home_site(conn)
    assert site is not None
    n, stanotte = api_night_plan._night(conn, key, site, None)
    assert n.sky.frame.end is not None and n.sky.frame.end.flat_cut
    assert night_plan.night(conn, key, site, stanotte).sky.frame.flats is not None
    pagina = client.post(PAGINA, json={"setup_id": rig, "action": "open"}).json()
    assert pagina["end"]["flat_cut"]


def test_rounds_for_a_filter_not_in_the_block_and_a_time_without_offset_are_refused(app):
    client, conn = app
    rig, (_, _, m42) = _oggetti(conn, 3)
    blocco = client.post(PAGINA, json={"setup_id": rig, "action": "redo"}).json()["blocks"][0]
    r = client.post(
        PAGINA,
        json={
            "setup_id": rig,
            "action": "rounds",
            "block_id": blocco["id"],
            "filter_key": "sii",
            "frames": 4,
        },
    )
    assert r.status_code == 422 and r.json()["detail"]["code"] == "bad_rounds"
    r = client.post(
        PAGINA,
        json={
            "setup_id": rig,
            "action": "put",
            "project_id": m42,
            "start": "2026-12-13T02:00:00",
            "end": "2026-12-13T03:00:00",
        },
    )
    assert r.status_code == 422
