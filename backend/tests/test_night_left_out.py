"""I progetti che il piano non riprende dicono perche' (Issue #169, testi di Marco 21/12), nel
piano per N.I.N.A. con le parole pronte e nella pagina col motivo."""

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.db.connect import connect
from astrolog.site_of import home_site
from astrolog.spine import night_answer, night_plan, night_setup, night_sky
from group_bench import luogo
from night_bench import M31, M42, M81, fatte, progetto, riga, setup

PIANO, PAGINA = "/api/v1/stanotte/piano", "/api/v1/stanotte/piano/pagina"
TEMPI = {
    "slew_min": 3, "filter_s": 8, "dither_s": 20, "download_s": 3, "focus_min": 3, "flip_min": 4,
    "cool_min": 10, "open_min": 0, "warm_min": 5, "close_min": 0, "flat_min": 5, "unpark_min": 1,
    "park_min": 1, "focus_every_h": 2,
}  # fmt: skip
ORE = "M 42 è fuori dal piano: mancano le ore dell'obiettivo."
CENTRO = "M 42 è fuori dal piano: manca l'inquadratura."
FILTRO = "M 42: una riga senza filtro su un setup con ruota, N.I.N.A. userà il filtro montato."


@pytest.fixture
def app(db_path, monkeypatch):
    monkeypatch.setattr("astrolog.api.night_plan.now_iso", lambda: "2026-12-12T15:00:00.000Z")
    conn = connect(db_path)
    luogo(conn)
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        yield client, conn
    conn.close()


def _nominato(conn, key, **campi):
    p = progetto(conn, key, M42, slug="m-42", **campi)
    conn.execute("UPDATE projects SET name = 'M 42' WHERE id = ?", (p,))
    return p


def _detto(client, rig):
    """Avvisi del plugin sui progetti, e le note della pagina."""
    corpo = {"setup_id": rig, "nina": {"lat": 45.5455, "lon": 11.5354}}
    avvisi = client.post(PIANO, json=corpo).json()["avvisi"]
    pagina = client.post(PAGINA, json={"setup_id": rig}).json()
    note = [(x["project_id"], x["name"], x["kind"]) for x in pagina["left_out"]]
    return avvisi, note, pagina["none_high"]


@pytest.fixture
def pronto(app):
    client, conn = app
    rig, key = setup(conn)
    night_setup.write(conn, key, TEMPI)
    return client, conn, rig, key


def test_a_goal_row_without_hours_leaves_the_project_out_and_says_it(pronto):
    client, conn, rig, key = pronto
    p = _nominato(conn, key)
    riga(conn, p, "l", None)
    assert _detto(client, rig) == ([ORE], [(p, "M 42", "no_goal")], False)


def test_no_framing_is_said_and_a_project_says_one_thing(pronto):
    client, conn, rig, key = pronto
    p = _nominato(conn, key)
    conn.execute("UPDATE projects SET ra_deg = NULL, dec_deg = NULL, rotation_deg = NULL")
    assert _detto(client, rig) == ([ORE], [(p, "M 42", "no_goal")], False)
    riga(conn, p, "l", 5)
    assert _detto(client, rig) == ([CENTRO], [(p, "M 42", "no_framing")], False)


def test_a_row_without_filter_is_said_only_with_a_wheel_and_when_it_is_shot(pronto):
    client, conn, rig, key = pronto
    p = _nominato(conn, key)
    riga(conn, p, "", 5)
    assert _detto(client, rig) == ([FILTRO], [(p, "M 42", "no_filter")], False)
    conn.execute("DELETE FROM declarations WHERE entity_type = 'rig'")
    assert _detto(client, rig) == ([], [], False)


def test_projects_with_their_hours_say_nothing(pronto):
    """Finito l'obiettivo non manca niente; finito il progetto, neanche: non e' piu' aperto."""
    client, conn, rig, key = pronto
    fatto = _nominato(conn, key)
    riga(conn, fatto, "l", 2)
    fatte(conn, fatto, "l", 3)
    avvisi, note, nessuno_alto = _detto(client, rig)
    assert (avvisi, note, nessuno_alto) == ([night_answer.Empty.NO_HOURS], [], True)
    aperto = progetto(conn, key, M31, slug="m-31")
    riga(conn, aperto, "l", 2)
    vuoto = progetto(conn, key, M81, slug="m-81")
    conn.execute("UPDATE projects SET finished_at = '2026-12-01T00:00:00Z' WHERE id = ?", (vuoto,))
    assert _detto(client, rig) == ([], [], False)


def test_one_left_out_and_the_others_low_are_both_said(pronto):
    client, conn, rig, key = pronto
    riga(conn, progetto(conn, key, (83.6, -70.0), slug="ngc-2070"), "l", 2)  # never up from here
    p = _nominato(conn, key)
    riga(conn, p, "l", None)
    bassi = night_answer.Empty.NONE_HIGH.format(30)
    assert _detto(client, rig) == ([bassi, ORE], [(p, "M 42", "no_goal")], True)


def test_the_night_carries_who_it_leaves_out(pronto):
    """La stessa riga dal progetto alla risposta: chi resta fuori, col nome dell'oggetto se il
    progetto non ne ha uno suo."""
    _, conn, _, key = pronto
    p = progetto(conn, key, M42, slug="m-42")
    riga(conn, p, "l", None)
    fuori = night_sky.LeftOut(p, "m-42", night_sky.Lack.NO_GOAL)
    assert night_sky.left_out(conn, key) == [fuori]
    site = home_site(conn)
    assert site is not None
    n = night_plan.night(conn, key, site, "2026-12-12")
    assert (n.left_out, n.candidates) == ((fuori,), ())
    assert night_answer._left_out(n, [], True) == [fuori]


def test_another_setup_s_project_is_not_said_here(pronto):
    client, conn, rig, key = pronto
    _, altra = setup(conn, ottica="RedCat 51", camera="ASI533MM")
    riga(conn, _nominato(conn, altra), "l", None)  # before this setup's, in Progetti' order
    mio = progetto(conn, key, M31, slug="m-31")
    detto = "m-31 è fuori dal piano: mancano le ore dell'obiettivo."
    assert _detto(client, rig) == ([detto], [(mio, "m-31", "no_goal")], False)


def test_a_ricerca_ask_says_nothing_of_deep_sky_projects(pronto):
    client, conn, rig, key = pronto
    riga(conn, _nominato(conn, key), "l", None)
    corpo = {"setup_id": rig, "notte": "ricerca", "nina": {"lat": 45.5455, "lon": 11.5354}}
    assert ORE not in client.post(PIANO, json=corpo).json()["avvisi"]
