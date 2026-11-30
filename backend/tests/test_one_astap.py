"""Un solo ASTAP (passo 40.5): il cielo e' della pipeline (`pipeline_solutions`), gli stadi vecchi
lo leggono da `frame_sky` e ne seguono l'arrivo; la scansione mostra il solve di sottofondo."""

import threading

from astrolog.pipeline import solve as pipeline_solve
from astrolog.spine import stages, typeless, typeless_answer
from astrolog.spine.chain import ORDER, after_the_sky
from astrolog.spine.declarations import TypeAnswer
from astrolog.spine.normalize import normalize_frames
from astrolog.spine.stages import StageName
from conftest import add_folder, db, frame_by_file, one, sky_solved, sky_tried, write_light
from porta import Upto, fill


def _status(conn, frame_id, stage):
    return one(
        conn,
        "SELECT status FROM frame_stages WHERE frame_id = ? AND stage = ?",
        (frame_id, stage),
    )


def _normalized(conn, tmp_path, name="a.fits", **header):
    write_light(tmp_path / "lib" / name, **header)
    fill(conn, add_folder(conn, tmp_path / "lib"), Upto.NORMALIZED)
    return frame_by_file(conn, name)["id"]


def test_the_worker_never_launches_astap():
    assert StageName.SOLVE not in ORDER
    assert StageName.SOLVE not in stages.STAGES


def test_identify_waits_until_the_pipeline_tried_the_sky(conn, tmp_path):
    frame_id = _normalized(conn, tmp_path)
    assert frame_id not in stages.ready(conn, StageName.IDENTIFY)
    assert stages.count_pending(conn, StageName.SOLVE) == 1
    sky_solved(conn, frame_id)
    assert stages.count_pending(conn, StageName.SOLVE) == 0


def test_a_timeout_frees_identify_on_the_header_name(conn, tmp_path):
    frame_id = _normalized(conn, tmp_path)
    sky_tried(conn, frame_id, "timeout")
    assert frame_id in stages.ready(conn, StageName.IDENTIFY)


def test_a_solution_arriving_sends_the_frame_back_to_the_stages(conn, tmp_path):
    frame_id = _normalized(conn, tmp_path)
    sky_tried(conn, frame_id, "timeout")
    for stage in (StageName.IDENTIFY, StageName.GROUP):
        stages.set_status(conn, frame_id, stage, stages.StageStatus.DONE)
    conn.execute(  # the pipeline's retry, solved: its UPSERT updates the outcome
        "UPDATE pipeline_solutions SET outcome = 'solved', ra_deg = 10, dec_deg = 41,"
        " scale_arcsec_px = 1.0 WHERE frame_id = ?",
        (frame_id,),
    )
    for stage in (StageName.NORMALIZE, StageName.IDENTIFY, StageName.GROUP):
        assert _status(conn, frame_id, stage) == "pending"


def test_after_the_sky_runs_the_stages_it_sent_back(conn, tmp_path):
    frame_id = _normalized(conn, tmp_path)
    sky_solved(conn, frame_id)
    after_the_sky(conn, threading.Event())
    for stage in (StageName.NORMALIZE, StageName.IDENTIFY, StageName.GROUP):
        assert _status(conn, frame_id, stage) != "pending"


def test_a_stop_ends_what_follows_the_sky(conn, tmp_path):
    frame_id = _normalized(conn, tmp_path)
    sky_solved(conn, frame_id)
    stop = threading.Event()
    stop.set()
    after_the_sky(conn, stop)
    assert _status(conn, frame_id, StageName.IDENTIFY) == "pending"


def _typeless(conn, tmp_path, **header):
    path = tmp_path / "lib" / "senza" / "x.fits"
    write_light(path, IMAGETYP=None, **header)
    fill(conn, add_folder(conn, tmp_path / "lib"), Upto.NORMALIZED)
    return frame_by_file(conn, "x.fits")["id"], str(path.parent).replace("\\", "/")


def _answer(conn, folder, answer):
    conn.execute(
        "INSERT INTO declarations (entity_type, entity_key, field, value, created_at)"
        " VALUES ('folder', ?, 'image_type', ?, 'ora')"
        " ON CONFLICT DO UPDATE SET value = excluded.value",
        (folder, answer),
    )


def test_a_calibration_answer_hides_the_sky_and_a_light_answer_shows_it_again(conn, tmp_path):
    frame_id, folder = _typeless(conn, tmp_path)
    sky_solved(conn, frame_id)
    seen = "SELECT COUNT(*) FROM frame_sky WHERE frame_id = ?"
    assert one(conn, seen, (frame_id,)) == 1
    _answer(conn, folder, TypeAnswer.CALIBRATION)
    assert one(conn, seen, (frame_id,)) == 0
    _answer(conn, folder, TypeAnswer.LIGHT)
    assert one(conn, seen, (frame_id,)) == 1
    assert one(conn, "SELECT COUNT(*) FROM pipeline_solutions") == 1  # nothing deleted


def test_a_frame_answered_calibration_lends_no_pointing(conn, tmp_path):
    frame_id, folder = _typeless(conn, tmp_path)
    sky_solved(conn, frame_id)
    conn.execute(
        "UPDATE pipeline_solutions SET file_id = (SELECT card_file_id FROM pipeline_frames"
        " WHERE id = ?) WHERE frame_id = ?",
        (frame_id, frame_id),
    )
    sister = {"object_name": "M 31"}
    assert conn.execute(pipeline_solve.SISTER_POINTING, sister).fetchone() is not None
    _answer(conn, folder, TypeAnswer.CALIBRATION)
    assert conn.execute(pipeline_solve.SISTER_POINTING, sister).fetchone() is None


def _untried(conn):
    """`populate` tries every sky (`porta.fill`): the newest frame goes back to be tried."""
    conn.execute("DELETE FROM pipeline_solutions WHERE frame_id = (SELECT MAX(id) FROM frames)")
    conn.commit()


def test_the_status_shows_the_solve_behind_as_a_phase(client, monkeypatch):
    since = "2026-11-28T20:00:00Z"
    monkeypatch.setattr(client.app.state.behind, "solving_since", lambda: since)
    conn = db(client)
    _untried(conn)
    first = one(conn, "SELECT MIN(id) FROM frames")
    sky_solved(conn, first)
    conn.execute("UPDATE pipeline_solutions SET tried_at = ? WHERE frame_id = ?", (since, first))
    left = stages.count_pending(conn, StageName.SOLVE)
    body = client.get("/api/v1/pipeline/status").json()
    assert body["action"] == "stop"
    assert body["worker"]["state"] == "running"
    assert body["worker"]["stage"] == "solve"
    assert body["worker"]["stages"][0] | {"tally": {}} == {
        "name": "solve", "state": "running", "current": 1, "total": 1 + left,
        "tally": {}, "pct": round(100 / (1 + left)), "reason": None,
    }  # fmt: skip
    assert body["pending"]["solve"] == left


def test_without_a_round_behind_the_status_is_the_worker_s(client):
    body = client.get("/api/v1/pipeline/status").json()
    assert body["worker"]["stage"] != "solve"


def test_resume_sends_the_folders_with_frames_to_solve_behind(client, monkeypatch):
    kicked = []
    monkeypatch.setattr(client.app.state.behind, "kick", kicked.extend)
    _untried(db(client))
    assert stages.count_pending(db(client), StageName.SOLVE) > 0
    client.post("/api/v1/pipeline/run")
    assert kicked == [one(db(client), "SELECT id FROM pipeline_roots WHERE retired_at IS NULL")]


def test_a_light_answer_after_calibration_moves_the_rig_to_the_measured_focal(conn, tmp_path):
    frame_id, folder = _typeless(
        conn, tmp_path, INSTRUME="ZWO ASI2600MM Pro", TELESCOP="Esprit 100", FOCALLEN=700,
        XPIXSZ=3.76,
    )  # fmt: skip
    _answer(conn, folder, TypeAnswer.CALIBRATION)
    sky_solved(conn, frame_id, scale=206.265 * 3.76 / 560, focal=560)
    after_the_sky(conn, threading.Event())
    row = typeless.row_of(conn, folder)
    _answer(conn, folder, TypeAnswer.LIGHT)
    typeless_answer.apply_answer(conn, {**row, "answer": TypeAnswer.LIGHT})
    after_the_sky(conn, threading.Event())
    rig = "SELECT r.focal_mm FROM frames f JOIN rigs r ON r.id = f.rig_id WHERE f.id = ?"
    assert one(conn, rig, (frame_id,)) == 560


def test_a_second_round_of_normalize_counts_each_frame_once(conn, tmp_path):
    """Off its rig (a merge), without XPIXSZ: the first round reads FOCALLEN, the rig's camera
    pixel then measures 560, and the second round moves it there."""
    frame_id = _normalized(
        conn, tmp_path, INSTRUME="ZWO ASI2600MM Pro", TELESCOP="Esprit 100", FOCALLEN=700,
        XBINNING=1,
    )  # fmt: skip
    conn.execute("UPDATE instruments SET pixel_size_um = 3.76 WHERE kind = 'camera'")
    sky_solved(conn, frame_id, scale=206.265 * 3.76 / 560)
    conn.execute("UPDATE frames SET rig_id = NULL WHERE id = ?", (frame_id,))
    events = list(normalize_frames(conn))
    rig = "SELECT r.focal_mm FROM frames f JOIN rigs r ON r.id = f.rig_id WHERE f.id = ?"
    assert one(conn, rig, (frame_id,)) == 560
    assert all(e["current"] <= e["total"] for e in events[:-1])
    assert events[-1]["normalized"] == 1


def test_a_frame_only_in_a_removed_folder_is_not_left_to_solve(conn, tmp_path):
    frame_id = _normalized(conn, tmp_path)
    conn.execute("UPDATE pipeline_roots SET retired_at = 'ora'")
    assert stages.count_pending(conn, StageName.SOLVE) == 0
    assert frame_id in stages.ready(conn, StageName.IDENTIFY)
