"""Le rotte dei Progetti (planner.md, "La pagina Progetti"): un progetto per oggetto e setup,
risposte pronte per lo schermo, ogni gesto riscrive subito frame, ore e misure del progetto."""

import io

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from PIL import Image

from astrolog.api import projects
from astrolog.api.app import create_app
from astrolog.api.models_projects import GoalIn, ProjectEdit
from astrolog.clock import now_iso
from astrolog.db.connect import connect
from astrolog.spine import archive_rows, backup, gear_usage, project_goals, project_read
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


@pytest.mark.parametrize(
    "riga",
    [{"filter": "", "goal_s": 3600}, {"filter": "Ha", "goal_s": 3600, "frames": 5}],
)
def test_a_goal_row_follows_cras_rules_an_empty_filter_or_an_unknown_field_is_refused(banco, riga):
    """Una riga obiettivo e una riga di Crea sono la stessa riga (#141): stesse regole."""
    client, rig = banco
    assert _crea(client, rig, goals=[riga]).status_code == 422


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


def test_the_last_night_is_the_one_of_the_session_as_in_nights(banco, db_path_col_catalogo):
    """Issue #141: un frame senza coordinate taglia la notte nel fuso di casa; messo su un sito in
    un altro fuso, Notti lo conta nella notte del sito, e Progetti con lei."""
    client, rig = banco
    with connect(db_path_col_catalogo) as c:
        sito = c.execute(
            "INSERT INTO sites(name, latitude, longitude, timezone, created_at)"
            " VALUES('Namibia', -23.2, 16.4, 'Africa/Windhoek', ?)",
            (now_iso(),),
        ).lastrowid
        notte = c.execute(
            "INSERT INTO nights(site_id, night_date, created_at) VALUES(?, '2026-10-13', ?)",
            (sito, now_iso()),
        ).lastrowid
        oggetto = c.execute("SELECT object_id FROM frames LIMIT 1").fetchone()[0]
        insert_frame(
            c, "viaggio", object_id=oggetto, rig_id=rig, exposure_s=300.0,
            local_night="2026-10-14", night_id=notte,
        )  # fmt: skip
        c.commit()
    r = _crea(client, rig, goals=[{"filter": "Ha", "goal_s": 3600}])
    assert r.status_code == 201
    assert r.json()["last_night"] == "2026-10-13"


def test_the_row_carries_its_ring_and_its_bar(banco):
    """La riga dell'elenco disegna anello e barra senza contare: percentuale e filtri pronti."""
    client, rig = banco
    _crea(client, rig, goals=[{"filter": "Ha", "goal_s": 3600}])
    p = client.get(URL).json()["projects"][0]
    assert (p["done_pct"], p["over_s"], p["untimed"]) == (25, 0, 0)
    assert p["bar"] == [
        {"filter_key": "ha", "filter_name": "Ha", "passband": "HA", "done_s": 900, "untimed": 0,
         "goal_s": 3600,
         "done_pct": 25, "frames": 3, "goal_frames": None, "exposure_s": None}
    ]  # fmt: skip


def test_the_bar_says_its_frames_and_the_plan_of_the_filter(banco):
    """Tavola Progetti v139 (Avanzamento): sotto ogni barra «N di M frame» e la posa del piano;
    M e' l'obiettivo diviso la posa, contato qui e non nella pagina."""
    client, rig = banco
    _crea(client, rig, goals=[{"filter": "Ha", "goal_s": 3600, "exposure_s": 300}])
    b = client.get(URL).json()["projects"][0]["bar"][0]
    assert (b["frames"], b["goal_frames"], b["exposure_s"]) == (3, 12, 300)


def test_the_frames_of_the_goal_round_up_as_the_planner_counts_them(banco):
    """M frame sono quelli che servono a coprire l'obiettivo: per eccesso, come i frame che il
    Planner chiede (planner_create, math.ceil). 2 h a pose da 420 s: 18, non 17 (7140 s)."""
    client, rig = banco
    _crea(client, rig, goals=[{"filter": "Ha", "goal_s": 7200, "exposure_s": 420}])
    assert client.get(URL).json()["projects"][0]["bar"][0]["goal_frames"] == 18


def test_the_card_carries_the_archive_photo_of_its_object_and_rig(banco, db_path_col_catalogo):
    """planner.md, la Scheda: la miniatura e' la foto finale se c'e' (la foto della produzione
    nell'Archivio: stesso oggetto, stessa ottica e camera), e solo se si puo' leggere."""
    client, rig = banco
    with connect(db_path_col_catalogo) as c:
        o, k = c.execute("SELECT optics_id, camera_id FROM rigs WHERE id = ?", (rig,)).fetchone()
        archive_rows.write(c)  # the Archive's rows, as a scan writes them: the photo's place
        c.commit()
    posto = f"/api/v1/archive/preview?key=m-31&production={o}%3A{k}"
    out = io.BytesIO()
    Image.new("RGB", (300, 200), (200, 40, 40)).save(out, "PNG")
    messa = client.put(posto, content=out.getvalue(), headers={"Content-Type": "image/png"})
    assert messa.status_code == 200, messa.text
    pid = _crea(client, rig, goals=[{"filter": "Ha", "goal_s": 3600}]).json()["id"]
    # running, the object lives in Progetti and leaves the Archive: its photo place cannot be read
    assert client.get(f"{URL}/{pid}").json()["picture"] is None
    client.patch(f"{URL}/{pid}", json={"finished": True, "confirm": False})
    foto = client.get(f"{URL}/{pid}").json()["picture"]
    assert foto == {"url": posto, "at": messa.json()["at"]}
    assert client.get(foto["url"]).status_code == 200
    altro = {"catalog_slug": "m-45", "rig_id": rig, "goals": [{"filter": "Ha", "goal_s": 3600}]}
    assert client.post(URL, json=altro).json()["picture"] is None


def test_the_bar_says_no_plan_when_the_panels_disagree(banco):
    """Due pannelli con pose diverse: la barra unisce i pannelli, quindi non ne sceglie una."""
    client, rig = banco
    framing = {"ra_deg": M31[0], "dec_deg": M31[1], "rotation_deg": 0, "cols": 2, "rows": 1}
    goals = [
        {"filter": "Ha", "goal_s": 1800, "exposure_s": 300, "panel": 1},
        {"filter": "Ha", "goal_s": 1800, "exposure_s": 600, "panel": 2},
    ]
    r = _crea(client, rig, framing=framing, goals=goals)
    assert r.status_code == 201, r.text
    b = r.json()["bar"][0]
    assert (b["exposure_s"], b["goal_frames"]) == (None, None)


@pytest.mark.parametrize(
    ("obiettivo", "pct", "oltre", "raggiunto"),
    [
        (600, 150, 300, True),  # oltre il 100%: «+ 5 min»
        (901, 99, 0, False),  # 99,9 non si arrotonda a 100: non e' raggiunto
        (None, None, 0, False),  # senza obiettivo: niente percentuale
    ],
)
def test_the_percentage_never_says_done_before_the_goal(banco, obiettivo, pct, oltre, raggiunto):
    client, rig = banco
    goals = [] if obiettivo is None else [{"filter": "Ha", "goal_s": obiettivo}]
    p = _crea(client, rig, goals=goals).json()
    assert (p["done_pct"], p["over_s"], p["goal_reached"]) == (pct, oltre, raggiunto)


def test_the_user_names_a_project_and_can_take_the_name_back(banco):
    """Il nome in Modifica (tavola Progetti): scritto vince, null torna all'oggetto."""
    client, rig = banco
    p = _crea(client, rig).json()
    assert p["name"] is None
    r = client.patch(f"{URL}/{p['id']}", json={"name": "Andromeda HOO"}).json()
    assert (r["name"], r["object_name"]) == ("Andromeda HOO", "M 31")
    assert client.patch(f"{URL}/{p['id']}", json={"name": None}).json()["name"] is None
    assert client.patch(f"{URL}/{p['id']}", json={"name": "  "}).status_code == 422


def test_the_planner_saves_the_name_with_the_new_project(banco):
    """«Nome del progetto» sta in cima al piano (tavola v84, DECISIONI v83 a): si salva subito."""
    client, rig = banco
    assert _crea(client, rig, name=" M 31 · Askar ").json()["name"] == "M 31 · Askar"
    assert _crea(client, rig, name="  ").status_code == 422


def test_a_mosaic_card_has_one_row_per_panel(banco):
    """Pannelli 1..n con fatte e obiettivo; l'obiettivo del campo intero diviso fra i pannelli
    (tavola Progetti); i frame che non cadono in un pannello contati a parte."""
    client, rig = banco
    griglia = {"ra_deg": M31[0], "dec_deg": M31[1], "rotation_deg": 0, "cols": 2, "rows": 1}
    p = _crea(client, rig, framing=griglia, goals=[{"filter": "Ha", "goal_s": 3600}]).json()
    assert [(x["panel"], x["goal_s"]) for x in p["panels"]] == [(1, 1800), (2, 1800)]
    assert sum(x["frames"] for x in p["panels"]) + p["unplaced_frames"] == 3
    # oltre l'obiettivo la percentuale non si ferma a 100: 900 s su 600 sono il 150%
    tanti = [{"filter": "Ha", "panel": k, "goal_s": 600} for k in (1, 2)]
    p = client.patch(f"{URL}/{p['id']}", json={"goals": tanti}).json()
    assert [x["done_pct"] for x in p["panels"]] == [
        None if x["goal_s"] is None else round(x["done_s"] / 6) for x in p["panels"]
    ]
    per_pannello = [{"filter": "Ha", "panel": 1, "goal_s": 1200}]
    p = client.patch(f"{URL}/{p['id']}", json={"goals": per_pannello}).json()
    assert [(x["panel"], x["goal_s"]) for x in p["panels"]] == [(1, 1200), (2, None)]


@pytest.mark.parametrize(
    ("pannelli", "atteso"),
    [
        ({1: 1800}, 3600),  # non tutti i pannelli: vale il campo intero
        ({1: 1800, 2: 1500}, 3300),  # tutti: valgono i pannelli
    ],
)
def test_the_bar_goal_follows_the_project_goal(banco, pannelli, atteso):
    """Campo intero e pannelli scritti insieme: la barra per filtro somma le stesse righe del
    totale, mai le due insieme."""
    client, rig = banco
    griglia = {"ra_deg": M31[0], "dec_deg": M31[1], "rotation_deg": 0, "cols": 2, "rows": 1}
    goals = [{"filter": "Ha", "goal_s": 3600}]
    goals += [{"filter": "Ha", "panel": k, "goal_s": v} for k, v in pannelli.items()]
    p = _crea(client, rig, framing=griglia, goals=goals).json()
    assert p["goal_s"] == atteso
    assert [b["goal_s"] for b in p["bar"]] == [atteso]


GRIGLIA = {"ra_deg": M31[0], "dec_deg": M31[1], "rotation_deg": 0, "cols": 2, "rows": 1}


def _righe(piano):
    return {(g["panel"], g["filter_name"]): (g["goal_s"], g["exposure_s"]) for g in piano}


def test_the_hours_of_a_mosaic_are_shared_among_its_panels(banco):
    """Modifica mostra le ore del mosaico intero: il doppio raddoppia ogni pannello, che tiene la
    sua parte e la sua posa. Prima nasceva un pannello 0 accanto e l'obiettivo nuovo si perdeva."""
    client, rig = banco
    goals = [{"filter": "Ha", "panel": 1, "goal_s": 1800, "exposure_s": 300, "binning": 2},
             {"filter": "Ha", "panel": 2, "goal_s": 600, "exposure_s": 120}]  # fmt: skip
    p = _crea(client, rig, framing=GRIGLIA, goals=goals).json()
    ore = [{"filter_key": p["bar"][0]["filter_key"], "goal_s": 4800}]
    p = client.patch(f"{URL}/{p['id']}", json={"hours": ore}).json()
    assert (p["goal_s"], [b["goal_s"] for b in p["bar"]]) == (4800, [4800])
    assert _righe(p["plan"]) == {(1, "Ha"): (3600, 300), (2, "Ha"): (1200, 120)}
    assert [g["binning"] for g in p["plan"]] == [2, None]


def test_a_filter_without_hours_gets_them_on_every_panel_that_counts(db_path_col_catalogo):
    c = connect(db_path_col_catalogo)
    for cols, pannelli, attese in (
        (2, {1: 900, 2: 900}, {1: 1500, 2: 1500}),  # i pannelli contano: meta' per uno
        (2, {0: 900}, {0: 3000}),  # conta il campo intero
        (2, {1: 900}, {0: 3000}),  # un pannello solo non basta a contare
        (1, {}, {0: 3000}),
    ):
        c.execute("DELETE FROM projects")
        pid = c.execute(
            "INSERT INTO projects (catalog_slug, rig_key, ra_deg, dec_deg, rotation_deg, cols,"
            ' "rows", overlap_pct, origin, created_at)'
            " VALUES ('m-31', 'a|b|1', 10, 41, 0, ?, 1, 20, 'planner', 'ora')",
            (cols,),
        ).lastrowid
        for pannello, s in pannelli.items():
            c.execute(
                "INSERT INTO project_goals (project_id, panel, role, filter_key, goal_s)"
                " VALUES (?, ?, 'light', 'ha', ?)",
                (pid, pannello, s),
            )
        project_goals.write_whole(c, pid, "oiii", 3000)
        scritte = c.execute(
            "SELECT panel, goal_s FROM project_goals WHERE filter_key = 'oiii' AND role = 'light'"
        )
        assert dict(tuple(r) for r in scritte) == attese
        ha = c.execute("SELECT panel, goal_s FROM project_goals WHERE filter_key = 'ha'")
        assert dict(tuple(r) for r in ha) == pannelli  # gli altri filtri restano
    c.close()


def test_raised_hours_reopen_a_finished_project(banco):
    client, rig = banco
    p = _crea(client, rig, goals=[{"filter": "Ha", "goal_s": 600}]).json()
    client.patch(f"{URL}/{p['id']}", json={"finished": True})
    ore = [{"filter_key": p["bar"][0]["filter_key"], "goal_s": 7200}]
    r = client.patch(f"{URL}/{p['id']}", json={"hours": ore}).json()
    assert (r["finished_at"], r["goal_s"]) == (None, 7200)


def test_a_panel_says_its_untimed_frames_beside_its_hours():
    """#141 senza durata: un pannello coi soli frame senza tempo non ha zero ore, ha frame che non
    dicono quanto; li conta come le righe per filtro della barra."""
    righe = [
        {"panel": 1, "filter_key": "ha", "done_s": 600.0, "frames": 3, "untimed": 1},
        {"panel": 1, "filter_key": "oiii", "done_s": 0.0, "frames": 2, "untimed": 2},
        {"panel": 2, "filter_key": "ha", "done_s": 0.0, "frames": 2, "untimed": 2},
    ]
    pannelli = project_read.panels(righe, 2)
    assert [(p["panel"], p["done_s"], p["frames"], p["untimed"]) for p in pannelli] == [
        (1, 600.0, 5, 3),
        (2, 0.0, 2, 2),
    ]


def test_a_single_field_has_no_panels(banco):
    client, rig = banco
    p = _crea(client, rig).json()
    assert (p["panels"], p["unplaced_frames"]) == ([], 0)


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


def _frame_della_riga(db_path) -> int | None:
    """I frame della riga Archivio di M 31 nelle misure: tutte le produzioni, notti e filtri."""
    c = connect(db_path)
    try:
        r = c.execute(
            "SELECT frames FROM object_measure_groups WHERE object_id = 1 AND every_production = 1"
            " AND night_id IS NULL AND filter_id IS NULL AND unfiltered = 0"
        ).fetchone()
    finally:
        c.close()
    return None if r is None else r["frames"]


def _in_una_notte(db_path) -> None:
    """I frame del banco in una notte: le misure contano solo i frame con la notte."""
    c = connect(db_path)
    sito = c.execute(
        "INSERT INTO sites (name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Campo', 45.5, 11.5, 'Europe/Rome', 0, 'ora')"
    ).lastrowid
    notte = c.execute(
        "INSERT INTO nights (site_id, night_date, created_at) VALUES (?, '2026-10-12', 'ora')",
        (sito,),
    ).lastrowid
    c.execute("UPDATE frames SET night_id = ?", (notte,))
    c.commit()
    c.close()


def test_a_project_takes_its_frames_out_of_the_archive_row_measures_and_gives_them_back(
    banco, db_path_col_catalogo
):
    """Come l'Archivio conta (`counts.ALONE`, #141): aperto li tiene, finito li rende."""
    client, rig = banco
    _in_una_notte(db_path_col_catalogo)
    p = _crea(client, rig).json()["id"]
    assert _frame_della_riga(db_path_col_catalogo) is None
    client.patch(f"{URL}/{p}", json={"finished": True})
    assert _frame_della_riga(db_path_col_catalogo) == 3


def test_a_project_back_from_a_backup_takes_its_frames_out_of_the_archive_row_measures(
    banco, db_path_col_catalogo
):
    """L'import di un altro PC col progetto aperto: le misure seguono subito, come l'Archivio."""
    client, rig = banco
    _in_una_notte(db_path_col_catalogo)
    p = _crea(client, rig).json()["id"]
    c = connect(db_path_col_catalogo)
    dati = backup.collect(c, this_machine=False)
    c.close()
    client.delete(f"{URL}/{p}")
    assert _frame_della_riga(db_path_col_catalogo) == 3
    c = connect(db_path_col_catalogo)
    backup.restore(c, dati, this_machine=False)
    c.close()
    assert _frame_della_riga(db_path_col_catalogo) is None


def test_goals_change_freely_and_a_higher_goal_reopens(banco):
    client, rig = banco
    p = _crea(client, rig, goals=[{"filter": "Ha", "goal_s": 600}]).json()["id"]
    finito = client.patch(f"{URL}/{p}", json={"finished": True}).json()
    assert finito["group"] == "finished"
    r = client.patch(f"{URL}/{p}", json={"goals": [{"filter": "Ha", "goal_s": 7200}]}).json()
    assert (r["finished_at"], r["goal_reached"]) == (None, False)


def test_a_raised_goal_reopens_when_a_filter_misses_hours_though_the_total_is_done(monkeypatch):
    """Ha 15 h su 10, OIII da 10 a 15 h: il totale fatto pareggia, ma l'OIII manca (#141)."""
    from unittest.mock import MagicMock

    riga = {"goal_s": 90000, "finished_at": "2026-12-01", "done_s": 90000, "goal_reached": False}
    monkeypatch.setattr(projects.project_read, "rows", lambda *_: [riga])
    monkeypatch.setattr(projects, "_follow", lambda *_: None)
    conn = MagicMock()
    projects._reopen_if_raised(conn, 7, 72000)
    assert conn.execute.call_args.args == (
        "UPDATE projects SET finished_at = NULL WHERE id = ?", (7,),
    )  # fmt: skip


def test_a_finished_project_stays_finished_unless_the_goal_rises(banco):
    client, rig = banco
    p = _crea(client, rig, goals=[{"filter": "Ha", "goal_s": 7200}]).json()["id"]
    client.patch(f"{URL}/{p}", json={"finished": True})
    posa = {"filter": "Ha", "goal_s": 7200, "exposure_s": 120}
    r = client.patch(f"{URL}/{p}", json={"goals": [posa]}).json()
    assert r["group"] == "finished"
    r = client.patch(f"{URL}/{p}", json={"goals": [{"filter": "Ha", "goal_s": 3600}]}).json()
    assert r["group"] == "finished"


def test_a_goal_without_frames_shows_with_nothing_done(banco, db_path_col_catalogo):
    """Un obiettivo senza frame si vede (planner.md, «La pagina Progetti»): zero fatto, zero
    frame, nessuno senza durata; letto diretto, la rotta gira in un altro filo."""
    client, rig = banco
    goals = [{"filter": "Ha", "goal_s": 3600}, {"filter": "OIII", "goal_s": 1800}]
    pid = _crea(client, rig, goals=goals).json()["id"]
    c = connect(db_path_col_catalogo)
    try:
        scheda = project_read.detail(c, pid)
        assert scheda is not None
        oiii = next(s for s in scheda["filters"] if s["goal_s"] == 1800)
        assert (oiii["done_s"], oiii["frames"], oiii["untimed"]) == (0.0, 0, 0)
        assert (scheda["done_s"], scheda["untimed"]) == (900.0, 0)
        slots = project_read.slots_by_project(c)[pid]
        assert [(s["done_s"], s["untimed"]) for s in slots if s["goal_s"] == 1800] == [(0.0, 0)]
    finally:
        c.close()


def test_the_rows_written_keep_what_was_not_sent_and_skip_only_the_empty_one(db_path):
    conn = connect(db_path)
    pid = conn.execute(
        "INSERT INTO projects (catalog_slug, rig_key, created_at) VALUES ('m-31', 'a|b|1', 'ora')"
    ).lastrowid
    vuota = GoalIn(filter="Ha")
    projects._write_goals(conn, pid, [GoalIn(filter="UV.IR", goal_s=60, binning=2)])
    righe = [vuota, GoalIn(filter="uv.ir", exposure_s=30), GoalIn(filter="L", goal_s=90)]
    projects._write_goals(conn, pid, righe)
    scritte = conn.execute(
        "SELECT filter_key, goal_s, exposure_s, binning FROM project_goals ORDER BY filter_key"
    )
    assert [tuple(r) for r in scritte] == [("l", 90, None, None), ("uv.ir", None, 30, 2)]
    conn.close()


def test_a_deleted_project_leaves_its_frames(banco):
    client, rig = banco
    p = _crea(client, rig).json()["id"]
    assert client.delete(f"{URL}/{p}").json() == {"project_id": p, "deleted": True}
    assert client.get(f"{URL}/{p}").status_code == 404
    assert client.get(URL).json()["projects"] == []


def test_an_unknown_project_is_refused_with_its_code(banco, db_path_col_catalogo):
    """404 `project_not_found`, dalla rotta e chiamato diretto (la rotta gira in un altro filo e
    mutmut non la lega a `_detail`)."""
    client, _ = banco
    r = client.get(f"{URL}/9999")
    assert (r.status_code, r.json()["detail"]) == (404, {"code": "project_not_found"})
    c = connect(db_path_col_catalogo)
    try:
        with pytest.raises(HTTPException) as no:
            projects._detail(c, 9999)
        assert (no.value.status_code, no.value.detail) == (404, {"code": "project_not_found"})
    finally:
        c.close()


def _modifica(c, pid, **campi):
    """Modifica chiamata diretta, come la rotta dentro la transazione: la scheda dopo."""
    body = ProjectEdit.model_validate(campi)
    projects._edit(c, pid, body, body.model_fields_set)
    return project_read.detail(c, pid)


def test_modifica_called_directly_saves_priority_finished_and_star_rows(
    banco, db_path_col_catalogo
):
    """planner.md, Modifica: priorita', «Finito» e la sua revoca, le righe delle stelle mandate;
    `rig_id` null non tocca il setup; «Stelle» acceso con righe gia' scritte le lascia com'erano."""
    client, rig = banco
    pid = _crea(client, rig, goals=[{"filter": "Ha", "goal_s": 3600}]).json()["id"]
    c = connect(db_path_col_catalogo)
    try:
        assert _modifica(c, pid, priority="high")["priority"] == "high"
        assert _modifica(c, pid, finished=True)["finished_at"] is not None
        assert _modifica(c, pid, finished=False)["finished_at"] is None
        assert _modifica(c, pid, rig_id=None)["rig_id"] == rig

        def righe(scheda):
            return [
                (g["role"], g["filter_key"], g["goal_s"], g["exposure_s"]) for g in scheda["plan"]
            ]

        stelle = _modifica(c, pid, stars=[{"filter": "Ha", "goal_s": 600}])
        assert righe(stelle) == [("light", "ha", 3600, None), ("stars", "ha", 600, None)]
        # rows already there stay as written: no exposure filled in from the starts
        assert righe(_modifica(c, pid, stars_on=True)) == righe(stelle)
        assert righe(_modifica(c, pid, stars_on=False)) == righe(stelle)[:1]
    finally:
        c.close()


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
         "frames": 3, "untimed": 0, "shooting": None}
    ]  # fmt: skip
    assert p["measures"] is None  # nessun frame misurato
    assert p["months"] == []  # nessun sito di casa


def test_a_night_of_the_project_is_read_as_written_and_says_its_untimed_frames(
    banco, db_path_col_catalogo
):
    """**#141**: le notti del progetto le scrive chi scrive le ore (`project_nights`), la scheda
    le legge; un frame senza posa non somma secondi e si dice, come nelle ore per filtro."""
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
    c.execute("UPDATE frames SET exposure_s = NULL WHERE id = (SELECT MIN(id) FROM frames)")
    c.commit()
    c.close()
    p = _crea(client, rig).json()
    notti = [(n["frames"], n["integration_s"], n["untimed"]) for n in p["nights"]]
    assert notti == [(3, 600, 1)]
    c = connect(db_path_col_catalogo)
    scritte = c.execute("SELECT frames, integration_s, untimed FROM project_nights").fetchall()
    c.close()
    assert [tuple(r) for r in scritte] == [(3, 600, 1)]


def test_the_card_read_directly_carries_its_nights_filters_and_offers(banco, db_path_col_catalogo):
    """Letta qui, non dalla rotta: la scheda giusta fra due, la notte col suo tipo di ripresa
    e i nomi dei filtri di Attrezzatura."""
    from astrolog.db import config
    from astrolog.spine import nights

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
    c.execute(
        "INSERT INTO night_moons (night_id, version, night_date, latitude, longitude, timezone,"
        " floor_deg, phase_key, illumination_pct, dark_s, moonless_dark_s)"
        " VALUES (?, 1, '2026-10-12', 45, 11, 'Europe/Rome', 0, 'new', 2, 30000, 30000)",
        (notte,),
    )
    c.execute("UPDATE frames SET night_id = ?", (notte,))
    c.commit()
    primo = _crea(client, rig, goals=[{"filter": "Ha", "goal_s": 3600}]).json()["id"]
    secondo = client.post(URL, json={"catalog_slug": "m-33", "rig_id": rig}).json()["id"]

    letta = project_read.detail(c, primo)
    assert letta is not None
    assert (letta["id"], letta["catalog_slug"]) == (primo, "m-31")
    assert project_read.detail(c, secondo)["catalog_slug"] == "m-33"  # pyright: ignore[reportOptionalSubscript]
    assert project_read.detail(c, secondo + 1) is None
    assert notte is not None
    luna = c.execute(
        "SELECT ? AS id, 2 AS illumination_pct, 30000 AS dark_s, 30000 AS moonless_dark_s",
        (notte,),
    ).fetchall()
    attesa = nights.shooting_of(luna, config.moon_rule(config.read(c)))[notte]["kind"]
    assert attesa is not None
    assert letta["nights"] == [
        {"night_id": notte, "night_date": "2026-10-12", "site": "Casa", "integration_s": 900,
         "frames": 3, "untimed": 0, "shooting": attesa}
    ]  # fmt: skip
    assert [(f["filter_key"], f["filter_name"], f["passband"]) for f in letta["filters"]] == [
        ("ha", "Ha", "HA")
    ]
    assert [r["id"] for r in project_read.rows(c)] == [primo, secondo]
    assert project_read.offers_state(c) == {"asked": 0, "later": False}
    c.close()


def test_the_project_goes_into_the_backup(banco):
    """Un gesto dell'utente: la scrittura del file delle risposte lo segue (ADR 0017)."""
    from astrolog.api.backup import is_user_write

    assert is_user_write("POST", URL)
    assert is_user_write("PATCH", f"{URL}/3")
