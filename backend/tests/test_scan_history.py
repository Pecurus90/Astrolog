"""La storia delle scansioni come l'utente le ha fatte (`pipeline/scan_history.py`): un gesto e' una
scansione, quante che siano le cartelle lette; le sue ricevute si sommano."""

from astrolog.pipeline import scan_history as sh
from astrolog.pipeline.changes import open_receipt
from astrolog.pipeline.receipts import ScanStatus, finish_run
from conftest import add_folder

PRIMA, DOPO = "2026-11-29T12:00:00+00:00", "2026-11-29T12:05:00+00:00"


def _chiudi(conn, receipt, gesture, ora, tallies, skipped, unchanged=0):
    finish_run(conn, receipt, gesture, ScanStatus.OK, None, tallies, skipped, [], ora)
    conn.execute("UPDATE pipeline_scans SET unchanged = ? WHERE id = ?", (unchanged, receipt))


def test_a_gesture_sums_what_each_folder_left_out(conn):
    """Gia' in archivio e' l'invariato della scansione piu' i riletti al loro posto; ogni motivo
    si somma fra le cartelle, nell'ordine della pagina."""
    a = open_receipt(conn, add_folder(conn, "D:/A"), PRIMA)
    b = open_receipt(conn, add_folder(conn, "D:/B"), PRIMA, gesture=a)
    _chiudi(conn, a, a, PRIMA, {"born": 2, "same": 1, "duplicates": 1, "online_only": 2},
            {"calibration": 1}, unchanged=3)  # fmt: skip
    _chiudi(conn, b, a, DOPO, {"born": 1, "same": 2, "online_only": 1},
            {"calibration": 2, "rewritten": 1})  # fmt: skip

    g = sh.one(conn, a, None)

    assert g is not None
    assert g.left_out == [
        (sh.LeftOut.UNCHANGED, 6), (sh.LeftOut.DUPLICATES, 1), (sh.LeftOut.CALIBRATION, 3),
        (sh.LeftOut.REWRITTEN, 1), (sh.LeftOut.ONLINE_ONLY, 3),
    ]  # fmt: skip
    assert (g.new, g.run_ids, g.folders) == (3, [a, b], ["D:/A", "D:/B"])
    assert (g.outcome, g.started_at, g.ended_at, g.reason) == (
        sh.Outcome.COMPLETED, PRIMA, DOPO, None,
    )  # fmt: skip
    assert sh.unread_files(conn, a) == []  # no file unread, no list written


def test_an_open_receipt_is_running_only_for_the_gesture_the_worker_reads(conn):
    """Aperta e del gesto vivo: sta leggendo. Aperta e di nessuno: l'ha lasciata un processo
    morto, e la pagina lo dice."""
    a = open_receipt(conn, add_folder(conn, "D:/A"), PRIMA)
    b = open_receipt(conn, add_folder(conn, "D:/B"), PRIMA, gesture=a)
    _chiudi(conn, a, a, PRIMA, {}, {})

    vivo, lasciato = sh.one(conn, a, a), sh.one(conn, a, None)

    assert vivo is not None and lasciato is not None
    assert (vivo.outcome, vivo.ended_at, vivo.reason) == (sh.Outcome.RUNNING, None, None)
    assert (lasciato.outcome, lasciato.reason, lasciato.reason_folder) == (
        sh.Outcome.BLOCKED, sh.LEFT_OPEN, "D:/B",
    )  # fmt: skip
    assert [g.outcome for g in sh.page(conn, 10, 0, a)] == [sh.Outcome.RUNNING]
    assert lasciato.run_ids == [a, b]


def test_the_scans_are_counted_by_gesture_not_by_folder(conn):
    a = open_receipt(conn, add_folder(conn, "D:/A"), PRIMA)
    open_receipt(conn, add_folder(conn, "D:/B"), PRIMA, gesture=a)
    open_receipt(conn, add_folder(conn, "D:/C"), DOPO)
    assert sh.count(conn) == 2
