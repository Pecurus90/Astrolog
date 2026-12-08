"""I progetti finiti nell'Archivio (tavola v83, archivio.md): l'etichetta della riga e della
produzione, il filtro «Progetto», la carta Setup della finestra col gesto «È un progetto in corso».

Chi non e' in corso e' finito e resta in Archivio (Marco 8/12): il Finito della prima lettura ha
l'etichetta col mese e nessun progetto da aprire.
"""

import pytest

import test_api_project_offers as offerte
from astrolog.spine import archive_criteria

URL = "/api/v1/archive"
banco = offerte.banco  # the first reading closed: M 31 four frames, M 45 one
_risposte = offerte._risposte


def _righe(client, **query):
    return {o["slug"]: o for o in client.get(URL, params=query).json()["items"]}


def _riga(client, slug="m-31"):
    return _righe(client)[slug]


def _progetto(client):
    _risposte(client, ("m-31", "running"))
    return client.get("/api/v1/projects").json()["projects"][0]["id"]


def test_a_finished_project_labels_its_row_and_production(banco):
    client, _ = banco
    pid = _progetto(client)
    client.patch(f"/api/v1/projects/{pid}", json={"finished": True})

    riga = _riga(client)

    fine = riga["finished"]
    assert (fine["month_only"], fine["project_id"], fine["finished"], fine["productions"]) == (
        False, pid, 1, 1,
    )  # fmt: skip
    assert len(fine["on"]) == 10
    assert riga["productions"][0]["finished"]["project_id"] == pid
    assert _riga(client, "m-45")["finished"] is None


def test_a_first_reading_finito_has_its_month_and_no_project(banco):
    client, _ = banco
    _risposte(client, ("m-31", "finished"))

    fine = _riga(client)["finished"]

    assert (fine["on"], fine["month_only"], fine["project_id"]) == ("2026-09-27", True, None)


def test_raising_the_goal_reopens_and_takes_the_label_off(banco):
    """R1: la riapertura arriva dopo il giro dei derivati, che si rifa'."""
    client, conn = banco
    pid = _progetto(client)
    client.patch(f"/api/v1/projects/{pid}", json={"finished": True})
    alto = [{"panel": 0, "filter": "Ha", "goal_s": 360000.0, "exposure_s": 300.0}]

    client.patch(f"/api/v1/projects/{pid}", json={"goals": alto})

    finiti = "SELECT COUNT(*) FROM archive_finished WHERE finished_on IS NOT NULL"
    assert conn.execute(finiti).fetchone()[0] == 0
    assert "m-31" not in _righe(client)  # aperto: fuori dall'Archivio


@pytest.mark.parametrize("scritte", [False, True], ids=["dal vivo", "tabelle scritte"])
def test_the_project_filter_narrows_and_counts_its_options(banco, scritte):
    client, conn = banco
    _risposte(client, ("m-31", "finished"))
    if scritte:
        archive_criteria.write(conn)
        conn.commit()

    body = client.get(URL).json()
    progetto = next(c for c in body["criteria"] if c["key"] == "project")

    assert [(o["value"], o["rows"]) for o in progetto["options"]] == [("finished", 1), ("none", 1)]
    assert progetto is body["criteria"][-1] or body["criteria"][-1]["key"] == "project"
    assert [o["slug"] for o in client.get(URL, params={"project": "finished"}).json()["items"]] == [
        "m-31"
    ]
    assert [o["slug"] for o in client.get(URL, params={"project": "none"}).json()["items"]] == [
        "m-45"
    ]


def test_the_window_says_each_setup_finished_or_plannable(banco):
    client, _ = banco
    _risposte(client, ("m-31", "finished"))

    m31 = client.get(f"{URL.replace('archive', 'objects')}/m-31").json()
    m45 = client.get(f"{URL.replace('archive', 'objects')}/m-45").json()

    assert m31["rigs"][0]["finished"]["month_only"] is True
    assert m45["rigs"][0]["finished"] is None
    assert (m31["plannable"], m45["plannable"]) == (True, True)
