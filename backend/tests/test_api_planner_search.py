"""Le rotte di Trova del Planner: per nome sul catalogo vero, poi Sesame al gesto e l'oggetto
aggiunto con «Vola fin lì» (tavola v84 Planner:749-761)."""

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.catalog import sesame
from sesame_bench import REAL_NOTHING, REAL_PGC_2557, REAL_UGC_12158

SEARCH = "/api/v1/planner/search"
ONLINE = "/api/v1/planner/online"
ADDED = "/api/v1/planner/added"


@pytest.fixture
def client(db_path_col_catalogo):
    with TestClient(create_app(db_path_col_catalogo), base_url="http://localhost") as c:
        yield c


def test_the_whole_catalogue_is_searched_by_name(client):
    body = client.get(SEARCH, params={"q": "sh2 129", "limit": 7}).json()
    first = body["rows"][0]
    assert body["total"] == 1
    assert (first["name"], first["common_name"], first["match"]) == (
        "Sh2 129",
        "Flying Bat Nebula",
        "designation",
    )
    assert first["constellation"] == "Cep" and first["in_archive"] is False


def test_the_limit_is_kept_and_the_total_told(client):
    body = client.get(SEARCH, params={"q": "M 1", "limit": 7}).json()
    assert len(body["rows"]) == 7 and body["total"] > 7


def test_a_blank_query_finds_nothing(client):
    assert client.get(SEARCH, params={"q": " "}).json() == {"total": 0, "rows": []}


def test_a_name_too_long_is_refused(client):
    assert client.get(SEARCH, params={"q": "x" * 201}).status_code == 422


def test_online_found_then_flown_to_adds_it_once(client, monkeypatch):
    monkeypatch.setattr(sesame, "_fetch", lambda url, timeout_s: REAL_UGC_12158)
    asked = client.post(ONLINE, json={"name": "UGC 12158"}).json()
    assert asked["status"] == "found" and asked["key"] is None
    assert asked["answer"]["source"] == "simbad"
    added = client.post(ADDED, json={"name": "UGC 12158"})
    assert added.status_code == 200
    key = added.json()["key"]
    assert key.startswith("added:")
    row = client.get(SEARCH, params={"q": "UGC 12158"}).json()["rows"][0]
    assert row["key"] == key and row["primary"] is None


def test_online_landing_on_an_entry_answers_its_key(client, monkeypatch):
    monkeypatch.setattr(sesame, "_fetch", lambda url, timeout_s: REAL_PGC_2557)
    asked = client.post(ONLINE, json={"name": "PGC 2557"}).json()
    assert asked["status"] == "found" and asked["key"]
    assert client.post(ADDED, json={"name": "PGC 2557"}).status_code == 409


def test_online_not_found_and_not_added(client, monkeypatch):
    monkeypatch.setattr(sesame, "_fetch", lambda url, timeout_s: REAL_NOTHING)
    asked = client.post(ONLINE, json={"name": "Nessuno 1"}).json()
    assert asked == {"status": "not_found", "answer": None, "key": None}
    assert client.post(ADDED, json={"name": "Nessuno 1"}).status_code == 404


def test_never_asked_is_not_added(client):
    assert client.post(ADDED, json={"name": "UGC 12158"}).status_code == 404


def test_offline_says_so(client, offline):
    asked = client.post(ONLINE, json={"name": "UGC 12158"}).json()
    assert asked["status"] == "offline"
