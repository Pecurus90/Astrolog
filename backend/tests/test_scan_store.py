"""La ricevuta di una scansione (`spine/scan_store.py`): di quale gesto e', cosa scrive quando si
chiude, cosa rifiuta. La storia come la pagina la legge sta in `test_scan_history.py`."""

import pytest

from astrolog.pipeline.changes import open_receipt
from astrolog.spine import scan_store
from conftest import add_folder

ORA = "2026-11-29T12:00:00+00:00"


def test_a_receipt_says_its_gesture_and_one_that_is_not_there_says_so(conn):
    primo = open_receipt(conn, add_folder(conn, "D:/A"), ORA)
    secondo = open_receipt(conn, add_folder(conn, "D:/B"), ORA, gesture=primo)
    assert (scan_store.gesture_of(conn, primo), scan_store.gesture_of(conn, secondo)) == (
        primo, primo,
    )  # fmt: skip
    with pytest.raises(ValueError, match=r"^ricevuta inesistente: id=999$"):
        scan_store.gesture_of(conn, 999)
    # Behind's own rounds have no gesture: not a receipt of the user
    conn.execute("UPDATE pipeline_scans SET gesture = NULL WHERE id = ?", (secondo,))
    with pytest.raises(ValueError, match=rf"^ricevuta inesistente: id={secondo}$"):
        scan_store.gesture_of(conn, secondo)


def test_a_file_reason_outside_the_vocabulary_is_refused_by_name(conn):
    receipt = open_receipt(conn, add_folder(conn, "D:/A"), ORA)
    with pytest.raises(ValueError, match=r"^motivi fuori dal vocabolario: \['boh', 'mah'\]$"):
        scan_store.finish_run(
            conn, receipt, receipt, scan_store.ScanStatus.OK, None, {}, {"mah": 1},
            [{"path": "a.fits", "reason": "boh"}], ORA,
        )  # fmt: skip


def test_the_unread_files_are_written_as_they_are_named(conn):
    """Un nome con l'accento resta leggibile nel database, non `\\u00e8`."""
    receipt = open_receipt(conn, add_folder(conn, "D:/Più"), ORA)
    errori = [{"path": "notte è/a.fits", "reason": scan_store.FileError.FILE_UNREADABLE}]
    scan_store.finish_run(
        conn, receipt, receipt, scan_store.ScanStatus.OK, None, {"errors": 1}, {}, errori, ORA
    )
    scritto = conn.execute("SELECT errors_detail FROM pipeline_scans").fetchone()[0]
    assert scritto == '[{"path": "notte è/a.fits", "reason": "file_unreadable"}]'


def test_a_placeholder_never_read_is_discarded_and_one_read_is_kept(conn):
    tenuto = open_receipt(conn, add_folder(conn, "D:/A"), ORA)
    scartato = open_receipt(conn, add_folder(conn, "D:/B"), ORA, gesture=tenuto)
    scan_store.finish_run(conn, tenuto, tenuto, scan_store.ScanStatus.OK, None, {}, {}, [], ORA)
    scan_store.discard_run(conn, tenuto)  # closed: it stays
    scan_store.discard_run(conn, scartato)
    esiti = scan_store.run_outcomes(conn, tenuto)
    assert [(r["id"], r["status"], r["ended_at"]) for r in esiti] == [(tenuto, "ok", ORA)]
