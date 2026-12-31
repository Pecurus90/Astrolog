"""Errori e avvisi della notte (notte-col-plugin.md par. 8): `POST /stanotte/stato` li prende
sempre, li salva una volta sola e li scrive nel log del programma."""

import json
import logging
from dataclasses import asdict

import pytest

from astrolog.clock import now_iso
from astrolog.db.connect import connect
from astrolog.log import setup_logging
from astrolog.spine import focus_run, night_events
from conftest import one, rows
from group_bench import luogo
from night_bench import M31, progetto, setup

STATO = "/api/v1/stanotte/stato"
MOTIVO = (
    "La fotocamera collegata non ha un riscaldatore anti-appannamento che può essere controllato"
)
# Un errore vero, com'e' partito da N.I.N.A. sul banco del plugin (AL-reale-5).
VERO = {
    "id": "0ec352ee-c78d-4fbf-b3ee-d5c4921cfeb5", "setup_id": 1, "night_id": "2026-12-23",
    "progetto_id": None, "blocco": None, "quando_utc": "2026-12-23T08:16:39.208Z",
    "tipo": "istruzione_fallita", "livello": "errore", "oggetto": None,
    "istruzione": "Riscaldatore Umidita'", "tentativi": 3, "motivo": MOTIVO, "dispositivo": None,
    "esito": None,
}  # fmt: skip


@pytest.fixture
def conn(client_vuoto, db_path):
    c = connect(db_path)
    yield c
    c.close()


@pytest.fixture
def registro(tmp_path):
    """Le righe del file di log vero, come le legge chi cerca un errore."""
    radice = logging.getLogger()
    livello = radice.level
    cartella = tmp_path / "log"
    cartella.mkdir()
    handler = setup_logging(cartella)

    def righe():
        testo = (cartella / "astrolog.log").read_text(encoding="utf-8")
        lette = [json.loads(r) for r in testo.splitlines()]
        return [r for r in lette if r["logger"] == "astrolog.api.night_events"]

    yield righe
    radice.removeHandler(handler)
    radice.setLevel(livello)
    handler.close()


def _manda(client, corpo):
    testa = {"Content-Type": "application/json"}
    r = client.post(STATO, content=json.dumps(corpo), headers=testa)
    assert r.status_code == 200, r.text
    return r.json()


def _salvato(conn, id_):
    (riga,) = rows(conn, "SELECT * FROM night_events WHERE id = ?", (id_,))
    return dict(riga)


def test_a_real_error_is_kept_and_stands_in_the_log(client_vuoto, conn, registro):
    prima = now_iso()
    assert _manda(client_vuoto, VERO) == {"id": VERO["id"], "new": True}
    tenuto = _salvato(conn, VERO["id"])
    assert prima <= tenuto.pop("arrived_at") <= now_iso()
    detto = {
        "id": VERO["id"], "setup_id": 1, "night_date": "2026-12-23",
        "happened_at": "2026-12-23T08:16:39.208Z", "kind": "istruzione_fallita",
        "level": "errore", "instruction": "Riscaldatore Umidita'", "attempts": 3, "reason": MOTIVO,
    }  # fmt: skip
    assert {k: v for k, v in tenuto.items() if v is not None} == detto
    (riga,) = registro()
    assert (riga["level"], riga["msg"]) == ("ERROR", "N.I.N.A.: istruzione_fallita")
    assert riga["event"].pop("arrived_at") >= prima
    assert riga["event"] == detto


def test_the_same_id_again_is_taken_and_changes_nothing(client_vuoto, conn, registro):
    _manda(client_vuoto, VERO)
    assert _manda(client_vuoto, {**VERO, "motivo": "altro"}) == {"id": VERO["id"], "new": False}
    assert _salvato(conn, VERO["id"])["reason"] == MOTIVO
    assert len(registro()) == 1


@pytest.mark.parametrize(
    ("livello", "nel_log"),
    [("info", "INFO"), ("avviso", "WARNING"), ("errore", "ERROR"), ("grave", "WARNING"),
     (None, "WARNING")],
)  # fmt: skip
def test_the_plugin_s_level_is_the_log_s_and_an_unknown_one_is_seen(
    client_vuoto, conn, registro, livello, nel_log
):
    _manda(client_vuoto, {**VERO, "livello": livello})
    assert _salvato(conn, VERO["id"])["level"] == livello
    assert [r["level"] for r in registro()] == [nel_log]


def test_every_field_of_every_kind_is_kept(client_vuoto, conn):
    luogo(conn)
    rig, key = setup(conn)
    p = progetto(conn, key, M31)
    _manda(client_vuoto, {**VERO, "id": "a", "setup_id": rig, "progetto_id": p, "blocco": "oggetto",
                          "tipo": "dispositivo_scollegato", "oggetto": "M 31",
                          "dispositivo": "camera"})  # fmt: skip
    _manda(client_vuoto, {**VERO, "id": "b", "tipo": "sequenza_finita", "esito": "fermata"})
    a = _salvato(conn, "a")
    assert (a["setup_id"], a["project_id"], a["block"]) == (rig, p, "oggetto")
    assert (a["kind"], a["object_name"], a["device"]) == (
        "dispositivo_scollegato", "M 31", "camera")  # fmt: skip
    assert _salvato(conn, "b")["outcome"] == "fermata"


def test_an_autofocus_is_kept_with_its_report(client_vuoto, conn):
    fuoco = {"posizione": 5120, "hfr": 2.1, "filtro": "L", "punti": [{"posizione": 5100, "hfr": 3}]}
    _manda(client_vuoto, {"id": "f", "tipo": "messa_a_fuoco", "fuoco": fuoco})
    tenuto = focus_run.read(_salvato(conn, "f")["focus_json"])
    detto = (tenuto.position, tenuto.hfr_px, tenuto.filter_name, len(tenuto.points))
    assert detto == (5120, 2.1, "L", 1)


def test_unknown_texts_stay_and_what_cannot_be_read_is_null(client_vuoto, conn, registro):
    _manda(client_vuoto, {"id": " x ", "tipo": "di_domani", "blocco": "cometa", "tentativi": "tre",
                          "quando_utc": "ieri", "setup_id": 1.5, "progetto_id": True,
                          "motivo": "a\ud800b", "campo_nuovo": {"a": 1}})  # fmt: skip
    tenuto = _salvato(conn, "x")
    assert tenuto.pop("arrived_at")
    assert {k: v for k, v in tenuto.items() if v is not None} == {
        "id": "x", "kind": "di_domani", "block": "cometa", "reason": "a?b"}  # fmt: skip
    _manda(client_vuoto, {"id": "y"})
    assert [r["msg"] for r in registro()] == ["N.I.N.A.: di_domani", "N.I.N.A.: evento senza tipo"]


def test_a_trial_s_event_stands_in_the_log_alone(client_vuoto, conn, registro):
    """44.5.2.4: chi prova i tempi trova l'errore nel log; la notte non lo ha."""
    assert _manda(client_vuoto, {**VERO, "prova": True}) == {"id": VERO["id"], "new": False}
    assert one(conn, "SELECT COUNT(*) FROM night_events") == 0
    (riga,) = registro()
    assert (riga["level"], riga["msg"]) == (
        "ERROR", "N.I.N.A., prova dei tempi: istruzione_fallita")  # fmt: skip
    assert riga["event"]["reason"] == MOTIVO


@pytest.mark.parametrize("corpo", [{}, {"id": None}, {"id": "  "}, {"id": 7}])
def test_only_without_an_id_it_is_refused(client_vuoto, conn, corpo):
    assert client_vuoto.post(STATO, json={**corpo, "tipo": "sicuro"}).status_code == 422
    assert one(conn, "SELECT COUNT(*) FROM night_events") == 0


def test_a_project_deleted_since_does_not_lose_the_event(client_vuoto, conn):
    luogo(conn)
    _, key = setup(conn)
    p = progetto(conn, key, M31)
    _manda(client_vuoto, {**VERO, "id": "prima", "progetto_id": p})
    conn.execute("DELETE FROM projects WHERE id = ?", (p,))
    _manda(client_vuoto, {**VERO, "id": "dopo", "progetto_id": p})
    assert [_salvato(conn, i)["project_id"] for i in ("prima", "dopo")] == [None, None]


def test_out_of_a_plan_the_night_is_the_event_s_at_home(client_vuoto, conn):
    luogo(conn)  # Roma: le 10:30 UTC di dicembre sono ancora la notte prima
    for id_, quando in (("a", "2026-12-23T10:30:00.000Z"), ("b", "2026-12-23T11:30:00.000Z")):
        _manda(client_vuoto, {**VERO, "id": id_, "night_id": None, "quando_utc": quando})
    assert [_salvato(conn, i)["night_date"] for i in "ab"] == ["2026-12-22", "2026-12-23"]


def test_an_event_the_database_refuses_is_not_said_in_the_log(client_vuoto, registro, monkeypatch):
    """Il plugin riprova: la riga nel log arriva con l'evento salvato, una volta."""

    def cade(*_a):
        raise RuntimeError

    monkeypatch.setattr(night_events, "arrive", cade)
    with pytest.raises(RuntimeError):
        client_vuoto.post(STATO, json=VERO)
    assert registro() == []


def test_the_event_in_the_log_carries_only_what_was_said():
    vuoto = night_events.NightEvent(id="x", arrived_at="ora")
    assert vuoto.said() == {"id": "x", "arrived_at": "ora"}
    assert set(asdict(vuoto)) > set(vuoto.said())
