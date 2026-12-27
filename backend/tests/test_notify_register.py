"""Il registro di cio' che e' gia' stato detto e la coda degli invii (passo 44.7.1.3, notifiche.md
par. 2): una volta per episodio, i tentativi che si diradano, chi non c'e' piu', il giro."""

import datetime as dt
import json
import threading

import pytest

from astrolog.api.app import create_app
from astrolog.db.connect import connect
from astrolog.db.transaction import transaction
from astrolog.notify import devices, push, register, rounds
from astrolog.notify.register import Notice
from astrolog.spine import backup
from group_bench import luogo
from nina_bench import FCM, Notte, Setup, ora

ORA = ora(21)


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    luogo(c)
    yield c
    c.close()


@pytest.fixture
def notte(conn, db_path, monkeypatch):
    return Notte(conn, db_path, monkeypatch)


def _avviso(episodio="e", kind="k", at=ORA, dura_s=600, **campi):
    messaggio = push.Message(f"{kind} {episodio}", "testo", "/", "tag", dura_s, urgent=True)
    return Notice(alert="prova", subject="1", kind=kind, episode=episodio, at=at,
                  message=messaggio, **campi)  # fmt: skip


def _di(conn, *avvisi, now=ORA, on=True):
    with transaction(conn):
        return register.tell(conn, register.new(conn, avvisi), now, lambda a: on and a == "prova")


def _dopo(secondi):
    return ORA + dt.timedelta(seconds=secondi)


def _consegna(conn, notte, quando):
    prima = len(notte.arrivate)
    register.deliver(conn, quando)
    return [m.title for _, m in notte.arrivate[prima:]]


def test_an_episode_is_told_once_to_every_device(conn, notte):
    altro = "https://web.push.apple.com/tablet"
    devices.add(conn, altro, "P", "A", "")
    assert _di(conn, _avviso()) == 1
    assert _di(conn, _avviso(), now=_dopo(5)) == 0
    register.deliver(conn, ORA)
    assert [e for e, _ in notte.arrivate] == [FCM, altro]
    assert notte.ultima == push.Message("k e", "testo", "/", "tag", 600, urgent=True)
    assert _consegna(conn, notte, _dopo(1)) == []


@pytest.mark.parametrize("eta_s, detti", [(599, 1), (600, 0)])
def test_an_old_fact_is_written_down_and_not_told(conn, notte, eta_s, detti):
    assert _di(conn, _avviso(at=_dopo(-eta_s))) == detti
    register.deliver(conn, ORA)
    assert [m.lasts_s for _, m in notte.arrivate] == [600 - eta_s] * detti
    assert _di(conn, _avviso(at=_dopo(-eta_s))) == 0


def test_a_quiet_one_is_written_down_and_not_told(conn, notte):
    assert _di(conn, _avviso(quiet=True)) == 0
    assert _di(conn, _avviso()) == 0


@pytest.mark.parametrize("dopo_s, detti", [(299, 0), (300, 1)])
def test_one_of_its_kind_a_moment_ago_silences_the_next(conn, notte, dopo_s, detti):
    _di(conn, _avviso("primo", rest_s=300))
    dopo = _dopo(dopo_s)
    assert _di(conn, _avviso("altro tipo", kind="h", at=dopo, rest_s=300), now=dopo) == 1
    assert _di(conn, _avviso("secondo", at=dopo, rest_s=300), now=dopo) == detti


def test_one_that_closes_another_needs_it_told(conn, notte):
    fine = _avviso("notte", kind="fine", after="k")
    assert _di(conn, fine) == 0
    _di(conn, _avviso("notte 1"), on=False)
    assert _di(conn, fine) == 0  # la prima non l'ha sentita nessuno
    _di(conn, _avviso("altra 1"), now=_dopo(1))
    assert _di(conn, fine) == 0  # di un'altra notte
    _di(conn, _avviso("notte 2"), now=_dopo(2))
    assert _di(conn, fine, now=_dopo(3)) == 1
    assert _di(conn, fine, now=_dopo(4)) == 0
    _di(conn, _avviso("notte 3"), now=_dopo(5))
    assert _di(conn, fine, now=_dopo(6)) == 1


def test_a_service_not_reached_is_tried_again_further_and_further_apart(conn, notte):
    notte.servizio = TimeoutError()
    _di(conn, _avviso(dura_s=7200))
    tentativi, t = [], 0
    while t <= 3600:
        if _consegna(conn, notte, _dopo(t)):
            tentativi.append(t)
        t += 10
    # 30 s, poi il doppio ogni volta, mai oltre un quarto d'ora
    assert tentativi == [0, 30, 90, 210, 450, 930, 1830, 2730]
    notte.servizio = 201
    assert _consegna(conn, notte, _dopo(3630)) == ["k e"]
    assert notte.ultima.lasts_s == 7200 - 3630
    assert _consegna(conn, notte, _dopo(7000)) == []


@pytest.mark.parametrize("quando_s, provati", [(598, 1), (600, 0)])
def test_no_longer_news_it_leaves_the_queue(conn, notte, quando_s, provati):
    _di(conn, _avviso())
    assert len(_consegna(conn, notte, _dopo(quando_s))) == provati
    assert conn.execute("SELECT COUNT(*) FROM push_queue").fetchone()[0] == 0


def test_the_same_episode_twice_in_a_round_is_one(conn, notte):
    assert _di(conn, _avviso(), _avviso()) == 1
    assert _di(conn, _avviso(), now=_dopo(1)) == 0


def test_a_clock_ahead_does_not_make_it_last_longer(conn, notte):
    assert _di(conn, _avviso(at=_dopo(86400))) == 1
    register.deliver(conn, ORA)
    assert notte.ultima.lasts_s == 600


def test_what_waits_leaves_even_when_the_look_falls(conn, notte, monkeypatch, caplog):
    _di(conn, _avviso())

    def cade(*_):
        raise RuntimeError("scheda che non si legge")

    monkeypatch.setattr(rounds.nina_alerts, "found", cade)
    assert notte.giro(ORA) == ["k e"]
    assert "uno sguardo e' caduto" in caplog.text


def test_one_that_cannot_go_does_not_stop_the_ones_after_it(conn, notte):
    _di(conn, _avviso("corto", dura_s=10), _avviso("lungo"))
    assert _consegna(conn, notte, _dopo(20)) == ["k lungo"]
    notte.servizio = TimeoutError()
    _di(conn, _avviso("tre"), _avviso("quattro"))
    assert _consegna(conn, notte, _dopo(20)) == ["k tre", "k quattro"]


def test_a_device_gone_takes_its_messages_away(conn, notte):
    assert _di(conn, _avviso("uno"), _avviso("due")) == 2
    notte.servizio = 410
    assert _consegna(conn, notte, ORA) == ["k uno"]  # il secondo non si prova nemmeno
    assert devices.every(conn) == []
    assert conn.execute("SELECT COUNT(*) FROM push_queue").fetchone()[0] == 0


def test_a_refusal_is_not_tried_again(conn, notte):
    _di(conn, _avviso())
    notte.servizio = 403
    assert _consegna(conn, notte, ORA) == ["k e"]
    assert _consegna(conn, notte, _dopo(60)) == []
    assert len(devices.every(conn)) == 1


def test_what_was_told_comes_back_with_the_backup_and_stays_out_of_the_export(conn, notte, db_path):
    fra = Setup(notte, "FRA400")
    fra.evento(ORA, "sequenza_avviata")
    assert len(notte.giro(ORA)) == 1
    dati = json.loads(backup.path_for(db_path).read_text(encoding="utf-8"))
    ((detto,),) = [dati["notices_said"]]
    assert (detto["alert"], detto["kind"], detto["told"]) == ("nina", "started", 1)
    assert "notices_said" not in backup.collect(conn, this_machine=False)
    conn.execute("DELETE FROM notices_said")
    backup.restore(conn, dati, this_machine=False)
    assert conn.execute("SELECT COUNT(*) FROM notices_said").fetchone()[0] == 0
    backup.restore(conn, dati)
    assert notte.giro(ora(21, 1)) == []


def test_a_round_that_tells_nothing_does_not_touch_the_backup(conn, notte, db_path):
    assert notte.giro(ORA) == []
    assert not backup.path_for(db_path).exists()


class _Orologio(dt.datetime):
    """Un orologio che dice le ore date, una per lettura."""

    ore: list = []

    @classmethod
    def now(cls, tz=None):
        assert tz is dt.UTC
        return cls.ore.pop(0)


def test_the_loop_knows_when_the_machine_slept_and_survives_a_fallen_round(monkeypatch, caplog):
    chiesti = []

    def giro(host, now, up_since, *, slow):
        assert host == "l'app"
        chiesti.append((now, up_since, slow))
        if len(chiesti) == 1:
            raise RuntimeError("database occupato")

    stop = threading.Event()
    _Orologio.ore = [
        ora(20), ora(20, 0, 20), ora(20, 3, 20), ora(20, 5, 19), ora(20, 5, 20), ora(20, 8, 21),
    ]  # fmt: skip
    attese = []

    def attendi(secondi):
        attese.append(secondi)
        return not _Orologio.ore

    monkeypatch.setattr(stop, "wait", attendi)
    monkeypatch.setattr(rounds.dt, "datetime", _Orologio)
    monkeypatch.setattr(rounds, "round_once", giro)
    rounds.scheduler("l'app", stop)
    # tre minuti fra un giro e l'altro si reggono; un secondo di piu' e' il PC che dormiva. Il resto
    # dell'app si guarda al primo giro e ogni cinque minuti
    assert chiesti == [
        (ora(20, 0, 20), ora(20), True), (ora(20, 3, 20), ora(20), False),
        (ora(20, 5, 19), ora(20), False), (ora(20, 5, 20), ora(20), True),
        (ora(20, 8, 21), ora(20, 8, 21), False),
    ]  # fmt: skip
    assert set(attese) == {20}
    assert "il giro e' caduto" in caplog.text


def test_the_app_runs_the_round_only_when_it_may_go_out(db_path, monkeypatch):
    partiti = []
    monkeypatch.setattr("astrolog.api.app._weather_scheduler", lambda *_: None)
    monkeypatch.setattr("astrolog.api.orbits.scheduler", lambda *_: None)
    monkeypatch.setattr(rounds, "scheduler", lambda host, _: partiti.append(host))
    from fastapi.testclient import TestClient

    with TestClient(create_app(db_path), base_url="http://localhost"):
        pass
    assert partiti == []
    with TestClient(create_app(db_path, weather_every_s=60), base_url="http://localhost"):
        pass
    (host,) = partiti
    assert host.db_path == db_path
    assert host.scanning() is False
    conn = connect(db_path)
    for n, cartella in enumerate(("qui", "manca", "tolta")):
        percorso = str(db_path.parent / cartella)
        conn.execute(
            "INSERT INTO pipeline_roots (path, written_key, real_key, ancestors, created_at,"
            " retired_at) VALUES (?, ?, ?, '[]', '2026', ?)",
            (percorso, percorso, percorso, None if n < 2 else "2026"),
        )
    (db_path.parent / "qui").mkdir()
    assert [
        host.is_away(conn, str(db_path.parent / c)) for c in ("qui", "manca", "tolta", "ignota")
    ] == [False, True, False, False]
    assert host.to_confirm(conn) == 0
    conn.close()
