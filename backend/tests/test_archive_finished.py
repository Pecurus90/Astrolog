"""Quali setup di una riga dell'Archivio sono progetti finiti (archivio.md, tavola v83).

Lo scrive chi scrive i frame dei progetti (`project_frames.write`), una riga per riga
dell'Archivio e setup: finita solo se ogni suo frame sta in un progetto chiuso o in un paio
segnato «Finito» alla prima lettura. La data: il giorno del «Segna come finito», o il mese
dell'ultima notte ripresa prima della risposta.
"""

import pytest

from astrolog.clock import now_iso
from astrolog.db import derived_fresh
from astrolog.spine import archive_criteria, archive_finished, gear_usage, project_write
from conftest import folder_read, insert_frame, rows, sky_solved
from group_bench import attrezzo, prepara

CHIAVE = "Askar 103Apo|ASI2600MM|560.0"
M31 = (10.6847, 41.2690)
PRIMA, DOPO = "2026-10-01T10:00:00Z", "2026-11-20T10:00:00Z"
RISPOSTA = "2026-10-05T10:00:00Z"

_n = iter(range(10_000))


@pytest.fixture
def banco(conn):
    prepara(conn)
    o = attrezzo(conn, "optics", "Askar 103Apo")
    c = attrezzo(conn, "camera", "ASI2600MM")
    rig = conn.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
        " VALUES(?, ?, 560.0, 1, ?)",
        (o, c, now_iso()),
    ).lastrowid
    folder_read(conn, "2026-10-01T12:00:00Z")
    return conn, rig


def _frame(conn, rig, *, oggetto=1, notte="2026-09-20", letto=PRIMA, **altro):
    f = insert_frame(
        conn, f"af-{next(_n)}", object_id=oggetto, rig_id=rig, exposure_s=300.0,
        local_night=notte, created_at=letto, **altro,
    )  # fmt: skip
    sky_solved(conn, f, *M31, width=1.6, height=1.07)
    return f


def _progetto(conn, slug="m-31", finito=None):
    return conn.execute(
        "INSERT INTO projects (catalog_slug, rig_key, finished_at, created_at)"
        " VALUES (?, ?, ?, 'ora')",
        (slug, CHIAVE, finito),
    ).lastrowid


def _finiti(conn):
    return {
        (r["row_key"], r["rig_id"]): (
            r["finished_on"], r["month_only"], r["project_id"], r["production_done"],
        )
        for r in rows(conn, "SELECT * FROM archive_finished")
    }  # fmt: skip


def test_a_finished_project_finishes_its_row_and_setup_on_its_day(banco):
    conn, rig = banco
    pid = _progetto(conn, finito="2026-02-12T21:30:00Z")
    _frame(conn, rig)

    gear_usage.write(conn)

    assert _finiti(conn) == {("o:1", rig): ("2026-02-12", 0, pid, 1)}


def test_a_frame_outside_a_finished_projects_framing_is_finished_with_it(banco):
    """Il paio e' del progetto chiuso: fuori dall'inquadratura non e' in corso (Marco 8/12)."""
    conn, rig = banco
    pid = _progetto(conn, finito="2026-02-12T21:30:00Z")
    conn.execute(
        "UPDATE projects SET ra_deg = ?, dec_deg = ?, rotation_deg = 0, cols = 1, rows = 1,"
        " overlap_pct = 10",
        M31,
    )
    _frame(conn, rig)
    fuori = insert_frame(
        conn, f"af-{next(_n)}", object_id=1, rig_id=rig, exposure_s=300.0,
        local_night="2026-09-21", created_at=PRIMA,
    )  # fmt: skip
    sky_solved(conn, fuori, 13.5, M31[1], width=1.6, height=1.07)

    gear_usage.write(conn)

    assert _finiti(conn) == {("o:1", rig): ("2026-02-12", 0, pid, 1)}


def test_an_open_project_is_not_in_the_archive_so_has_no_row(banco):
    conn, rig = banco
    _progetto(conn)
    _frame(conn, rig)

    gear_usage.write(conn)

    assert _finiti(conn) == {}


def test_a_pair_answered_finished_gives_the_month_of_its_last_night_before_the_answer(banco):
    """I frame ripresi dopo la risposta non spostano la data (riga sempre finita: chi non e' in
    corso e' finito, Marco 8/12)."""
    conn, rig = banco
    _frame(conn, rig, notte="2026-06-02")
    _frame(conn, rig, notte="2026-06-20")
    gear_usage.write(conn)
    conn.execute("UPDATE project_offers SET asked = 1")
    project_write.answer(conn, "m-31", CHIAVE, finished=True)
    conn.execute("UPDATE project_offer_answers SET answered_at = ?", (RISPOSTA,))
    _frame(conn, rig, notte="2026-11-19", letto=DOPO)

    gear_usage.write(conn)

    assert _finiti(conn) == {("o:1", rig): ("2026-06-20", 1, None, 1)}


def test_all_finished_answers_every_pair_still_asked_as_finished(banco):
    """Nightly 48778550796: «Tutti finiti» era provato solo dalla rotta."""
    conn, rig = banco
    _frame(conn, rig)
    gear_usage.write(conn)
    conn.execute("UPDATE project_offers SET asked = 1")
    assert project_write.all_finished(conn) == 1
    gear_usage.write(conn)
    assert _finiti(conn)[("o:1", rig)][-1] == 1


def test_the_row_label_takes_the_latest_finished_production():
    prima = {"on": "2026-03-01", "month_only": False}
    dopo = {"on": "2026-05-01", "month_only": True}
    produzioni = [{"finished": prima}, {"finished": None}, {"finished": dopo}]
    assert archive_finished.of_row(produzioni) == {**dopo, "productions": 3, "finished": 2}


def test_a_pair_not_answered_is_not_finished(banco):
    conn, rig = banco
    _frame(conn, rig)

    gear_usage.write(conn)

    assert _finiti(conn) == {("o:1", rig): (None, None, None, 0)}


def test_a_mosaic_with_one_panel_still_open_is_not_finished(banco):
    """La riga del mosaico tiene anche i frame dei progetti aperti (counts.ALONE)."""
    conn, rig = banco
    _progetto(conn, "m-31", finito="2026-02-12T21:30:00Z")
    _progetto(conn, "m-45")
    _frame(conn, rig, oggetto=1, mosaic_key="mk")
    _frame(conn, rig, oggetto=2, mosaic_key="mk")

    gear_usage.write(conn)

    assert _finiti(conn) == {("m:mk", rig): (None, None, None, 0)}


def test_a_frame_set_aside_is_out_of_the_archive_and_of_the_answer(banco):
    conn, rig = banco
    _progetto(conn, finito="2026-02-12T21:30:00Z")
    _frame(conn, rig)
    _frame(conn, 2, set_aside="deleted")  # un altro setup, scartato: nessuna riga

    gear_usage.write(conn)

    assert list(_finiti(conn)) == [("o:1", rig)]


def test_a_finito_marks_the_archive_to_be_counted_again(banco):
    """Il filtro «Progetto» conta da qui: senza segno resterebbe il conteggio vecchio."""
    conn, rig = banco
    _frame(conn, rig)
    gear_usage.write(conn)
    conn.execute("UPDATE project_offers SET asked = 1")
    archive_criteria.write(conn)
    assert derived_fresh.is_fresh(conn)

    project_write.answer_all(conn, [("m-31", CHIAVE, True)])

    assert not derived_fresh.is_fresh(conn)
