"""Il marchio di riscrittura lo scrive la scansione, dalla scheda del file (passo 40.7): la riga
`frames` non porta piu' l'header intero, e chi legge `frames.rewrite_mark` non ricalcola."""

import porta
from astrolog.pipeline.rewrite import RewriteMark, rewrite_mark
from conftest import add_folder, frame_by_file, one, run_normalize, scan, settle, write_light


def test_the_scan_writes_the_mark_before_normalize(conn, tmp_path):
    write_light(tmp_path / "raw.fits", INSTRUME="ATR2600M")
    write_light(
        tmp_path / "cal.fits", INSTRUME="ATR2600M", CALSTAT="BDF", date="2024-05-18T21:00:00"
    )
    scan(conn, tmp_path)
    assert frame_by_file(conn, "cal.fits")["rewrite_mark"] == RewriteMark.CALIBRATED
    assert frame_by_file(conn, "raw.fits")["rewrite_mark"] is None


def test_frames_no_longer_hold_the_whole_header(conn):
    columns = {r["name"] for r in conn.execute("PRAGMA table_info(frames)")}
    assert "header_json" not in columns


def test_a_mark_that_appears_later_sends_the_frame_back_to_normalize(conn, tmp_path):
    """Il file riscritto in posto con `CALSTAT` e' lo stesso scatto: il marchio cambia, e la
    copia o l'originale si ridecidono."""
    path = tmp_path / "a.fits"
    write_light(path, INSTRUME="ATR2600M")
    settle(path)
    root = add_folder(conn, tmp_path)
    porta.fill(conn, root, porta.Upto.SCANNED)
    run_normalize(conn)
    write_light(path, INSTRUME="ATR2600M", CALSTAT="BDF")
    settle(path, age_s=300)
    porta.fill(conn, root, porta.Upto.SCANNED)
    frame = frame_by_file(conn, "a.fits")
    assert frame["rewrite_mark"] == RewriteMark.CALIBRATED
    status = "SELECT status FROM frame_stages WHERE frame_id = ? AND stage = 'normalize'"
    assert one(conn, status, (frame["id"],)) == "pending"


def test_two_programs_named_are_a_rewrite_one_alone_is_not():
    assert rewrite_mark({"SWCREATE": "N.I.N.A. 3.1", "SWMODIFY": "Elab 1.9"}) == "rewritten"
    assert rewrite_mark({"SWCREATE": "N.I.N.A. 3.1", "SWMODIFY": "NINA"}) is None
    assert rewrite_mark({"SWMODIFY": "Elab 1.9"}) is None
