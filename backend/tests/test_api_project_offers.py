"""Le risposte alla domanda della prima lettura (planner.md, "Progetti dall'archivio", 44.1):
Da confermare › Progetti finiti, e le carte di Dashboard e Progetti (tavola v72).

«Finito» resta in Archivio; «In corso» crea subito il progetto con le ore fatte e l'inquadratura
dai frame, l'obiettivo da scrivere; «Tutti finiti» chiude la domanda; «Decido dopo» toglie le
carte e la conta, la domanda resta.
"""

import json

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.clock import now_iso
from astrolog.db.connect import connect
from astrolog.spine import archive_criteria, backup, gear_usage
from conftest import folder_read, insert_frame, sky_solved
from group_bench import attrezzo, filtro, prepara

M31 = (10.6847, 41.2690)
CHIAVE = "Askar 103Apo|ASI2600MM|560.0"


@pytest.fixture
def banco(db_path_col_catalogo):
    """Prima lettura chiusa: M 31 con un setup, tre Ha e un OIII risolti; M 45 con lo stesso."""
    c = connect(db_path_col_catalogo)
    prepara(c)
    o = attrezzo(c, "optics", "Askar 103Apo")
    k = attrezzo(c, "camera", "ASI2600MM")
    rig = c.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
        " VALUES(?, ?, 560.0, 1, ?)",
        (o, k, now_iso()),
    ).lastrowid
    folder_read(c)
    ha, oiii = filtro(c, "Ha", "HA"), filtro(c, "OIII", "OIII")
    for n, (f, notte) in enumerate([(ha, "2026-09-20"), (ha, "2026-09-21"), (ha, "2026-09-27"),
                                    (oiii, "2026-09-22")]):  # fmt: skip
        fid = insert_frame(
            c, f"a{n}", object_id=1, rig_id=rig, filter_id=f, exposure_s=300.0,
            local_night=notte, created_at="2026-10-01T10:00:00Z",
        )  # fmt: skip
        sky_solved(c, fid, *M31, width=1.6, height=1.07)
    insert_frame(
        c, "m45", object_id=2, rig_id=rig, filter_id=ha, exposure_s=60.0,
        local_night="2026-08-01", created_at="2026-10-01T10:00:00Z",
    )  # fmt: skip
    gear_usage.write(c)
    c.commit()
    with TestClient(create_app(db_path_col_catalogo), base_url="http://localhost") as client:
        yield client, c
    c.close()


def _risposte(client, *coppie):
    body = {"projects": [{"catalog_slug": s, "rig_key": CHIAVE, "answer": a} for s, a in coppie]}
    return client.post("/api/v1/review/apply", json=body)


def test_the_question_lists_each_object_and_rig_with_its_hours(banco):
    client, _ = banco
    r = client.get("/api/v1/review").json()
    m31, m45 = r["projects"]  # ultima notte piu' recente in cima
    assert (m31["object_name"], m31["done_s"], m31["frames"], m31["last_night"]) == (
        "M 31", 1200.0, 4, "2026-09-27",
    )  # fmt: skip
    assert m31["rig_title"]
    assert [(f["filter_name"], f["done_s"]) for f in m31["filters"]] == [
        ("Ha", 900.0), ("OIII", 300.0)
    ]  # fmt: skip
    assert m45["catalog_slug"] == "m-45"
    assert r["sections"][0] == {"key": "projects", "count": 1}  # una domanda sola (tavola 317)
    assert client.get("/api/v1/projects").json()["offers"] == {"asked": 2, "later": False}


def test_a_pair_read_after_the_first_reading_stays_out_of_the_question(banco):
    """La riga c'e' per il Planner (44.3), la domanda no: ne' carta, ne' conta, ne' risposta, ne'
    «Tutti finiti»."""
    client, c = banco
    c.execute(
        "INSERT INTO objects(id, catalog_slug, identity_method, identity_confidence, created_at)"
        " VALUES(3, 'm-42', 'coord_confirmed', 'certain', 'ora')"
    )
    insert_frame(
        c, "m42", object_id=3, rig_id=3, exposure_s=60.0, local_night="2026-11-02",
        created_at="2026-11-02T10:00:00Z",
    )  # fmt: skip
    gear_usage.write(c)
    c.commit()
    asked = "SELECT asked FROM project_offers WHERE catalog_slug = 'm-42'"
    assert [tuple(r) for r in c.execute(asked)] == [(0,)]

    assert [p["catalog_slug"] for p in client.get("/api/v1/review").json()["projects"]] == [
        "m-31", "m-45",
    ]  # fmt: skip
    assert client.get("/api/v1/projects").json()["offers"]["asked"] == 2
    _risposte(client, ("m-42", "finished"))
    client.post("/api/v1/projects/offers/finished")
    answered = "SELECT COUNT(*) FROM project_offer_answers WHERE catalog_slug = 'm-42'"
    assert c.execute(answered).fetchone()[0] == 0


def test_in_corso_makes_a_project_with_the_hours_done_and_no_goal(banco):
    """Inquadratura dai frame risolti; nessun obiettivo; «dalla prima scansione»."""
    client, _ = banco
    r = _risposte(client, ("m-31", "running"))
    assert r.status_code == 200, r.text

    p = client.get("/api/v1/projects").json()["projects"][0]
    assert (p["object_name"], p["done_s"], p["goal_s"], p["done_pct"]) == ("M 31", 1200, None, None)
    assert p["origin"] == "first_reading"
    assert (p["framing"]["ra_deg"], p["framing"]["dec_deg"]) == pytest.approx(M31)
    assert p["group"] == "running"
    assert [o["catalog_slug"] for o in client.get("/api/v1/review").json()["projects"]] == ["m-45"]


def test_finito_leaves_the_question_and_makes_no_project(banco):
    client, _ = banco
    assert _risposte(client, ("m-31", "finished"), ("m-45", "finished")).status_code == 200
    r = client.get("/api/v1/review").json()
    assert r["projects"] == [] and all(s["key"] != "projects" for s in r["sections"])
    assert client.get("/api/v1/projects").json()["projects"] == []


def test_an_answer_to_a_pair_no_longer_asked_is_refused_and_nothing_is_written(banco):
    """Una pagina vecchia: tutte insieme o nessuna (ADR 0014)."""
    client, _ = banco
    r = _risposte(client, ("m-31", "running"), ("m-33", "finished"))
    assert r.status_code == 404
    assert client.get("/api/v1/projects").json()["projects"] == []


def test_tutti_finiti_closes_the_question(banco):
    client, _ = banco
    r = client.post("/api/v1/projects/offers/finished")
    assert r.json() == {"asked": 0, "later": False}
    assert client.get("/api/v1/review").json()["projects"] == []


def test_decido_dopo_hides_the_cards_and_the_count_but_keeps_the_question(banco):
    client, _ = banco
    assert client.put("/api/v1/projects/offers/later", json={"later": True}).json() == {
        "asked": 2, "later": True,
    }  # fmt: skip
    r = client.get("/api/v1/review").json()
    assert len(r["projects"]) == 2 and r["projects_later"] is True
    assert all(s["key"] != "projects" for s in r["sections"])

    client.put("/api/v1/projects/offers/later", json={"later": False})  # «Riapri»
    assert client.get("/api/v1/review").json()["sections"][0]["key"] == "projects"


def test_deleting_a_project_born_from_in_corso_asks_its_pair_again(banco):
    client, _ = banco
    _risposte(client, ("m-31", "running"))
    pid = client.get("/api/v1/projects").json()["projects"][0]["id"]

    client.delete(f"/api/v1/projects/{pid}")

    assert {o["catalog_slug"] for o in client.get("/api/v1/review").json()["projects"]} == {
        "m-31", "m-45",
    }  # fmt: skip


def _archivio(client):
    r = client.get("/api/v1/archive").json()
    return {o["slug"]: (o["frames"], o["integration_s"]) for o in r["items"]}, r["whole"]


@pytest.mark.parametrize("scritte", [False, True], ids=["dal vivo", "tabelle scritte"])
def test_an_open_project_leaves_the_archive_and_comes_back_finished(banco, scritte):
    """archivio.md: l'Archivio e' la vetrina del lavoro finito. Il progetto aperto esce (riga,
    conti, testa), finito ci torna; lette dal vivo o dalle tabelle scritte (ADR 0048)."""
    client, conn = banco

    def guarda():
        if scritte:
            archive_criteria.write(conn)
            conn.commit()
        return _archivio(client)

    righe, testa = guarda()
    assert righe["m-31"] == (4, 1200.0) and testa["frames"] == 5
    _risposte(client, ("m-31", "running"))

    righe, testa = guarda()
    assert "m-31" not in righe and righe["m-45"] == (1, 60.0)
    assert (testa["frames"], testa["rows"]) == (1, 1)

    pid = client.get("/api/v1/projects").json()["projects"][0]["id"]
    client.patch(f"/api/v1/projects/{pid}", json={"finished": True})
    righe, testa = guarda()
    assert righe["m-31"] == (4, 1200.0) and testa["frames"] == 5


def test_only_the_project_rigs_frames_leave_the_archive(banco):
    """Un progetto e' oggetto e setup: M 31 ripreso anche con un altro setup resta in Archivio con
    le ore di quello."""
    client, conn = banco
    altro = conn.execute(
        "INSERT INTO rigs(focal_mm, detected, created_at) VALUES(250, 1, ?)", (now_iso(),)
    ).lastrowid
    insert_frame(conn, "altro", object_id=1, rig_id=altro, exposure_s=120.0)
    conn.commit()

    _risposte(client, ("m-31", "running"))

    assert _archivio(client)[0]["m-31"] == (1, 120.0)


def test_answers_and_origin_travel_in_the_answers_file(banco):
    """ADR 0017: Finito per chiave oggetto e setup; il progetto nato In corso col suo segno."""
    client, conn = banco
    _risposte(client, ("m-31", "running"), ("m-45", "finished"))
    data = json.loads(backup.json_text(backup.collect(conn, this_machine=True)))
    data["folders"] = []  # le cartelle sono gia' qui: tornano solo le risposte
    conn.execute("DELETE FROM project_offer_answers")
    conn.execute("DELETE FROM projects")
    conn.commit()

    backup.restore(conn, data)

    assert conn.execute("SELECT origin FROM projects").fetchone()[0] == "first_reading"
    assert conn.execute("SELECT catalog_slug FROM project_offer_answers").fetchone()[0] == "m-45"
