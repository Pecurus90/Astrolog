"""La tendina dei setup di Da confermare non conta i frame a ogni apertura (#16, passo 40.7): li
tiene `rig_frames`, scritta dai trigger, e la guardia di `conftest` la confronta a fine test."""

from astrolog.api import review_page
from conftest import one


def _rig(conn, camera, focal):
    conn.execute(
        "INSERT INTO instruments (kind, name, created_at) VALUES ('camera', ?, 'ora')", (camera,)
    )
    camera_id = one(conn, "SELECT id FROM instruments WHERE name = ?", (camera,))
    conn.execute(
        "INSERT INTO rigs (camera_id, focal_mm, detected, created_at) VALUES (?, ?, 1, 'ora')",
        (camera_id, focal),
    )
    return one(conn, "SELECT MAX(id) FROM rigs")


def _frame(conn, n, rig_id):
    conn.execute(
        "INSERT INTO frames (frame_hash, image_type, created_at, rig_id)"
        " VALUES (?, 'light', 'ora', ?)",
        (f"h{n}", rig_id),
    )
    return one(conn, "SELECT MAX(id) FROM frames")


def _held(conn):
    return dict(conn.execute("SELECT rig_id, frames FROM rig_frames").fetchall())


def test_the_rig_dropdown_reads_the_count_the_triggers_keep(conn):
    a, b = _rig(conn, "ASI2600MM", 560.0), _rig(conn, "ATR2600M", 420.0)
    first = _frame(conn, 1, a)
    _frame(conn, 2, b)
    _frame(conn, 3, b)
    assert _held(conn) == {a: 1, b: 2}
    assert [c.id for c in review_page.rig_choices(conn)] == [b, a]
    conn.execute("UPDATE frames SET rig_id = ? WHERE id = ?", (b, first))
    assert _held(conn) == {a: 0, b: 3}
    assert [c.id for c in review_page.rig_choices(conn)] == [b]  # a setup with no frame left
    conn.execute("DELETE FROM frames WHERE rig_id = ?", (b,))
    assert _held(conn) == {a: 0, b: 0}
    conn.execute("DELETE FROM rigs WHERE id = ?", (a,))
    assert _held(conn) == {b: 0}


def test_a_rig_written_again_with_its_frames_keeps_their_count(conn):
    """Un setup che rinasce con lo stesso id mentre i frame lo puntano conta i suoi frame, non
    zero: oggi non succede (chiavi esterne accese), e la tabella non deve dipenderne."""
    a = _rig(conn, "ASI2600MM", 560.0)
    _frame(conn, 1, a)
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute("DELETE FROM rigs WHERE id = ?", (a,))
    conn.execute(
        "INSERT INTO rigs (id, focal_mm, detected, created_at) VALUES (?, 560.0, 1, 'ora')", (a,)
    )
    conn.execute("PRAGMA foreign_keys = ON")
    assert _held(conn) == {a: 1}
