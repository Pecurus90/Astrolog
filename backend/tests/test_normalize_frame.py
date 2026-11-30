"""Lo stadio `normalize` su un frame solo: la risposta della firma che nomina un filtro, l'ora del
passo, e un frame rifatto senza cambiare niente che non riapre gli stadi dopo di lui."""

import logging

from astrolog.spine import gear_create, normalize, signature, stages
from conftest import one, rows, run_normalize, scan, write_fits

CARD = {"IMAGETYP": "Light Frame", "OBJECT": "M 31", "EXPTIME": 300.0, "INSTRUME": "Mono"}
ADESSO = "2001-02-03T04:05:06.000Z"


def _due_pose(conn, cartella):
    for i in range(2):
        write_fits(cartella / f"{i}.fits", {**CARD, "DATE-OBS": f"2024-05-17T21:0{i}:00"})
    scan(conn, cartella)
    return [r["id"] for r in rows(conn, "SELECT id FROM frames ORDER BY id")]


def _rispondi(conn, ids, nome):
    chiave = signature.key_of(signature.parts_of(rows(conn, "SELECT * FROM frames")[0]))
    signature.declare(
        conn, chiave, signature.Answer(filter=signature.FilterAnswer.ONE_OF_YOURS, filter_name=nome)
    )
    stages.invalidate(conn, ids, "normalize")
    return run_normalize(conn)


def test_a_signature_naming_a_filter_puts_the_poses_on_it(conn, tmp_path):
    ids = _due_pose(conn, tmp_path)
    run_normalize(conn)
    filtro = gear_create.filter_declared(conn, "Ha 7nm", [{"band": "Ha"}], "ora")
    ricevuta = _rispondi(conn, ids, "Ha 7nm")
    assert ricevuta["to_review"] == 0 and ricevuta["errors"] == 0
    assert {r["filter_id"] for r in rows(conn, "SELECT filter_id FROM frames")} == {filtro}


def test_a_signature_naming_a_filter_that_is_gone_leaves_the_poses_to_review(
    conn, tmp_path, caplog
):
    ids = _due_pose(conn, tmp_path)
    run_normalize(conn)
    with caplog.at_level(logging.WARNING, logger=normalize.log.name):
        ricevuta = _rispondi(conn, ids, "Un filtro cancellato")
    assert ricevuta["to_review"] == 2 and ricevuta["errors"] == 0
    assert one(conn, "SELECT COUNT(*) FROM frames WHERE filter_id IS NOT NULL") == 0
    avvisi = [r for r in caplog.records if r.name == normalize.log.name]
    assert [r.getMessage() for r in avvisi] == ["normalize: la risposta dice un filtro sparito"] * 2
    assert [(r.filter, r.frame_id) for r in avvisi] == [("Un filtro cancellato", i) for i in ids]


def test_the_step_and_what_it_reopens_carry_the_stage_own_hour(conn, tmp_path, monkeypatch):
    monkeypatch.setattr(normalize, "now_iso", lambda: ADESSO)
    (frame_id, _) = _due_pose(conn, tmp_path)
    run_normalize(conn)
    ore = dict(
        conn.execute(
            "SELECT stage, updated_at FROM frame_stages WHERE frame_id = ?", (frame_id,)
        ).fetchall()
    )
    assert ore["normalize"] == ADESSO
    assert ore["identify"] == ADESSO  # riaperto: il frame ha preso filtro e setup


def test_a_pose_redone_without_changes_does_not_reopen_what_follows(conn, tmp_path):
    ids = _due_pose(conn, tmp_path)
    run_normalize(conn)
    for i in ids:
        stages.set_status(conn, i, "identify", "done")
    stages.set_status(conn, ids[0], "normalize", "pending")
    run_normalize(conn)
    assert one(conn, "SELECT COUNT(*) FROM frame_stages WHERE stage = 'identify'"
               " AND status = 'done'") == 2  # fmt: skip
