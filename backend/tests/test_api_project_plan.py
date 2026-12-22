"""Crea del Planner salva il piano intero (planner.md, "Crea"): priorita', righe luce e righe per
le stelle con posa e binning per filtro (gain e offset li da' N.I.N.A., Marco 12/12/2026)."""

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.api.backup import is_user_write
from astrolog.clock import now_iso
from astrolog.db.connect import connect
from astrolog.spine import backup, gear_usage, project_seasons, rigs
from astrolog.vocab.instruments import InstrumentKind
from group_bench import attrezzo, filtro, prepara

URL = "/api/v1/projects"


@pytest.fixture
def banco(db_path_col_catalogo):
    """Catalogo vero, un setup mono con L, R, G, B e Ha, nessun frame."""
    c = connect(db_path_col_catalogo)
    prepara(c)
    o = attrezzo(c, "optics", "Askar 103Apo")
    k = attrezzo(c, "camera", "ASI2600MM")
    rig = c.execute(
        "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
        " VALUES(?, ?, 560.0, 1, ?)",
        (o, k, now_iso()),
    ).lastrowid
    for nome, banda in (("L", "L"), ("R", "R"), ("G", "G"), ("B", "B"), ("Ha", "HA")):
        filtro(c, nome, banda)
    gear_usage.write(c)
    c.commit()
    with TestClient(create_app(db_path_col_catalogo), base_url="http://localhost") as client:
        yield client, rig, c, k
    c.close()


def _luce(nome, ore, **altro):
    return {"filter": nome, "goal_s": ore * 3600, "exposure_s": 120, **altro}


def test_stars_and_light_on_the_same_filter_are_two_rows(banco):
    """Le stelle in R non cancellano la R della luce: due righe, ognuna coi suoi numeri."""
    client, rig, _, _ = banco
    goals = [_luce("R", 2, binning=1)]
    stars = [{"filter": "R", "goal_s": 1200, "exposure_s": 30, "binning": 2}]
    body = {"catalog_slug": "m-31", "rig_id": rig, "goals": goals, "stars": stars}
    p = client.post(URL, json=body).json()
    assert p["goal_s"] == 7200  # l'obiettivo del progetto conta solo la luce
    assert [
        (g["role"], g["filter_name"], g["goal_s"], g["exposure_s"], g["binning"]) for g in p["plan"]
    ] == [("light", "R", 7200, 120, 1), ("stars", "R", 1200, 30, 2)]


def test_modifica_sending_hours_only_keeps_stars_and_nina_numbers(banco):
    """Modifica in Progetti manda solo ore e pose: stelle e binning restano; vuoto lo toglie."""
    client, rig, _, _ = banco
    body = {
        "catalog_slug": "m-31", "rig_id": rig, "goals": [_luce("R", 2, binning=2)],
        "stars": [{"filter": "G", "goal_s": 1200}],
    }  # fmt: skip
    pid = client.post(URL, json=body).json()["id"]
    p = client.patch(f"{URL}/{pid}", json={"goals": [{"filter": "R", "goal_s": 10800}]}).json()
    assert [(g["role"], g["filter_name"], g["goal_s"], g["binning"]) for g in p["plan"]] == [
        ("light", "R", 10800, 2),
        ("stars", "G", 1200, None),
    ]
    p = client.patch(f"{URL}/{pid}", json={"stars": [], "goals": [_luce("R", 3, binning=None)]})
    assert [(g["role"], g["binning"]) for g in p.json()["plan"]] == [("light", None)]


def test_priority_is_saved_and_orders_the_list(banco):
    """Alta prima, poi Media (la partenza), poi Bassa: l'ordine in Progetti (tavola v82)."""
    client, rig, _, _ = banco
    for slug, prio in (("m-31", None), ("m-42", "low"), ("m-45", "high")):
        body = {"catalog_slug": slug, "rig_id": rig, "goals": [_luce("L", 1)]}
        if prio:
            body["priority"] = prio
        assert client.post(URL, json=body).status_code == 201
    rows = client.get(URL).json()["projects"]
    assert [(r["catalog_slug"], r["priority"]) for r in rows] == [
        ("m-45", "high"), ("m-31", "medium"), ("m-42", "low"),
    ]  # fmt: skip
    pid = rows[2]["id"]
    assert client.patch(f"{URL}/{pid}", json={"priority": "high"}).json()["priority"] == "high"


def test_stars_do_not_make_a_narrowband_project_broadband(banco):
    """La banda del progetto (crepuscolo nautico) la decidono i filtri della luce."""
    client, rig, c, _ = banco
    body = {"catalog_slug": "m-31", "rig_id": rig, "goals": [_luce("Ha", 5)],
            "stars": [{"filter": "R", "goal_s": 1200}]}  # fmt: skip
    pid = client.post(URL, json=body).json()["id"]
    bands = project_seasons.goal_bands(c)
    assert [b.value for b in bands[pid]] == ["narrow"]


@pytest.mark.parametrize(
    "male",
    [{"binning": 0}, {"binning": 5}, {"gain": 100}, {"offset": 50}],
)
def test_a_wrong_number_is_a_422(banco, male):
    """Gain e offset non sono piu' campi di una riga: li da' la camera in N.I.N.A."""
    client, rig, _, _ = banco
    body = {"catalog_slug": "m-31", "rig_id": rig, "goals": [_luce("L", 1, **male)]}
    assert client.post(URL, json=body).status_code == 422


def test_camera_start_values_per_band(banco):
    """Impostazioni › N.I.N.A.: una riga per camera, banda larga e stretta; vuoto = come N.I.N.A."""
    client, _, _, camera = banco
    url = "/api/v1/settings/nina/cameras"
    rows = client.get(url).json()["cameras"]
    assert [(r["camera_id"], r["camera_name"], r["broad"], r["narrow"]) for r in rows] == [
        (camera, "ASI2600MM", {"binning": None}, {"binning": None}),
    ]
    # tavola v93 SezioneServizi:51: a colori una riga sola; tipo ignoto: le due bande
    assert rows[0]["colour"] is False
    put = {"camera_id": camera, "band": "narrow", "binning": 2}
    assert client.put(url, json=put).status_code == 200
    row = client.get(url).json()["cameras"][0]
    assert (row["narrow"], row["broad"]) == ({"binning": 2}, {"binning": None})
    client.put(url, json={**put, "binning": None})  # vuoto: torna al profilo di N.I.N.A.
    assert client.get(url).json()["cameras"][0]["narrow"] == {"binning": None}
    assert client.put(url, json={**put, "camera_id": 9999}).status_code == 404
    assert is_user_write("PUT", url)  # il file delle risposte la segue (ADR 0017)


def test_the_backup_brings_back_priority_rows_and_camera_starts(banco):
    """Righe luce e stelle, binning e priorita' tornano dal file; le partenze per nome."""
    client, rig, c, camera = banco
    body = {
        "catalog_slug": "m-31", "rig_id": rig, "goals": [_luce("R", 2, binning=2)],
        "stars": [{"filter": "R", "goal_s": 1200, "binning": 3}], "priority": "low",
    }  # fmt: skip
    prima = client.post(URL, json=body).json()
    client.put(
        "/api/v1/settings/nina/cameras",
        json={"camera_id": camera, "band": "broad", "binning": 2},
    )
    data = backup.collect(c, this_machine=True)
    c.execute("DELETE FROM projects")
    c.execute("DELETE FROM nina_camera_start")
    c.commit()
    backup.restore(c, data)
    dopo = client.get(f"{URL}/{client.get(URL).json()['projects'][0]['id']}").json()
    assert (dopo["priority"], dopo["plan"]) == ("low", prima["plan"])
    assert [tuple(r) for r in c.execute("SELECT * FROM nina_camera_start")] == [
        ("ASI2600MM", "broad", 2)
    ]


def test_a_backup_with_gain_and_offset_still_comes_back(banco):
    """Un file scritto quando AstroLog teneva gain e offset: il resto torna, quelli si ignorano."""
    client, rig, c, camera = banco
    body = {"catalog_slug": "m-31", "rig_id": rig, "goals": [_luce("R", 2, binning=2)]}
    prima = client.post(URL, json=body).json()
    client.put(
        "/api/v1/settings/nina/cameras",
        json={"camera_id": camera, "band": "broad", "binning": 2},
    )
    data = backup.collect(c, this_machine=True)
    for riga in (*data["projects"][0]["goals"], *data["nina_camera_start"]):
        riga.update(gain=100, offset=50)
    c.execute("DELETE FROM projects")
    c.execute("DELETE FROM nina_camera_start")
    c.commit()
    backup.restore(c, data)
    dopo = client.get(f"{URL}/{client.get(URL).json()['projects'][0]['id']}").json()
    assert dopo["plan"] == prima["plan"]
    assert [tuple(r) for r in c.execute("SELECT * FROM nina_camera_start")] == [
        ("ASI2600MM", "broad", 2)
    ]


def test_a_renamed_camera_keeps_its_start_values(banco):
    client, _, c, camera = banco
    url = "/api/v1/settings/nina/cameras"
    client.put(url, json={"camera_id": camera, "band": "narrow", "binning": 2})
    rigs.follow_piece(c, InstrumentKind.CAMERA, "ASI2600MM", "ZWO ASI2600MM Pro")
    assert [tuple(r) for r in c.execute("SELECT camera, binning FROM nina_camera_start")] == [
        ("ZWO ASI2600MM Pro", 2)
    ]


def test_an_optics_with_the_camera_name_does_not_take_its_start_values(banco):
    """Smart telescope, ottica e camera con un nome: rinominare l'ottica non tocca la camera."""
    client, _, c, camera = banco
    client.put("/api/v1/settings/nina/cameras", json={"camera_id": camera, "band": "broad",
                                                       "binning": 2})  # fmt: skip
    rigs.follow_piece(c, InstrumentKind.OPTICS, "ASI2600MM", "ASI2600MM obiettivo")
    assert [tuple(r) for r in c.execute("SELECT camera, binning FROM nina_camera_start")] == [
        ("ASI2600MM", 2)
    ]
