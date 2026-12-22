"""Il piano senza blocchi dice al plugin il perche' (Issue #175, testi di Marco 22/12): una frase
sola, il motivo principale; con un blocco nessuna."""

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.spine import night_setup
from group_bench import luogo
from night_bench import M31, M42, fatte, progetto, riga, setup
from test_night_left_out import PAGINA, PIANO, TEMPI

QUI = {"lat": 45.5455, "lon": 11.5354}
BUIO = "Nessun buio stanotte: niente piano."
BASSI = "Nessun progetto alto più di 30 gradi stanotte."
LUNA = "Niente piano: stanotte la Luna è troppo vicina ai progetti per i loro filtri."
CORTA = "Niente piano: stanotte nessun progetto ha abbastanza tempo per il tempo minimo di ripresa."
VUOTO = "Il piano di stanotte è vuoto: in AstroLog premi Rifai il piano, poi rigenera la sequenza."
FATTI = "Niente piano: nessun progetto ha ore da riprendere."
PANNELLO = "Niente piano: stanotte nessun pannello del mosaico ci sta per intero."
MOTIVI = {BUIO, BASSI, LUNA, CORTA, VUOTO, FATTI, PANNELLO}
PIENA = "2026-12-23"  # full Moon: broadband wants 120 degrees, narrowband 60
BASSO = (83.6, -70.0)  # never up from here


@pytest.fixture
def pronto(db_path, monkeypatch):
    monkeypatch.setattr("astrolog.api.night_plan.now_iso", lambda: "2026-12-12T15:00:00.000Z")
    conn = connect(db_path)
    conn.execute("INSERT INTO filters(name, passband, created_at) VALUES('Ha', 'HA', 'ora')")
    luogo(conn)
    rig, key = setup(conn)
    night_setup.write(conn, key, TEMPI)
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        yield client, conn, rig, key
    conn.close()


def _chiede(client, rig, **corpo):
    """I blocchi, e i motivi fra gli avvisi."""
    piano = client.post(PIANO, json={"setup_id": rig, "nina": QUI, **corpo}).json()
    return piano["blocchi"], [a for a in piano["avvisi"] if a in MOTIVI]


def test_no_project_high_is_said_as_the_page_says_it(pronto):
    client, conn, rig, key = pronto
    riga(conn, progetto(conn, key, BASSO, slug="ngc-2070"), "l", 2)
    assert _chiede(client, rig) == ([], [BASSI])


def test_the_moon_that_keeps_every_row_out_is_the_reason(pronto):
    client, conn, rig, key = pronto
    p = progetto(conn, key, M31, slug="m-31")
    riga(conn, p, "l", 5)
    assert _chiede(client, rig, night_id=PIENA) == ([], [LUNA])
    riga(conn, p, "ha", 5)  # narrowband may shoot nearer: a block, and no reason
    blocchi, motivi = _chiede(client, rig, night_id=PIENA)
    assert blocchi and motivi == []


def test_high_without_moon_but_no_stretch_long_enough(pronto):
    """Alto quanto basta per la proposta, ma l'avvio lungo si mangia il tratto."""
    client, conn, rig, key = pronto
    riga(conn, progetto(conn, key, M42, slug="m-42"), "l", 20)
    night_setup.write(conn, key, {**TEMPI, "open_min": 500})
    config.write(conn, "planner_min_min", 240)
    assert _chiede(client, rig) == ([], [CORTA])


def test_a_dark_shorter_than_the_minimum_is_not_a_low_project(pronto):
    """A 48,4 nord al solstizio il buio dura meno di un'ora, con Vega a 76 gradi."""
    client, conn, rig, key = pronto
    conn.execute("UPDATE sites SET latitude = 48.4")
    riga(conn, progetto(conn, key, (279.23, 38.78), slug="vega"), "l", 5)
    corpo = {"setup_id": rig, "night_id": "2027-06-20"}
    piano = client.post(PIANO, json=corpo).json()
    assert piano["blocchi"] == [] and CORTA in piano["avvisi"] and BASSI not in piano["avvisi"]


def test_a_mosaic_whose_panels_do_not_fit_whole_says_the_panel_or_the_moon(pronto):
    """D9: un pannello piu' lungo della notte non si comincia; con la Luna addosso conta la Luna."""
    client, conn, rig, key = pronto
    riga(conn, progetto(conn, key, M42, slug="m-42", cols=2), "l", 80)
    assert _chiede(client, rig) == ([], [PANNELLO])
    assert _chiede(client, rig, night_id=PIENA) == ([], [LUNA])


def test_a_plan_emptied_by_hand_says_how_to_make_it_again(pronto):
    client, conn, rig, key = pronto
    riga(conn, progetto(conn, key, M42, slug="m-42"), "l", 5)
    for b in client.post(PAGINA, json={"setup_id": rig}).json()["blocks"]:
        client.post(PAGINA, json={"setup_id": rig, "action": "remove", "block_id": b["id"]})
    assert _chiede(client, rig) == ([], [VUOTO])


def test_every_goal_shot_says_no_hours_left(pronto):
    client, conn, rig, key = pronto
    p = progetto(conn, key, M42, slug="m-42")
    riga(conn, p, "l", 2)
    fatte(conn, p, "l", 3)
    assert _chiede(client, rig) == ([], [FATTI])


def test_no_dark_is_said_once_also_when_the_start_descends(pronto):
    """A meta' giugno a 58 gradi nord il buio non arriva: l'avvio scende, il motivo e' il buio."""
    client, conn, rig, key = pronto
    conn.execute("UPDATE sites SET latitude = 58.0")
    riga(conn, progetto(conn, key, M31, slug="m-31"), "l", 5)
    corpo = {"setup_id": rig, "night_id": "2027-06-20"}
    piano = client.post(PIANO, json=corpo).json()
    assert piano["notte"]["avvio"] is not None and piano["blocchi"] == []
    assert [a for a in piano["avvisi"] if a in MOTIVI] == [BUIO]


def test_a_block_taken_out_or_ricerca_have_their_own_word(pronto):
    client, conn, rig, key = pronto
    p = progetto(conn, key, M42, slug="m-42")
    riga(conn, p, "l", 5)
    assert _chiede(client, rig, notte="ricerca") == ([], [])
    blocchi, motivi = _chiede(client, rig)
    assert blocchi and motivi == []
    fatte(conn, p, "l", 6)  # its block is among the dropped ones, and that is said
    assert _chiede(client, rig) == ([], [])
