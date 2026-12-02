"""Le linguette e i conti della pagina della Selezione (selezione.md, passo 40.1 C4): l'ordine dei
filtri per banda, nome ed esposizione, la banda accanto, cosa distingue due linguette dello stesso
filtro, gli scarti per filtro, i non misurati, la cartella alla radice, la notte scelta."""

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.selection import gestures, rewrite
from conftest import add_folder, put_file
from test_selection_rewrite import _object, _rig, _Shots
from test_selection_view import N1, N2, _night

N3 = "2026-10-19"


@pytest.fixture
def api(db_path):
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        yield client


def _filter(conn, name, passband):
    conn.execute(
        "INSERT INTO filters (name, passband, created_at) VALUES (?, ?, 'ora')", (name, passband)
    )
    return conn.execute("SELECT MAX(id) FROM filters").fetchone()[0]


@pytest.fixture
def world(conn):
    """M31 in una notte: Lum 300 e 600 s, Ha 300 s, senza filtro, Ab di banda ignota; tre frame
    ciascuno, troppo pochi per una soglia relativa."""
    conn.execute(
        "INSERT INTO sites (name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', 45.5, 11.5, 'Europe/Rome', 1, 'ora')"
    )
    night = _night(conn, N1)
    shots, rig, obj = _Shots(conn), _rig(conn), _object(conn, "m31")
    lum, ha, ab = _filter(conn, "Lum", "L"), _filter(conn, "Ha", "HA"), _filter(conn, "Ab", "XYZ")
    made = {}
    for name, filter_id, seconds in [("lum300", lum, 300), ("ha", ha, 300), ("none", None, 300),
                                     ("ab", ab, 300), ("lum600", lum, 600)]:  # fmt: skip
        made[name] = [shots.shot(rig, obj) for _ in range(3)]
        for frame_id in made[name]:
            conn.execute(
                "UPDATE frames SET filter_id = ?, exposure_s = ?, night_id = ? WHERE id = ?",
                (filter_id, seconds, night, frame_id),
            )
    unmeasured = shots.shot(rig, obj, measured=False)
    conn.execute("UPDATE frames SET night_id = ? WHERE id = ?", (night, unmeasured))
    made["unmeasured"] = [unmeasured]
    rewrite.rewrite(conn)
    conn.commit()
    return made


def _view(api, *nights):
    return api.get("/api/v1/selection/view", params={"night": list(nights)}).json()


def test_tabs_by_band_then_name_then_the_longer_exposure(api, world):
    tabs = _view(api, N1)["tabs"]
    assert [(t["filter_name"], t["exposure_s"], t["passband"]) for t in tabs] == [
        ("Lum", 600.0, "L"), ("Lum", 300.0, "L"), ("Ha", 300.0, "HA"), (None, 300.0, None),
        ("Ab", 300.0, "XYZ"),
    ]  # fmt: skip


def test_the_summary_rows_say_the_band_and_what_tells_two_tabs_apart(api, world):
    (block,) = _view(api, N1)["blocks"]
    rows = {(r["filter_name"], r["exposure_s"]): r for r in block["rows"]}
    assert rows["Lum", 600.0]["passband"] == "L"
    assert rows["Lum", 600.0]["shows_exposure"] is True
    assert rows["Ha", 300.0]["shows_exposure"] is False


def test_discards_count_per_filter_and_the_unmeasured_stay(api, world, conn):
    for frame_id in world["lum300"][:2]:
        gestures.set_choice(conn, frame_id, gestures.Choice.DISCARD, "ora")
    conn.commit()
    body = _view(api, N1)
    assert [(f["filter_name"], f["frames"]) for f in body["discard"]["by_filter"]] == [("Lum", 2)]
    assert body["remain"]["not_measured"] == 1


def test_a_file_at_the_top_of_its_folder_and_a_frame_without_file(api, world, conn, tmp_path):
    root = tmp_path / "archivio"
    top, bare = world["ha"][0], world["ha"][1]
    put_file(conn, top, add_folder(conn, root), "L_00.fits")
    for frame_id in (top, bare):
        gestures.set_choice(conn, frame_id, gestures.Choice.DISCARD, "ora")
    conn.commit()
    folders = {
        (f["path"] or "").replace("\\", "/"): (f["to"] or "").replace("\\", "/")
        for f in _view(api, N1)["discard"]["folders"]
    }
    assert folders == {root.as_posix(): f"{root.as_posix()}/scartate", "": ""}


def test_no_night_before_the_first_light(api):
    assert _view(api)["chosen"] == []


def test_a_frame_without_exposure_adds_no_time(api, world, conn):
    conn.execute("UPDATE frames SET exposure_s = NULL WHERE id = ?", (world["unmeasured"][0],))
    rewrite.rewrite(conn)
    conn.commit()
    remain = _view(api, N1)["remain"]
    assert (remain["total_frames"], remain["total_s"]) == (16, 5400.0)


def test_the_last_night_is_chosen_and_the_chart_follows_the_nights_asked(api, world, conn):
    second, third = _night(conn, N2), _night(conn, N3)
    conn.execute("UPDATE frames SET night_id = ? WHERE id = ?", (second, world["ha"][0]))
    conn.execute("UPDATE frames SET night_id = ? WHERE id = ?", (third, world["ha"][1]))
    conn.commit()
    assert _view(api)["chosen"] == [N3]
    tab = next(t["key"] for t in _view(api, N1)["tabs"] if t["filter_name"] == "Ha")
    last = api.get("/api/v1/selection/frames", params={"tab": tab}).json()
    assert [f["id"] for f in last["frames"]] == [world["ha"][1]]
    first = api.get("/api/v1/selection/frames", params={"night": [N1], "tab": tab}).json()
    assert [f["id"] for f in first["frames"]] == [world["ha"][2]]
