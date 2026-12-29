"""La cupola senza HTTP: cosa si scrive per la notte, cosa si legge del sito e delle riprese,
e il file che la pagina tiene. Chiamati diretti: la prova dei mutanti non vede dentro una rotta."""

import json
from dataclasses import replace

import pytest
from starlette.requests import Request

from astrolog.api import dome, kept_file, tonight, tonight_sky
from astrolog.catalog import load, sky_chart
from astrolog.catalog.sky_chart import SkyFile
from astrolog.catalog.sky_labels import WHOLE_SKY_DEG, SkyGroup
from astrolog.db.connect import connect
from astrolog.ephemeris import dome as sky_turn
from astrolog.site_of import home_site
from astrolog.spine import sky_objects
from astrolog.spine.sky_objects import SkyObject

ADESSO = "2026-12-28T20:00:00.000Z"


def _chiesto(etag=None):
    intestazioni = [] if etag is None else [(b"if-none-match", etag.encode())]
    return Request({"type": "http", "method": "GET", "path": "/", "headers": intestazioni})


def _mai():
    raise AssertionError("letto un file che la pagina ha gia'")


# ---------------------------------------------------------------- il file tenuto


def test_a_kept_file_comes_with_its_tag_and_is_asked_again():
    r = kept_file.answer(_chiesto(), "abc", "image/png", lambda: b"byte")
    assert (r.status_code, r.body, r.media_type) == (200, b"byte", "image/png")
    assert r.headers["etag"] == '"abc"'
    assert r.headers["cache-control"] == "private, no-cache"
    assert r.headers["x-content-type-options"] == "nosniff"


@pytest.mark.parametrize("etag", ['"abc"', 'W/"abc"'])
def test_a_file_the_page_has_is_neither_read_nor_sent(etag):
    """Anche con l'etichetta indebolita da un proxy che comprime."""
    r = kept_file.answer(_chiesto(etag), "abc", "image/png", _mai)
    assert (r.status_code, r.body) == (304, b"")
    assert r.headers["etag"] == '"abc"'
    assert r.headers["cache-control"] == "private, no-cache"


@pytest.mark.parametrize("etag", ['"altro"', "abc", ""])
def test_another_tag_gets_the_file(etag):
    assert kept_file.answer(_chiesto(etag), "abc", "image/png", lambda: b"x").status_code == 200


@pytest.mark.parametrize("file", list(SkyFile))
def test_a_shipped_file_goes_out_as_it_is(file):
    r = dome._shipped(_chiesto(), file, "image/png")
    assert r.body == (sky_chart.FOLDER / file).read_bytes() == sky_chart.read(file)
    assert r.media_type == "image/png"
    assert r.headers["etag"] == f'"{sky_chart.digest(sky_chart.FOLDER / file)}"'
    assert dome._shipped(_chiesto(r.headers["etag"]), file, "image/png").status_code == 304


# ---------------------------------------------------------------- la notte del sito


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    c.execute(
        "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', 45.5, 11.5, 'Europe/Rome', 1, ?)",
        (ADESSO,),
    )
    c.commit()
    yield c
    c.close()


def _casa(conn):
    casa = home_site(conn)
    assert casa is not None
    return casa


def test_the_dome_s_night_is_the_site_s_noon_to_noon(conn):
    casa = _casa(conn)
    d = tonight_sky.dome_of(casa, "2026-10-24")  # the clock goes back: 25 hours
    vero = sky_turn.night(tonight_sky.night_window("2026-10-24", casa.timezone)[0], 45.5, 11.5, 25)
    assert (d.times[0], d.times[-1]) == ("2026-10-24T10:00:00+00:00", "2026-10-25T11:00:00+00:00")
    assert d.turns == vero.turns
    assert {b.key: (b.ra_deg, b.dec_deg) for b in d.bodies} == vero.tracks


def test_tonight_s_row_is_the_one_of_this_place_and_night(conn, monkeypatch):
    monkeypatch.setattr(tonight, "now_iso", lambda: ADESSO)
    assert tonight.written_tonight(conn, _casa(conn)) is None
    tonight_sky.rebuild(conn, _casa(conn), ADESSO)

    riga = tonight.written_tonight(conn, _casa(conn))

    assert riga is not None
    assert riga["night_date"] == "2026-12-28"
    assert json.loads(riga["sky_json"])["night"] == "2026-12-28"
    assert json.loads(riga["dome_json"])["times"][0] == "2026-12-28T11:00:00+00:00"
    for colonna, valore in [("latitude", 46.0), ("longitude", 12.0), ("timezone", "Europe/Paris")]:
        conn.execute(f"UPDATE sites SET {colonna} = ?", (valore,))  # noqa: S608
        assert tonight.written_tonight(conn, _casa(conn)) is None, colonna
        conn.rollback()
    conn.execute("UPDATE sites SET timezone = NULL")
    assert tonight.written_tonight(conn, _casa(conn)) is None


def test_the_night_starts_at_the_site_s_noon_not_at_greenwich_s(conn, monkeypatch):
    """Alle 12:30 di Roma la notte e' gia' quella nuova; a Greenwich sono le 11:30."""
    tonight_sky.rebuild(conn, _casa(conn), ADESSO)
    monkeypatch.setattr(tonight, "now_iso", lambda: "2026-12-28T11:30:00.000Z")
    riga = tonight.written_tonight(conn, _casa(conn))
    assert riga is not None and riga["night_date"] == "2026-12-28"


@pytest.mark.parametrize("fuso", [None, ""])
def test_without_a_zone_or_a_site_no_sky_is_kept(conn, fuso):
    casa = _casa(conn)
    for dove in (None, replace(casa, timezone=fuso)):
        tonight_sky.rebuild(conn, casa, ADESSO)
        assert conn.execute("SELECT COUNT(*) FROM tonight_sky").fetchone()[0] == 2
        tonight_sky.rebuild(conn, dove, ADESSO)
        assert conn.execute("SELECT COUNT(*) FROM tonight_sky").fetchone()[0] == 0


def test_the_edges_are_the_two_that_count(conn):
    casa = _casa(conn)
    assert dome._edges(conn, casa.id) == {"from_deg": None, "to_deg": None}
    profili = {"low_deg": [1], "high_deg": [2], "from_deg": [3], "to_deg": [4]}
    conn.execute("UPDATE sites SET horizon_window_json = ?", (json.dumps({"profiles": profili}),))
    assert dome._edges(conn, casa.id) == {"from_deg": [3], "to_deg": [4]}


# ---------------------------------------------------------------- le riprese


def test_what_was_shot_is_found_with_its_place(conn, tmp_path):
    voci = [
        {"slug": s, "name": n, "ra": ra, "dec": 10.0, "constellation": "Ori",
         "type_code": "GALAXY", "n": [n.split()], "size_major_arcmin": 30.0,
         "size_minor_arcmin": 20.0, "position_angle_deg": 40.0}
        for s, n, ra in [("m-1", "M 1", 80.0), ("m-2", "M 2", 90.0), ("m-3", "M 3", 95.0)]
    ]  # fmt: skip
    file = tmp_path / "catalogo-prova-1.json"
    file.write_text(json.dumps({"version": "p", "objects": voci}), encoding="utf-8")
    load.load_catalog(conn, file)
    for chiave in ("x1", "x2"):
        conn.execute(
            "INSERT INTO added_objects (key, name, oname, ra_deg, dec_deg, resolver, added_at)"
            " VALUES (?, 'Mio', 'Mio', 100.0, 5.0, 'simbad', ?)",
            (chiave, ADESSO),
        )
    for slug, secondi in [("m-2", 60), ("m-1", 60), ("added:x1", 900), ("body:moon", 9)]:
        conn.execute(
            "INSERT INTO archive_rows (row_key, catalog_slug, frames, integration_s, untimed)"
            " VALUES (?, ?, 4, ?, 1)",
            (slug, slug, secondi),
        )

    trovati = sky_objects.shot(conn)

    assert [(o.key, s.integration_s) for o, s in trovati] == [
        ("added:x1", 900), ("m-1", 60), ("m-2", 60),
    ]  # fmt: skip
    assert trovati[0][0] == SkyObject(
        "added:x1", "Mio", SkyGroup.OTHER, WHOLE_SKY_DEG, 100.0, 5.0, None, None, None
    )
    m1 = trovati[1][0]
    assert (m1.label, m1.group, m1.ra_deg, m1.dec_deg) == ("M 1", SkyGroup.MESSIER, 80.0, 10.0)
    assert (m1.size_major, m1.size_minor, m1.angle_deg) == (30.0, 20.0, 40.0)


def test_a_view_takes_what_enters_its_circle(conn, tmp_path):
    """Il bordo conta: un aggiunto a 5 gradi entra in un cerchio di 5, un oggetto largo 2 gradi
    entra gia' da 6."""
    voci = [{"slug": "m-1", "name": "M 1", "ra": 100.0, "dec": 0.0, "constellation": "Ori",
             "type_code": "GALAXY", "n": [["M", "1"]], "size_major_arcmin": 120.0}]  # fmt: skip
    file = tmp_path / "catalogo-prova-1.json"
    file.write_text(json.dumps({"version": "p", "objects": voci}), encoding="utf-8")
    load.load_catalog(conn, file)
    conn.execute(
        "INSERT INTO added_objects (key, name, oname, ra_deg, dec_deg, resolver, added_at)"
        " VALUES ('x1', 'Mio', 'Mio', 105.0, 0.0, 'simbad', ?)",
        (ADESSO,),
    )

    def visti(ra, raggio, posto=0.0):
        vista = sky_objects.Sight(ra, 0.0, raggio, posto)
        return {o.key: round(sep, 3) for o, sep in sky_objects._near(conn, vista)}

    assert visti(110.0, 5.001) == {"added:x1": 5.0}
    assert visti(110.0, 4.99) == {}
    assert visti(94.0, 5.001) == {"m-1": 6.0}
    assert visti(94.0, 4.99) == {}
    assert visti(100.0, 1.0, WHOLE_SKY_DEG) == {"m-1": 0.0}


def test_an_object_exactly_on_the_edge_is_in(conn, tmp_path):
    voci = [{"slug": "m-1", "name": "M 1", "ra": 0.0, "dec": 0.0, "constellation": "Psc",
             "type_code": "GALAXY", "n": [["M", "1"]]}]  # fmt: skip
    file = tmp_path / "catalogo-prova-1.json"
    file.write_text(json.dumps({"version": "p", "objects": voci}), encoding="utf-8")
    load.load_catalog(conn, file)
    conn.execute(
        "INSERT INTO added_objects (key, name, oname, ra_deg, dec_deg, resolver, added_at)"
        " VALUES ('x1', 'Mio', 'Mio', 0.0, 0.0, 'simbad', ?)",
        (ADESSO,),
    )
    punto = sky_objects.Sight(0.0, 0.0, 0.0, 0.0)
    assert [o.key for o, _ in sky_objects._near(conn, punto)] == ["added:x1", "m-1"]
