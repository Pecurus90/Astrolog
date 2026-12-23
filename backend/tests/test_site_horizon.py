"""L'orizzonte del sito: si importa il file di N.I.N.A., si sostituisce, si toglie
(planner.md, "L'orizzonte del sito"). Caricato, conta dove conta l'altezza: le ore visibili di
stanotte e i mesi buoni dei progetti si riscrivono subito.
"""

import codecs
import dataclasses
import datetime as dt

import pytest

from astrolog.clock import now_iso
from astrolog.db import config
from astrolog.ephemeris.target import Target
from astrolog.site_of import home_site
from astrolog.spine import project_ahead, project_seasons, site_horizon
from astrolog.spine.project_sky import Nights, ask_of
from conftest import rows
from test_sites import create

pytestmark = pytest.mark.usefixtures("offline")  # il sito nasce senza chiedere a nessuno

ESEMPIO = b"# File Example\n0 10\n90 20\n180 30\n270 20\n360 10\n"
M42 = (83.8221, -5.3911)  # da 45 gradi Nord culmina a 39,6 gradi
OGGI = dt.date(2026, 12, 6)


def _importa(client, sito, corpo=ESEMPIO, nome="Casa.hrz"):
    return client.put(
        f"/api/v1/sites/{sito}/horizon",
        params={"name": nome},
        content=corpo,
        headers={"content-type": "text/plain"},
    )


def test_a_new_site_has_no_horizon(client_vuoto):
    assert create(client_vuoto)["horizon"] is None


def test_an_imported_file_reads_as_nina_with_its_profile(client_vuoto):
    sito = create(client_vuoto)["id"]

    r = _importa(client_vuoto, sito)

    assert r.status_code == 200, r.text
    oriz = r.json()["horizon"]
    assert oriz["file"]["name"] == "Casa.hrz"
    assert oriz["file"]["points"] == 5
    assert dt.datetime.fromisoformat(oriz["file"]["imported_at"]).tzinfo is not None
    assert oriz["file"]["imported_day"] == "today"
    assert len(oriz["low_deg"]) == 360
    assert oriz["low_deg"][0] == 10
    assert oriz["low_deg"][45] == pytest.approx(15)
    assert oriz["low_deg"][180] == 30
    assert client_vuoto.get("/api/v1/sites").json()["items"][0]["horizon"] == oriz


def test_a_second_file_replaces_the_first(client_vuoto):
    sito = create(client_vuoto)["id"]
    _importa(client_vuoto, sito)

    oriz = _importa(client_vuoto, sito, b"0 2\n180 4\n", "Nuovo.hrz").json()["horizon"]

    assert (oriz["file"]["name"], oriz["file"]["points"], oriz["low_deg"][90]) == (
        "Nuovo.hrz",
        2,
        3,
    )


def test_taking_it_away_leaves_only_the_minimum(client_vuoto):
    sito = create(client_vuoto)["id"]
    _importa(client_vuoto, sito)

    r = client_vuoto.delete(f"/api/v1/sites/{sito}/horizon")

    assert r.status_code == 200
    assert r.json()["horizon"] is None


def test_a_file_without_two_pairs_is_refused_and_the_old_one_stays(client_vuoto):
    sito = create(client_vuoto)["id"]
    _importa(client_vuoto, sito)

    r = _importa(client_vuoto, sito, b"# vuoto\n120 15\n", "Rotto.hrz")

    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "horizon_unreadable"
    assert (
        client_vuoto.get("/api/v1/sites").json()["items"][0]["horizon"]["file"]["name"]
        == "Casa.hrz"
    )


@pytest.mark.parametrize("corpo", [b"\xff\xfe\x00\x00garbage", b"0 5\n\x9090 7\n", b"0\x005\n90 7"])
def test_bytes_that_are_not_text_are_unreadable(client_vuoto, corpo):
    sito = create(client_vuoto)["id"]

    assert _importa(client_vuoto, sito, corpo).json()["detail"]["code"] == "horizon_unreadable"


def test_a_utf16_file_as_notepad_saves_it_reads(client_vuoto):
    sito = create(client_vuoto)["id"]
    corpo = codecs.BOM_UTF16_LE + ESEMPIO.decode().encode("utf-16-le")

    assert _importa(client_vuoto, sito, corpo).json()["horizon"]["file"]["points"] == 5


def test_a_file_too_big_is_refused_before_it_is_read(client_vuoto):
    sito = create(client_vuoto)["id"]

    r = _importa(client_vuoto, sito, b"0 5\n" * (site_horizon.MAX_BYTES // 4 + 1))

    assert r.status_code == 413
    assert r.json()["detail"]["code"] == "too_large"


def test_importing_or_removing_it_is_a_write_of_the_user():
    """Il file delle risposte lo segue (ADR 0017)."""
    from astrolog.api.backup import is_user_write

    assert is_user_write("PUT", "/api/v1/sites/1/horizon")
    assert is_user_write("DELETE", "/api/v1/sites/1/horizon")


def test_a_site_that_does_not_exist_is_404(client_vuoto):
    assert _importa(client_vuoto, 999).status_code == 404
    assert client_vuoto.delete("/api/v1/sites/999/horizon").status_code == 404


def test_a_name_too_long_is_refused(client_vuoto):
    sito = create(client_vuoto)["id"]

    assert _importa(client_vuoto, sito, nome="x" * 121).status_code == 422


# -- i progetti lo leggono ----------------------------------------------------------------------


def _casa(conn):
    return conn.execute(
        "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', 45.0, 11.0, 'Europe/Rome', 1, ?)",
        (now_iso(),),
    ).lastrowid


def _progetto(conn):
    return conn.execute(
        "INSERT INTO projects (catalog_slug, rig_key, ra_deg, dec_deg, rotation_deg, created_at)"
        " VALUES ('m-42', 'o|c|500.0', ?, ?, 0, '2026-11-20T12:00:00+00:00')",
        M42,
    ).lastrowid


def _stanotte(conn, p):
    return rows(conn, "SELECT visible_s FROM project_tonight WHERE project_id = ?", (p,))[0]


def _dicembre(conn, p):
    sql = "SELECT visible_s FROM project_seasons WHERE project_id = ? AND month = 12"
    return rows(conn, sql, (p,))[0]["visible_s"]


def test_a_wall_above_the_object_takes_its_hours_and_its_months(conn):
    """Un muro a 45 gradi tutto intorno: M42, che da 45 gradi Nord non passa i 40, non si vede."""
    sito, p = _casa(conn), _progetto(conn)
    project_ahead.follow(conn, OGGI)
    assert _stanotte(conn, p)["visible_s"] > 2 * 3600
    assert _dicembre(conn, p) > 3 * 3600

    site_horizon.put(conn, sito, "Muro.hrz", b"0 45\n180 45\n")
    project_ahead.follow(conn, OGGI)

    assert _dicembre(conn, p) == 0
    # senza mesi buoni non e' piu' in corso: la carta di stanotte non lo porta
    assert rows(conn, "SELECT 1 FROM project_tonight WHERE project_id = ?", (p,)) == []


def test_a_wall_to_the_south_shortens_tonight_and_not_the_northern_sky(conn):
    """Un muro a 38 gradi da sud-est a sud-ovest: M42 vi passa sopra appena; Capella, a nord,
    non lo incontra mai."""
    sito = _casa(conn)
    site_horizon.set_margin(conn, sito, 0)
    site_horizon.put(conn, sito, "Sud.hrz", b"0 0\n89 0\n90 38\n270 38\n271 0\n")
    prefs = config.read(conn)
    casa, chiara = home_site(conn), dataclasses.replace(home_site(conn), horizon=None)
    notte = "2026-12-06"

    def ore(sito_, target):
        return Nights(sito_, prefs).seen(ask_of(target, None, prefs), notte).visible_s

    orione, capella = Target(*M42), Target(79.1723, 45.998)
    assert 0 < ore(casa, orione) < ore(chiara, orione) / 2
    assert ore(casa, capella) == ore(chiara, capella) > 0


def test_a_low_horizon_under_the_minimum_changes_nothing(conn):
    """Sotto l'altezza minima (30 gradi) vince il minimo: le ore restano quelle."""
    sito, p = _casa(conn), _progetto(conn)
    project_ahead.follow(conn, OGGI)
    prima = (_stanotte(conn, p)["visible_s"], _dicembre(conn, p))

    site_horizon.put(conn, sito, "Basso.hrz", b"0 10\n180 20\n")
    project_ahead.follow(conn, OGGI)

    assert (_stanotte(conn, p)["visible_s"], _dicembre(conn, p)) == prima


def test_taking_the_wall_away_gives_the_hours_back(conn):
    sito, p = _casa(conn), _progetto(conn)
    project_ahead.follow(conn, OGGI)
    prima = _dicembre(conn, p)
    site_horizon.put(conn, sito, "Muro.hrz", b"0 45\n180 45\n")
    project_ahead.follow(conn, OGGI)

    site_horizon.remove(conn, sito)
    project_seasons.refresh(conn, OGGI)

    assert _dicembre(conn, p) == prima
