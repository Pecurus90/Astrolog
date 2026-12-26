"""**Le orbite scaricate** (passo 41.4, ADR 0026): l'interruttore `orbits_auto`, un giro al mese,
la copia che si accumula e non si guasta. Risposte registrate: righe vere del MPC del 2/12/2026."""

import gzip
import math
import threading
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from astrolog import net
from astrolog.api import orbits as api_orbits
from astrolog.api.app import create_app
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.db.transaction import transaction
from astrolog.orbits import fetch
from astrolog.spine import stages
from astrolog.spine.stages import StageName
from conftest import insert_frame
from test_ephemeris_minor import DODICI_P, NEOWISE, PIAZZIA, PLUTONE, VESTA, WIRTANEN

CERERE = "00001    3.34  0.15 K2669 274.41935   73.29420   80.24863   10.58803  0.0796923  0.21430445   2.7655526  0 E2026-SD4  7376 127 1801-2026 0.82 M-v 30k MPCORBFIT  4000      (1) Ceres              20260922"  # noqa: E501 - colonne fisse MPC
APOPHIS = "99942   19.00  0.15 K2669 175.33041  126.67957  203.89365    3.34100  0.1911492  1.11263811   0.9223592  0 E2026-T09  9417  13 2004-2021 0.50 M-v 3Ek Pan        8802  (99942) Apophis            20210520"  # noqa: E501 - colonne fisse MPC
TESTA = "Des'n     H     G   Epoch     M        Peri.      Node       Incl.       e\n" + "-" * 80
ORA = datetime(2026, 12, 2, 20, 0, tzinfo=UTC)


def _risposte(comete: list[str], asteroidi: list[str]) -> dict[str, bytes]:
    return {
        fetch.COMETS_URL: ("\n".join(comete) + "\n").encode("ascii"),
        fetch.ASTEROIDS_URL: gzip.compress(("\n".join([TESTA, *asteroidi]) + "\n").encode("ascii")),
    }


class Mpc:
    """Il Minor Planet Center finto: scrive nel file cio' che ha, o cade come la rete."""

    def __init__(self, risposte: dict[str, bytes] | Exception) -> None:
        self.risposte, self.chiesti = risposte, []

    def __call__(self, url: str, dest: Path) -> Path:
        self.chiesti.append(url)
        if isinstance(self.risposte, Exception):
            raise self.risposte
        dest.write_bytes(self.risposte[url])
        return dest


@pytest.fixture
def cartella(tmp_path):
    """Dove il giro scarica: a parte dal database, cosi' si vede che non resta niente."""
    dove = tmp_path / "cache"
    dove.mkdir()
    return dove


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    yield c
    c.close()


def _accendi(conn) -> None:
    with transaction(conn):
        config.write(conn, fetch.SETTING, 1)


def _righe(conn) -> dict[str, str]:
    return dict(conn.execute("SELECT designation, name FROM minor_bodies").fetchall())


def test_switched_off_nothing_is_asked(conn, cartella, monkeypatch):
    mpc = Mpc(_risposte([DODICI_P], [VESTA]))
    monkeypatch.setattr(fetch, "_download", mpc)
    assert fetch.step(conn, cartella, ORA) is None
    assert fetch.step(conn, cartella, ORA, forced=True) is None
    assert mpc.chiesti == []


def test_switched_on_every_comet_and_the_bright_asteroids_are_kept(conn, cartella, monkeypatch):
    monkeypatch.setattr(fetch, "_download", Mpc(_risposte(
        [DODICI_P, NEOWISE, WIRTANEN], [CERERE, VESTA, PIAZZIA, APOPHIS, PLUTONE]
    )))  # fmt: skip
    _accendi(conn)
    assert fetch.step(conn, cartella, ORA) == 6
    # Piazzia (H 10,62, q 2,35 au) arriva a 13,1 all'opposizione: sotto il limite della BAA.
    # Apophis e' un NEO: fuori dal 41.4. Plutone sempre.
    assert _righe(conn) == {
        "12P": "12P/Pons-Brooks",
        "C/2020 F3": "C/2020 F3 (NEOWISE)",
        "46P": "46P/Wirtanen",
        "1": "(1) Ceres",
        "4": "(4) Vesta",
        "134340": "(134340) Pluto",
    }
    riga = conn.execute("SELECT * FROM minor_bodies_fetch").fetchone()
    assert (riga["status"], riga["comets"], riga["asteroids"]) == ("ok", 3, 3)
    assert riga["next_at"] == "2027-01-01T20:00:00.000Z"  # un mese
    assert list(cartella.iterdir()) == []  # i file scaricati non restano


INTESTAZIONE = "              **** 01  1       0.00      0.00        0         0         0                  9.0  4.0"  # noqa: E501 - la prima riga vera, 26/12/2026


def test_the_heading_of_the_comets_is_passed_over_and_only_there(tmp_path):
    """L'MPC apre l'elenco con una riga di zeri senza nome: non e' una cometa ne' un guasto."""
    file = tmp_path / "c.txt"
    comete = f"{INTESTAZIONE}\n{DODICI_P}\n{WIRTANEN} \u00e9\n\n"
    file.write_text(comete, encoding="utf-8")
    lette = list(fetch.comets(file))
    assert [o.designation for o, _ in lette] == ["12P", "46P"]
    assert lette[1][1].endswith(" \ufffd\ufffd")  # colonne fisse: un byte, un carattere
    for guasto, motivo in (
        ("", "nessuna cometa letta"),
        (f"{INTESTAZIONE}\n", "nessuna cometa letta"),
        (f"{DODICI_P}\n{INTESTAZIONE}\n", "riga di cometa troppo corta"),
        ("<html>\n<p>\n", "riga di cometa troppo corta"),
    ):
        file.write_text(guasto, encoding="ascii")
        with pytest.raises(ValueError, match=f"^{motivo}$"):
            list(fetch.comets(file))


def test_an_asteroid_is_kept_by_its_magnitude_at_its_best_opposition():
    """Sole a q, Terra un'unita' piu' vicina, fase zero: H + 5 log10(q (q - 1)) fino a 12 (BAA).
    Fase zero: G non conta, e uno senza G vale come G 0,15. Da q 1,3 au in giu' e' un NEO."""
    vesta = fetch.mpc.asteroid(VESTA)
    assert vesta is not None
    soglia = 12 - 5 * math.log10(2.5 * 1.5)
    assert fetch.worth_keeping(replace(vesta, q_au=2.5, h=soglia - 0.01, slope=None))
    assert not fetch.worth_keeping(replace(vesta, q_au=2.5, h=soglia + 0.01, slope=None))
    assert fetch.worth_keeping(replace(vesta, q_au=1.3, h=5.0))
    assert not fetch.worth_keeping(replace(vesta, q_au=1.29, h=5.0))
    assert not fetch.worth_keeping(replace(vesta, h=None))


def test_a_month_later_it_downloads_again_and_not_before(conn, cartella, monkeypatch):
    mpc = Mpc(_risposte([DODICI_P], [VESTA]))
    monkeypatch.setattr(fetch, "_download", mpc)
    _accendi(conn)
    fetch.step(conn, cartella, ORA)
    assert fetch.step(conn, cartella, ORA + timedelta(days=29)) is None
    assert fetch.step(conn, cartella, ORA + timedelta(days=30)) == 0  # niente di nuovo
    assert len(mpc.chiesti) == 4  # due file per giro, due giri


def test_a_comet_gone_from_the_mpc_file_stays_and_a_changed_one_is_rewritten(
    conn, cartella, monkeypatch
):
    _accendi(conn)
    monkeypatch.setattr(fetch, "_download", Mpc(_risposte([DODICI_P, WIRTANEN], [VESTA])))
    fetch.step(conn, cartella, ORA)
    nuova = DODICI_P.replace("20260609", "20261202")  # elementi a un'epoca nuova
    monkeypatch.setattr(fetch, "_download", Mpc(_risposte([nuova], [VESTA])))
    assert fetch.step(conn, cartella, ORA, forced=True) == 1
    assert set(_righe(conn)) == {"12P", "46P", "4"}
    riga = conn.execute("SELECT line FROM minor_bodies WHERE designation = '12P'").fetchone()
    assert riga["line"] == nuova


def test_the_network_down_leaves_the_copy_and_tries_again_tomorrow(conn, cartella, monkeypatch):
    _accendi(conn)
    monkeypatch.setattr(fetch, "_download", Mpc(_risposte([DODICI_P], [VESTA])))
    fetch.step(conn, cartella, ORA)
    monkeypatch.setattr(fetch, "_download", Mpc(TimeoutError("rete assente")))
    assert fetch.step(conn, cartella, ORA, forced=True) is None
    riga = conn.execute("SELECT * FROM minor_bodies_fetch").fetchone()
    assert (riga["status"], riga["succeeded_at"]) == ("unreachable", "2026-12-02T20:00:00.000Z")
    assert riga["next_at"] == "2026-12-03T20:00:00.000Z"
    assert set(_righe(conn)) == {"12P", "4"}


@pytest.mark.parametrize(
    ("comete", "asteroidi"),
    [([], [VESTA]), (["non e' una riga del MPC"], [VESTA]), ([DODICI_P], ["formato cambiato"])],
)
def test_an_answer_that_does_not_read_is_not_written(
    conn, cartella, monkeypatch, comete, asteroidi
):
    _accendi(conn)
    monkeypatch.setattr(fetch, "_download", Mpc(_risposte(comete, asteroidi)))
    assert fetch.step(conn, cartella, ORA) is None
    assert conn.execute("SELECT status FROM minor_bodies_fetch").fetchone()[0] == "bad_answer"
    assert _righe(conn) == {}


def test_the_download_streams_to_a_file(cartella, monkeypatch):
    class Risposta:
        def __init__(self) -> None:
            self.pezzi = [b"0012P", b" riga", b""]

        def read(self, *_):
            return self.pezzi.pop(0)

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    chieste = []

    def urlopen(req, timeout):
        chieste.append((req.full_url, req.get_header("User-agent"), timeout))
        return Risposta()

    monkeypatch.setattr(net.urllib.request, "urlopen", urlopen)
    dove = net.download(fetch.COMETS_URL, cartella / "c.txt")
    assert dove.read_bytes() == b"0012P riga"
    assert chieste == [(fetch.COMETS_URL, net.USER_AGENT, net.TIMEOUT_S)]


def test_new_orbits_send_back_every_frame_identify_passed(db_path, cartella, monkeypatch):
    monkeypatch.setattr(fetch, "_download", Mpc(_risposte([DODICI_P], [VESTA])))
    monkeypatch.setattr(api_orbits, "cache_dir", lambda: cartella)
    rimandati, partiti = [], []
    monkeypatch.setattr(stages, "invalidate", lambda _c, ids, da: rimandati.append((ids, da)))
    monkeypatch.setattr(api_orbits.work, "after", lambda _s, quali: partiti.append(list(quali)))
    app = create_app(db_path)
    with connect(db_path) as c, transaction(c):
        config.write(c, fetch.SETTING, 1)
    assert api_orbits.round_once(app.state) == 2
    assert rimandati == [([], StageName.IDENTIFY)]
    assert partiti == [[StageName.IDENTIFY]]
    # di nuovo, nulla di cambiato: nessuno rimandato, nessun lavoro
    assert api_orbits.round_once(app.state, forced=True) == 0
    assert len(partiti) == 1


class Orologio:
    """`datetime` del giro: l'ora fissa, e solo in UTC."""

    @staticmethod
    def now(tz):
        assert tz is UTC
        return ORA


def test_a_round_passes_its_frames_and_the_route_says_what_it_wrote(db_path, cartella, monkeypatch):
    monkeypatch.setattr(fetch, "_download", Mpc(_risposte([DODICI_P], [VESTA])))
    monkeypatch.setattr(api_orbits, "cache_dir", lambda: cartella)
    monkeypatch.setattr(api_orbits, "datetime", Orologio)
    partiti = []
    monkeypatch.setattr(api_orbits.work, "after", lambda s, quali: partiti.append((s, list(quali))))
    app = create_app(db_path)
    with connect(db_path) as c, transaction(c):
        config.write(c, fetch.SETTING, 1)
        fatto = insert_frame(c, "fatto")
        stages.set_status(c, fatto, StageName.IDENTIFY, stages.StageStatus.DONE)
    assert api_orbits.round_once(app.state) == 2
    assert partiti == [(app.state, [StageName.IDENTIFY])]
    with connect(db_path) as c:
        assert stages.passed_by(c, StageName.IDENTIFY) == []  # rimandato a identify
        assert api_orbits.round_once(app.state) is None  # non forzato: il mese non e' passato
    with TestClient(app, base_url="http://localhost") as client:
        assert client.get("/api/v1/orbits").json() == {
            "enabled": True, "status": "ok", "attempted_at": "2026-12-02T20:00:00.000Z",
            "succeeded_at": "2026-12-02T20:00:00.000Z", "next_at": "2027-01-01T20:00:00.000Z",
            "comets": 1, "asteroids": 1, "source": "Minor Planet Center",
        }  # fmt: skip


class Sveglia(threading.Event):
    """`orbits_wake` del giro: suona subito, annota quanto il giro voleva aspettare e lo ferma."""

    def __init__(self, ferma) -> None:
        super().__init__()
        self.ferma, self.attese = ferma, []

    def wait(self, timeout=None):
        self.attese.append(timeout)
        self.ferma.set()
        return True


def test_the_scheduler_runs_a_forced_round_and_survives_its_fall(db_path, monkeypatch, caplog):
    app = create_app(db_path)
    giri = []

    def giro(state, *, forced):
        giri.append((state, forced, state.orbits_forced.is_set()))
        state.orbits_forced.set()  # un secondo "scarica ora" durante il giro
        raise RuntimeError("cade")

    monkeypatch.setattr(api_orbits, "round_once", giro)
    ferma = threading.Event()
    app.state.orbits_wake = Sveglia(ferma)
    api_orbits.wake(app.state)
    assert not app.state.orbits_forced.is_set()  # svegliare non forza
    api_orbits.wake(app.state, forced=True)
    api_orbits.scheduler(app.state, ferma)
    assert giri == [(app.state, True, False)]
    assert not app.state.orbits_forced.is_set()  # il giro appena fatto e' gia' fresco
    assert app.state.orbits_wake.attese == [api_orbits.TICK_S]
    assert "orbite: il giro e' caduto" in caplog.messages


def test_the_routes_say_the_state_and_refuse_a_download_while_off(db_path):
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        stato = client.get("/api/v1/orbits").json()
        assert stato == {
            "enabled": False, "status": None, "attempted_at": None, "succeeded_at": None,
            "next_at": None, "comets": 0, "asteroids": 0, "source": "Minor Planet Center",
        }  # fmt: skip
        r = client.post("/api/v1/orbits/refresh")
        assert (r.status_code, r.json()["detail"]["code"]) == (409, "orbits_off")
        assert client.patch("/api/v1/settings", json={"values": {"orbits_auto": 1}}).is_success
        assert client.app.state.orbits_wake.is_set()  # pyright: ignore[reportAttributeAccessIssue]
        r = client.post("/api/v1/orbits/refresh")
        assert (r.status_code, r.json()["enabled"]) == (202, True)
        assert client.app.state.orbits_forced.is_set()  # pyright: ignore[reportAttributeAccessIssue]
        r = client.patch("/api/v1/settings", json={"values": {"orbits_auto": 2}})
        assert r.json()["detail"]["code"] == "wrong_type"
