"""«Cerca online» nella scheda di Da confermare (passo 41.5): solo sulla scheda di un nome che il
catalogo non ha e senza cielo; il nome esce al clic, la risposta resta scritta per la pagina."""

import urllib.error

import pytest
from fastapi.testclient import TestClient

import porta
from astrolog.api.app import create_app
from astrolog.catalog import sesame
from astrolog.db.connect import connect
from conftest import apply, db
from identify_bench import M31, posa
from sesame_bench import REAL_NOTHING, REAL_PGC_2557, REAL_UGC_12158, asks

URL = "/api/v1/review/objects/online"


@pytest.fixture
def client_libero(db_path_col_catalogo):
    """Due nomi che il catalogo non ha, senza cielo, e M 45 che il cielo smentisce."""
    conn = connect(db_path_col_catalogo)
    try:
        posa(conn, obj="UGC 12158", solve="failed", hash_="libero")
        posa(conn, obj="PGC 2557", solve="failed", hash_="altro")
        posa(conn, obj="M 45", cielo=M31, hash_="dubbio")  # il cielo dice altro
        porta.identify(conn)
        conn.commit()
    finally:
        conn.close()
    with TestClient(create_app(db_path_col_catalogo), base_url="http://localhost") as c:
        yield c


def _card(client, name):
    cards = client.get("/api/v1/review").json()["objects"]
    return next(c for c in cards if c["name"] == name)


def test_a_free_name_card_says_it_can_be_asked_online_and_nothing_yet(client_libero):
    card = _card(client_libero, "UGC 12158")
    assert card["online"] == {"can_ask": True, "answer": None}
    assert _card(client_libero, "M 45")["online"] == {"can_ask": False, "answer": None}


def test_asking_finds_it_and_the_card_shows_the_answer(client_libero, monkeypatch):
    monkeypatch.setattr(sesame, "_fetch", lambda url, timeout_s: REAL_UGC_12158)
    key = _card(client_libero, "UGC 12158")["key"]
    answer = client_libero.post(URL, json={"key": key})
    assert answer.status_code == 200
    expected = {
        "found": True,
        "name": "Z 452-45",
        "ra_deg": 340.54386908,
        "dec_deg": 19.99691312,
        "type_code": "GALAXY",
        "source": "simbad",
    }
    assert answer.json() == {"status": "found", "answer": expected}
    assert _card(client_libero, "UGC 12158")["online"] == {"can_ask": True, "answer": expected}


def test_a_name_landing_on_a_catalog_entry_is_proposed_as_that_entry(client_libero, monkeypatch):
    monkeypatch.setattr(sesame, "_fetch", lambda url, timeout_s: REAL_PGC_2557)
    key = _card(client_libero, "PGC 2557")["key"]
    assert client_libero.post(URL, json={"key": key}).json()["status"] == "found"
    card = _card(client_libero, "PGC 2557")
    assert card["candidates"][0] == {
        "slug": "m-31",
        "name": "M 31",
        "common_name": "Andromeda Galaxy",
        "in_frame": None,
        "source": "online",
    }
    # il pulsante resta, e ogni clic chiede di nuovo
    assert card["online"]["can_ask"] is True
    assert client_libero.post(URL, json={"key": key}).json()["status"] == "found"


def test_nobody_knows_it(client_libero, monkeypatch):
    monkeypatch.setattr(sesame, "_fetch", lambda url, timeout_s: REAL_NOTHING)
    key = _card(client_libero, "UGC 12158")["key"]
    assert client_libero.post(URL, json={"key": key}).json() == {
        "status": "not_found",
        "answer": {
            "found": False,
            "name": None,
            "ra_deg": None,
            "dec_deg": None,
            "type_code": None,
            "source": None,
        },
    }


def test_without_network_the_card_keeps_what_it_had(client_libero, monkeypatch):
    giu = asks(urllib.error.URLError("giu'"))
    monkeypatch.setattr(sesame, "_fetch", lambda url, timeout_s: giu(url))
    key = _card(client_libero, "UGC 12158")["key"]
    assert client_libero.post(URL, json={"key": key}).json() == {
        "status": "offline",
        "answer": None,
    }
    assert _card(client_libero, "UGC 12158")["online"]["answer"] is None


def test_a_card_that_is_not_a_free_name_is_refused(client_libero):
    key = _card(client_libero, "M 45")["key"]
    answer = client_libero.post(URL, json={"key": key})
    assert (answer.status_code, answer.json()["detail"]["code"]) == (409, "not_a_free_name")


def test_a_card_that_is_gone_is_not_found(client_libero):
    answer = client_libero.post(URL, json={"key": "object:nessuno"})
    assert (answer.status_code, answer.json()["detail"]["code"]) == (404, "not_found")


def _found(client, monkeypatch, name, xml):
    monkeypatch.setattr(sesame, "_fetch", lambda url, timeout_s: xml)
    key = _card(client, name)["key"]
    assert client.post(URL, json={"key": key}).status_code == 200
    return key


def test_using_the_coordinates_adds_the_object_and_the_card_is_answered(client_libero, monkeypatch):
    key = _found(client_libero, monkeypatch, "UGC 12158", REAL_UGC_12158)
    out = apply(client_libero, objects=[{"key": key, "online": True}])
    assert out["changed"] == 1
    conn = db(client_libero)
    try:
        added = conn.execute("SELECT key, name, oname, type_code FROM added_objects").fetchall()
        slug = conn.execute(
            "SELECT o.catalog_slug FROM objects o JOIN object_names n ON n.object_id = o.id"
            " WHERE n.name = 'UGC 12158'"
        ).fetchone()[0]
    finally:
        conn.close()
    assert [tuple(r) for r in added] == [("ugc 12158", "UGC 12158", "Z 452-45", "GALAXY")]
    assert slug == "added:ugc 12158"
    open_names = [c["name"] for c in client_libero.get("/api/v1/review").json()["objects"]]
    assert "UGC 12158" not in open_names


def test_using_coordinates_never_found_is_refused(client_libero, monkeypatch):
    key = _found(client_libero, monkeypatch, "UGC 12158", REAL_NOTHING)
    r = client_libero.post("/api/v1/review/apply", json={"objects": [{"key": key, "online": True}]})
    assert (r.status_code, r.json()["detail"]["code"]) == (409, "online_not_found")
    never = _card(client_libero, "PGC 2557")["key"]  # mai cercato
    r = client_libero.post(
        "/api/v1/review/apply", json={"objects": [{"key": never, "online": True}]}
    )
    assert (r.status_code, r.json()["detail"]["code"]) == (409, "online_not_found")


def test_a_catalog_entry_found_online_is_answered_by_its_slug_not_added(client_libero, monkeypatch):
    key = _found(client_libero, monkeypatch, "PGC 2557", REAL_PGC_2557)
    r = client_libero.post("/api/v1/review/apply", json={"objects": [{"key": key, "online": True}]})
    assert (r.status_code, r.json()["detail"]["code"]) == (409, "online_not_found")
    apply(client_libero, objects=[{"key": key, "slug": "m-31"}])
    conn = db(client_libero)
    try:
        assert conn.execute("SELECT COUNT(*) FROM added_objects").fetchone()[0] == 0
    finally:
        conn.close()


@pytest.mark.parametrize("other", [{"slug": "m-31"}, {"name": "X"}, {"not_an_object": True}])
def test_online_is_one_answer_among_the_others(client_libero, other):
    r = client_libero.post(
        "/api/v1/review/apply",
        json={"objects": [{"key": "object:x", "online": True, **other}]},
    )
    assert r.status_code == 422
