"""The camera's bias for the sky brightness, one per offset the files wrote (ADR 0021, ADR 0022):
listed and declared through the API, carried by the answers' backup."""

from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.api.backup import is_user_write
from astrolog.db.connect import connect, create_database
from astrolog.pipeline.sqm_measure import declare_bias, sqm_root
from astrolog.spine import backup
from conftest import LATER
from test_pipeline_sqm_measure import _CARDS, _row, _shot

CAMERA = "ZWO ASI2600MM Pro"
# The camera card's bias: the one route that declares it (#141).
ROUTE = "/api/v1/gear/instruments/1/biases"


def _client(db_path):
    return TestClient(create_app(db_path), base_url="http://localhost")


def test_the_bias_by_the_files_spelling_has_no_route_any_more(client_vuoto):
    """#141: il bias si dichiara solo sulla camera della pagina, per tutte le sue grafie."""
    assert "/api/v1/gear/camera-biases" not in client_vuoto.get("/openapi.json").json()["paths"]


def test_a_bias_waits_while_the_worker_runs(client_vuoto, monkeypatch):
    monkeypatch.setattr(client_vuoto.app.state.board, "is_running", lambda: True)
    answer = client_vuoto.put(ROUTE, json={"offset": 50, "bias_adu": 500.0})
    assert (answer.status_code, answer.json()["detail"]) == (409, {"code": "worker_busy"})


def test_a_bias_must_be_above_zero(client_vuoto):
    answer = client_vuoto.put(ROUTE, json={"offset": 50, "bias_adu": 0})
    assert answer.status_code == 422


def test_declaring_a_bias_is_a_write_of_the_user():
    assert is_user_write("PUT", ROUTE)


def test_the_backup_carries_the_bias_and_a_new_database_gets_it_back(conn, tmp_path):
    declare_bias(conn, CAMERA, None, 500.0, LATER)
    data = backup.collect(conn, this_machine=False)
    assert data["camera_biases"] == [{"camera": CAMERA, "offset": None, "bias_adu": 500.0}]
    assert backup.has_answers({"camera_biases": data["camera_biases"]})

    create_database(tmp_path / "nuovo.db")
    other = connect(tmp_path / "nuovo.db")
    backup.restore(other, data)
    backup.restore(other, data)  # twice: one row per camera and offset
    rows = other.execute("SELECT camera, offset, bias_adu FROM pipeline_camera_bias").fetchall()
    assert [tuple(r) for r in rows] == [(CAMERA, None, 500.0)]


def test_an_imported_bias_rewrites_the_sky_brightness_as_declaring_it_does(db_path, conn, tmp_path):
    root = _shot(conn, tmp_path, *_CARDS, "FILTER  = 'L'")
    sqm_root(conn, root, LATER, tmp_path / "astap")
    conn.commit()
    before = _row(conn)
    create_database(tmp_path / "altro.db")
    other = connect(tmp_path / "altro.db")
    declare_bias(other, CAMERA, 50, 500.0, LATER)
    exported = backup.collect(other, this_machine=False)
    with _client(db_path) as c:
        answer = c.post("/api/v1/backup/import", json=exported)
        assert answer.status_code == 200, answer.text
    row = _row(connect(db_path))
    assert row is not None and before is not None
    assert row["bias_adu"] == 500.0 and row["sqm"] != before["sqm"]


def test_a_restored_bias_rewrites_the_sky_brightness_too(db_path, conn, tmp_path):
    root = _shot(conn, tmp_path, *_CARDS, "FILTER  = 'L'")
    sqm_root(conn, root, LATER, tmp_path / "astap")
    conn.commit()
    before = _row(conn)
    create_database(tmp_path / "altro.db")
    other = connect(tmp_path / "altro.db")
    declare_bias(other, CAMERA, 50, 500.0, LATER)
    backup.path_for(db_path).write_text(
        backup.json_text(backup.collect(other, this_machine=True)), encoding="utf-8"
    )
    with _client(db_path) as c:
        # the shot's root is a folder, an answer (step 40.3): the offer of a new database, by hand
        c.app.state.backup_offer = True
        answer = c.post("/api/v1/backup/restore")
        assert answer.status_code == 200, answer.text
    row = _row(connect(db_path))
    assert row is not None and before is not None
    assert row["bias_adu"] == 500.0 and row["sqm"] != before["sqm"]
