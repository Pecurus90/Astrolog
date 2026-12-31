"""Lo stato dal vivo, la miniatura e il fuoco (notte-col-plugin.md par. 8): cosa si tiene, cosa
entra nel diario da un cambio di stato, cosa dice la scheda."""

import asyncio
import datetime as dt
from dataclasses import replace
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder

from astrolog.api import body as api_body
from astrolog.api import live as api_live
from astrolog.api import night_events as api_night_events
from astrolog.api import tower as api_tower
from astrolog.api.models_announced import AnnouncedFrame
from astrolog.api.models_live import SentStatus
from astrolog.api.models_night_events import SentEvent
from astrolog.clock import iso_z, parse_iso
from astrolog.db.connect import connect
from astrolog.spine import (
    announced_arrival,
    focus_run,
    live_picture,
    live_status,
    night_diary,
    tower_live,
)
from group_bench import luogo
from night_bench import M31, progetto, setup

VIVO = "/api/v1/stanotte/vivo"
MINIATURA = "/api/v1/stanotte/miniatura"
SERA = "2026-12-12T20:00:00.000Z"
JPEG = b"\xff\xd8\xff\xe0" + b"x" * 40


@pytest.fixture
def banco(client_vuoto, db_path, monkeypatch):
    ora = {"adesso": SERA}
    for modulo in ("api.live", "api.tower", "api.models_announced", "api.models_night_events"):
        monkeypatch.setattr(f"astrolog.{modulo}.now_iso", lambda: ora["adesso"])
    conn = connect(db_path)
    luogo(conn)
    rig, key = setup(conn)
    yield Banco(client_vuoto, conn, ora, rig, key)
    conn.close()


class Banco:
    """N.I.N.A. finta: manda stati, eventi e pose con le rotte chiamate dirette."""

    def __init__(self, client, conn, ora, rig, key):
        self.client, self.conn, self.ora, self.n = client, conn, ora, 0
        self.rig, self.key = rig, key

    def vivo(self, secondi=0, **campi):
        """Uno stato `secondi` dopo le 20."""
        self.ora["adesso"] = _dopo(secondi)
        corpo = {"setup_id": self.rig, "intervallo_s": 15, "quando_utc": _dopo(secondi),
                 "night_id": "2026-12-12", "fase": "in_corso", "oggetto": "M 31",
                 "blocco": "oggetto", **campi}  # fmt: skip
        return api_live.take_status(SentStatus.model_validate(corpo), self.conn)

    def evento(self, secondi, tipo, **campi):
        self.n += 1
        self.ora["adesso"] = _dopo(secondi)
        corpo = {"id": f"e{self.n}", "setup_id": self.rig, "night_id": "2026-12-12",
                 "tipo": tipo, "livello": "info", "quando_utc": _dopo(secondi),
                 **campi}  # fmt: skip
        api_night_events.take_event(SentEvent.model_validate(corpo), self.conn)

    def posa(self, secondi, **campi):
        self.n += 1
        self.ora["adesso"] = _dopo(secondi)
        corpo = {"id": f"f{self.n}", "setup_id": self.rig, "night_id": "2026-12-12",
                 "posa_s": 300, "blocco": "oggetto", "oggetto": "M 31",
                 "inizio_utc": _dopo(secondi - 300), **campi}  # fmt: skip
        announced_arrival.arrive(self.conn, AnnouncedFrame.model_validate(corpo).shot())
        return f"f{self.n}"

    def torre(self, secondi=None):
        if secondi is not None:
            self.ora["adesso"] = _dopo(secondi)
        return jsonable_encoder(api_tower.tower_page(self.conn))

    def scheda(self, secondi=None):
        (carta,) = self.torre(secondi)["cards"]
        return carta

    def diario(self, secondi=None):
        """Dal primo all'ultimo."""
        return [e["kind"] for e in reversed(self.torre(secondi)["diary"])]


def _dopo(secondi):
    return iso_z(parse_iso(SERA) + dt.timedelta(seconds=secondi))


def _utc(ora):
    return iso_z(parse_iso(ora).astimezone(dt.UTC))


def test_a_status_never_refuses_a_strange_value(client_vuoto, db_path):
    conn = connect(db_path)
    luogo(conn)
    rig, _ = setup(conn)
    strano = {"setup_id": rig, "intervallo_s": "x", "quando_utc": 7, "fase": "di_domani",
              "posa": "no", "guida": [1], "camera": {"temperatura_c": "fredda"},
              "montatura": {"fase": 3, "lato": "su"}, "sicuro": "forse",
              "disco_libero_gb": -1, "nuovo": {"a": 1}}  # fmt: skip
    r = client_vuoto.post(VIVO, json=strano)
    assert (r.status_code, r.json()) == (200, {"kept": True})
    tenuto = live_status.of(conn, rig)
    assert (tenuto.phase, tenuto.pier_side, tenuto.interval_s) == ("di_domani", "su", 15.0)
    assert (tenuto.camera_temp_c, tenuto.safe, tenuto.disk_free_gb) == (None, None, None)
    assert tenuto.exposing is False and tenuto.said_at == tenuto.arrived_at
    conn.close()


@pytest.mark.parametrize("chi", [None, 999, "uno"])
def test_a_status_of_no_setup_of_ours_is_let_go(banco, chi):
    assert banco.vivo(setup_id=chi).kept is False
    assert banco.torre()["cards"] == []


def test_every_field_of_a_status_is_kept(banco):
    banco.vivo(
        attesa_fine_utc=_dopo(60), blocco="cometa",
        posa={"inizio_utc": _dopo(-20), "posa_s": 300, "filtro": "Ha", "binning": 2},
        guida={"fase": "guida", "rms_arcsec": 0.5, "rms_ra_arcsec": 0.4, "rms_dec_arcsec": 0.3},
        camera={"temperatura_c": -10.1, "raffreddamento_pct": 48},
        montatura={"fase": "insegue", "lato": "est"},
        meteo={"temperatura_c": 5.0, "punto_rugiada_c": 1.0},
        disco_libero_gb=412.3, tetto="aperto", sicuro=True,
    )  # fmt: skip
    assert live_status.of(banco.conn, banco.rig) == live_status.LiveStatus(
        setup_id=banco.rig, interval_s=15, said_at=SERA, night_date="2026-12-12", block="cometa",
        object_name="M 31", phase="in_corso", wait_ends_at=_dopo(60), exposing=True,
        exposure_start=_dopo(-20), exposure_s=300, exposure_filter="Ha", exposure_binning=2,
        guide_phase="guida", guide_rms_arcsec=0.5, guide_ra_arcsec=0.4, guide_dec_arcsec=0.3,
        camera_temp_c=-10.1, cooler_pct=48, mount_phase="insegue", pier_side="est",
        settled_side="est", air_temp_c=5.0, dew_point_c=1.0, disk_free_gb=412.3, roof="aperto",
        safe=True, arrived_at=SERA, phase_since=SERA, roof_since=SERA, safe_since=SERA,
    )  # fmt: skip


@pytest.mark.parametrize("silenzio_s, da", [(45, SERA), (45.001, None)])
def test_the_phase_counts_again_after_a_silence_and_the_roof_does_not(banco, silenzio_s, da):
    """Tre invii mancati: la coda del plugin e' forse in arrivo, la fase si conta da qui."""
    prima = live_status.LiveStatus(
        setup_id=banco.rig, interval_s=15, said_at=SERA, phase="in_corso", roof="aperto",
        arrived_at=SERA,
    )  # fmt: skip
    dopo = replace(prima, arrived_at=_dopo(silenzio_s))
    for stato in (prima, dopo):
        assert live_status.arrive(banco.conn, stato, None)
    ora = live_status.of(banco.conn, banco.rig)
    assert (ora.phase_since, ora.roof_since) == (da or dopo.arrived_at, SERA)


def test_an_interval_too_long_to_tell_a_silence_is_not_believed(banco):
    banco.vivo(intervallo_s=86400)
    assert live_status.of(banco.conn, banco.rig).interval_s == 300


def test_the_card_says_what_nina_does_now(banco):
    banco.vivo(
        posa={"inizio_utc": _dopo(-20), "posa_s": 300, "filtro": "Ha", "binning": 1},
        guida={"fase": "guida", "rms_arcsec": 0.5, "rms_ra_arcsec": 0.4, "rms_dec_arcsec": 0.3},
        camera={"temperatura_c": -10.0, "raffreddamento_pct": 48},
        montatura={"fase": "insegue", "lato": "est"},
        disco_libero_gb=412.3, tetto="aperto", sicuro=True,
    )  # fmt: skip
    carta = banco.scheda(10)
    assert (carta["state"], carta["object"], carta["live"]) == ("shooting", "M 31", True)
    assert carta["exposure"] == {
        "exposure_s": 300, "elapsed_s": 30, "filter": "Ha", "binning": 1}  # fmt: skip
    assert carta["guide"] == {
        "phase": "guida", "rms_arcsec": 0.5, "ra_arcsec": 0.4, "dec_arcsec": 0.3}  # fmt: skip
    assert carta["gear"] == {
        "camera_temp_c": -10.0, "cooler_pct": 48, "mount": "insegue", "side": "est",
        "dew_margin_c": None, "dew_risk": False, "disk_free_gb": 412.3, "disk_short": False,
        "roof": "aperto", "safe": True}  # fmt: skip
    assert _utc(carta["gear_at"]) == _utc(carta["heard_at"]) == SERA
    assert (carta["waits_until"], carta["star_lost_at"], carta["closed_at"]) == (None, None, None)


def test_the_exposure_counts_on_nina_s_clock_and_never_past_its_end(banco):
    """L'orologio del PC di N.I.N.A. avanti di un'ora non allunga la posa."""
    un_ora = 3600
    corpo = {"inizio_utc": _dopo(un_ora - 20), "posa_s": 60}
    banco.vivo(quando_utc=_dopo(un_ora), posa=corpo)
    assert banco.scheda(5)["exposure"]["elapsed_s"] == 25
    assert banco.scheda(44)["exposure"]["elapsed_s"] == 60
    banco.vivo(50, posa={"inizio_utc": None, "posa_s": None})
    assert banco.scheda()["exposure"]["elapsed_s"] is None
    banco.vivo(60, posa=None)
    assert banco.scheda()["exposure"] is None


def test_offline_after_three_missed_statuses(banco):
    banco.vivo()
    assert banco.scheda(45)["state"] == "shooting"
    carta = banco.scheda(46)
    assert (carta["state"], carta["live"], carta["silent_min"]) == ("offline", False, 0)
    assert _utc(carta["since"]) == SERA
    assert (carta["exposure"], carta["guide"]) == (None, None)
    assert carta["gear"] is not None  # l'ultimo stato arrivato resta
    assert banco.scheda(14 * 60)["silent_min"] == 14
    assert banco.torre()["shooting"] == 0


def test_a_plugin_that_stops_sending_statuses_is_read_from_its_frames(banco):
    """Tornato a un plugin vecchio: i frame arrivano ancora, fuori linea sarebbe falso."""
    banco.vivo()
    banco.posa(1000)
    assert banco.scheda(1010)["state"] == "shooting"
    assert banco.scheda(1000 + 901)["state"] == "silent"


def test_a_plan_asked_long_after_the_last_status_is_a_plan_ready(banco):
    """N.I.N.A. caduta ieri, oggi un plugin senza stato dal vivo chiede il piano."""
    banco.vivo(0, fase="ferma", oggetto=None)
    casa = banco.conn.execute("SELECT id FROM sites").fetchone()[0]
    banco.conn.execute(
        "INSERT INTO asked_plans(setup_id, site_id, night_date, min_altitude_deg, blocks_json,"
        " asked_at) VALUES(?, ?, '2026-12-12', 30, '[]', ?)",
        (banco.rig, casa, _dopo(600)),
    )
    assert banco.scheda(660)["state"] == "ready"


def test_tonight_s_card_takes_a_status_of_any_night(banco):
    """Un piano di domani in N.I.N.A.: `night_id` e' di domani, ma si riprende adesso."""
    banco.posa(0)
    banco.vivo(10, night_id="2026-12-13", guida={"fase": "guida"})
    banco.evento(20, "nina_chiuso")
    assert banco.scheda()["state"] == "closed"
    banco.vivo(30, night_id="2026-12-13")
    assert banco.scheda()["state"] == "shooting"


def test_two_setups_offline_together_say_the_network(banco):
    altro, _ = setup(banco.conn, ottica="RedCat 51", camera="ASI533MM Pro", focale=250.0)
    banco.vivo()
    assert banco.torre(300)["offline_min"] is None  # uno solo: affare suo
    banco.vivo(60, setup_id=altro)
    assert banco.torre(100)["offline_min"] is None  # il secondo risponde
    assert banco.torre(60 + 9 * 60)["offline_min"] == 9


@pytest.mark.parametrize(
    ("fase", "campi", "stato"),
    [("attesa", {"attesa_fine_utc": _dopo(600)}, "waiting"), ("ferma", {"oggetto": None}, "idle"),
     ("in_corso", {}, "shooting"), ("in_corso", {"oggetto": None}, "shooting")],
)  # fmt: skip
def test_the_sequence_s_phase_is_the_card_s_state(banco, fase, campi, stato):
    banco.vivo(fase=fase, **campi)
    carta = banco.scheda()
    assert carta["state"] == stato
    assert carta["waits_until"] == (None if fase != "attesa" else "2026-12-12T21:10:00+01:00")


def test_nina_fallen_and_opened_again_leaves_the_sequence_stopped(banco):
    banco.evento(0, "sequenza_avviata")
    banco.vivo(10, fase="ferma", oggetto=None, quando_utc=_dopo(-5))
    assert banco.scheda()["state"] == "shooting"  # detto prima dell'avvio
    banco.vivo(20, fase="ferma", oggetto=None)
    assert banco.scheda()["state"] == "stopped"


def test_a_pause_stays_one_with_a_live_status(banco):
    banco.evento(0, "sequenza_avviata")
    banco.evento(10, "non_sicuro", livello="avviso")
    banco.vivo(20, sicuro=False)
    assert banco.scheda()["state"] == "paused"


def test_a_live_setup_is_never_silent(banco):
    banco.evento(0, "sequenza_avviata")
    banco.vivo(3600, oggetto=None)
    assert banco.scheda()["state"] == "shooting"


def test_nina_closed_is_not_offline(banco):
    banco.evento(0, "sequenza_avviata")
    banco.vivo(10)
    banco.evento(20, "nina_chiuso")
    carta = banco.scheda(4000)
    assert (carta["state"], _utc(carta["closed_at"])) == ("closed", _dopo(20))
    banco.vivo(4100, fase="ferma", oggetto=None)  # riaperta
    carta = banco.scheda()
    assert (carta["state"], carta["closed_at"]) == ("stopped", None)


def test_just_closed_nothing_goes_on(banco):
    """L'ultimo stato sarebbe ancora fresco, ma N.I.N.A. non c'e' piu'."""
    banco.vivo(0, posa=POSA, guida={"fase": "guida"})
    banco.evento(5, "nina_chiuso")
    carta = banco.scheda(10)
    assert (carta["live"], carta["exposure"], carta["guide"]) == (False, None, None)
    assert carta["gear"] is not None


@pytest.mark.parametrize("detto", [19, 20])
def test_a_status_said_before_the_closing_but_come_after_does_not_open_nina_again(banco, detto):
    """Un `/vivo` lento, su un'altra connessione: conta quando e' stato detto (accordo 27/12)."""
    banco.evento(0, "sequenza_avviata")
    banco.vivo(10)
    banco.evento(20, "nina_chiuso")
    banco.vivo(25, quando_utc=_dopo(detto))
    carta = banco.scheda(26)
    assert (carta["state"], carta["live"], _utc(carta["closed_at"])) == ("closed", False, _dopo(20))
    banco.vivo(40)
    carta = banco.scheda(41)
    assert (carta["state"], carta["live"], carta["closed_at"]) == ("shooting", True, None)


@pytest.mark.parametrize(("finita", "stato"), [(False, "closed"), (True, "finished")])
def test_nina_opened_the_day_after_leaves_last_night_as_it_was(banco, finita, stato):
    banco.evento(0, "sequenza_avviata")
    banco.vivo(10)
    if finita:
        banco.evento(15, "sequenza_finita", esito="completata")
    banco.evento(20, "nina_chiuso")
    banco.vivo(18 * 3600, fase="ferma", oggetto=None, night_id=None)
    carta = banco.scheda()
    assert (carta["night"], carta["state"]) == ("2026-12-12", stato)
    assert _utc(carta["closed_at"]) == _dopo(20)
    assert carta["live"] is True  # N.I.N.A. e' aperto adesso


def test_a_setup_never_used_goes_offline_and_does_not_vanish(banco):
    banco.vivo(0, fase="ferma", oggetto=None)
    assert banco.scheda(60)["state"] == "offline"
    assert banco.torre(18 * 3600)["cards"] == []  # un'altra notte


def test_a_finished_night_stays_finished_and_says_nina_closed(banco):
    banco.evento(0, "sequenza_avviata")
    banco.evento(10, "sequenza_finita", esito="completata")
    banco.evento(20, "nina_chiuso")
    carta = banco.scheda(30)
    assert (carta["state"], _utc(carta["closed_at"])) == ("finished", _dopo(20))


def test_nina_closed_in_the_afternoon_leaves_last_night_s_card(banco):
    banco.posa(0)
    pomeriggio = 18 * 3600  # le 14 UTC del giorno dopo: gia' la notte dopo
    banco.evento(pomeriggio, "nina_chiuso", night_id=None)
    carta = banco.scheda(pomeriggio + 60)
    assert (carta["night"], carta["tonight"], carta["state"]) == ("2026-12-12", False, "unclosed")


def test_nina_open_by_day_does_not_hide_last_night_and_shows_its_equipment(banco):
    banco.posa(0)
    giorno = 18 * 3600
    banco.vivo(giorno, fase="ferma", oggetto=None, night_id=None, tetto="chiuso")
    carta = banco.scheda()
    assert (carta["night"], carta["gear"]["roof"]) == ("2026-12-12", "chiuso")
    assert banco.scheda(giorno + 60)["gear"] is None  # non e' di quella notte


def test_a_new_object_enters_the_diary_once(banco):
    banco.vivo(0)
    banco.vivo(15)
    banco.vivo(30, oggetto=None)
    banco.vivo(45)
    banco.posa(400)
    banco.vivo(415, oggetto="M 42")
    detto = banco.torre()["diary"]
    assert [(e["kind"], e["object"]) for e in reversed(detto)] == [
        ("object", "M 31"), ("object", "M 42")]  # fmt: skip


POSA = {"inizio_utc": SERA, "posa_s": 300}
FUOCHI = {"inizio_utc": None, "posa_s": None}


def _lato(lato, fase="insegue", posa=POSA, **campi):
    return {"montatura": {"fase": fase, "lato": lato}, "posa": posa, **campi}


def test_a_flip_is_the_side_changed_between_two_exposures_of_an_object(banco):
    banco.vivo(0, **_lato("est"))
    banco.vivo(15, **_lato("ovest", "in_movimento"))
    banco.vivo(30, **_lato(None))  # il driver tace
    banco.vivo(45, **_lato("ovest", posa=None))
    banco.vivo(60, **_lato("ovest", posa=FUOCHI))  # centra: non riprende ancora
    assert "flip" not in banco.diario()
    banco.vivo(75, **_lato("ovest"))
    banco.vivo(90, **_lato("ovest"))
    assert banco.diario().count("flip") == 1
    banco.vivo(105, **_lato("est"))
    assert banco.diario().count("flip") == 2


@pytest.mark.parametrize("prima", [_lato("est"), _lato("est", "parcheggiata", None, oggetto=None)])
def test_going_to_a_new_object_is_never_a_flip(banco, prima):
    """L'oggetto nuovo si dice prima che la montatura si muova: il lato e' quello di prima."""
    banco.vivo(0, **{"oggetto": "M 42", **prima})
    banco.vivo(15, **_lato("est", posa=None))
    banco.vivo(30, **_lato("ovest", "in_movimento", None))
    banco.vivo(45, **_lato("ovest"))
    assert "flip" not in banco.diario()


def test_another_night_is_not_compared(banco):
    banco.vivo(0, **_lato("est"), guida={"fase": "stella_persa"})
    banco.vivo(86400, **_lato("ovest"), guida={"fase": "guida"}, night_id="2026-12-13")
    assert banco.diario() == ["object"]


def test_the_guide_star_lost_and_found(banco):
    banco.vivo(0, guida={"fase": "guida"})
    banco.vivo(15, guida={"fase": "stella_persa"})
    banco.vivo(30, guida={"fase": "stella_persa"})
    carta = banco.scheda()
    assert _utc(carta["star_lost_at"]) == _dopo(15)
    assert (carta["last_error"]["kind"], carta["state"]) == ("star_lost", "shooting")
    banco.vivo(45, guida={"fase": "calibra"})
    assert banco.scheda()["star_lost_at"] is None
    banco.vivo(60, guida={"fase": "stella_persa"})
    banco.vivo(75, guida={"fase": "guida"})
    assert banco.diario()[1:] == ["star_lost", "star_lost", "guide_back"]
    assert banco.scheda()["star_lost_at"] is None


def test_a_change_is_a_whole_line_of_the_night(banco):
    """Con la sua notte anche quando il plugin non la dice, e il progetto solo se esiste."""
    pid = progetto(banco.conn, banco.key, M31, slug="m-31")
    banco.vivo(0, **_lato("est"), progetto_id=pid, night_id=None, guida={"fase": "stella_persa"})
    banco.vivo(15, **_lato("ovest"), progetto_id=pid, night_id=None, guida={"fase": "guida"},
               quando_utc=_dopo(12))  # fmt: skip
    righe = banco.conn.execute("SELECT * FROM night_events ORDER BY rowid").fetchall()
    assert [(r["kind"], r["level"], r["happened_at"], r["arrived_at"]) for r in righe] == [
        ("object", None, SERA, SERA), ("star_lost", "errore", SERA, SERA),
        ("flip", "info", _dopo(12), _dopo(15)), ("guide_back", "info", _dopo(12), _dopo(15)),
    ]  # fmt: skip
    assert {(r["setup_id"], r["project_id"], r["night_date"], r["block"], r["object_name"])
            for r in righe} == {(banco.rig, pid, "2026-12-12", "oggetto", "M 31")}  # fmt: skip


def test_an_event_s_night_is_the_plan_s_too(banco):
    banco.evento(0, "messa_a_fuoco", night_id="2026-12-13")
    assert [r[0] for r in banco.conn.execute("SELECT night_date FROM night_events")] == [
        "2026-12-13"]  # fmt: skip


def test_the_plan_s_night_wins_over_the_clock_s(banco):
    banco.vivo(0, night_id="2026-12-13")
    assert live_status.of(banco.conn, banco.rig).night_date == "2026-12-13"
    assert [r[0] for r in banco.conn.execute("SELECT night_date FROM night_events")] == [
        "2026-12-13"]  # fmt: skip


def _prova(banco, da):
    """La sequenza di prova dei tempi come la manda il plugin: `prova` vero ovunque."""
    banco.evento(da, "sequenza_avviata", prova=True)
    banco.vivo(da, prova=True, oggetto="Prova 1", blocco="prova", guida={"fase": "guida"},
               posa={"posa_s": None}, tetto="aperto", montatura={"fase": "insegue"})  # fmt: skip
    banco.vivo(da + 15, prova=True, oggetto="Prova 2", blocco="prova", tetto="aperto",
               guida={"fase": "stella_persa"}, montatura={"fase": "insegue"})  # fmt: skip
    banco.evento(da + 16, "messa_a_fuoco", prova=True, fuoco={"posizione": 5000, "punti": []})
    banco.evento(da + 17, "istruzione_fallita", prova=True, livello="errore", istruzione="Center")
    banco.evento(da + 18, "sequenza_finita", prova=True, esito="completata")


def test_a_trial_does_not_open_the_night(banco):
    """44.5.2.4: la Torre dice N.I.N.A. aperto e gli apparecchi, non una notte partita o finita."""
    _prova(banco, 0)
    scheda = banco.scheda(20)
    assert (scheda["state"], scheda["object"], scheda["guide"]) == ("idle", None, None)
    assert (scheda["last_error"], scheda["exposure"], scheda["focus"]) == (None, None, None)
    assert scheda["gear"]["roof"] == "aperto"
    assert live_status.of(banco.conn, banco.rig).phase == live_status.Phase.TRIAL
    assert banco.diario() == []
    assert banco.conn.execute("SELECT COUNT(*) FROM night_events").fetchone()[0] == 0


def test_a_trial_does_not_close_nor_change_the_night(banco):
    """Una notte finita resta finita alla sua ora; una cominciata dopo la prova va come sempre."""
    banco.evento(0, "sequenza_avviata")
    banco.posa(310)
    banco.evento(400, "sequenza_finita", esito="fermata")
    _prova(banco, 500)
    scheda = banco.scheda(520)
    assert (scheda["state"], scheda["since"]) == ("stopped", "2026-12-12T21:06:40+01:00")
    banco.evento(600, "sequenza_avviata")
    banco.vivo(610, guida={"fase": "guida"})
    assert banco.scheda(612)["state"] == "shooting"
    assert "guide_back" not in banco.diario()


def test_nina_closed_in_a_trial_is_still_closed(banco):
    """`nina_chiuso` e' un fatto di N.I.N.A., non della prova: senza, sarebbe fuori linea."""
    _prova(banco, 0)
    banco.evento(20, "nina_chiuso", prova=True)
    assert banco.scheda(300)["state"] == "closed"


@pytest.mark.parametrize("prova", [False, None, "forse"])
def test_without_a_trial_said_the_night_is_the_real_one(banco, prova):
    banco.evento(0, "sequenza_avviata", prova=prova)
    banco.vivo(5, prova=prova)
    assert banco.scheda()["state"] == "shooting"


@pytest.mark.parametrize(
    ("guida", "detta"),
    [({}, False), ({"fase": "ferma"}, True), ({"rms_arcsec": 0.5}, True), (None, False)],
)
def test_a_guider_is_told_by_its_phase_or_its_numbers(guida, detta):
    stato = SentStatus.model_validate({"guida": guida}).status(1, SERA)
    assert (tower_live.guide(stato) is not None) is detta


@pytest.mark.parametrize(
    ("posa", "passati"),
    [({"inizio_utc": SERA, "posa_s": None}, None), ({"inizio_utc": None, "posa_s": 300}, None),
     ({"inizio_utc": _dopo(60), "posa_s": 300}, 0), ({"inizio_utc": SERA, "posa_s": 300}, 0.5)],
)  # fmt: skip
def test_the_seconds_of_an_exposure_need_its_start_and_its_length(posa, passati):
    stato = SentStatus.model_validate({"posa": posa, "quando_utc": SERA}).status(1, SERA)
    mezzo = parse_iso(SERA) + dt.timedelta(seconds=0.5)
    assert tower_live.exposure(stato, mezzo).elapsed_s == passati


@pytest.mark.parametrize("in_mezzo", [{"fase": "ferma"}, {"fase": "calibra"}, None])
def test_the_guide_is_back_even_after_a_stop(banco, in_mezzo):
    for i, guida in enumerate(({"fase": "guida"}, {"fase": "stella_persa"}, in_mezzo,
                               {"fase": "guida"}, in_mezzo, {"fase": "guida"})):  # fmt: skip
        banco.vivo(15 * i, guida=guida)
    assert banco.diario() == ["object", "star_lost", "guide_back"]


def test_dew_is_said_under_a_clear_still_sky(banco):
    """Beysens 2016, Eq. 25: a cielo sereno e senza vento la soglia sta fra 2 e 8 gradi."""
    banco.vivo(meteo={"temperatura_c": 5.04, "punto_rugiada_c": 4.2})
    gear = banco.scheda()["gear"]
    assert (gear["dew_margin_c"], gear["dew_risk"]) == (0.8, True)
    banco.vivo(15, meteo={"temperatura_c": 15.0, "punto_rugiada_c": 4.0})
    gear = banco.scheda()["gear"]
    assert (gear["dew_margin_c"], gear["dew_risk"]) == (11.0, False)
    banco.vivo(30, meteo={"temperatura_c": 15.0})
    assert banco.scheda()["gear"]["dew_margin_c"] is None


@pytest.mark.parametrize(("libero", "stretto"), [(1.99, True), (2.0, False), (None, False)])
def test_a_disk_is_short_when_the_frames_to_come_do_not_fit(libero, stretto):
    stato = SentStatus(disk_free_gb=libero).status(1, SERA)
    assert tower_live.gear(stato, float(2**30)).disk_short is stretto  # 2 byte per pixel
    assert tower_live.gear(stato, None).disk_short is False


FUOCO = {
    "posizione": 14820, "hfr": 1.86, "r2": 0.98, "filtro": "L", "temperatura_c": 4.0,
    "punti": [{"posizione": 14900, "hfr": 2.0}, {"posizione": 14700, "hfr": 2.4},
              {"posizione": 14800, "hfr": 1.9}, {"hfr": 3}, "boh"],
}  # fmt: skip


def test_an_autofocus_is_on_the_card_with_its_curve(banco):
    banco.posa(300, mediana_adu=1200)
    banco.evento(400, "messa_a_fuoco", fuoco=FUOCO)
    banco.posa(800, mediana_adu=1300)
    carta = banco.scheda()
    fuoco = carta["focus"]
    assert _utc(fuoco.pop("at")) == _dopo(400)
    assert fuoco == {"position": 14820, "hfr_px": 1.86, "r2": 0.98, "filter": "L", "temp_c": 4.0}
    assert carta["last_frame"]["background_adu"] == 1300
    (riga,) = [e for e in banco.torre()["diary"] if e["kind"] == "messa_a_fuoco"]
    assert (riga["hfr_px"], riga["position"]) == (1.86, 14820)
    disegni = jsonable_encoder(api_tower.charts_of_card(banco.rig, banco.conn))
    curva = disegni["focus"]
    assert [(p["x"], p["hfr"]) for p in curva["points"]] == [(0, 2.4), (0.5, 1.9), (1, 2.0)]
    assert curva["chosen_x"] == pytest.approx(0.6)
    assert curva["points"][0]["y"] == pytest.approx(0.15 / 1.3)
    assert curva["points"][1]["y"] == pytest.approx(1.15 / 1.3)
    assert (curva["chosen"], curva["r2"]) == (14820, 0.98)
    assert len(disegni["focus_x"]) == 1
    assert [p["value"] for p in disegni["background"]["points"]] == [1200, 1300]


@pytest.mark.parametrize(
    ("fuoco", "curva"),
    [({"posizione": 14820, "punti": [{"posizione": 1, "hfr": None}, {"posizione": 2}]}, False),
     ({"posizione": 14820, "punti": [{"posizione": 1, "hfr": 2}]}, False),
     ({"posizione": 14820}, False), ({"posizione": 14820, "punti": 7}, False),
     ({"posizione": 14820, "punti": None}, False),
     ({"posizione": 9, "punti": [{"posizione": 1, "hfr": 2}, {"posizione": 2, "hfr": 2}]}, True)],
)  # fmt: skip
def test_an_autofocus_without_measures_has_no_curve(banco, fuoco, curva):
    banco.evento(0, "messa_a_fuoco", fuoco=fuoco)
    assert banco.scheda()["focus"]["position"] == fuoco["posizione"]
    disegno = jsonable_encoder(api_tower.charts_of_card(banco.rig, banco.conn))["focus"]
    assert (disegno is not None) is curva
    if disegno:
        assert disegno["chosen_x"] is None  # fuori dai punti


def test_an_autofocus_reads_back_as_it_was_kept():
    punti = (focus_run.FocusPoint(1.0, 2.5), focus_run.FocusPoint(2.0, None))
    fuoco = focus_run.FocusRun(1.5, 1.8, None, "L", -3.0, punti)
    assert focus_run.read(fuoco.text()) == fuoco


@pytest.mark.parametrize(("limite", "passa"), [(4, True), (3, False)])
def test_a_body_is_read_up_to_its_limit(limite, passa):
    async def pezzi():
        yield b"ab"
        yield b"cd"

    letto = api_body.read_capped(SimpleNamespace(stream=pezzi), limite)
    if passa:
        assert asyncio.run(letto) == b"abcd"
        return
    with pytest.raises(HTTPException) as troppo:
        asyncio.run(letto)
    assert (troppo.value.status_code, troppo.value.detail) == (413, {"code": "too_large"})


def _manda_foto(banco, posa_id, corpo, rig=None):
    """La rotta diretta, col corpo a pezzi come arriva."""

    async def pezzi():
        for i in range(0, len(corpo), 1 << 20):
            yield corpo[i : i + (1 << 20)]

    app = SimpleNamespace(state=SimpleNamespace(db_path=banco.client.app.state.db_path))
    richiesta = SimpleNamespace(stream=pezzi, app=app)
    return asyncio.run(api_live.take_picture(richiesta, rig or banco.rig, posa_id))


def test_the_picture_may_come_before_its_frame(banco):
    banco.vivo()
    assert _manda_foto(banco, "f1", JPEG).kept is True
    foto = banco.scheda()["picture"]
    assert (foto["frame_id"], foto["filter"], _utc(foto["at"])) == ("f1", None, SERA)
    assert banco.posa(300, filtro="Ha") == "f1"
    foto = banco.scheda()["picture"]
    assert (foto["filter"], foto["exposure_s"], _utc(foto["at"])) == ("Ha", 300, SERA)
    r = api_live.picture_of_card(banco.rig, banco.conn)
    assert (r.body, r.media_type, r.headers["x-content-type-options"]) == (
        JPEG, "image/jpeg", "nosniff")  # fmt: skip
    _manda_foto(banco, "f2", JPEG + b"2")
    assert live_picture.read(banco.conn, banco.rig) == JPEG + b"2"


def test_a_picture_is_of_its_frame_s_night(banco):
    """Arrivata dopo mezzogiorno, la foto di una posa di ieri resta della scheda di ieri."""
    banco.posa(0)
    banco.ora["adesso"] = _dopo(18 * 3600)
    _manda_foto(banco, "f1", JPEG)
    assert banco.scheda()["picture"]["frame_id"] == "f1"


def test_a_picture_of_another_night_is_not_this_card_s(banco):
    _manda_foto(banco, "boh", JPEG)
    banco.vivo(86400, night_id="2026-12-13")
    assert banco.scheda()["picture"] is None


def test_a_picture_of_two_megabytes_is_the_last_taken(banco):
    assert _manda_foto(banco, "f1", JPEG[:4] + b"x" * (live_picture.MAX_BYTES - 4)).kept is True


def test_a_picture_too_big_or_not_a_jpeg_is_refused(banco):
    with pytest.raises(HTTPException) as grande:
        _manda_foto(banco, "f1", JPEG[:4] + b"x" * live_picture.MAX_BYTES)
    assert (grande.value.status_code, grande.value.detail) == (413, {"code": "too_large"})
    with pytest.raises(HTTPException) as altro:
        _manda_foto(banco, "f1", b"<svg/>")
    assert (altro.value.status_code, altro.value.detail) == (422, {"code": "not_a_jpeg"})
    assert _manda_foto(banco, "f1", JPEG, rig=999).kept is False
    with pytest.raises(HTTPException) as niente:
        api_live.picture_of_card(banco.rig, banco.conn)
    assert (niente.value.status_code, niente.value.detail) == (404, {"code": "no_picture"})


def test_the_picture_over_the_wire(banco):
    chiede = {"setup_id": banco.rig, "posa_id": "f1"}
    testa = {"Content-Type": "image/jpeg"}
    enorme = {**chiede, "setup_id": 10**20}  # SQLite non lo tiene
    assert banco.client.post(MINIATURA, params=enorme, content=JPEG).status_code == 422
    r = banco.client.post(MINIATURA, params=chiede, content=JPEG, headers=testa)
    assert (r.status_code, r.json()) == (200, {"kept": True})
    assert banco.client.get(f"/api/v1/tower/{banco.rig}/picture").content == JPEG


def _notte(conn, sito):
    return conn.execute(
        "INSERT INTO nights(site_id, night_date, created_at) VALUES(?, '2026-12-12', 'ora')"
        " RETURNING id",
        (sito,),
    ).fetchone()[0]


def test_a_saved_night_keeps_its_diary(banco):
    casa = banco.conn.execute("SELECT id FROM sites").fetchone()[0]
    notte = _notte(banco.conn, casa)
    vuoto = api_tower.diary_of_night(notte, banco.conn)
    assert (vuoto.setups, vuoto.entries) == ([], [])
    banco.vivo(0, guida={"fase": "guida"})
    banco.vivo(15, guida={"fase": "stella_persa"})
    detto = jsonable_encoder(api_tower.diary_of_night(notte, banco.conn))
    assert [s["setup_id"] for s in detto["setups"]] == [banco.rig]
    assert [(e["kind"], e["at"]) for e in detto["entries"]] == [
        ("star_lost", "2026-12-12T21:00:15+01:00"),
        ("object", "2026-12-12T21:00:00+01:00"),
    ]
    assert night_diary.of(banco.conn, 999) is None
    with pytest.raises(HTTPException) as niente:
        api_tower.diary_of_night(999, banco.conn)
    assert (niente.value.status_code, niente.value.detail) == (404, {"code": "night_not_found"})


def test_a_night_at_another_site_does_not_take_the_diary(banco):
    """La stessa sera in due siti: il piano chiesto dice di quale era il setup."""
    casa = banco.conn.execute("SELECT id FROM sites").fetchone()[0]
    altrove = banco.conn.execute(
        "INSERT INTO sites(name, latitude, longitude, coords_source, timezone, created_at)"
        " SELECT 'Altrove', 40, 10, coords_source, timezone, created_at FROM sites RETURNING id"
    ).fetchone()[0]
    banco.vivo()
    banco.conn.execute(
        "INSERT INTO asked_plans(setup_id, site_id, night_date, min_altitude_deg, blocks_json,"
        " asked_at) VALUES(?, ?, '2026-12-12', 30, '[]', ?)",
        (banco.rig, casa, SERA),
    )
    assert night_diary.of(banco.conn, _notte(banco.conn, altrove))[1] == {}
    assert list(night_diary.of(banco.conn, _notte(banco.conn, casa))[1]) == [banco.rig]
