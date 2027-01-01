"""La Torre di controllo (notte-col-plugin.md par. 8) da cio' che il plugin gia' manda: il piano
chiesto, i frame annunciati, gli eventi. Solo lettura."""

import datetime as dt
import json
from dataclasses import fields, replace
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder

from astrolog.api import night_plan as api_night_plan
from astrolog.api import tower as api_tower
from astrolog.api.models_night_plan import PluginAsk
from astrolog.clock import iso_z, parse_iso
from astrolog.db.connect import connect
from astrolog.spine import night_answer, night_setup, rigs, tower, tower_charts
from astrolog.spine.asked_plan import AskedRow
from astrolog.spine.night_sky import Candidate
from group_bench import luogo
from night_bench import M31, NGC7000, nella_ruota, progetto, riga, setup

POMERIGGIO = "2026-12-12T15:00:00.000Z"
TORRE = "/api/v1/tower"
POSE = "/api/v1/stanotte/pose"
STATO = "/api/v1/stanotte/stato"
SCARTO = dt.timedelta(minutes=4)  # il cambio di blocco: 180 s di puntamento e 60 di fuoco


@pytest.fixture
def banco(client_vuoto, db_path, monkeypatch):
    """Un'ora sola per tutta l'app, che il test sposta."""
    ora = {"adesso": POMERIGGIO}
    for modulo in ("api.night_plan", "spine.night_plan", "api.tower", "api.models_announced",
                   "api.models_night_events"):  # fmt: skip
        monkeypatch.setattr(f"astrolog.{modulo}.now_iso", lambda: ora["adesso"])
    conn = connect(db_path)
    for nome, banda in (("L", "L"), ("Ha", "HA")):
        conn.execute(
            "INSERT INTO filters(name, passband, created_at) VALUES(?, ?, 'ora')", (nome, banda)
        )
    luogo(conn)
    yield Banco(client_vuoto, conn, ora)
    conn.close()


class Banco:
    """Il plugin finto: chiede il piano, annuncia frame, manda eventi."""

    def __init__(self, client, conn, ora):
        self.client, self.conn, self.ora, self.n = client, conn, ora, 0

    def alle(self, istante):
        self.ora["adesso"] = istante if isinstance(istante, str) else iso_z(istante)

    def piano(self, rig, **corpo):
        """Chiamata diretta, non per la rete: cosi' i mutanti sanno quale test la prova."""
        chiesto = PluginAsk.model_validate({"setup_id": rig, **corpo})
        fermo = SimpleNamespace(board=SimpleNamespace(is_running=lambda: False))
        richiesta = SimpleNamespace(app=SimpleNamespace(state=fermo), state=SimpleNamespace())
        return api_night_plan.plugin_plan(chiesto, richiesta, self.conn)

    def frame(self, rig, inizio, **campi):
        """Annunciato appena finito, come fa il plugin."""
        self.n += 1
        fine = parse_iso(inizio) + dt.timedelta(seconds=campi.get("posa_s", 300))
        self.alle(fine)
        corpo = {"id": f"f{self.n}", "setup_id": rig, "night_id": "2026-12-12", "posa_s": 300,
                 "blocco": "oggetto", "inizio_utc": inizio, **campi}  # fmt: skip
        assert self.client.post(POSE, json=corpo).status_code == 200

    def evento(self, rig, quando, tipo, livello="info", **campi):
        self.n += 1
        self.alle(quando)
        corpo = {"id": f"e{self.n}", "setup_id": rig, "night_id": "2026-12-12", "tipo": tipo,
                 "livello": livello, "quando_utc": quando, **campi}  # fmt: skip
        assert self.client.post(STATO, json=corpo).status_code == 200

    def torre(self):
        return jsonable_encoder(api_tower.tower_page(self.conn))

    def testa(self):
        return jsonable_encoder(api_tower.tower_head(self.conn))

    def scheda(self):
        (carta,) = self.torre()["cards"]
        return carta


def _due_oggetti(conn):
    rig, key = setup(conn)
    night_setup.write(conn, key, {"slew_s": 180, "focus_s": 60})
    for centro, slug in ((NGC7000, "ngc-7000"), (M31, "m-31")):
        p = progetto(conn, key, centro, slug=slug)
        riga(conn, p, "l", 20)
        riga(conn, p, "ha", 10)
    return rig


def _utc(ora_del_piano):
    return parse_iso(ora_del_piano).astimezone(dt.UTC)


def test_nobody_connected_is_an_empty_tower(banco):
    torre = banco.torre()
    assert (torre["cards"], torre["diary"], torre["night"]) == ([], [], None)
    assert banco.testa() == {"connected": False, "working": 0}


def test_a_computer_with_its_key_shows_the_round_mark_until_it_is_turned_off(banco):
    carta = "/api/v1/settings/nina/computers"
    banco.client.post(carta, json={"name": "Osservatorio"})
    assert banco.testa() == {"connected": True, "working": 0}
    (c,) = banco.client.get(carta).json()["computers"]
    banco.client.patch(f"{carta}/{c['id']}", json={"on": False})
    assert banco.testa()["connected"] is False


def test_a_plan_asked_and_not_started_waits_with_what_comes(banco):
    rig = _due_oggetti(banco.conn)
    blocchi = banco.piano(rig)["blocchi"]
    carta = banco.scheda()
    assert (carta["setup_id"], carta["state"], carta["night"]) == (rig, "ready", "2026-12-12")
    assert carta["tonight"] is True
    assert [n["object"] for n in carta["next"] if n["kind"] == "block"] == [
        b["nome"] for b in blocchi
    ]
    assert carta["next"][-1]["kind"] == "end"
    assert carta["last_frame"] is None and carta["frames"] == 0


def test_a_sequence_shooting_says_the_object_its_filters_and_its_measures(banco):
    rig = _due_oggetti(banco.conn)
    nina = {"lat": 45.5455, "lon": 11.5354, "filtri": nella_ruota("Lum", "Halfa"),
            "flip_pausa_prima_min": 0, "flip_minuti_dopo": 5, "flip_minuti_max": 5}  # fmt: skip
    b = banco.piano(rig, nina=nina)["blocchi"][0]
    inizio = _utc(b["inizio"])
    banco.evento(rig, iso_z(inizio), "sequenza_avviata")
    primo, dopo = inizio + SCARTO, inizio + SCARTO + dt.timedelta(minutes=6)
    comuni = {"oggetto": b["nome"], "filtro": b["fasce"][0]["righe"][0]["filtro"]}
    banco.frame(rig, iso_z(primo), **comuni, hfr=2.1, stelle=900, guida_rms_arcsec=0.6)
    banco.frame(rig, iso_z(dopo), **comuni, hfr=1.9, stelle=1000, temperatura_camera_c=-10)
    carta = banco.scheda()
    assert (carta["state"], carta["object"], carta["frames"]) == ("shooting", b["nome"], 2)
    ultimo = carta["last_frame"]
    assert (ultimo["hfr_px"], ultimo["star_count"], ultimo["sensor_temp_c"]) == (1.9, 1000, -10)
    assert ultimo["guide_rms_arcsec"] is None  # non detto: mai quello di prima
    assert _utc(ultimo["at"]) == dopo
    fatte = {r["filter"]: r["done"] for r in carta["plan"]["rows"]}
    assert fatte[comuni["filtro"]] == 2 and sum(fatte.values()) == 2
    assert all(r["frames"] >= 1 for r in carta["plan"]["rows"])
    assert carta["plan"]["done_s"] == 600
    assert 0 < carta["altitude_deg"] < 90
    assert b["nome"] not in [n["object"] for n in carta["next"]]  # e' adesso, non dopo
    assert banco.testa() == {"connected": True, "working": 1}


def test_the_altitude_is_the_sky_s_at_this_hour(banco):
    """Contro la formula di una mano sola: un blocco al transito sta a 90 - |lat - dec|."""
    rig, key = setup(banco.conn)
    p = progetto(banco.conn, key, M31, slug="m-31")
    riga(banco.conn, p, "l", 20)
    (b,) = banco.piano(rig)["blocchi"]
    transito = dt.datetime(2026, 12, 12, 18, 32, tzinfo=dt.UTC)  # M 31 da Arcugnano
    assert _utc(b["inizio"]) < transito < _utc(b["fine"])
    banco.frame(rig, iso_z(transito - dt.timedelta(minutes=5)), oggetto=b["nome"], filtro="L")
    assert banco.scheda()["altitude_deg"] == pytest.approx(90 - (45.55 - 41.27), abs=0.6)


def test_not_safe_is_a_pause_until_it_is_safe_again(banco):
    rig = _due_oggetti(banco.conn)
    b = banco.piano(rig)["blocchi"][0]
    t = _utc(b["inizio"]) + SCARTO
    banco.evento(rig, iso_z(t - SCARTO), "sequenza_avviata")
    banco.frame(rig, iso_z(t), oggetto=b["nome"], filtro="L")
    nuvole = iso_z(t + dt.timedelta(minutes=6))
    banco.evento(rig, nuvole, "non_sicuro", "avviso")
    carta = banco.scheda()
    assert carta["state"] == "paused"
    assert _utc(carta["since"]) == parse_iso(nuvole)
    assert carta["last_warning"]["kind"] == "non_sicuro"
    # una pausa lunga resta una pausa: il plugin non ha niente da dire finche' dura
    banco.alle(t + dt.timedelta(hours=2))
    assert banco.scheda()["state"] == "paused"
    banco.evento(rig, iso_z(t + dt.timedelta(hours=2)), "sicuro")
    assert banco.scheda()["state"] == "shooting"


def test_a_pause_ends_with_its_sequence(banco):
    """Fermata mentre non e' sicuro: a sequenza ferma il plugin non manda `sicuro`."""
    rig = _due_oggetti(banco.conn)
    b = banco.piano(rig)["blocchi"][0]
    t = _utc(b["inizio"]) + SCARTO
    minuti = [iso_z(t + dt.timedelta(minutes=m)) for m in (0, 5, 10, 12, 20)]
    banco.evento(rig, minuti[0], "sequenza_avviata")
    banco.evento(rig, minuti[1], "non_sicuro", "avviso")
    banco.evento(rig, minuti[2], "sequenza_finita", "avviso", esito="fermata")
    banco.evento(rig, minuti[3], "sequenza_avviata")
    banco.frame(rig, minuti[3], oggetto=b["nome"], filtro="L")
    assert banco.scheda()["state"] == "shooting"
    assert banco.testa()["working"] == 1
    banco.evento(rig, minuti[4], "non_sicuro", "avviso")
    carta = banco.scheda()
    assert (carta["state"], _utc(carta["since"])) == ("paused", parse_iso(minuti[4]))


def test_a_long_silence_is_said_and_never_called_offline(banco):
    rig = _due_oggetti(banco.conn)
    b = banco.piano(rig)["blocchi"][0]
    t = _utc(b["inizio"]) + SCARTO
    banco.frame(rig, iso_z(t), oggetto=b["nome"], filtro="L")
    fine = t + dt.timedelta(seconds=300)
    banco.alle(fine + dt.timedelta(minutes=15))
    assert banco.scheda()["state"] == "shooting"
    banco.alle(fine + dt.timedelta(minutes=15, seconds=1))
    carta = banco.scheda()
    assert (carta["state"], _utc(carta["heard_at"])) == ("silent", fine)
    assert banco.testa()["working"] == 0


def test_the_silence_grows_with_the_exposure(banco):
    """Pose da 10 minuti: tre pose senza notizie, non un quarto d'ora."""
    rig = _due_oggetti(banco.conn)
    b = banco.piano(rig)["blocchi"][0]
    t = _utc(b["inizio"]) + SCARTO
    banco.frame(rig, iso_z(t), oggetto=b["nome"], filtro="L", posa_s=600)
    fine = t + dt.timedelta(seconds=600)
    banco.alle(fine + dt.timedelta(minutes=30))
    assert banco.scheda()["state"] == "shooting"
    banco.alle(fine + dt.timedelta(minutes=31))
    assert banco.scheda()["state"] == "silent"


def test_before_the_next_object_it_waits_for_it(banco):
    rig = _due_oggetti(banco.conn)
    b = banco.piano(rig)["blocchi"][0]
    prima = _utc(b["inizio"]) - dt.timedelta(minutes=40)
    banco.evento(rig, iso_z(prima), "sequenza_avviata")
    banco.alle(prima + dt.timedelta(minutes=30))
    carta = banco.scheda()
    assert (carta["state"], carta["next"][0]["object"]) == ("waiting", b["nome"])


@pytest.mark.parametrize(("esito", "stato"), [("completata", "finished"), ("fermata", "stopped")])
def test_a_finished_sequence_sums_the_night(banco, esito, stato):
    rig = _due_oggetti(banco.conn)
    a, z = banco.piano(rig)["blocchi"][:2]
    t = _utc(a["inizio"]) + SCARTO
    banco.frame(rig, iso_z(t), oggetto=a["nome"], filtro="L")
    banco.frame(rig, iso_z(t + dt.timedelta(minutes=6)), oggetto=a["nome"], filtro="Ha")
    ultimo = _utc(z["inizio"]) + SCARTO
    banco.frame(rig, iso_z(ultimo), oggetto=z["nome"], filtro="L")
    fine = iso_z(ultimo + dt.timedelta(minutes=20))
    banco.evento(rig, fine, "sequenza_finita", "info", esito=esito)
    carta = banco.scheda()
    assert (carta["state"], _utc(carta["since"])) == (stato, parse_iso(fine))
    assert [(o["name"], o["frames"], o["exposure_s"]) for o in carta["objects"]] == [
        (a["nome"], 2, 600), (z["nome"], 1, 300)]  # fmt: skip
    assert (carta["plan"], carta["next"], carta["altitude_deg"]) == (None, [], None)


def test_a_sequence_started_again_after_its_end_shoots_again(banco):
    rig = _due_oggetti(banco.conn)
    b = banco.piano(rig)["blocchi"][0]
    t = _utc(b["inizio"]) + SCARTO
    banco.evento(rig, iso_z(t), "sequenza_finita", "avviso", esito="fermata")
    banco.frame(rig, iso_z(t + dt.timedelta(minutes=2)), oggetto=b["nome"], filtro="L")
    assert banco.scheda()["state"] == "shooting"


def test_the_day_after_the_card_tells_the_last_night(banco):
    rig = _due_oggetti(banco.conn)
    b = banco.piano(rig)["blocchi"][0]
    banco.frame(rig, iso_z(_utc(b["inizio"]) + SCARTO), oggetto=b["nome"], filtro="L")
    banco.alle("2026-12-13T14:00:00.000Z")
    carta = banco.scheda()
    assert (carta["tonight"], carta["state"]) == (False, "unclosed")  # mai detta finita
    assert (carta["plan"], carta["next"]) == (None, [])
    assert banco.torre()["shooting"] == 0


def test_a_plan_never_started_does_not_hide_the_last_night_shot(banco):
    rig = _due_oggetti(banco.conn)
    banco.frame(rig, "2026-12-12T19:00:00.000Z", oggetto="M 31", filtro="L")
    banco.alle("2026-12-13T15:00:00.000Z")
    banco.piano(rig)
    assert (banco.scheda()["night"], banco.scheda()["state"]) == ("2026-12-13", "ready")
    banco.alle("2026-12-14T15:00:00.000Z")
    carta = banco.scheda()
    assert (carta["night"], carta["state"], carta["frames"]) == ("2026-12-12", "unclosed", 1)


def test_a_plan_of_a_past_night_alone_leaves_no_card_but_the_round_mark(banco):
    """Sul NAS la chiave non serve: che il plugin abbia chiamato lo dice il piano."""
    rig = _due_oggetti(banco.conn)
    banco.piano(rig)
    banco.alle("2026-12-14T15:00:00.000Z")
    assert banco.torre()["cards"] == []
    assert banco.testa() == {"connected": True, "working": 0}


def test_an_error_alone_of_a_past_night_is_not_a_plan_ready(banco):
    rig = _due_oggetti(banco.conn)
    banco.evento(rig, "2026-12-12T17:00:00.000Z", "istruzione_fallita", "errore")
    banco.alle("2026-12-13T15:00:00.000Z")
    assert banco.scheda()["state"] == "unclosed"


def test_after_the_last_block_it_closes_and_gives_no_false_alarm(banco):
    """Flat, riscaldamento, attesa dell'alba: il plugin non dice niente finche' durano."""
    rig = _due_oggetti(banco.conn)
    b = banco.piano(rig)["blocchi"][-1]
    fine = _utc(b["fine"])
    banco.frame(rig, iso_z(fine - dt.timedelta(minutes=10)), oggetto=b["nome"], filtro="L")
    banco.alle(fine + dt.timedelta(minutes=40))
    carta = banco.scheda()
    assert (carta["state"], carta["silent_min"], carta["plan"]) == ("closing", None, None)
    assert banco.testa()["working"] == 0
    banco.evento(rig, iso_z(fine + dt.timedelta(minutes=50)), "sequenza_finita", esito="completata")
    assert banco.scheda()["state"] == "finished"


def test_a_transit_starts_when_the_plugin_was_told(banco, monkeypatch):
    """Il cambio di una serie sta prima di `inizio`, in `preparazione`."""
    rig = _due_oggetti(banco.conn)
    normale = banco.piano(rig)["blocchi"][0]["inizio"]
    assert _utc(banco.scheda()["next"][0]["at"]) == _utc(normale)
    monkeypatch.setattr(Candidate, "series", True)
    monkeypatch.setattr(night_answer, "_trials", lambda p: dt.timedelta())
    monkeypatch.setattr(night_answer, "_measured", lambda *_: {})
    banco.piano(rig)
    assert _utc(banco.scheda()["next"][0]["at"]) == _utc(normale) + SCARTO


def _blocchi(conn, *blocchi):
    """Il piano chiesto, coi blocchi della Ricerca detti qui: tipo, nome, inizio."""
    scritti = [
        {"kind": t, "name": n, "start": f"2026-12-12T{a}:00:00.000Z", "flip_at": None, "rows": [],
         "end": f"2026-12-12T{a}:30:00.000Z", "curve": []} for t, n, a in blocchi
    ]  # fmt: skip
    conn.execute("UPDATE asked_plans SET blocks_json = ?", (json.dumps(scritti),))


def test_a_clock_off_says_whose_hour_it_spoils(banco):
    """46.13.7: dopo la fine, o dopo lo Start seguente, conta l'ora della misura e non l'arrivo."""
    rig = _due_oggetti(banco.conn)
    banco.piano(rig)
    _blocchi(
        banco.conn, ("transito", "X-1b", 19), ("minimo", "RZ Cas", 21), ("oggetto", "M 31", 22)
    )
    banco.evento(rig, "2026-12-12T18:30:00.000Z", "sequenza_avviata")
    banco.evento(rig, "2026-12-12T20:10:00.000Z", "sequenza_finita", esito="fermata")
    prima = banco.scheda()
    buono = {"errore_s": -0.2, "precisione_s": 0.02, "voto": "sufficiente"}
    male = {"errore_s": 12.4, "precisione_s": 0.02, "voto": "insufficiente"}
    banco.evento(rig, "2026-12-12T20:20:00.000Z", "orologio", orologio=buono)
    banco.evento(rig, "2026-12-12T18:31:00.000Z", "orologio", "avviso", orologio=male)
    dopo = banco.scheda()
    assert (dopo["state"], dopo["since"]) == (prima["state"], prima["since"])
    assert dopo["state"] == "stopped"
    righe = [e for e in banco.torre()["diary"] if e["kind"] == "orologio"]
    assert [(e["clock_error_s"], e["clock_vote"], e["clock_unreliable"]) for e in righe] == [
        (-0.2, "sufficiente", []),
        (12.4, "insufficiente", ["X-1b"]),
    ]
    assert dopo["last_warning"]["clock_unreliable"] == ["X-1b"]


def test_a_clock_not_measured_spoils_nothing(banco):
    rig = _due_oggetti(banco.conn)
    banco.piano(rig)
    _blocchi(banco.conn, ("transito", "X-1b", 19))
    niente = dict.fromkeys(("errore_s", "precisione_s", "voto"))
    banco.evento(rig, "2026-12-12T18:31:00.000Z", "orologio", "avviso", orologio=niente)
    (riga,) = banco.torre()["diary"]
    assert (riga["clock_error_s"], riga["clock_unreliable"]) == (None, [])


def test_a_neo_s_clock_is_judged_on_the_setup_s_pixel(banco, monkeypatch):
    rig = _due_oggetti(banco.conn)
    banco.piano(rig)
    _blocchi(banco.conn, ("neo", "2027 AB", 19))
    misura = {"errore_s": 0.3, "precisione_s": None, "voto": "x"}
    banco.evento(rig, "2026-12-12T18:31:00.000Z", "orologio", orologio=misura)
    for scala, chi in ((1.4, ["2027 AB"]), (1.6, [])):  # un decimo di pixel: 0,28 e 0,32 s
        monkeypatch.setattr(rigs, "written_scale", lambda *_, s=scala: s)
        assert banco.torre()["diary"][0]["clock_unreliable"] == chi


def test_tomorrow_s_plan_asked_tonight_leaves_tonight_s_running(banco):
    rig = _due_oggetti(banco.conn)
    b = banco.piano(rig)["blocchi"][0]
    banco.frame(rig, iso_z(_utc(b["inizio"]) + SCARTO), oggetto=b["nome"], filtro="L")
    prima = banco.scheda()["plan"]
    assert prima is not None
    banco.piano(rig, night_id="2026-12-13")
    assert banco.scheda()["plan"] == prima
    banco.alle("2026-12-13T15:00:00.000Z")
    assert (banco.scheda()["night"], banco.scheda()["state"]) == ("2026-12-13", "ready")


def test_a_night_still_to_come_does_not_take_the_card(banco):
    """Un PC con l'orologio avanti fermerebbe la scheda su una notte che non arriva."""
    rig = _due_oggetti(banco.conn)
    banco.frame(rig, "2026-12-12T19:00:00.000Z", oggetto="M 31", filtro="L")
    adesso = banco.ora["adesso"]
    banco.frame(rig, "2031-01-01T19:00:00.000Z", oggetto="M 42", night_id="2031-01-01")
    banco.alle(adesso)
    carta = banco.scheda()
    assert (carta["night"], carta["state"], carta["frames"]) == ("2026-12-12", "shooting", 1)


def test_a_frame_dated_years_away_stays_off_the_axis(banco):
    rig, _ = setup(banco.conn)
    banco.frame(rig, "1990-01-01T00:00:00.000Z", oggetto="M 31", hfr=9.0)
    banco.frame(rig, "2026-12-12T19:30:00.000Z", oggetto="M 31", hfr=2.0)
    g = _grafici(banco, rig)
    assert [p["value"] for p in g["hfr"]["points"]] == [2.0]
    assert g["hfr"]["points"][0]["x"] == pytest.approx(0.5)
    assert len(g["hours"]) == 1


def test_the_last_error_and_the_last_warning_are_two(banco):
    rig = _due_oggetti(banco.conn)
    banco.piano(rig)
    banco.evento(rig, "2026-12-12T17:00:00.000Z", "istruzione_fallita", "errore",
                 istruzione="Centra", motivo="plate solve", oggetto="M 31")  # fmt: skip
    banco.evento(rig, "2026-12-12T17:10:00.000Z", "di_domani", "avviso")
    banco.evento(rig, "2026-12-12T17:20:00.000Z", "sequenza_avviata")
    carta = banco.scheda()
    errore = carta["last_error"]
    assert (errore["instruction"], errore["reason"]) == ("Centra", "plate solve")
    assert carta["last_warning"]["kind"] == "di_domani"


def test_the_diary_goes_from_the_latest_and_says_each_object_once(banco):
    rig = _due_oggetti(banco.conn)
    a, z = banco.piano(rig)["blocchi"][:2]
    t = _utc(a["inizio"])
    banco.evento(rig, iso_z(t), "sequenza_avviata")
    banco.frame(rig, iso_z(t + SCARTO), oggetto=a["nome"], filtro="L")
    banco.frame(rig, iso_z(t + 2 * SCARTO), oggetto=a["nome"], filtro="Ha")
    banco.frame(rig, iso_z(_utc(z["inizio"]) + SCARTO), oggetto=z["nome"], filtro="L")
    diario = banco.torre()["diary"]
    assert [(r["kind"], r["object"]) for r in diario] == [
        ("object", z["nome"]), ("object", a["nome"]), ("sequenza_avviata", None)]  # fmt: skip
    assert {r["setup_id"] for r in diario} == {rig}


def test_two_setups_are_two_cards_by_name(banco):
    uno = _due_oggetti(banco.conn)
    due, key = setup(banco.conn, ottica="Askar 103", camera="ASI294", focale=700.0)
    p = progetto(banco.conn, key, M31, slug="m-31")
    riga(banco.conn, p, "l", 5)
    banco.piano(uno)
    banco.piano(due)
    carte = banco.torre()["cards"]
    assert {c["setup_id"] for c in carte} == {uno, due}
    assert [c["name"] for c in carte] == sorted(c["name"] for c in carte)


def test_without_a_plan_the_frames_alone_make_the_card(banco):
    """Una sequenza non fatta dal plugin: niente piano ne' altezza, il resto si'."""
    rig, _ = setup(banco.conn)
    banco.frame(rig, "2026-12-12T19:00:00.000Z", oggetto="Saturno", night_id=None, blocco=None)
    carta = banco.scheda()
    assert (carta["state"], carta["object"], carta["site"]) == ("shooting", "Saturno", None)
    assert (carta["plan"], carta["altitude_deg"], carta["next"]) == (None, None, [])


def test_another_object_in_the_block_s_hours_is_the_one_said(banco):
    """Piano chiesto, poi una sequenza propria: ne' nome ne' altezza ne' blocco dell'altro."""
    rig = _due_oggetti(banco.conn)
    b = banco.piano(rig)["blocchi"][0]
    t = _utc(b["inizio"]) + SCARTO
    banco.evento(rig, iso_z(t - SCARTO), "sequenza_avviata")
    assert banco.scheda()["object"] == b["nome"]  # nessun frame ancora: vale il blocco
    banco.frame(rig, iso_z(t), oggetto="Saturno", blocco=None)
    carta = banco.scheda()
    assert (carta["state"], carta["object"]) == ("shooting", "Saturno")
    assert (carta["plan"], carta["altitude_deg"], carta["kind"]) == (None, None, None)
    assert _grafici(banco, rig)["altitude"] is None
    banco.frame(rig, iso_z(t + 2 * SCARTO), oggetto=b["nome"], filtro="L")
    carta = banco.scheda()
    assert (carta["object"], sum(r["done"] for r in carta["plan"]["rows"])) == (b["nome"], 1)


def test_a_frame_before_the_block_or_without_a_name_leaves_the_block_s_object(banco):
    rig = _due_oggetti(banco.conn)
    b = banco.piano(rig)["blocchi"][0]
    inizio = _utc(b["inizio"])
    banco.frame(rig, iso_z(inizio - dt.timedelta(minutes=5)), oggetto="Saturno", blocco=None)
    banco.alle(inizio + SCARTO)
    assert banco.scheda()["object"] == b["nome"]
    banco.frame(rig, iso_z(inizio + SCARTO), blocco=None)
    assert banco.scheda()["object"] == b["nome"]


@pytest.mark.parametrize(
    ("posa", "filtri", "con_l", "senza"),
    [
        (300, ["Ha"], 0, 1),  # montato un filtro che il piano non ha
        (300, ["L"], 1, 0),  # lo stesso della riga L: prima quella
        (60, ["L", "Ha"], 0, 2),  # la durata dice la riga
    ],
)
def test_a_row_without_filter_takes_the_mounted_one(banco, posa, filtri, con_l, senza):
    rig, key = setup(banco.conn)
    p = progetto(banco.conn, key, M31, slug="m-31")
    riga(banco.conn, p, "l", 20)
    riga(banco.conn, p, "", 20, posa=posa)
    (b,) = banco.piano(rig)["blocchi"]
    t = _utc(b["inizio"]) + SCARTO
    for i, filtro in enumerate(filtri):
        banco.frame(rig, iso_z(t + i * SCARTO), oggetto=b["nome"], filtro=filtro, posa_s=posa)
    piano = banco.scheda()["plan"]
    assert {r["filter"]: r["done"] for r in piano["rows"]} == {"L": con_l, None: senza}
    assert piano["done_s"] == posa * len(filtri)


def test_a_full_row_leaves_the_mounted_filter_s_frames_to_the_one_without():
    righe = [AskedRow("L", "L", 300, 1), AskedRow(None, None, 300, 2)]
    vuoto = tower.Frame(**dict.fromkeys(f.name for f in fields(tower.Frame)))
    pose = [replace(vuoto, filter_name="L", exposure_s=300)] * 3
    assert [r.done for r in tower._tally(righe, pose)] == [1, 2]


def test_what_names_no_living_setup_has_no_card(banco):
    banco.frame(None, "2026-12-12T19:00:00.000Z", oggetto="M 31")
    banco.frame(99, "2026-12-12T19:10:00.000Z", oggetto="M 31")
    assert banco.torre()["cards"] == []


def test_the_charts_carry_the_night_s_curve_and_every_frame(banco):
    rig = _due_oggetti(banco.conn)
    b = banco.piano(rig)["blocchi"][0]
    t = _utc(b["inizio"]) + SCARTO
    banco.frame(rig, iso_z(t), oggetto=b["nome"], filtro="L", hfr=2.0, stelle=800)
    banco.frame(rig, iso_z(t + SCARTO), oggetto=b["nome"], filtro="Ha", guida_rms_arcsec=0.7)
    banco.frame(rig, iso_z(t + 2 * SCARTO), oggetto=b["nome"], filtro="L", hfr=3.0, stelle=400)
    g = _grafici(banco, rig)
    alta = g["altitude"]
    assert (alta["top"], alta["bottom"], g["limit_y"]) == (90, 0, pytest.approx(2 / 3))
    assert len(alta["points"]) > 50
    assert all(p["y"] == pytest.approx(1 - p["value"] / 90) for p in alta["points"])
    assert g["shot_from"] < g["shot_to"] == g["now_x"]
    hfr = g["hfr"]
    assert [p["value"] for p in hfr["points"]] == [2.0, None, 3.0]
    assert [p["y"] for p in hfr["points"]] == [pytest.approx(1.15 / 1.3), None,
                                               pytest.approx(0.15 / 1.3)]  # fmt: skip
    assert (hfr["last"], hfr["mean"]) == (3.0, 2.5)
    assert (g["stars"]["bottom"], g["stars"]["top"]) == (0, pytest.approx(920))
    assert g["guide"]["top"] == pytest.approx(0.7 * 1.15)
    with pytest.raises(HTTPException) as e:
        api_tower.charts_of_card(999, banco.conn)
    assert (e.value.status_code, e.value.detail) == (404, {"code": "setup_not_found"})


def test_the_two_axes_of_the_guide_share_one_scale(banco):
    """RA e Dec separate, come PHD2; il totale solo se il plugin non dice gli assi."""
    rig, _ = setup(banco.conn)
    banco.frame(rig, "2026-12-12T20:00:00.000Z", guida_rms_arcsec=0.5, guida_rms_ra_arcsec=0.4,
                guida_rms_dec_arcsec=0.3)  # fmt: skip
    banco.frame(rig, "2026-12-12T20:10:00.000Z", guida_rms_arcsec=1.0, guida_rms_ra_arcsec=0.8,
                guida_rms_dec_arcsec=0.6)  # fmt: skip
    ultimo = banco.scheda()["last_frame"]
    assert (ultimo["guide_ra_arcsec"], ultimo["guide_dec_arcsec"]) == (0.8, 0.6)
    g = _grafici(banco, rig)
    assert g["guide"] is None
    assert g["guide_ra"]["top"] == g["guide_dec"]["top"] == pytest.approx(0.8 * 1.15)
    assert (g["guide_ra"]["last"], g["guide_dec"]["last"]) == (0.8, 0.6)
    assert g["guide_dec"]["mean"] == pytest.approx(0.45)


def _grafici(banco, rig):
    grafici = api_tower.charts_of_card(rig, banco.conn)
    assert isinstance(grafici, tower_charts.TowerCharts)
    return jsonable_encoder(grafici)


def test_the_page_reads_the_same_over_the_wire(banco):
    rig = _due_oggetti(banco.conn)
    b = banco.piano(rig)["blocchi"][0]
    banco.frame(rig, iso_z(_utc(b["inizio"]) + SCARTO), oggetto=b["nome"], filtro="L", hfr=2.0)
    for via, diretto in (("", banco.torre()), ("/head", banco.testa()),
                         (f"/{rig}/charts", _grafici(banco, rig))):  # fmt: skip
        r = banco.client.get(TORRE + via)
        assert (r.status_code, r.json()) == (200, diretto)
    r = banco.client.get(f"{TORRE}/999/charts")
    assert (r.status_code, r.json()["detail"]) == (404, {"code": "setup_not_found"})


def test_the_axis_hours_are_the_clock_s_at_the_site(banco):
    rig = _due_oggetti(banco.conn)
    banco.piano(rig)
    ore = _grafici(banco, rig)["hours"]
    assert [h["at"][11:16] for h in ore[:3]] == ["17:00", "19:00", "21:00"]
    passi = [z["x"] - a["x"] for a, z in zip(ore, ore[1:], strict=False)]
    assert all(p == pytest.approx(passi[0]) for p in passi)


def test_without_a_plan_the_axis_is_the_frames_hours(banco):
    rig, _ = setup(banco.conn)
    for inizio in ("2026-12-12T19:30:00.000Z", "2026-12-12T21:00:00.000Z"):
        banco.frame(rig, inizio, oggetto="Saturno", hfr=2.0)
    g = _grafici(banco, rig)
    assert [p["x"] for p in g["hfr"]["points"]] == [pytest.approx(0.5 / 3), pytest.approx(2 / 3)]
    assert (g["altitude"], g["limit_y"], g["shot_from"], g["guide"]) == (None, None, None, None)
    assert [h["at"][11:16] for h in g["hours"]] == ["21:00", "23:00"]


def test_the_flip_is_after_the_transit_by_the_profile_s_minutes(banco):
    rig, key = setup(banco.conn)
    p = progetto(banco.conn, key, M31, slug="m-31")
    riga(banco.conn, p, "l", 20)
    nina = {"flip_pausa_prima_min": 0, "flip_minuti_dopo": 10, "flip_minuti_max": 15}
    b = banco.piano(rig, nina=nina)["blocchi"][0]
    banco.frame(rig, iso_z(_utc(b["inizio"])), oggetto=b["nome"], filtro="L")
    carta = banco.scheda()
    transito = dt.datetime(2026, 12, 12, 18, 32, tzinfo=dt.UTC)
    ritardo = _utc(carta["flip_at"]) - transito
    assert ritardo == pytest.approx(dt.timedelta(minutes=10), abs=dt.timedelta(minutes=2))
    assert (carta["next"][0]["kind"], carta["next"][0]["at"]) == ("flip", carta["flip_at"])
    g = _grafici(banco, rig)
    assert g["now_x"] < g["flip_x"] < 1
