"""L'unico scrittore lungo: stadi in ordine, uno alla volta; Stop cooperativo a transazione
chiusa; niente avvio da solo; un lavoro alla volta; i timbri; il rilascio comunque vada."""

import threading
import time

import pytest

from astrolog.pipeline import board as board_mod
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


def events(*items):
    """A stage's generator over these events: the board closes it, a plain iterator has no close."""
    yield from items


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
    monkeypatch.setattr(run, "without_brightness", lambda conn: [])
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
    monkeypatch.setattr(run, "without_brightness", lambda conn: [])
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


def test_the_board_shows_the_item_in_course_while_the_stage_runs():
    """La pagina legge il tabellone a meta' stadio: posizione, totale, conteggi e l'ultimo evento
    dell'elemento appena fatto, non quelli di prima."""
    log, gate = [], threading.Event()

    def factory():
        for i in (1, 2, 3):
            log.append(i)
            if i > 1:
                gate.wait(5.0)
            yield {"current": i, "total": 3, "processed": i}

    w = Board()
    w.start([Stage("scan", factory)])
    assert wait_until(lambda: len(log) == 2)  # item 1 applied, item 2 waits on the gate
    stadio = w.stage_record("scan")
    gate.set()
    w.join(5.0)
    assert (stadio.state, stadio.current, stadio.total) == (State.RUNNING, 1, 3)
    assert stadio.tally == {"processed": 1}
    assert stadio.last_event == {"current": 1, "total": 3, "processed": 1}
    assert w.snapshot().stage is None


def test_a_finished_stage_reads_all_its_items_done():
    """Finito, lo stadio dice fatti tutti i suoi elementi, anche se l'ultimo evento ne dava meno."""

    def factory():
        return events({"current": 1, "total": 2}, {"done": True, "total": 2})

    w = Board()
    w.start([Stage("scan", factory)])
    w.join(5.0)
    stadio = w.snapshot().stages[0]
    assert (stadio.state, stadio.current, stadio.total) == (State.COMPLETED, 2, 2)


def test_a_stage_without_its_done_event_is_completed():
    w = Board()
    w.start([Stage("scan", lambda: events({"current": 1, "total": 1}))])
    w.join(5.0)
    assert w.snapshot().stages[0].state == State.COMPLETED


def test_a_stop_asked_while_the_stage_is_made_reads_none_of_its_items():
    """Lo Stop arrivato mentre lo stadio si prepara: nessun elemento letto, il lavoro fermato."""
    letti = []
    w = Board()

    def factory():
        w.stop()

        def gen():
            letti.append(1)
            yield {"current": 1, "total": 1}

        return gen()

    w.start([Stage("scan", factory)])
    w.join(5.0)
    snap = w.snapshot()
    assert (snap.state, snap.stages[0].state, snap.stages[0].current) == (
        State.STOPPED,
        State.STOPPED,
        None,
    )
    assert letti == [] and snap.stage is None


def test_a_job_that_breaks_says_why_and_which_stage(caplog):
    w = Board()

    def boom():
        def gen():
            yield {"current": 1, "total": 2}
            raise RuntimeError("boom")

        return gen()

    w.start([Stage("esplode", boom), fake_stage("mai", 1, [])])
    w.join(5.0)
    snap = w.snapshot()
    assert (snap.state, snap.error, snap.stage) == (State.ERROR, "boom", None)
    assert [s.state for s in snap.stages] == [State.ERROR, State.NOT_RUN]
    caduto = [r for r in caplog.records if r.name == "astrolog.pipeline.board"]
    assert [r.getMessage() for r in caduto] == [board_mod.RUN_FALLEN] and caduto[0].exc_info


def test_a_stages_on_finish_that_breaks_is_logged_with_its_name(caplog):
    def broken():
        raise OSError("ricevuta")

    Stage("scan", lambda: iter(()), on_finish=broken).finish()
    (record,) = [r for r in caplog.records if r.name == "astrolog.pipeline.board"]
    assert record.getMessage() == board_mod.ON_FINISH_FALLEN % "scan" and record.exc_info


def test_a_new_job_starts_clean_after_one_that_broke():
    w = Board()
    w.start([Stage("esplode", lambda: events({"current": 1}, 1))])  # 1 has no .get: it breaks
    w.join(5.0)
    assert w.snapshot().error is not None
    snap = w.start([Stage("altro", events)])
    assert (snap.state, snap.stage, snap.error) == (State.RUNNING, None, None)
    w.join(5.0)


def test_a_board_alone_runs_its_job_on_a_daemon_thread_of_its_own():
    """Fuori dall'app (strumenti, test) il lavoro ha un thread suo, che non tiene viva l'uscita."""
    seen = []

    def factory():
        here = threading.current_thread()
        seen.append((here.name, here.daemon))
        return events()

    w = Board()
    w.start([Stage("a", factory)])
    w.join(5.0)
    assert seen == [("astrolog-board", True)]


def test_a_reset_keeps_the_thread_the_jobs_go_to():
    launched = []
    w = Board(lambda job: launched.append(job) or True)
    w.reset()
    w.start([Stage("a", events)])
    assert len(launched) == 1


def _round_on(monkeypatch, round_):
    """The round's stages after the folders replaced: the board's tests look at Behind alone."""
    from astrolog.pipeline import behind as behind_mod
    from astrolog.pipeline import run

    monkeypatch.setattr(run, "run_roots", round_)
    monkeypatch.setattr(run, "without_brightness", lambda conn: [])
    monkeypatch.setattr(behind_mod, "_end_of_round", lambda conn, now: None)
    monkeypatch.setattr(behind_mod, "_same_for_all", lambda conn, stop: None)
    monkeypatch.setattr(behind_mod, "connect", lambda *a, **k: _NoConn())


def test_the_round_hands_its_connection_instant_and_stop_on(tmp_path, monkeypatch):
    """Passo 40.11: gli stadi dopo il cielo, la fine del giro e le anteprime uguali lavorano sulla
    connessione del giro, col suo istante e il suo stop; mentre gira, l'istante e' il suo."""
    from astrolog.pipeline import behind as behind_mod
    from astrolog.pipeline import run
    from astrolog.pipeline.behind import Behind

    conn, seen = _NoConn(), {}

    def round_(c, roots, now, exe, work):
        seen["run"] = (c, roots, exe, work[0], behind.solving_since() == now)
        seen["now"], seen["stop"] = now, work[1]
        yield {"current": 1}

    monkeypatch.setattr(run, "run_roots", round_)
    monkeypatch.setattr(run, "without_brightness", lambda conn: [])
    monkeypatch.setattr(behind_mod, "connect", lambda *a, **k: conn)
    monkeypatch.setattr(behind_mod, "_end_of_round", lambda c, now: seen.update(end=(c, now)))
    monkeypatch.setattr(behind_mod, "_same_for_all", lambda c, stop: seen.update(same=(c, stop)))
    after = lambda c, stop: seen.update(after=(c, stop))  # noqa: E731
    behind = Behind(tmp_path / "mai.db", tmp_path, lambda c: f"astap {id(c)}", after=after)
    behind.kick([7])
    behind.join(5.0)
    stop, now = seen["stop"], seen["now"]
    assert seen["run"] == (conn, [7], f"astap {id(conn)}", tmp_path, True)
    assert isinstance(stop, threading.Event) and isinstance(now, str)
    assert seen["after"] == (conn, stop) and seen["same"] == (conn, stop)
    assert seen["end"] == (conn, now)
    assert behind.solving_since() is None


def test_without_stages_after_the_sky_the_round_logs_nothing(tmp_path, monkeypatch, caplog):
    def round_(conn, roots, now, exe, work):
        yield {"current": 1}

    _round_on(monkeypatch, round_)
    behind = _behind(tmp_path)
    behind.kick([1])
    behind.join(5.0)
    assert [r for r in caplog.records if r.name == "astrolog.pipeline.behind"] == []


def test_stages_after_the_sky_that_break_are_logged_and_the_round_ends(
    tmp_path, monkeypatch, caplog
):
    from astrolog.pipeline import behind as behind_mod
    from astrolog.pipeline.behind import Behind

    ended = []

    def round_(conn, roots, now, exe, work):
        yield {"current": 1}

    def broken(conn, stop):
        raise RuntimeError("stadio")

    _round_on(monkeypatch, round_)
    monkeypatch.setattr(behind_mod, "_end_of_round", lambda conn, now: ended.append(now))
    behind = Behind(tmp_path / "mai.db", tmp_path, lambda conn: None, after=broken)
    behind.kick([1])
    behind.join(5.0)
    (record,) = [r for r in caplog.records if r.name == "astrolog.pipeline.behind"]
    assert record.getMessage() == behind_mod.AFTER_FALLEN and record.exc_info
    assert len(ended) == 1


def test_after_the_sky_the_measures_are_written_again(tmp_path, monkeypatch):
    """I campi dei setup appena scritti possono dare frame a un progetto aperto: le righe
    dell'Archivio nelle misure li seguono (`counts.ALONE`, #141)."""
    from astrolog.pipeline import night_measures
    from astrolog.pipeline.behind import Behind

    ordine = []
    monkeypatch.setattr(night_measures, "rebuild", lambda conn: ordine.append(("misure", conn)))
    after = lambda conn, stop: ordine.append(("cielo", conn))  # noqa: E731
    behind = Behind(tmp_path / "mai.db", tmp_path, lambda conn: None, after=after)
    conn = object()
    behind._after_the_sky(conn, threading.Event())
    assert ordine == [("cielo", conn), ("misure", conn)]


def _yield_on_event(tmp_path, monkeypatch, first_event, roots):
    """A round over `roots` that sends `first_event`, then waits for a user's job to stop it;
    returns the roots of every round."""
    started, rounds = threading.Event(), []

    def round_(conn, roots, now, exe, work):
        rounds.append(list(roots))
        if len(rounds) > 1:
            return
        started.set()
        yield first_event
        work[1].wait(5.0)

    _round_on(monkeypatch, round_)
    behind = _behind(tmp_path)
    board = Board(behind.submit)
    behind.kick(roots)
    assert started.wait(5.0)
    board.start([fake_stage("utente", 1, [])])
    board.join(5.0)
    behind.join(5.0)
    return rounds


def test_a_round_that_yields_keeps_the_root_being_read_and_those_after(tmp_path, monkeypatch):
    """Il giro cede leggendo la seconda radice: la prima e' fatta, la seconda e la terza tornano."""
    rounds = _yield_on_event(tmp_path, monkeypatch, {"current": 2}, [1, 2, 3])
    assert rounds == [[1, 2, 3], [2, 3]]


def test_a_round_that_yields_before_any_root_keeps_them_all(tmp_path, monkeypatch):
    rounds = _yield_on_event(tmp_path, monkeypatch, {"phase": "inizio"}, [1, 2])
    assert rounds == [[1, 2], [1, 2]]


def test_folders_kicked_while_a_job_runs_wait_together(tmp_path, monkeypatch):
    rounds, gate = [], threading.Event()

    def round_(conn, roots, now, exe, work):
        rounds.append(list(roots))
        yield {"current": len(roots)}

    _round_on(monkeypatch, round_)
    behind = _behind(tmp_path)
    behind.submit(lambda: gate.wait(5.0))
    behind.kick([1])
    behind.kick([2, 1])
    gate.set()
    behind.join(5.0)
    assert rounds == [[1, 2]]


def test_a_job_that_breaks_is_logged_and_the_next_runs(tmp_path, caplog):
    from astrolog.pipeline import behind as behind_mod

    done, gate = [], threading.Event()
    behind = _behind(tmp_path)
    behind.submit(lambda: gate.wait(5.0))
    behind.submit(lambda: 1 / 0)
    behind.submit(lambda: done.append(1))
    gate.set()
    behind.join(5.0)
    (record,) = [r for r in caplog.records if r.name == "astrolog.pipeline.behind"]
    assert record.getMessage() == behind_mod.JOB_FALLEN and record.exc_info
    assert done == [1]


def test_the_same_pictures_are_written_again_as_a_job(tmp_path, monkeypatch):
    """Passo 40.11 (ADR 0051): un gesto che sposta il riferimento rifa' le anteprime "uguali per
    tutti" e toglie quelle dei frame eliminati, sul thread di Behind."""
    from astrolog.pipeline import behind as behind_mod

    conn, calls = _NoConn(), []
    monkeypatch.setattr(behind_mod, "connect", lambda *a, **k: conn)
    monkeypatch.setattr(behind_mod, "_same_for_all", lambda c, stop: calls.append(("same", c)))
    monkeypatch.setattr(behind_mod, "_swept", lambda c: calls.append(("swept", c)))
    behind = _behind(tmp_path)
    assert behind.refresh_previews()
    behind.join(5.0)
    assert calls == [("same", conn), ("swept", conn)]


def test_the_same_pictures_after_a_stop_are_written_all_the_same(tmp_path, monkeypatch):
    """Passo 42: uno Stop di prima non ferma il gesto dopo; lo Stop durante si'."""
    from astrolog.pipeline import behind as behind_mod

    seen = []
    monkeypatch.setattr(behind_mod, "connect", lambda *a, **k: _NoConn())
    monkeypatch.setattr(behind_mod, "_same_for_all", lambda c, stop: seen.append(stop.is_set()))
    monkeypatch.setattr(behind_mod, "_swept", lambda c: None)
    behind = _behind(tmp_path)
    behind.stop()
    assert behind.refresh_previews()
    behind.join(5.0)
    assert seen == [False]


def test_the_end_of_the_round_rewrites_the_selection(conn, monkeypatch):
    from astrolog.pipeline import behind as behind_mod
    from astrolog.selection import rewrite

    seen = []
    monkeypatch.setattr(rewrite, "rewrite", seen.append)
    behind_mod._end_of_round(conn, "2026-12-02T20:00:00Z")
    assert seen == [conn]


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
