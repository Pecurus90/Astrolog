"""Conto dei frame per oggetto tenuto dai trigger (#16, passo 40.8): Da confermare legge e basta.
La guardia di conftest confronta la tabella col conto vero a fine di ogni test."""

import sqlite3

from astrolog.spine import frame_proofs, objects
from conftest import insert_frame, one


def _object(conn, name):
    conn.execute(
        "INSERT INTO objects (identity_method, identity_confidence, created_at)"
        " VALUES ('exact_name', 'low', 'ora')"
    )
    object_id = one(conn, "SELECT MAX(id) FROM objects")
    conn.execute(
        "INSERT INTO object_names (object_id, name, origin, is_primary) VALUES (?, ?, 'raw', 1)",
        (object_id, name),
    )
    return object_id


def _frame(
    conn: sqlite3.Connection,
    object_id: int | None,
    exposure: float | None = 300.0,
    copy: int | None = None,
) -> int:
    seen = one(conn, "SELECT COUNT(*) FROM frames")
    insert_frame(conn, f"h{seen}", object_id=object_id, exposure_s=exposure, copy_of=copy)
    return one(conn, "SELECT MAX(id) FROM frames")


def _counts(conn):
    return {
        r["primary_name"]: (r["frames"], r["integration_s"], r["untimed"])
        for r in objects.listing(conn)
    }


def test_the_listing_counts_originals_with_their_hours(conn):
    m31 = _object(conn, "M 31")
    first = _frame(conn, m31, 300.0)
    _frame(conn, m31, 120.5)
    _frame(conn, m31, None)
    _frame(conn, m31, 300.0, copy=first)  # una copia non conta
    _object(conn, "Vuoto")
    assert _counts(conn) == {"M 31": (3, 420.5, 1), "Vuoto": (0, 0.0, 0)}


def test_a_frame_that_moves_changes_object_and_hours(conn):
    m31, m45 = _object(conn, "M 31"), _object(conn, "M 45")
    frame = _frame(conn, m31, 300.0)
    conn.execute("UPDATE frames SET object_id = ? WHERE id = ?", (m45, frame))
    conn.execute("UPDATE frames SET exposure_s = 60.0 WHERE id = ?", (frame,))
    assert _counts(conn) == {"M 31": (0, 0.0, 0), "M 45": (1, 60.0, 0)}


def test_a_frame_that_becomes_a_copy_or_goes_counts_no_more(conn):
    m31 = _object(conn, "M 31")
    first, second, third = (_frame(conn, m31) for _ in range(3))
    conn.execute("UPDATE frames SET copy_of = ? WHERE id = ?", (first, second))
    conn.execute("DELETE FROM frames WHERE id = ?", (third,))
    assert _counts(conn) == {"M 31": (1, 300.0, 0)}
    conn.execute("UPDATE frames SET copy_of = NULL WHERE id = ?", (second,))
    assert _counts(conn) == {"M 31": (2, 600.0, 0)}


def test_a_frame_set_aside_counts_no_more_and_comes_back(conn):
    """Selezione, "Le ore": in «scartate» o eliminato esce dalle ore; Riporta lo rimette."""
    m31 = _object(conn, "M 31")
    first, second = (_frame(conn, m31) for _ in range(2))
    conn.execute("UPDATE frames SET set_aside = 'moved' WHERE id = ?", (first,))
    conn.execute("UPDATE frames SET set_aside = 'deleted' WHERE id = ?", (second,))
    assert _counts(conn) == {"M 31": (0, 0.0, 0)}
    assert frame_proofs.of_objects(conn) == frame_proofs.of(conn, "f.object_id")
    conn.execute("UPDATE frames SET set_aside = NULL WHERE id = ?", (first,))
    assert _counts(conn) == {"M 31": (1, 300.0, 0)}
    assert frame_proofs.of_objects(conn) == frame_proofs.of(conn, "f.object_id")


def test_one_family_of_triggers_keeps_frames_hours_and_proofs(conn):
    """Un fatto, una casa (#141): frame, ore e prove di un oggetto in `object_proofs` sola."""
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert "object_proofs" in tables
    assert "object_frames" not in tables


def _walks_frames(conn, sql):
    plan = " ".join(str(r[-1]) for r in conn.execute(f"EXPLAIN QUERY PLAN {sql}"))
    return "frames" in plan.replace("object_frames", "")


def test_the_listing_and_its_proofs_do_not_walk_the_frames(conn):
    """Una lettura non calcola: il piano delle due query non tocca `frames`."""
    _frame(conn, _object(conn, "M 31"))
    assert not _walks_frames(conn, objects._LIST)
    assert not _walks_frames(conn, frame_proofs._OF_OBJECTS)


def test_the_proofs_follow_night_rig_and_copy(conn):
    """Notti e setup per oggetto: quelle che i frame dicono, come la lettura di prima."""
    conn.execute("INSERT INTO rigs (focal_mm, detected, created_at) VALUES (500, 1, 'ora')")
    rig = one(conn, "SELECT MAX(id) FROM rigs")
    m31 = _object(conn, "M 31")
    a, b, c = (_frame(conn, m31) for _ in range(3))
    conn.execute("UPDATE frames SET local_night = '2024-05-17' WHERE id IN (?, ?)", (a, b))
    conn.execute("UPDATE frames SET rig_id = ? WHERE id = ?", (rig, a))
    conn.execute("UPDATE frames SET copy_of = ? WHERE id = ?", (a, c))
    assert frame_proofs.of_objects(conn) == frame_proofs.of(conn, "f.object_id")
    assert frame_proofs.of_objects(conn)[m31].nights == ["2024-05-17"]
    conn.execute("DELETE FROM frames WHERE id = ?", (b,))
    conn.execute("UPDATE frames SET local_night = '2024-05-18' WHERE id = ?", (a,))
    assert frame_proofs.of_objects(conn) == frame_proofs.of(conn, "f.object_id")
