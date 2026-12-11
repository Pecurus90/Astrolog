"""The frame's preview on the Selezione page (ADR 0051): each row says ready, later or never and
why, from the rows written; the picture's route serves the file with its ETag."""

import pytest
from fastapi.testclient import TestClient

from astrolog import frame_previews
from astrolog.api.app import create_app
from astrolog.frame_previews import View
from astrolog.selection import rewrite
from test_selection_rewrite import _object, _rig, _Shots

CURVE = "[[0.01, 0.1]]"


def _hex(n: int) -> str:
    return f"{n:064x}"


def _previewed(conn, frame_id: int, outcome: str = "written") -> None:
    conn.execute(
        "UPDATE pipeline_frames SET fingerprint = ? WHERE id = ?", (_hex(frame_id), frame_id)
    )
    conn.execute(
        "INSERT INTO pipeline_previews (frame_id, version, outcome, curve, written_at)"
        " VALUES (?, ?, ?, ?, 'ora')",
        (frame_id, frame_previews.VERSION, outcome, CURVE if outcome == "written" else None),
    )


@pytest.fixture
def world(conn):
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    frames = shots.steady(rig, obj)
    for f in frames[:9]:
        _previewed(conn, f)
    _previewed(conn, frames[9], "fz_unsupported")
    rewrite.rewrite(conn)
    conn.commit()
    return frames


@pytest.fixture
def api(db_path):
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        yield client


def _rows(api) -> dict[int, dict]:
    (group,) = api.get("/api/v1/selection/groups").json()["groups"]
    body = api.get("/api/v1/selection/group", params={"key": group["key"]}).json()
    return {f["id"]: f["preview"] for f in body["frames"]}


def test_rewrite_gives_the_group_one_reference_and_its_curve(conn, world):
    rows = conn.execute("SELECT reference_id, curve FROM selection_references").fetchall()
    assert len(rows) == 9  # the frames with a picture
    assert {tuple(r) for r in rows} == {(world[0], CURVE)}  # all backgrounds equal: lowest id


def test_each_row_says_ready_later_or_never_and_why(api, conn, world):
    rows = _rows(api)
    assert rows[world[0]] == {"state": "ready", "reason": None, "same": "later"}
    assert rows[world[9]] == {"state": "none", "reason": "fz", "same": "none"}
    assert rows[world[10]] == {"state": "later", "reason": None, "same": "later"}
    conn.execute(
        "UPDATE pipeline_previews SET same_curve = ? WHERE frame_id = ?", (CURVE, world[0])
    )
    conn.commit()
    assert _rows(api)[world[0]]["same"] == "ready"


def test_an_old_version_is_later_not_ready(api, conn, world):
    conn.execute(
        "UPDATE pipeline_previews SET version = version - 1 WHERE frame_id = ?", (world[0],)
    )
    conn.commit()
    assert _rows(api)[world[0]]["state"] == "later"


def test_the_picture_is_served_with_its_etag_and_304(api, conn, world):
    folder = frame_previews.folder_here(conn)
    assert folder is not None
    assert frame_previews.write(folder, _hex(world[0]), View.OWN, b"RIFF-webp")
    url = f"/api/v1/selection/frames/{world[0]}/preview/own"
    got = api.get(url)
    assert got.status_code == 200
    assert got.headers["content-type"] == "image/webp"
    assert got.content == b"RIFF-webp"
    assert got.headers["x-content-type-options"] == "nosniff"
    again = api.get(url, headers={"If-None-Match": got.headers["etag"]})
    assert again.status_code == 304


def test_no_picture_is_a_404_with_its_code_and_a_strange_view_a_422(api, world):
    same = api.get(f"/api/v1/selection/frames/{world[0]}/preview/same")  # not on the curve yet
    assert (same.status_code, same.json()["detail"]) == (404, {"code": "no_preview"})
    fz = api.get(f"/api/v1/selection/frames/{world[9]}/preview/own")
    assert fz.status_code == 404
    assert api.get(f"/api/v1/selection/frames/{world[0]}/preview/..%2F..%2Fx").status_code in (
        404,
        422,
    )
    assert api.get(f"/api/v1/selection/frames/{world[0]}/preview/raw").status_code == 422


def test_pixels_it_cannot_read_are_not_supported_as_in_the_measures(api, conn, world):
    conn.execute(
        "UPDATE pipeline_previews SET outcome = 'not_supported' WHERE frame_id = ?", (world[9],)
    )
    conn.commit()
    assert _rows(api)[world[9]] == {"state": "none", "reason": "not_supported", "same": "none"}
