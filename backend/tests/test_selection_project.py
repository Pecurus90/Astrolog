"""La Selezione da un progetto in corso (tavola Selezione dei frame v139, «Parti da: Un progetto in
corso»): i frame del progetto, tutte le sue notti; la rotta e i moduli chiamati direttamente."""

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from astrolog.api import selection as routes
from astrolog.api.app import create_app
from astrolog.selection import project, view
from test_selection_view import N1, N2, world  # noqa: F401 - the fixture of the page's world


def _project(conn, frame_ids, goal_s=None, slug="m31", finished=None):
    """Un progetto (M31 di norma), coi frame dati dentro e l'obiettivo senza filtro."""
    conn.execute(
        "INSERT INTO projects (catalog_slug, rig_key, finished_at, created_at)"
        " VALUES (?, 'r', ?, 'ora')",
        (slug, finished),
    )
    pid = conn.execute("SELECT MAX(id) FROM projects").fetchone()[0]
    conn.executemany(
        "INSERT INTO project_frames (frame_id, project_id, panel) VALUES (?, ?, 0)",
        [(f, pid) for f in frame_ids],
    )
    if goal_s is not None:
        conn.execute(
            "INSERT INTO project_goals (project_id, panel, filter_key, goal_s)"
            " VALUES (?, 0, '', ?)",
            (pid, goal_s),
        )
    if frame_ids:
        conn.execute(
            "INSERT INTO project_hours (project_id, panel, filter_key, frames, integration_s,"
            " untimed) VALUES (?, 0, '', ?, ?, 0)",
            (pid, len(frame_ids), 300.0 * len(frame_ids)),
        )
    conn.commit()
    return pid


def test_the_running_projects_are_the_dropdown_s_with_goals_and_frames(conn, world):  # noqa: F811
    pid = _project(conn, world["steady"][:3], goal_s=7200.0)
    _project(conn, world["other"], slug="m42", finished="2026-11-01")
    (only,) = project.running(conn)
    assert (only["id"], only["object_name"], only["frames"]) == (pid, "m31", 3)
    assert only["rig_title"] is None  # the bench's rig key is in no rig of Gear
    assert [(g["filter_name"], g["goal_s"]) for g in only["goals"]] == [(None, 7200.0)]


def test_the_progress_counts_the_kept_hours_against_the_goal(conn, world):  # noqa: F811
    pid = _project(conn, [*world["steady"], world["soft"]], goal_s=7200.0)
    body = view.view(conn, [], pid)
    p = body["project"]
    assert (p["id"], p["kept_s"], p["total_s"], p["not_kept"]) == (pid, 3300.0, 3600.0, 1)
    assert (p["goal_s"], p["done_pct"], p["goal_reached"]) == (7200.0, 46, False)
    (f,) = p["filters"]
    assert (f["filter_name"], f["kept_s"], f["goal_s"], f["done_pct"]) == (None, 3300.0, 7200.0, 46)
    assert [x["id"] for x in body["projects"]] == [pid]


def test_past_the_goal_the_project_is_reached_and_without_a_goal_no_percentage(conn, world):  # noqa: F811
    pid = _project(conn, world["steady"], goal_s=600.0)
    p = view.view(conn, [], pid)["project"]
    assert (p["done_pct"], p["goal_reached"]) == (550, True)
    bare = _project(conn, world["other"], slug="m42")
    q = view.view(conn, [], bare)["project"]
    assert (q["goal_s"], q["done_pct"], q["goal_reached"], q["filters"]) == (None, None, False, [])


def test_a_filter_without_kept_hours_is_at_zero_and_the_others_extra_does_not_cover_it(
    conn,
    world,  # noqa: F811
):
    """Senza filtro 600 s di obiettivo e 3300 tenuti, Ha 100 s e nessun frame: Ha a zero, e il
    progetto conta 600 su 700, non 3300 (come Progetti, #141)."""
    pid = _project(conn, world["steady"], goal_s=600.0)
    conn.execute(
        "INSERT INTO project_goals (project_id, panel, filter_key, goal_s) VALUES (?, 0, 'ha', ?)",
        (pid, 100.0),
    )
    conn.commit()
    p = view.view(conn, [], pid)["project"]
    ha = next(f for f in p["filters"] if f["goal_s"] == 100.0)
    assert (ha["kept_s"], ha["done_pct"]) == (0.0, 0)
    assert (p["kept_s"], p["goal_s"]) == (3300.0, 700.0)
    assert (p["done_pct"], p["goal_reached"]) == (86, False)


def test_the_chart_of_a_project_leaves_out_a_group_of_the_tab_without_its_frames(
    conn,
    world,  # noqa: F811
):
    """Il solo M31 sfocato di N2: la linguetta di N2 ha anche M42, che non e' del progetto."""
    pid = _project(conn, [world["soft"]])
    tab = view.view(conn, [], pid)["tabs"][0]["key"]
    found = view.chart(conn, [], tab, pid) or {}
    assert ([f["id"] for f in found["frames"]], len(found["groups"])) == ([world["soft"]], 1)


def test_from_the_nights_there_is_no_project_but_the_dropdown_s_list(conn, world):  # noqa: F811
    pid = _project(conn, world["steady"])
    body = view.view(conn, [N1])
    assert body["project"] is None
    assert [x["id"] for x in body["projects"]] == [pid]


@pytest.fixture
def api(db_path):
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        yield client


def test_frame_ids_are_the_project_s_and_none_for_a_missing_project(conn, world):  # noqa: F811
    pid = _project(conn, world["steady"][:3])
    assert project.frame_ids(conn, pid) == set(world["steady"][:3])
    assert project.frame_ids(conn, pid + 1) is None


def test_the_project_s_nights_are_those_of_its_frames(conn, world):  # noqa: F811
    pid = _project(conn, [*world["steady"][:2], world["soft"]])
    assert project.nights(conn, project.frame_ids(conn, pid) or set()) == [N1, N2]
    assert project.nights(conn, set()) == []


def test_the_view_of_a_project_takes_every_night_and_only_its_frames(conn, world):  # noqa: F811
    pid = _project(conn, [*world["steady"], world["soft"]])
    body = view.view(conn, [], pid)
    assert body["chosen"] == [N1, N2]
    assert body["remain"]["total_frames"] == 12
    assert [b["object_key"] for b in body["blocks"]] == []  # one exposure: no «per filtro e posa»
    assert [t["frames"] for t in body["tabs"]] == [12]


def test_the_view_of_a_missing_project_is_none(conn, world):  # noqa: F811
    assert view.view(conn, [], 999) is None
    assert view.chart(conn, [], "x", 999) is None


def test_the_chart_of_a_project_has_only_its_frames(conn, world):  # noqa: F811
    pid = _project(conn, world["steady"][:4])
    tab = view.view(conn, [], pid)["tabs"][0]["key"]
    found = view.chart(conn, [], tab, pid)
    assert {f["id"] for f in found["frames"]} == set(world["steady"][:4])


def test_project_blocks_keep_the_first_with_an_exposure_shown():
    plain = {"rows": [{"shows_exposure": False}]}
    shown = {"rows": [{"shows_exposure": False}, {"shows_exposure": True}]}
    assert project.blocks([plain, shown, shown]) == [shown]
    assert project.blocks([plain]) == []


def test_the_route_answers_a_project_and_404_without_it(api, conn, world):  # noqa: F811
    pid = _project(conn, world["steady"])
    body = api.get("/api/v1/selection/view", params={"project": pid}).json()
    assert body["projects"][0]["rig_title"] is None
    assert body["chosen"] == [N1]
    tab = body["tabs"][0]["key"]
    chart = api.get("/api/v1/selection/frames", params={"project": pid, "tab": tab}).json()
    assert len(chart["frames"]) == 11
    missing = api.get("/api/v1/selection/view", params={"project": pid + 5})
    assert (missing.status_code, missing.json()["detail"]["code"]) == (404, "project_not_found")
    gone = api.get("/api/v1/selection/frames", params={"project": pid + 5, "tab": tab})
    assert (gone.status_code, gone.json()["detail"]["code"]) == (404, "project_not_found")


def test_the_route_functions_called_directly(conn, world):  # noqa: F811
    pid = _project(conn, world["steady"][:2], goal_s=3600.0)
    out = routes.selection_view(night=[], project_id=pid, conn=conn)
    assert (out.project.id, out.project.kept_s, out.chosen) == (pid, 600.0, [N1])
    assert [p.id for p in out.projects] == [pid]
    chart = routes.selection_chart(tab=out.tabs[0].key, night=[], project_id=pid, conn=conn)
    assert len(chart.frames) == 2
    routes._no_project(conn, None)
    routes._no_project(conn, pid)
    for call in (
        lambda: routes._no_project(conn, pid + 1),
        lambda: routes.selection_view(night=[], project_id=pid + 1, conn=conn),
    ):
        with pytest.raises(HTTPException) as err:
            call()
        assert (err.value.status_code, err.value.detail) == (404, {"code": "project_not_found"})
