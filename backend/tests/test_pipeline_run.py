"""La pipeline nuova dietro le scansioni dell'app: ogni cartella letta e risolta, niente a
schermo; una cartella che non parte e' scritta nel log e saltata."""

import threading
from contextlib import nullcontext

import pytest

from astrolog import astap
from astrolog.pipeline import run as run_module
from astrolog.pipeline.behind import Behind
from astrolog.pipeline.roots import add_root
from astrolog.pipeline.run import run_roots
from astrolog.pipeline.scan import Watch, busy
from conftest import NOW, nina_light
from test_pipeline_solve import _SKY, FakeAstap, _solutions


def _solver(tmp_path):
    return astap.Solver("astap_cli", FakeAstap("solved.ini"), databases=tmp_path / "db")


def test_each_folder_is_scanned_and_solved_and_a_missing_one_is_skipped(conn, tmp_path, caplog):
    nas = tmp_path / "nas"
    nina_light(nas / "a.fits", 1, _SKY)
    roots = [add_root(conn, tmp_path / "gone", NOW), add_root(conn, nas, NOW)]
    events = list(run_roots(conn, roots, NOW, _solver(tmp_path), (tmp_path / "work", None)))
    assert events[-1] == {"done": True, "total": 2}
    assert [e["current"] for e in events[:-1]] == [1, 2]
    assert [r["outcome"] for r in _solutions(conn)] == ["solved"]
    # measured after its sky: 16 x 16 pixels are too few, and the row says so
    measured = conn.execute("SELECT outcome FROM pipeline_measures").fetchall()
    assert [r["outcome"] for r in measured] == ["not_supported"]
    # one folder skipped, by its path: every stage of the other went through (Nightly 48778550796)
    saltate = [r for r in caplog.records if r.msg == "pipeline nuova: cartella saltata %s"]
    assert [r.args for r in saltate] == [(str(tmp_path / "gone"),)]


def test_the_measures_of_the_nights_are_written_at_the_end_even_if_one_fails(
    conn, tmp_path, monkeypatch, caplog
):
    """At the end of the round, like the sky of the sites; a failure behind is only logged."""

    def broken(conn_):
        raise RuntimeError("x")

    monkeypatch.setattr(run_module.night_measures, "rebuild", broken)
    events = list(run_roots(conn, [], NOW, _solver(tmp_path), (tmp_path / "work", None)))
    assert events == [{"done": True, "total": 0}]
    assert "misure delle notti non riscritte" in caplog.text


def _behind(db_path, tmp_path):
    return Behind(db_path, tmp_path / "work", lambda conn: None)  # no ASTAP: reads, then stops


def test_behind_runs_on_its_own_thread_and_folders_kicked_meanwhile_wait(
    conn, db_path, tmp_path, monkeypatch
):
    gate, entered, seen = threading.Event(), threading.Event(), []
    real = run_module.run_roots

    def slow(conn_, roots, *rest):
        seen.append(list(roots))
        entered.set()
        gate.wait(10.0)
        yield from real(conn_, roots, *rest)

    monkeypatch.setattr(run_module, "run_roots", slow)
    for name in ("a", "b"):
        nina_light(tmp_path / name / "x.fits", ord(name))
    a, b = (add_root(conn, tmp_path / n, NOW) for n in ("a", "b"))
    behind = _behind(db_path, tmp_path)
    behind.kick([a])
    assert entered.wait(10.0)  # the first round has taken `a`: the next kick waits its turn
    behind.kick([b, a])
    gate.set()
    behind.join(10.0)
    # `a` kicked again while it ran: a scan may have brought new files, it runs again
    assert seen == [[a], [b, a]]
    assert conn.execute("SELECT count(*) FROM pipeline_files").fetchone()[0] == 2


def test_the_sky_of_the_sites_is_written_again_behind_even_after_a_stop(
    conn, db_path, tmp_path, monkeypatch
):
    """Non e' una scansione: lo Stop ferma le cartelle, non il cielo che un sito cambiato chiede."""
    rebuilt = []
    monkeypatch.setattr(run_module, "rebuild", lambda conn_, now: rebuilt.append(now))
    behind = _behind(db_path, tmp_path)
    behind.stop()
    behind.refresh_sky()
    behind.join(10.0)
    assert len(rebuilt) == 1
    assert conn.execute("SELECT count(*) FROM pipeline_files").fetchone()[0] == 0


def test_what_follows_the_sites_runs_after_their_sky_and_a_failure_is_only_logged(
    conn, db_path, tmp_path, monkeypatch, caplog
):
    """`follow` e' dell'app (la Luna delle notti): dopo il cielo dei siti, sia da solo sia a fine
    giro di cartelle; se cade, Behind lo scrive nel log e va avanti."""
    monkeypatch.setattr(run_module, "rebuild", lambda conn_, now: None)
    followed = []
    behind = Behind(db_path, tmp_path / "work", lambda conn: None, followed.append)
    behind.refresh_sky()
    behind.join(10.0)
    behind.kick([add_root(conn, tmp_path / "none", NOW)])
    behind.join(10.0)
    assert len(followed) == 2

    def broken(conn_):
        raise RuntimeError("x")

    behind = Behind(db_path, tmp_path / "work", lambda conn: None, broken)
    behind.refresh_sky()
    behind.join(10.0)
    assert "cio' che segue i siti non riscritto" in caplog.text


@pytest.mark.parametrize("cambiati", [0, 3])
def test_skies_written_for_another_place_take_what_reads_them_along(
    conn, db_path, tmp_path, monkeypatch, cambiati
):
    """46.13.5: un sito cambiato rifa' cieli, medie delle notti e giudizi; la luminosita' che manca
    la misura un giro di quella cartella."""
    from astrolog.pipeline import behind as behind_module

    fatti = []
    monkeypatch.setattr(run_module, "rebuild", lambda conn_, now: None)
    visti = []  # la stessa connessione e la stessa ora a tutti

    def dice(cosa, risposta=None):
        def finto(*chi):
            visti.append(chi)
            fatti.append(cosa) if cosa else None
            return risposta

        return finto

    class Finta:
        def close(self):
            fatti.append("chiusa")

    vera = Finta()
    monkeypatch.setattr(behind_module, "connect", lambda p, **_: vera if p == db_path else None)
    monkeypatch.setattr(behind_module, "now_iso", lambda: "ora")
    monkeypatch.setattr(behind_module, "transaction", lambda c: nullcontext())
    monkeypatch.setattr(run_module, "sky_of_sites", dice("cieli"))
    monkeypatch.setattr(run_module, "without_brightness", dice("", [4]))
    monkeypatch.setattr(behind_module.night_measures, "rebuild", dice("notti"))
    monkeypatch.setattr(behind_module, "_end_of_round", dice("giudizi"))
    behind = Behind(db_path, tmp_path / "work", lambda conn: None, lambda c: cambiati)
    monkeypatch.setattr(behind, "_run", lambda roots, stop: fatti.append(roots))
    behind.refresh_sky()
    behind.join(10.0)
    dopo = ["notti", "giudizi", "chiusa", [4]] if cambiati else ["chiusa"]
    assert fatti == ["cieli", *dopo]
    seguono = [(vera,), (vera, "ora"), (vera,)] if cambiati else []
    assert visti == [(vera, "ora"), *seguono]


def test_a_brightness_lost_in_a_round_is_measured_in_the_next_one(
    conn, db_path, tmp_path, monkeypatch
):
    """Chi raggruppa da' al frame un altro sito: la cartella torna in coda, una volta sola; quella
    che mancava gia' non gira in eterno."""
    giri, mancano = [], iter([[7], [7, 4], [7], [7]])
    monkeypatch.setattr(run_module, "rebuild", lambda conn_, now: None)
    monkeypatch.setattr(run_module, "without_brightness", lambda conn_: next(mancano))
    monkeypatch.setattr(run_module, "run_roots", lambda c, roots, *_: giri.append(roots) or [])
    behind = _behind(db_path, tmp_path)
    behind.kick([1])
    behind.join(20.0)
    assert giri == [[1], [4]]


def test_a_stopped_behind_starts_again_at_the_next_kick(conn, db_path, tmp_path):
    nina_light(tmp_path / "a" / "x.fits", 1)
    behind = _behind(db_path, tmp_path)
    behind.stop()
    behind.kick([add_root(conn, tmp_path / "a", NOW)])
    behind.join(10.0)
    assert conn.execute("SELECT count(*) FROM pipeline_files").fetchone()[0] == 1


def test_a_kick_while_a_stopped_round_is_still_ending_starts_a_new_one(
    conn, db_path, tmp_path, monkeypatch
):
    """Stop a meta' di un lotto e subito una scansione, anche della stessa cartella: riparte dopo il
    giro fermato, sullo stesso thread, non aspetta un kick che magari non viene."""
    import time

    entered, seen = threading.Event(), []
    real = run_module.run_roots

    def until_stopped(conn_, roots, now, solver, where):
        seen.append(list(roots))
        if len(seen) == 1:  # holds its root as a batch does, a little past the stop
            with busy(roots[0]):
                entered.set()
                while not where[1].is_set():
                    time.sleep(0.01)
                time.sleep(0.3)
        yield from real(conn_, roots, now, solver, where)

    monkeypatch.setattr(run_module, "run_roots", until_stopped)
    nina_light(tmp_path / "a" / "x.fits", 1)
    a = add_root(conn, tmp_path / "a", NOW)
    behind = _behind(db_path, tmp_path)
    behind.kick([a])
    assert entered.wait(10.0)
    behind.stop()
    behind.kick([a])
    time.sleep(2.0)
    behind.join(10.0)
    assert seen == [[a], [a]]
    assert conn.execute("SELECT count(*) FROM pipeline_files").fetchone()[0] == 1


def test_a_stop_while_the_round_yields_to_a_scan_holds_after_it(
    conn, db_path, tmp_path, monkeypatch
):
    """Stop premuto mentre il giro cede il passo alla scansione dell'utente: finita la scansione,
    il giro interrotto non riparte (spina-scan.md: non fa partire altro)."""
    import time

    entered, rounds = threading.Event(), []

    def slow_to_yield(conn_, roots, now, solver, where):
        rounds.append(list(roots))
        entered.set()
        where[1].wait(10.0)
        time.sleep(0.5)
        yield {"done": True, "total": len(roots)}

    monkeypatch.setattr(run_module, "run_roots", slow_to_yield)
    nina_light(tmp_path / "a" / "x.fits", 1)
    a = add_root(conn, tmp_path / "a", NOW)
    behind = _behind(db_path, tmp_path)
    behind.kick([a])
    assert entered.wait(10.0)
    results = []
    user = threading.Thread(target=lambda: results.append(behind.scan_now(a, Watch())))
    user.start()
    time.sleep(0.1)
    behind.stop()
    user.join(10.0)
    behind.join(10.0)
    assert results and results[0].finished
    assert rounds == [[a]]


def test_a_stop_before_a_folder_leaves_it_for_next_time(conn, tmp_path):
    nas = tmp_path / "nas"
    nina_light(nas / "a.fits", 1, _SKY)
    stop = threading.Event()
    stop.set()
    events = list(
        run_roots(
            conn, [add_root(conn, nas, NOW)], NOW, _solver(tmp_path), (tmp_path / "work", stop)
        )
    )
    assert events == [{"done": True, "total": 1}] and _solutions(conn) == []
