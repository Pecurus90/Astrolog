"""Un fatto, lo stesso numero su ogni pagina (piano 44.3.2.2.2, difesa 3).

Per ogni grandezza del glossario con una casa, l'elenco e il dettaglio della stessa cosa danno
lo stesso valore: la notte in `GET /nights` e in `GET /nights/{night_id}`, l'oggetto in
`GET /objects` e in `GET /objects/{key}`, il progetto. Due rotte che la arrotondano o la contano
in modo diverso sono due case: rosso. Fra rotte diverse senza un dettaglio comune la stessa
grandezza ha spesso un'altra grana (le ore di un oggetto in una notte, le ore della notte): li'
tengono la colonna casa del glossario e lo strumento `grandezze`.
"""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.clock import now_iso
from astrolog.db.connect import connect
from astrolog.spine import gear_usage
from conftest import insert_frame, sky_solved
from group_bench import ROMA, attrezzo, corri, filtro, luogo, posa, prepara

# The first parent holding tools/: mutmut runs this file from backend/mutants/tests/.
ROOT = next(
    p for p in Path(__file__).resolve().parents if (p / "tools" / "doppioni_codice.py").exists()
)
sys.path.insert(0, str(ROOT / "tools"))

import doppioni_codice  # noqa: E402 - la casa delle righe del glossario e' tools/

ITEMS = 3  # dettagli chiesti per elenco: tre bastano a vedere una formula diversa [T]
# (elenco, dettaglio, campo che dice quale cosa): le pagine che mostrano la stessa cosa due volte
PAIRS = (
    ("/api/v1/nights", "/api/v1/nights/{}", "id"),
    ("/api/v1/archive", "/api/v1/objects/{}", "key"),
    ("/api/v1/projects", "/api/v1/projects/{}", "id"),
)


def _quantities() -> set[str]:
    text = (ROOT / doppioni_codice.GLOSSARY).read_text(encoding="utf-8")
    return {name for row in doppioni_codice.homes(text) for name in row.names}


def _items(node) -> list[dict]:
    """I dizionari di un elenco, a ogni profondita'."""
    if isinstance(node, list):
        return [d for item in node for d in _items(item)]
    if isinstance(node, dict):
        return [node] + [d for value in node.values() for d in _items(value)]
    return []


def disagreements(item: dict, detail: dict, quantities: set[str], where: str) -> list[str]:
    """Le grandezze che l'elenco e il dettaglio dicono diverse."""
    return [
        f"{where} {q}: elenco {item[q]}, dettaglio {detail[q]}"
        for q in sorted(quantities & item.keys() & detail.keys())
        if item[q] != detail[q]
    ]


def _match(detail, field: str, value) -> dict:
    """Nel dettaglio, il dizionario piu' in alto con la stessa identita' dell'elenco."""
    level = [detail]
    while level:
        for node in level:
            if isinstance(node, dict) and node.get(field) == value:
                return node
        level = [c for n in level for c in (n.values() if isinstance(n, dict) else n)]
        level = [c for c in level if isinstance(c, dict | list)]
    return {}


def test_a_detail_rounding_one_quantity_apart_from_its_list_is_red():
    item = {"id": 7, "integration_s": 3600, "untimed": 0}
    detail = {"id": 7, "integration_s": 3599, "untimed": 0, "dark_s": 1}
    assert disagreements(item, detail, {"integration_s", "untimed", "dark_s"}, "/n/7") == [
        "/n/7 integration_s: elenco 3600, dettaglio 3599"
    ]


@pytest.fixture
def notti(db_path):
    """Una notte a Roma con due filtri: l'archivio sintetico non ha sito, e quindi notti."""
    conn = connect(db_path)
    try:
        prepara(conn)
        luogo(conn, ROMA)
        ha, oiii = filtro(conn, "Ha"), filtro(conn, "OIII", "oiii")
        posa(conn, quando="2024-05-18T22:00:00Z", filtro_id=ha, esposizione=600.0, hash_="b1")
        posa(conn, quando="2024-05-18T23:00:00Z", filtro_id=oiii, esposizione=120.0, hash_="b2")
        corri(conn)
        conn.commit()
    finally:
        conn.close()
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        yield c


def _compared(client, pairs, quantities: set[str]) -> tuple[set, list[str]]:
    """Le grandezze confrontate fra elenco e dettaglio, e quelle che non tornano."""
    found, compared = [], set()
    for listing, detail_path, field in pairs:
        items = [d for d in _items(client.get(listing).json()) if d.get(field) is not None]
        for item in items[:ITEMS]:
            where = detail_path.format(item[field])
            detail = _match(client.get(where).json(), field, item[field])
            compared |= {(listing, q) for q in quantities & item.keys() & detail.keys()}
            found += disagreements(item, detail, quantities, where)
    return compared, found


def test_an_object_shows_one_value_in_the_archive_and_on_its_page(client):
    compared, found = _compared(client, PAIRS[1:], _quantities())
    assert ("/api/v1/archive", "integration_s") in compared
    assert found == []


def test_a_night_shows_one_value_in_the_list_and_on_its_page(notti):
    compared, found = _compared(notti, PAIRS[:1], _quantities())
    assert ("/api/v1/nights", "integration_s") in compared
    assert found == []


@pytest.fixture
def progetti(db_path_col_catalogo):
    """M 31 con tre Ha da 300 s risolti e un progetto da un'ora: l'archivio sintetico non ne ha."""
    c = connect(db_path_col_catalogo)
    prepara(c)
    o, k = attrezzo(c, "optics", "Askar 103Apo"), attrezzo(c, "camera", "ASI2600MM")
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
        sky_solved(c, f, 10.6847, 41.2690, width=1.6, height=1.07)
    gear_usage.write(c)
    c.commit()
    with TestClient(create_app(db_path_col_catalogo), base_url="http://localhost") as client:
        body = {"catalog_slug": "m-31", "rig_id": rig, "goals": [{"filter": "Ha", "goal_s": 3600}]}
        assert client.post("/api/v1/projects", json=body).status_code == 201
        yield client
    c.close()


def test_a_project_shows_one_value_in_the_list_and_on_its_page(progetti):
    compared, found = _compared(progetti, PAIRS[2:], _quantities())
    assert ("/api/v1/projects", "untimed") in compared
    assert found == []
