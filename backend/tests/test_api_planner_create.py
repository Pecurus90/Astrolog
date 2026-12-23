"""La rotta di Crea (planner.md, "Crea"; tavola v84 Planner:916-993): proposta dal setup, righe del
progetto salvato, partenze di N.I.N.A. per camera e banda, setup di prova che non si salva."""

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from astrolog.api import planner
from astrolog.api.app import create_app
from astrolog.api.models_planner_create import CreateIn
from astrolog.api.planner_stars import proposed_stars
from astrolog.api.rig_key import rig_key_by_id
from astrolog.clock import now_iso
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.spine import gear_usage, rigs
from astrolog.spine import planner_create as pc
from astrolog.spine.project_panels import Framing, panel_centers
from conftest import insert_frame, sky_solved
from group_bench import attrezzo, filtro, luogo, prepara

URL = "/api/v1/planner/object/{}/create"
PROVA = {"focal_mm": 530, "pixel_um": 3.76, "width_px": 6248, "height_px": 4176}


@pytest.fixture
def banco(db_path_col_catalogo):
    """Catalogo vero, un setup mono con L, R, G, B e Ha nella ruota, nessun frame."""
    c = connect(db_path_col_catalogo)
    prepara(c)
    o = attrezzo(c, "optics", "Askar 103Apo")
    k = attrezzo(c, "camera", "ASI2600MM", camera_type="mono")
    rig = c.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
        " VALUES(?, ?, 560.0, 1, ?)",
        (o, k, now_iso()),
    ).lastrowid
    ruota = [filtro(c, n, b) for n, b in (("L", "L"), ("R", "R"), ("G", "G"), ("B", "B"),
                                           ("Ha", "HA"))]  # fmt: skip
    filtro(c, "O3", "OIII")
    gear_usage.write(c)
    c.executemany(
        "INSERT INTO rig_parts(rig_id, kind, piece_id, frames, chosen, position)"
        " VALUES(?, 'filter', ?, 0, 1, ?)",
        [(rig, fid, i) for i, fid in enumerate(ruota)],
    )
    c.commit()
    with TestClient(create_app(db_path_col_catalogo), base_url="http://localhost") as client:
        yield client, rig, k
    c.close()


def test_a_galaxy_on_a_mono_rig_gets_lrgb_from_the_start_hours(banco):
    client, rig, _ = banco
    p = client.post(URL.format("m-31"), json={"rig_id": rig}).json()
    assert p["scheme"] == "lrgb" and p["schemes"][0] == {"scheme": "lrgb", "offered": True}
    assert [(r["filter_name"], r["goal_s"], r["exposure_s"]) for r in p["filters"]] == [
        ("L", 19800, 120), ("R", 5400, 120), ("G", 5400, 120), ("B", 5400, 120),
    ]  # fmt: skip
    assert [f["name"] for f in p["addable"]] == ["Ha"]
    assert [f["name"] for f in p["others"]] == ["O3"]
    assert p["total_s"] == 36000 and p["can_save"] and p["project_id"] is None
    assert p["name_default"] == "M 31" and p["priority"] == "medium"
    assert p["start"] == {"hours_min": 600, "broad_s": 120, "narrow_s": 300}


def test_a_new_home_site_waits_for_its_year_it_is_not_missing(banco, db_path_col_catalogo):
    """Sito aggiunto, giro del cielo non ancora passato: in preparazione, non senza sito (#176)."""
    client, rig, _ = banco

    def detto():
        carta = client.get("/api/v1/planner/object/m-31").json()
        crea = client.post(URL.format("m-31"), json={"rig_id": rig}).json()
        return carta["state"], carta["season"], crea["sky"]

    c = connect(db_path_col_catalogo)
    c.execute("DELETE FROM sites")
    assert detto() == ("no_site", "no_site", "unknown")
    luogo(c)
    c.close()
    assert detto() == ("pending", "pending", "pending")


def test_the_camera_start_values_fill_the_rows(banco):
    client, rig, camera = banco
    body = {"camera_id": camera, "band": "broad", "binning": 2}
    assert client.put("/api/v1/settings/nina/cameras", json=body).status_code == 200
    p = client.post(URL.format("m-31"), json={"rig_id": rig}).json()
    assert {r["binning"] for r in p["filters"]} == {2}
    assert not {"gain", "offset"} & set(p["filters"][0])  # li da' la camera in N.I.N.A.


def test_a_row_added_without_its_numbers_starts_from_impostazioni(banco):
    """Tavola v93 Planner:958-962 «ogni riga di filtro parte da qui»; null mandato: come N.I.N.A."""
    client, rig, camera = banco
    body = {"camera_id": camera, "band": "broad", "binning": 2}
    client.put("/api/v1/settings/nina/cameras", json=body)
    rows = [{"filter": "L", "goal_s": 1800, "exposure_s": None}]
    rows.append({"filter": "R", "goal_s": 1800, "exposure_s": None, "binning": None})
    p = client.post(URL.format("m-31"), json={"rig_id": rig, "filters": rows}).json()
    assert [r["binning"] for r in p["filters"]] == [2, None]


def test_stars_come_in_frames_with_their_hours_and_every_row_its_start(banco):
    """Tavola v93 Planner:964-967: «20 frame ciascuno, 30 min»; la partenza per «cambiato»."""
    client, rig, camera = banco
    body = {"camera_id": camera, "band": "broad", "binning": 2}
    client.put("/api/v1/settings/nina/cameras", json=body)
    p = client.post(URL.format("m-31"), json={"rig_id": rig, "stars": True}).json()
    assert (p["star_frames"], p["stars_s"]) == (20, 1800)
    assert (p["star_title"], p["stars_missing"]) == ("R, G, B", [])
    assert {r["start_binning"] for r in p["filters"]} == {2}
    rows = [{"filter": n, "goal_s": None, "exposure_s": 60, "frames": 25} for n in "RGB"]
    p = client.post(URL.format("m-31"), json={"rig_id": rig, "star_filters": rows}).json()
    assert (p["star_frames"], p["stars_s"]) == (25, 4500)
    assert client.post(URL.format("m-31"), json={"rig_id": rig}).json()["star_frames"] is None


def test_modifica_turns_the_stars_on_with_the_planners_rule_and_off(banco):
    """Tavola Progetti v139 (Modifica, «Stelle»): acceso su un progetto senza righe delle stelle,
    le scrive la regola di Crea (planner.md, «Frame per le stelle»: R, G, B, 20 frame da 30 s);
    spento le toglie."""
    client, rig, _ = banco
    nuovo = {"catalog_slug": "m-31", "rig_id": rig, "goals": [{"filter": "L", "goal_s": 3600}]}
    pid = client.post("/api/v1/projects", json=nuovo).json()["id"]

    def stelle(r):
        rows = [g for g in r.json()["plan"] if g["role"] == "stars"]
        return [(g["filter_name"], g["goal_s"], g["exposure_s"]) for g in rows]

    acceso = client.patch(f"/api/v1/projects/{pid}", json={"stars_on": True})
    assert acceso.status_code == 200, acceso.text
    assert sorted(stelle(acceso)) == [("B", 600, 30), ("G", 600, 30), ("R", 600, 30)]
    ancora = client.patch(f"/api/v1/projects/{pid}", json={"stars_on": True})
    assert sorted(stelle(ancora)) == sorted(stelle(acceso))  # acceso due volte: niente doppioni
    altro = client.patch(f"/api/v1/projects/{pid}", json={"name": "Andromeda"})
    assert sorted(stelle(altro)) == sorted(stelle(acceso))  # senza stars_on non si toccano
    spento = client.patch(f"/api/v1/projects/{pid}", json={"stars_on": False})
    assert stelle(spento) == []


def test_the_star_rows_and_the_rig_key_are_read_from_the_saved_project(banco, db_path_col_catalogo):
    """proposed_stars legge oggetto e chiave del setup salvati nel progetto e chiede le righe al
    Planner; rig_key_by_id da' la chiave stabile, 404 rig_not_found per un id che non c'e'."""
    client, rig, _ = banco
    nuovo = {"catalog_slug": "m-31", "rig_id": rig, "goals": [{"filter": "L", "goal_s": 3600}]}
    pid = client.post("/api/v1/projects", json=nuovo).json()["id"]
    c = connect(db_path_col_catalogo)
    try:
        chiave = rig_key_by_id(c, rig)
        assert (
            chiave == c.execute("SELECT rig_key FROM projects WHERE id = ?", (pid,)).fetchone()[0]
        )
        with pytest.raises(HTTPException) as no:
            rig_key_by_id(c, rig + 999)
        assert no.value.status_code == 404
        righe = proposed_stars(c, pid)
        assert sorted((g.filter, g.goal_s, g.exposure_s) for g in righe) == [
            ("B", 600, 30),
            ("G", 600, 30),
            ("R", 600, 30),
        ]
        c.execute("UPDATE projects SET rig_key = 'altro' WHERE id = ?", (pid,))
        assert proposed_stars(c, pid) == []  # setup sparito: nessuna riga
    finally:
        c.close()


def test_the_star_rows_proposed_start_from_impostazioni_and_keep_the_saved_ones(
    banco, db_path_col_catalogo
):
    """Come Crea (planner.md, «Frame per le stelle»): il binning della partenza larga della
    camera; un progetto con le sue righe delle stelle se le vede riproporre."""
    client, rig, camera = banco
    body = {"camera_id": camera, "band": "broad", "binning": 2}
    client.put("/api/v1/settings/nina/cameras", json=body)
    nuovo = {"catalog_slug": "m-31", "rig_id": rig, "goals": [{"filter": "L", "goal_s": 3600}]}
    pid = client.post("/api/v1/projects", json=nuovo).json()["id"]
    c = connect(db_path_col_catalogo)
    try:
        righe = proposed_stars(c, pid)
        assert [g.binning for g in righe] == [2] * 3
        stelle = [{"filter": "R", "goal_s": 600, "exposure_s": 20}]
        client.patch(f"/api/v1/projects/{pid}", json={"stars": stelle})
        assert [(g.filter, g.goal_s, g.exposure_s) for g in proposed_stars(c, pid)] == [
            ("R", 600, 20)
        ]
    finally:
        c.close()


def test_a_colour_camera_starts_every_band_from_its_one_row(banco, db_path_col_catalogo):
    """Tavola v93 SezioneServizi:51: «Una camera a colori ha una riga sola»; il duo e' stretto."""
    client, _, _ = banco
    c = connect(db_path_col_catalogo)
    o = c.execute("SELECT id FROM instruments WHERE kind = 'optics'").fetchone()[0]
    k = attrezzo(c, "camera", "ASI294MC", camera_type="color")
    rig = c.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
        " VALUES(?, ?, 560.0, 1, ?)",
        (o, k, now_iso()),
    ).lastrowid
    duo = filtro(c, "L-eXtreme", "DUO_HAOIII")
    c.execute(
        "INSERT INTO rig_parts(rig_id, kind, piece_id, frames, chosen, position)"
        " VALUES(?, 'filter', ?, 0, 1, 0)",
        (rig, duo),
    )
    c.commit()
    c.close()
    for band, binning in (("broad", 2), ("narrow", 3)):
        body = {"camera_id": k, "band": band, "binning": binning}
        client.put("/api/v1/settings/nina/cameras", json=body)
    p = client.post(URL.format("m-1"), json={"rig_id": rig, "scheme": "multiband"}).json()
    assert [(r["filter_name"], r["band"], r["binning"]) for r in p["filters"]] == [
        ("L-eXtreme", "narrow", 2)
    ]
    stelle = client.post(URL.format("m-1"), json={"rig_id": rig, "stars": True}).json()
    assert [r["filter_name"] for r in stelle["star_filters"]] == [None]
    assert stelle["star_title"] is None  # «Stelle · senza filtro»
    cams = client.get("/api/v1/settings/nina/cameras").json()["cameras"]
    assert [(r["camera_name"], r["colour"]) for r in cams] == [
        ("ASI2600MM", False), ("ASI294MC", True),
    ]  # fmt: skip


def test_a_saved_project_comes_back_with_its_rows_and_priority(banco):
    client, rig, _ = banco
    goals = [{"filter": "Ha", "goal_s": 7200, "exposure_s": 600, "binning": 2}]
    stars = [{"filter": "R", "goal_s": 600, "exposure_s": 20}]
    pid = client.post("/api/v1/projects", json={
        "catalog_slug": "m-31", "rig_id": rig, "goals": goals, "stars": stars, "priority": "high",
    }).json()["id"]  # fmt: skip
    p = client.post(URL.format("m-31"), json={"rig_id": rig}).json()
    assert p["project_id"] == pid and p["priority"] == "high"
    righe = [(r["filter_name"], r["goal_s"], r["exposure_s"], r["binning"]) for r in p["filters"]]
    assert righe == [("Ha", 7200, 600, 2)]
    assert p["stars"] and [r["filter_name"] for r in p["star_filters"]] == ["R"]


def test_from_the_archive_the_hours_done_come_without_a_goal(banco, db_path_col_catalogo):
    """Nessun progetto, frame d'archivio con questo setup: ore fatte per filtro, senza obiettivo
    (tavola v84, DECISIONI v83: «5 h 30 fatte · senza obiettivo»)."""
    client, rig, _ = banco
    c = connect(db_path_col_catalogo)
    ha = c.execute("SELECT id FROM filters WHERE name = 'Ha'").fetchone()[0]
    for n in range(3):
        insert_frame(c, f"h{n}", object_id=1, rig_id=rig, filter_id=ha, exposure_s=600.0)
    gear_usage.write(c)
    c.commit()
    c.close()
    p = client.post(URL.format("m-31"), json={"rig_id": rig}).json()
    ha_row = next(r for r in p["filters"] if r["filter_name"] == "Ha")
    assert (ha_row["done_s"], ha_row["goal_s"]) == (1800.0, None)
    assert (ha_row["done_pct"], ha_row["reached"], ha_row["left_s"]) == (None, False, None)
    assert p["project_id"] is None
    # la barretta della riga (DECISIONI v83 b): fatte sull'obiettivo di ogni pannello
    # e «mancano {ore}» (tavola v84:930): l'obiettivo di ogni pannello meno le fatte, mai sotto 0
    for goal, cols, attese in ((3600, 1, (50, False, 1800)), (900, 2, (100, True, 0))):
        rows = [{"filter": "Ha", "goal_s": goal, "exposure_s": 600}]
        body = {"rig_id": rig, "filters": rows, "cols": cols, "rows": 1}
        r = client.post(URL.format("m-31"), json=body).json()["filters"][0]
        assert (r["done_pct"], r["reached"], r["left_s"]) == attese


def test_a_saved_row_without_a_filter_comes_back_and_goes_back_as_null(banco):
    """/projects scrive `filter` null come chiave '': Crea la ridà, e «Aggiorna» la rimanda."""
    client, rig, _ = banco
    goals = [{"filter": None, "goal_s": 7200, "exposure_s": 60}]
    client.post("/api/v1/projects", json={"catalog_slug": "m-31", "rig_id": rig, "goals": goals})
    p = client.post(URL.format("m-31"), json={"rig_id": rig}).json()
    assert [(r["filter_name"], r["filter_key"], r["goal_s"]) for r in p["filters"]] == [
        (None, "", 7200)
    ]
    assert p["can_save"]
    body = {"rig_id": rig, "filters": [{"filter": None, "goal_s": 3600, "exposure_s": 60}]}
    (row,) = client.post(URL.format("m-31"), json=body).json()["filters"]
    assert row["filter_key"] == "" and row["frames_left"] == 75  # 60 col margine del 25%


def test_crea_says_the_announced_hours_of_the_project(banco, db_path_col_catalogo):
    """Le annunciate e le non trovate accanto al filtro, col margine di Impostazioni."""
    client, rig, _ = banco
    c = connect(db_path_col_catalogo)
    config.write(c, "planner_margin_pct", 50)
    goals = [{"filter": "Ha", "goal_s": 7200, "exposure_s": 300}]
    corpo = {"catalog_slug": "m-31", "rig_id": rig, "goals": goals}
    pid = client.post("/api/v1/projects", json=corpo).json()["id"]
    c.executemany(
        "INSERT INTO project_announced VALUES (?, 0, 'ha', '2026-12-12', ?, 1, ?)",
        [(pid, "provisional", 1800), (pid, "not_found", 600)],
    )
    c.close()
    p = client.post(URL.format("m-31"), json={"rig_id": rig}).json()
    (ha,) = p["filters"]
    assert (ha["provisional_s"], ha["not_found_s"], ha["left_s"]) == (1800, 600, 7200)
    assert (ha["to_shoot_s"], ha["frames_left"]) == (9000, 30)
    assert (p["provisional_s"], p["to_shoot_s"], p["margin_pct"]) == (1800, 9000, 50)
    trovato = {"night_date": "2026-12-12", "filters": [{"filter_name": "Ha", "passband": "HA"}]}
    assert p["not_found"] == [trovato] and p["not_found_s"] == 600
    altro = client.post(URL.format("m-42"), json={"rig_id": rig}).json()
    assert altro["not_found"] == [] and altro["provisional_s"] == 0


def test_the_rows_sent_are_recounted(banco):
    client, rig, _ = banco
    body = {"rig_id": rig, "filters": [{"filter": "O3", "goal_s": 3600}], "cols": 2}
    p = client.post(URL.format("m-31"), json=body).json()
    (o3,) = p["filters"]
    assert o3["added_by_hand"] and o3["exposure_s"] == 300 and o3["frames_left"] == 30
    assert p["total_s"] == 7200 and p["panels"] == 2


def test_the_gear_row_without_a_filter_is_not_an_other_filter(banco, db_path_col_catalogo):
    """Gear's «No filter» (`is_none`) is no owned filter: only `filter` null names it (#129)."""
    client, rig, _ = banco
    c = connect(db_path_col_catalogo)
    c.execute(
        "INSERT INTO filters(name, passband, is_none, created_at)"
        " VALUES('No filter', 'no_filter', 1, ?)",
        (now_iso(),),
    )
    c.commit()
    c.close()
    p = client.post(URL.format("m-31"), json={"rig_id": rig}).json()
    assert [f["name"] for f in p["others"]] == ["O3"]
    body = {"rig_id": rig, "filters": [{"filter": "No filter", "goal_s": 3600}]}
    r = client.post(URL.format("m-31"), json=body)
    assert r.status_code == 422 and r.json()["detail"]["code"] == "unknown_filter"


def test_a_confirmed_mosaic_without_a_project_starts_from_its_grid(banco, db_path_col_catalogo):
    """Pannelli d'archivio di un mosaico confermato M 31 (C4c2b): la scheda li da' come griglia
    2 x 1, e Crea parte da 2 pannelli senza che la pagina mandi colonne e righe."""
    client, rig, _ = banco
    c = connect(db_path_col_catalogo)
    c.execute(
        "INSERT INTO declarations (entity_type, entity_key, field, value, created_at)"
        " VALUES ('mosaic', 'mk', 'answer', 'catalog:m-31', ?)",
        (now_iso(),),
    )
    lum = c.execute("SELECT id FROM filters WHERE name = 'L'").fetchone()[0]
    grid = Framing(10.6847, 41.269, 30.0, 2, 1, 20.0)
    for n, (ra, dec) in enumerate(panel_centers(grid, 1.6, 1.07)):
        panel = c.execute(
            "INSERT INTO panels (ra_deg, dec_deg, radius_deg) VALUES (?, ?, 1.0)", (ra, dec)
        ).lastrowid
        f = insert_frame(c, f"p{n}", object_id=1, rig_id=rig, exposure_s=600.0, filter_id=lum,
                         mosaic_key="mk", panel_id=panel)  # fmt: skip
        sky_solved(c, f, ra, dec, rotation=150.0, width=1.6, height=1.07)
    gear_usage.write(c)
    c.commit()
    c.close()
    (found,) = client.get("/api/v1/planner/object/m-31").json()["found"]
    assert (found["framing"]["cols"], found["framing"]["rows"]) == (2, 1)
    p = client.post(URL.format("m-31"), json={"rig_id": rig}).json()
    assert p["panels"] == 2
    assert [(r["filter_name"], r["done_s"], r["goal_s"]) for r in p["filters"]] == [
        ("L", 1200.0, None)
    ]


def test_a_saved_mosaic_comes_back_with_its_panels(banco):
    """One ceiling for /projects and Crea; a saved mosaic's panels count when not sent (#129)."""
    client, rig, _ = banco
    framing = {"ra_deg": 10.7, "dec_deg": 41.3, "rotation_deg": 0, "cols": 7, "rows": 1}
    body = {"catalog_slug": "m-31", "rig_id": rig, "framing": framing,
            "goals": [{"filter": "Ha", "goal_s": 3600, "exposure_s": 300}]}  # fmt: skip
    assert client.post("/api/v1/projects", json=body).status_code == 422
    framing["cols"] = 3
    assert client.post("/api/v1/projects", json=body).status_code == 201
    p = client.post(URL.format("m-31"), json={"rig_id": rig}).json()
    assert p["panels"] == 3 and p["total_s"] == 3 * 3600
    p = client.post(URL.format("m-31"), json={"rig_id": rig, "cols": 1}).json()
    assert p["panels"] == 1 and p["total_s"] == 3600


def test_the_trial_setup_proposes_but_never_saves(banco):
    client, _, _ = banco
    p = client.post(URL.format("ngc-7000"), json={"trial": PROVA, "camera": "color"}).json()
    assert p["scheme"] == "multiband" and not p["can_save"] and p["reason"] == "trial"


@pytest.mark.parametrize(
    ("body", "codice", "stato"),
    [
        ({"rig_id": 999}, "no_rig", 404),
        ({"rig_id": None, "filters": [{"filter": "Nessuno", "goal_s": 60}]}, "unknown_filter", 422),
    ],
)
def test_errors_say_why(banco, body, codice, stato):
    client, rig, _ = banco
    body = {**body, "rig_id": body["rig_id"] or rig}
    r = client.post(URL.format("m-31"), json=body)
    assert r.status_code == stato and r.json()["detail"]["code"] == codice


def corpo(**campi):
    return CreateIn.model_validate(campi)


def test_the_setup_of_crea_called_directly(banco, db_path_col_catalogo):
    """Nightly 48778550796: il setup di prova mono, la partenza stretta di un mono e il nome del
    setup non erano provati."""
    client, rig, camera = banco
    for band, binning in (("broad", 1), ("narrow", 2)):
        body = {"camera_id": camera, "band": band, "binning": binning}
        client.put("/api/v1/settings/nina/cameras", json=body)
    conn = connect(db_path_col_catalogo)
    try:
        setup, project, title, held = planner.create_setup(conn, corpo(rig_id=rig), "m-31")
        assert setup.starts == {"broad": 1, "narrow": 2}
        assert (project, title) == (None, rigs.titles(conn)[rig]) and title
        for camera_type, mono in (("mono", True), ("color", False)):
            prova = CreateIn.model_validate({"trial": PROVA, "camera": camera_type})
            setup, project, title, held = planner.create_setup(conn, prova, "m-31")
            assert (setup.filters, setup.mono, setup.trial) == (pc.trial_filters(mono), mono, True)
            assert (project, title, held) == (None, None, 1)
        with pytest.raises(HTTPException) as no:
            planner.create_setup(conn, corpo(rig_id=999), "m-31")
        assert no.value.detail == {"code": "no_rig", "rig_id": 999}
    finally:
        conn.close()


@pytest.mark.usefixtures("banco")
def test_a_rig_without_a_camera_takes_no_cameras_start(db_path_col_catalogo):
    """La partenza di N.I.N.A. e' della camera del setup (planner.md, «Crea»): senza camera nessuna,
    qualunque nome abbia la camera che ne ha una."""
    conn = connect(db_path_col_catalogo)
    try:
        o = conn.execute("SELECT id FROM instruments WHERE name = 'Askar 103Apo'").fetchone()[0]
        nuda = conn.execute(
            "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
            " VALUES(?, NULL, 560.0, 0, ?)",
            (o, now_iso()),
        ).lastrowid
        conn.executemany(
            "INSERT INTO nina_camera_start (camera, band, binning) VALUES(?, ?, 1)",
            [(nome, banda) for nome in ("XXXX", "ASI2600MM") for banda in ("broad", "narrow")],
        )
        conn.commit()
        setup, *_ = planner.create_setup(conn, corpo(rig_id=nuda), "m-31")
        assert setup.starts == {}
    finally:
        conn.close()


def test_a_saved_project_brings_its_own_hours_done_not_the_archives(banco, db_path_col_catalogo):
    """Crea con un progetto salvato: le ore fatte sono quelle del progetto, non quelle dei frame
    d'archivio senza progetto (planner.md, «Crea»)."""
    client, rig, _ = banco
    conn = connect(db_path_col_catalogo)
    try:
        ha = conn.execute("SELECT id FROM filters WHERE name = 'Ha'").fetchone()[0]
        for n in range(3):
            insert_frame(conn, f"s{n}", object_id=1, rig_id=rig, filter_id=ha, exposure_s=600.0)
        gear_usage.write(conn)
        conn.commit()
        goals = [{"filter": "Ha", "goal_s": 7200}]
        nuovo = {"catalog_slug": "m-31", "rig_id": rig, "goals": goals}
        assert client.post("/api/v1/projects", json=nuovo).status_code == 201
        setup, project, *_ = planner.create_setup(conn, corpo(rig_id=rig), "m-31")
        assert project is not None and setup.done == project.done
        assert sum(setup.done.values()) == 1800.0
    finally:
        conn.close()


def test_panels_sent_on_one_side_count_the_other_as_one():
    assert planner._panels(corpo(rig_id=1, rows=2), 5) == 2
    assert planner._panels(corpo(rig_id=1, cols=3), 5) == 3
    assert planner._panels(corpo(rig_id=1, cols=3, rows=2), 5) == 6
    assert planner._panels(corpo(rig_id=1), 5) == 5


@pytest.mark.parametrize("binning", [2, None])
def test_a_row_sent_with_any_of_its_numbers_keeps_them(binning):
    """Il binning mandato, anche vuoto: la riga e' dell'utente, non di Impostazioni."""
    riga = {"filter": "Ha", "goal_s": 60, "binning": binning}
    body = CreateIn.model_validate(
        {"rig_id": 1, "scheme": "sho", "filters": [riga], "star_filters": [riga]}
    )
    ask = planner._ask(body, 4)
    assert (ask.scheme, ask.panels) == ("sho", 4)
    assert ask.rows and ask.rows[0].binning_sent
    assert ask.star_rows and ask.star_rows[0].binning_sent


def test_an_unknown_object_and_two_setups_are_refused(banco):
    client, rig, _ = banco
    assert client.post(URL.format("non-esiste"), json={"rig_id": rig}).status_code == 404
    both = client.post(URL.format("m-31"), json={"rig_id": rig, "trial": PROVA})
    assert both.status_code == 422
