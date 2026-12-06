"""Le rotte dei Progetti (planner.md, "La pagina Progetti"): un progetto per oggetto e setup,
risposte pronte per lo schermo, ogni gesto riscrive subito frame, ore e misure del progetto."""

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.clock import now_iso
from astrolog.db.connect import connect
from astrolog.spine import gear_usage
from conftest import insert_frame, sky_solved
from group_bench import attrezzo, filtro, prepara

M31 = (10.6847, 41.2690)
URL = "/api/v1/projects"


@pytest.fixture
def banco(db_path_col_catalogo):
    """Catalogo vero, M 31 in casa, un setup e tre frame Ha da 300 s risolti sul centro."""
    c = connect(db_path_col_catalogo)
    prepara(c)
    o = attrezzo(c, "optics", "Askar 103Apo")
    k = attrezzo(c, "camera", "ASI2600MM")
    rig = c.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
        " VALUES(?, ?, 560.0, 1, ?)",
        (o, k, now_iso()),
    ).lastrowid
    ha = filtro(c, "Ha", "HA")
    for n in range(3):
        f = insert_frame(
            c, f"p{n}", object_id=1, rig_id=rig, filter_id=ha, exposure_s=300.0,
            local_night="2026-10-12",
        )  # fmt: skip
        sky_solved(c, f, *M31, width=1.6, height=1.07)
    gear_usage.write(c)
    c.commit()
    with TestClient(create_app(db_path_col_catalogo), base_url="http://localhost") as client:
        yield client, rig
    c.close()


def _crea(client, rig, **altro):
    body = {"catalog_slug": "m-31", "rig_id": rig, **altro}
    return client.post(URL, json=body)


def test_a_new_project_counts_the_frames_already_shot(banco):
    client, rig = banco
    r = _crea(client, rig, goals=[{"filter": "Ha", "goal_s": 3600}])
    assert r.status_code == 201
    p = r.json()
    assert (p["object_name"], p["done_s"], p["goal_s"], p["missing_s"]) == ("M 31", 900, 3600, 2700)
    assert p["last_night"] == "2026-10-12"
    assert p["rig_title"]
    ha = p["filters"][0]
    assert (ha["filter_name"], ha["frames"], ha["goal_s"]) == ("Ha", 3, 3600)


def test_one_project_per_object_and_rig(banco):
    client, rig = banco
    primo = _crea(client, rig).json()["id"]
    r = _crea(client, rig)
    assert r.status_code == 409
    assert r.json()["detail"] == {"code": "project_exists", "project_id": primo}


@pytest.mark.parametrize(
    ("slug", "codice", "stato"),
    [
        ("non-esiste", "object_not_found", 404),
        ("body:moon", "moving_object", 422),
        ("minor:12P", "moving_object", 422),
    ],
)
def test_an_object_that_cannot_be_a_project_is_refused(banco, slug, codice, stato):
    client, rig = banco
    r = client.post(URL, json={"catalog_slug": slug, "rig_id": rig})
    assert (r.status_code, r.json()["detail"]["code"]) == (stato, codice)


def test_an_unknown_rig_is_refused(banco):
    client, _ = banco
    r = _crea(client, 9999)
    assert (r.status_code, r.json()["detail"]["code"]) == (404, "rig_not_found")


def test_a_framing_that_drops_hours_asks_first(banco):
    """L'inquadratura spostata lontano: le ore gia' fatte non conterebbero piu' (planner.md)."""
    client, rig = banco
    p = _crea(client, rig).json()["id"]
    lontano = {"ra_deg": 40.0, "dec_deg": 10.0, "rotation_deg": 0}
    r = client.patch(f"{URL}/{p}", json={"framing": lontano})
    assert r.status_code == 409
    assert r.json()["detail"] == {"code": "hours_would_drop", "lost_s": 900}
    assert client.get(f"{URL}/{p}").json()["done_s"] == 900  # niente e' cambiato
    r = client.patch(f"{URL}/{p}", json={"framing": lontano, "confirm": True})
    assert (r.status_code, r.json()["done_s"]) == (200, 0)


def test_a_rig_that_brings_more_hours_still_asks_for_the_ones_it_drops(banco, db_path_col_catalogo):
    """Il setup B porta 1200 s di M 31, ma i 900 s del setup A smettono di contare: si chiede."""
    client, rig = banco
    c = connect(db_path_col_catalogo)
    o = attrezzo(c, "optics", "RedCat 51")
    k = attrezzo(c, "camera", "ASI533MC")
    altro = c.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
        " VALUES(?, ?, 250.0, 1, ?)",
        (o, k, now_iso()),
    ).lastrowid
    ha = c.execute("SELECT id FROM filters WHERE name = 'Ha'").fetchone()[0]
    for n in range(4):
        f = insert_frame(
            c, f"b{n}", object_id=1, rig_id=altro, filter_id=ha, exposure_s=300.0,
            local_night="2026-10-13",
        )  # fmt: skip
        sky_solved(c, f, *M31, width=1.6, height=1.07)
    gear_usage.write(c)
    c.commit()
    c.close()
    p = _crea(client, rig).json()["id"]
    r = client.patch(f"{URL}/{p}", json={"rig_id": altro})
    assert r.status_code == 409
    assert r.json()["detail"] == {"code": "hours_would_drop", "lost_s": 900}
    r = client.patch(f"{URL}/{p}", json={"rig_id": altro, "confirm": True})
    assert (r.status_code, r.json()["done_s"]) == (200, 1200)


def test_goals_change_freely_and_a_higher_goal_reopens(banco):
    client, rig = banco
    p = _crea(client, rig, goals=[{"filter": "Ha", "goal_s": 600}]).json()["id"]
    finito = client.patch(f"{URL}/{p}", json={"finished": True}).json()
    assert finito["group"] == "finished"
    r = client.patch(f"{URL}/{p}", json={"goals": [{"filter": "Ha", "goal_s": 7200}]}).json()
    assert (r["finished_at"], r["goal_reached"]) == (None, False)


def test_a_finished_project_stays_finished_unless_the_goal_rises(banco):
    client, rig = banco
    p = _crea(client, rig, goals=[{"filter": "Ha", "goal_s": 7200}]).json()["id"]
    client.patch(f"{URL}/{p}", json={"finished": True})
    posa = {"filter": "Ha", "goal_s": 7200, "exposure_s": 120}
    r = client.patch(f"{URL}/{p}", json={"goals": [posa]}).json()
    assert r["group"] == "finished"
    r = client.patch(f"{URL}/{p}", json={"goals": [{"filter": "Ha", "goal_s": 3600}]}).json()
    assert r["group"] == "finished"


def test_a_deleted_project_leaves_its_frames(banco):
    client, rig = banco
    p = _crea(client, rig).json()["id"]
    assert client.delete(f"{URL}/{p}").json() == {"project_id": p, "deleted": True}
    assert client.get(f"{URL}/{p}").status_code == 404
    assert client.get(URL).json()["projects"] == []


def test_the_list_says_when_there_is_no_home_site(banco):
    client, rig = banco
    _crea(client, rig)
    lista = client.get(URL).json()
    assert lista["home_site"] is None
    assert lista["projects"][0]["group"] == "running"
    assert lista["projects"][0]["next_night"] is None


def test_the_card_lists_the_nights_of_the_project(banco, db_path_col_catalogo):
    """Una riga per notte, come Notti; senza la Luna della notte nessun tipo di ripresa."""
    client, rig = banco
    c = connect(db_path_col_catalogo)
    sito = c.execute(
        "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', 45, 11, 'Europe/Rome', 0, ?)",
        (now_iso(),),
    ).lastrowid
    notte = c.execute(
        "INSERT INTO nights (site_id, night_date, created_at) VALUES (?, '2026-10-12', ?)",
        (sito, now_iso()),
    ).lastrowid
    c.execute("UPDATE frames SET night_id = ?", (notte,))
    c.commit()
    c.close()
    p = _crea(client, rig).json()
    assert p["nights"] == [
        {"night_id": notte, "night_date": "2026-10-12", "site": "Casa", "integration_s": 900,
         "frames": 3, "shooting": None}
    ]  # fmt: skip
    assert p["measures"] is None  # nessun frame misurato
    assert p["months"] == []  # nessun sito di casa


def test_the_project_goes_into_the_backup(banco):
    """Un gesto dell'utente: la scrittura del file delle risposte lo segue (ADR 0017)."""
    from astrolog.api.backup import is_user_write

    assert is_user_write("POST", URL)
    assert is_user_write("PATCH", f"{URL}/3")
