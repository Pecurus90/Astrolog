"""L'unico scrittore lungo: stadi in ordine, uno alla volta; Stop cooperativo a transazione
chiusa; niente avvio da solo; un lavoro alla volta; i timbri; il rilascio comunque vada."""

import threading
import time

import pytest

from astrolog.pipeline.board import Board, Stage, State, WorkerBusyError
from conftest import wait_until


def fake_stage(name, items, log, gate=None):
    def factory():
        def gen():
            for i in range(1, items + 1):
                log.append(f"{name}:{i}")
                if gate is not None:
                    gate.wait(2.0)
                yield {"current": i, "total": items, "processed": i}
            yield {"done": True, "total": items, "processed": items, "errors_detail": []}

        return gen()

    return Stage(name, factory)


def test_a_stage_that_aborted_is_not_reported_as_completed():
    """Uno stadio che si e' FERMATO da solo non e' "completato", e il suo motivo deve arrivare
    a chi legge lo stato.

    Senza questo, il solver che si ferma perche' ASTAP non ha il suo catalogo stellare diceva
    `current 1 / total 1`, stato "completato", zero risolte e **nessun motivo** -- su un
    archivio da cinquemila frame. Cioe' la corsa dichiarava di aver fatto tutto."""

    def factory():
        def gen():
            yield {"current": 1, "total": 1, "processed": 0}
            yield {
                "done": True,
                "status": "aborted",
                "reason": "no_star_database",
                "total": 1,
                "processed": 0,
                "errors_detail": [],
            }

        return gen()

    w = Board()
    w.start([Stage("solve", factory)])
    w.join(5.0)
    stadio = w.snapshot().stages[0]
    assert (stadio.state, stadio.reason) == (State.ERROR, "no_star_database")


def test_worker_events_stages_run_in_order_one_at_a_time():
    log = []
    w = Board()
    w.start([fake_stage("scan", 3, log), fake_stage("solve", 2, log)])
    w.join(5.0)
    assert log == ["scan:1", "scan:2", "scan:3", "solve:1", "solve:2"]
    snap = w.snapshot()
    assert snap.state == State.COMPLETED
    assert [s.name for s in snap.stages] == ["scan", "solve"]
    assert all(s.state == State.COMPLETED for s in snap.stages)
    assert snap.stages[0].tally == {"processed": 3}
    assert snap.stages[0].total == 3


def test_the_state_says_there_were_errors_without_carrying_them():
    """Lo stato del worker lo chiede la pagina della scansione ogni pochi secondi: dice che uno
    stadio e' finito con dei file non letti, ma non ne porta l'elenco, che puo' contarne migliaia.
    I file non letti si leggono a pagine dalla ricevuta scritta (`api/scan.py`)."""

    def factory():
        def gen():
            yield {"current": 1, "total": 1, "processed": 0}
            rotto = [{"file": "a.fits", "reason": "header_unreadable"}]
            yield {"done": True, "total": 1, "processed": 0, "errors_detail": rotto}

        return gen()

    w = Board()
    w.start([Stage("scan", factory)])
    w.join(5.0)
    stadio = w.snapshot().stages[0]
    assert stadio.state == State.COMPLETED_WITH_ERRORS
    assert all("errors_detail" not in m for m in (stadio.tally, stadio.last_event or {}))


def test_worker_stop_cooperative():
    log = []
    w = Board()
    gate = threading.Event()

    def stopper():
        def gen():
            log.append("scan:1")
            yield {"current": 1, "total": 2, "processed": 1}
            w.stop()
            log.append("scan:2")
            yield {"current": 2, "total": 2, "processed": 2}
            yield {"done": True, "total": 2, "processed": 2, "errors_detail": []}

        return gen()

    w.start([Stage("scan", stopper), fake_stage("solve", 2, log, gate)])
    w.join(5.0)
    snap = w.snapshot()
    assert snap.state == State.STOPPED
    assert "solve:1" not in log  # fermare ferma, non trasforma
    assert snap.stages[0].state == State.STOPPED and snap.stages[1].state == State.NOT_RUN
    assert log == ["scan:1", "scan:2"]  # si ferma al confine dopo l'elemento in corso


def test_worker_no_autostart_and_stop_when_idle_is_a_noop():
    w = Board()
    assert w.snapshot().state == State.IDLE and not w.is_running()
    w.stop()
    assert w.snapshot().state == State.IDLE
    log = []
    w.start([fake_stage("a", 2, log)])
    w.join(3.0)
    assert w.snapshot().state == State.COMPLETED and len(log) == 2


def test_worker_one_job_at_a_time():
    log = []
    gate = threading.Event()
    w = Board()
    w.start([fake_stage("scan", 2, log, gate)])
    assert wait_until(lambda: w.snapshot().state == State.RUNNING)
    with pytest.raises(WorkerBusyError):
        w.start([fake_stage("altro", 1, log)])
    gate.set()
    w.join(5.0)
    assert "altro:1" not in log


def test_worker_on_finish_runs_once_even_if_the_stage_explodes():
    released = []
    w = Board()

    def boom():
        def gen():
            yield {"current": 1, "total": 2}
            raise RuntimeError("boom")

        return gen()

    w.start([Stage("esplode", boom, on_finish=lambda: released.append("esplode")),
             Stage("mai", lambda: iter(()), on_finish=lambda: released.append("mai"))])  # fmt: skip
    w.join(5.0)
    assert released == ["esplode", "mai"] and w.snapshot().state == State.ERROR


def _behind(tmp_path):
    from astrolog.pipeline.behind import Behind

    return Behind(tmp_path / "mai.db", tmp_path, lambda conn: None)


def test_the_users_job_runs_on_behinds_thread_and_is_waited_by_join(tmp_path):
    """Passo 40.11: il lavoro dell'utente non ha piu' un thread suo, gira su quello di Behind; chi
    lo aspetta (la cadenza, la chiusura) aspetta il lavoro, non il thread."""
    behind = _behind(tmp_path)
    board = Board(behind.submit)
    threads = []

    def factory():
        def gen():
            threads.append(threading.current_thread().name)
            yield {"done": True}

        return gen()

    board.start([Stage("uno", factory)])
    board.join(5.0)
    assert threads == ["astrolog-pipeline"]
    assert not board.is_running() and board.snapshot().state == State.COMPLETED


def test_a_second_job_while_one_waits_for_its_thread_is_refused():
    """Preso e non finito conta anche prima che il thread lo prenda: due richieste di fila non
    fanno due lavori."""
    gate = threading.Event()
    board = Board(lambda job: True)  # a thread that never takes it
    board.start([fake_stage("a", 1, [], gate)])
    assert board.is_running()
    with pytest.raises(WorkerBusyError):
        board.start([fake_stage("b", 1, [])])


def test_after_the_close_no_job_starts_and_its_receipts_are_let_go(tmp_path):
    """Chiusa l'app, una scansione della cadenza arrivata tardi non parte: rifiutata, il tabellone
    resta com'era e `on_finish` gira (le ricevute mai cominciate si scartano li')."""
    behind = _behind(tmp_path)
    board = Board(behind.submit)
    behind.close()
    released = []
    with pytest.raises(WorkerBusyError):
        board.start([Stage("tardi", lambda: iter(()), on_finish=lambda: released.append(1))])
    assert released == [1]
    assert not board.is_running() and board.snapshot().state == State.IDLE


def test_a_users_job_makes_the_round_yield(tmp_path, monkeypatch):
    """Come la scansione chiesta prima del 40.11: il giro in corso cede (il suo stop acceso, ASTAP
    ucciso), il lavoro dell'utente gira, le radici non raggiunte tornano in coda."""
    from astrolog.pipeline import behind as behind_mod
    from astrolog.pipeline import run

    started, yielded, rounds = threading.Event(), [], []

    def round_(conn, roots, now, exe, work):
        _, stop = work
        rounds.append(list(roots))
        if len(rounds) > 1:  # the round again, after the job: nothing to wait for
            return
        started.set()
        yield {"current": 1}
        stop.wait(5.0)
        yielded.append(stop.is_set())

    monkeypatch.setattr(run, "run_roots", round_)
    monkeypatch.setattr(behind_mod, "_end_of_round", lambda conn, now: None)
    monkeypatch.setattr(behind_mod, "connect", lambda *a, **k: _NoConn())
    behind = _behind(tmp_path)
    board = Board(behind.submit)
    behind.kick([1, 2])
    assert started.wait(5.0)
    log = []
    board.start([fake_stage("utente", 1, log)])
    board.join(5.0)
    assert yielded == [True] and log == ["utente:1"]
    behind.join(5.0)
    assert rounds == [[1, 2], [1, 2]]  # the first root was being read: it goes again


def test_a_round_that_falls_does_not_hold_the_users_job(tmp_path, monkeypatch):
    """Rilievo della revisione del 40.11: un giro che cade mentre un lavoro dell'utente aspetta lo
    lasciava preso per sempre (ogni risposta 409, la chiusura appesa). Il giro cade da solo."""
    from astrolog.pipeline import behind as behind_mod
    from astrolog.pipeline import run

    started = threading.Event()

    def round_(conn, roots, now, exe, work):
        started.set()
        yield {"current": 1}
        work[1].wait(5.0)
        raise RuntimeError("il giro cade")

    monkeypatch.setattr(run, "run_roots", round_)
    monkeypatch.setattr(behind_mod, "connect", lambda *a, **k: _NoConn())
    behind = _behind(tmp_path)
    board = Board(behind.submit)
    behind.kick([1])
    assert started.wait(5.0)
    log = []
    board.start([fake_stage("utente", 1, log)])
    board.join(5.0)
    assert log == ["utente:1"] and not board.is_running()


class _NoConn:
    def close(self):
        pass


def test_worker_stamps_and_reset():
    w = Board()
    assert w.snapshot().started_at is None and w.snapshot().ended_at is None
    w.start([Stage("noop", lambda: iter([{"done": True}]))])
    w.join(3.0)
    snap = w.snapshot()
    assert snap.started_at <= snap.ended_at and snap.ended_at.endswith("Z")
    time.sleep(0.01)
    snap = w.reset()
    assert snap.state == State.IDLE and snap.started_at is None
