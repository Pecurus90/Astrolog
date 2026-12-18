"""La rotta delle liste del Planner (planner.md, "Trova"; tavola v84 Planner:826-906): i Criteri
come parametri, le righe pronte per lo schermo."""

import json

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.catalog import load
from astrolog.clock import now_iso
from astrolog.db.connect import connect
from astrolog.site_of import home_tonight
from astrolog.spine import catalog_sky
from test_planner_list import VOCI

LIST = "/api/v1/planner/list"
# A fixed new-Moon night: on the real clock the Moon rule drops M42 on some nights.
ADESSO = "2026-12-09T15:00:00.000Z"


def _prepara(db_path, tmp_path, *, sito=True):
    file = tmp_path / "catalogo-prova-1.json"
    file.write_text(json.dumps({"version": "prova-1", "objects": VOCI}), encoding="utf-8")
    conn = connect(db_path)
    try:
        load.load_catalog(conn, file)
        if sito:
            conn.execute(
                "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
                " VALUES ('Casa', 45.0, 11.0, 'Europe/Rome', 1, ?)",
                (now_iso(),),
            )
            catalog_sky.follow(conn, home_tonight(conn))
        conn.execute(
            "INSERT INTO gear_numbers (subject, subject_id, numbers_json) VALUES ('rig', 1, ?),"
            " ('rig', 2, ?)",
            (
                json.dumps({"field": {"width": 3.5, "height": 2.5, "missing": None}}),
                json.dumps(
                    {"field": {"width": None, "height": None, "missing": {"kind": "camera"}}}
                ),
            ),
        )
        conn.commit()
    finally:
        conn.close()


@pytest.fixture
def client(db_path, tmp_path, monkeypatch):
    monkeypatch.setattr("astrolog.site_of.now_iso", lambda: ADESSO)
    _prepara(db_path, tmp_path)
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        yield c


def test_best_tonight_with_the_impostazioni(client):
    body = client.get(LIST, params={"duration_min": 30}).json()
    assert body["state"] == "ready" and body["total"] == len(body["rows"]) <= 12
    first = body["rows"][0]
    assert first["visible_min"] >= 30 and first["highest_at"] is not None
    assert body["archive_empty"] is True and 30 in body["altitudes"]


def test_limit_cuts_the_rows_not_the_total(client):
    body = client.get(LIST, params={"duration_min": 30, "limit": 2}).json()
    assert len(body["rows"]) == 2 and body["total"] > 2
    every = client.get(LIST, params={"duration_min": 30, "limit": body["total"]}).json()
    assert len(every["rows"]) == every["total"] == body["total"]


def test_criteria_as_repeated_parameters(client):
    params = [("kind", "nebulae"), ("catalogue", "ngc"), ("duration_min", "30")]
    keys = {r["key"] for r in client.get(LIST, params=params).json()["rows"]}
    assert keys <= {"m-42", "ngc-1499"} and keys


def test_fits_the_field_of_the_rig(client):
    """NGC 1499 (160′, senza angolo) non entra nel lato corto di 2,5°; nel mosaico 2 x 2 si'."""
    found = client.get(LIST, params={"rig": 1, "duration_min": 30}).json()["rows"]
    keys = {r["key"] for r in found}
    assert "m-42" in keys and "ngc-1499" not in keys
    mosaic = {"rig": 1, "cols": 2, "rows": 2, "duration_min": 30}
    larger = {r["key"] for r in client.get(LIST, params=mosaic).json()["rows"]}
    assert larger >= keys | {"ngc-1499"}


def test_a_rig_without_field_is_refused(client):
    answer = client.get(LIST, params={"rig": 2})
    assert answer.status_code == 409
    assert answer.json()["detail"] == {"code": "no_field", "rig_id": 2}


def test_bad_criteria_are_refused(client):
    for params in ({"duration_min": 10}, {"direction": "up"}, {"moon": "red"}, {"dec_min": 99}):
        assert client.get(LIST, params=params).status_code == 422


def test_projects_and_shots_lists(client):
    assert client.get(LIST, params={"which": "projects"}).json()["rows"] == []
    assert client.get(LIST, params={"which": "shots"}).json()["total"] == 0


def test_without_site(db_path, tmp_path):
    _prepara(db_path, tmp_path, sito=False)
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        body = c.get(LIST).json()
        card = c.get(OBJECT + "m-31").json()
    assert body["state"] == "no_site" and body["rows"] == [] and body["altitudes"] == []
    assert card["state"] == "no_site" and card["track"] == [] and card["row"]["name"] == "M 31"


OBJECT = "/api/v1/planner/object/"


def test_an_objects_card_is_ready_for_the_screen(client):
    """Scheda dell'oggetto (tavola v84 Planner:782-800, 1013-1065): la riga della lista e il
    cielo di stanotte e dell'anno; la stessa altezza e la stessa Luna della lista."""
    body = client.get(OBJECT + "m-42", params={"altitude_deg": 30, "moon": "none"}).json()
    assert body["state"] == "ready" and body["altitude_deg"] == 30
    assert body["row"]["name"] == "M 42" and body["size_minor_arcmin"] == 60.0
    assert len(body["months"]) == 12 and body["track"][0]["horizon_deg"] is None
    listed = client.get(LIST, params={"altitude_deg": 30, "moon": "none", "limit": 50}).json()
    same = [r for r in listed["rows"] if r["key"] == "m-42"]
    if same:
        assert same[0]["visible_min"] == body["row"]["visible_min"]
    assert body["window"] is None or len(body["window"]) == 2
    assert all(b in ("broad", "oiii", "narrow") for b in body["moon_near"])


def test_an_unknown_object_is_404_and_bad_choices_422(client):
    answer = client.get(OBJECT + "m-999")
    assert answer.status_code == 404 and answer.json()["detail"] == {"code": "not_found"}
    assert client.get(OBJECT + "m-31", params={"moon": "red"}).status_code == 422
