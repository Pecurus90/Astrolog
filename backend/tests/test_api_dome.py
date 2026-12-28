"""La cupola, le rotte (carta.md): il cielo fisso dal pacchetto, la notte scritta, le mie ore."""

import io
import json

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from astrolog.api import tonight_sky
from astrolog.api.app import create_app
from astrolog.api.models_dome import SkyChart
from astrolog.catalog import load, sky_chart
from astrolog.catalog.sky_labels import SkyGroup
from astrolog.db.connect import connect

pytestmark = pytest.mark.usefixtures("offline")
CARTA, VIA_LATTEA = "/api/v1/sky/chart", "/api/v1/sky/milky-way"
NOTTE, RIPRESI = "/api/v1/sky/night", "/api/v1/sky/shot"
ADESSO = "2026-12-28T20:00:00.000Z"


@pytest.fixture
def carta(client_vuoto):
    r = client_vuoto.get(CARTA)
    assert r.status_code == 200, r.text
    return SkyChart.model_validate(r.json())


def _posto(carta, nome):
    """Una stella per nome: ascensione retta, declinazione, magnitudine."""
    i = next(n.star for n in carta.stars.names if n.name == nome)
    return carta.stars.ra_deg[i], carta.stars.dec_deg[i], carta.stars.magnitude[i]


def test_the_stars_stop_at_six_and_a_half_the_brightest_first(carta):
    s = carta.stars
    assert len(s.ra_deg) == len(s.dec_deg) == len(s.magnitude) == len(s.color_bv) > 8000
    assert s.magnitude == sorted(s.magnitude)
    assert s.magnitude[-1] == 6.5


@pytest.mark.parametrize(
    ("nome", "ra", "dec", "mag"),
    # SIMBAD, ICRS J2000, V
    [("Sirius", 101.287, -16.716, -1.46), ("Vega", 279.235, 38.784, 0.03),
     ("Polaris", 37.955, 89.264, 2.02), ("Alula Australis", 169.546, 31.529, 4.33)],
)  # fmt: skip
def test_a_star_is_where_simbad_says(carta, nome, ra, dec, mag):
    assert _posto(carta, nome) == pytest.approx((ra, dec, mag), abs=0.06)


def test_a_number_or_a_companion_is_not_a_star_s_name(carta):
    nomi = [n.name for n in carta.stars.names]
    assert len(nomi) == len(set(nomi)) > 400
    assert not [n for n in nomi if any(c.isdigit() for c in n) or n.endswith(" B")]


def test_the_figures_are_the_iau_s_eighty_eight(carta):
    """Ogni vertice e' una stella della carta; Orione passa per Rigel e Betelgeuse."""
    assert len({c.code for c in carta.constellations}) == len(carta.constellations) == 88
    stelle = set(zip(carta.stars.ra_deg, carta.stars.dec_deg, strict=True))
    assert not [c.code for c in carta.constellations
                if any(p not in stelle for line in c.lines for p in line)]  # fmt: skip
    orione = next(c for c in carta.constellations if c.code == "Ori")
    vertici = {p for line in orione.lines for p in line}
    assert {_posto(carta, "Rigel")[:2], _posto(carta, "Betelgeuse")[:2]} <= vertici
    assert orione.brightest == _posto(carta, "Rigel")[2]


def test_a_constellation_s_name_stays_on_its_figure(carta):
    """Il Serpente e' in due pezzi con Ofiuco in mezzo: il nome sta sulla testa. Pegaso sta a
    cavallo delle 23 ore, l'Orsa Minore gira intorno al polo."""
    posti = {c.code: (c.label_ra_deg, c.label_dec_deg) for c in carta.constellations}
    assert posti["Ser"] == pytest.approx((237, 9), abs=3)
    assert posti["Peg"] == pytest.approx((341, 22), abs=3)
    assert posti["UMi"][1] > 75


def test_the_ecliptic_crosses_the_equator_and_reaches_the_solstices(carta):
    linea = carta.ecliptic
    assert linea[0] == linea[-1] == (0, 0)
    assert max(d for _, d in linea) == pytest.approx(23.439, abs=0.001)
    assert max(linea, key=lambda p: p[1])[0] == pytest.approx(90)


def test_the_milky_way_is_the_right_way_round(client_vuoto):
    """Da 0 a 360 gradi da sinistra a destra, nord in alto: il Sagittario e la Nube di Magellano
    sono chiari dove stanno, i loro specchi no."""
    r = client_vuoto.get(VIA_LATTEA)
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    luce = np.asarray(Image.open(io.BytesIO(r.content)))
    alto, largo = luce.shape

    def in_cielo(ra, dec):
        y, x = int((90 - dec) / 180 * alto), int(ra / 360 * largo)
        return luce[y - 3 : y + 4, x - 3 : x + 4].mean()

    for ra, dec in [(271, -28), (80.9, -69.4)]:
        assert in_cielo(ra, dec) > 120
        assert in_cielo(360 - ra, dec) < in_cielo(ra, dec) / 1.5
        assert in_cielo(ra, -dec) < in_cielo(ra, dec) / 1.5
    assert in_cielo(192.9, 27.1) < 5  # the galactic pole


def test_the_page_keeps_the_fixed_sky(client_vuoto):
    """Il cielo fisso non si riscarica a ogni apertura: 304 finche' il file e' quello."""
    for rotta in (CARTA, VIA_LATTEA):
        prima = client_vuoto.get(rotta)
        dopo = client_vuoto.get(rotta, headers={"If-None-Match": prima.headers["etag"]})
        assert (dopo.status_code, dopo.content) == (304, b"")
        assert client_vuoto.get(rotta, headers={"If-None-Match": '"altro"'}).status_code == 200


def test_the_fixed_sky_names_its_sources():
    testo = (sky_chart.FOLDER / "NOTICE").read_text(encoding="utf-8")
    for fonte in ("HYG", "CC BY-SA 4.0", "Stellarium", "NASA"):
        assert fonte in testo


# ---------------------------------------------------------------- la notte


def _casa(client, **altro):
    r = client.post(
        "/api/v1/sites",
        json={"name": "Vicenza", "latitude": 45.5455, "longitude": 11.5354, "is_default": True,
              **altro},
    )  # fmt: skip
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture
def adesso(monkeypatch):
    for casa in ("astrolog.api.tonight_sky", "astrolog.api.tonight"):
        monkeypatch.setattr(f"{casa}.now_iso", lambda: ADESSO)


def test_without_a_site_there_is_no_night_to_turn(client_vuoto):
    d = client_vuoto.get(NOTTE).json()
    assert d["state"] == "no_site"
    assert (d["night"], d["site"], d["times"], d["bodies"]) == (None, None, [], [])
    assert d["timezone"] is None


@pytest.mark.usefixtures("adesso")
def test_the_night_of_the_home_site_is_read_not_computed(client_vuoto, monkeypatch):
    _casa(client_vuoto)

    def guasto(*_a, **_k):
        raise AssertionError("la lettura ha calcolato il cielo")

    monkeypatch.setattr("astrolog.ephemeris.dome.night", guasto)
    d = client_vuoto.get(NOTTE).json()

    assert (d["state"], d["night"], d["site"]) == ("ready", "2026-12-28", "Vicenza")
    assert d["timezone"] == "Europe/Rome"  # the page writes the time bar's hours in it
    assert d["times"][0] == "2026-12-28T11:00:00+00:00"  # noon in Rome
    assert d["times"][-1] == "2026-12-29T11:00:00+00:00"
    assert len(d["turns"]) == len(d["times"])
    assert " ".join(b["key"] for b in d["bodies"]) == (
        "sun moon mercury venus mars jupiter saturn uranus neptune"
    )
    # the Sun at the end of December, the Moon that has run about 13 degrees
    sole, luna = d["bodies"][:2]
    assert sole["ra_deg"][0] == pytest.approx(277, abs=1)
    assert sole["dec_deg"][0] == pytest.approx(-23.3, abs=0.2)
    assert 9 < (luna["ra_deg"][-1] - luna["ra_deg"][0]) % 360 < 18


@pytest.mark.usefixtures("adesso")
def test_a_night_not_written_yet_says_so(client_vuoto, db_path):
    _casa(client_vuoto)
    conn = connect(db_path)
    conn.execute("DELETE FROM tonight_sky")
    conn.commit()
    conn.close()

    d = client_vuoto.get(NOTTE).json()

    assert (d["state"], d["night"], d["site"], d["turns"]) == ("pending", None, "Vicenza", [])


@pytest.mark.usefixtures("adesso")
def test_the_edges_come_with_their_margin(client_vuoto, db_path):
    """I due bordi col margine, un valore per grado; senza bordi, niente."""
    _casa(client_vuoto)
    senza = client_vuoto.get(NOTTE).json()
    assert (senza["from_deg"], senza["to_deg"]) == (None, None)
    conn = connect(db_path)
    profili = {"low_deg": [10] * 360, "high_deg": [60] * 360,
               "from_deg": [12] * 360, "to_deg": [58] * 359 + [None]}  # fmt: skip
    conn.execute(
        "UPDATE sites SET horizon_window_json = ?",
        (json.dumps({"floor": None, "ceiling": None, "profiles": profili}),),
    )
    conn.commit()
    conn.close()

    d = client_vuoto.get(NOTTE).json()

    assert d["from_deg"] == [12] * 360
    assert d["to_deg"] == [58] * 359 + [None]


@pytest.mark.usefixtures("adesso")
def test_both_nights_are_written_with_their_own_dome(client_vuoto, db_path):
    """A mezzogiorno la cupola passa alla notte dopo, gia' scritta."""
    _casa(client_vuoto)
    conn = connect(db_path)
    righe = conn.execute("SELECT night_date, dome_json FROM tonight_sky ORDER BY 1").fetchall()
    conn.close()
    inizi = [(r[0], json.loads(r[1])["times"][0][:10]) for r in righe]
    assert inizi == [("2026-12-28", "2026-12-28"), ("2026-12-29", "2026-12-29")]
    assert tonight_sky.COLUMNS[-1] == "dome_json"


# ---------------------------------------------------------------- le mie riprese


@pytest.fixture
def ripresi(db_path, tmp_path):
    voci = [
        {"slug": s, "name": n, "ra": ra, "dec": dec, "constellation": "Ori", "type_code": "GALAXY",
         "n": [n.split()], "size_major_arcmin": lato}
        for s, n, ra, dec, lato in [
            ("m-42", "M 42", 83.8, -5.4, 90.0), ("m-31", "M 31", 10.7, 41.3, 190.0),
            ("ngc-1", "NGC 1", 1.8, 27.7, None), ("m-1", "M 1", 83.6, 22.0, 6.0),
        ]
    ]  # fmt: skip
    file = tmp_path / "catalogo-prova-1.json"
    file.write_text(json.dumps({"version": "prova-1", "objects": voci}), encoding="utf-8")
    conn = connect(db_path)
    load.load_catalog(conn, file)
    conn.execute(
        "INSERT INTO added_objects (key, name, oname, ra_deg, dec_deg, resolver, added_at)"
        " VALUES ('x1', 'Mio', 'Mio', 100.0, 5.0, 'simbad', ?)",
        (ADESSO,),
    )
    conn.commit()
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        for riga, slug, frame, secondi, muti in [
            ("a", "m-42", 40, 7200, 0), ("b", "m-31", 10, 36000, 0), ("c", "ngc-1", 5, None, 5),
            ("d", "added:x1", 3, 900, 0), ("e", "body:moon", 9, 90, 0),
        ]:  # fmt: skip
            conn.execute(
                "INSERT INTO archive_rows (row_key, catalog_slug, frames, integration_s, untimed)"
                " VALUES (?, ?, ?, ?, ?)",
                (riga, slug, frame, secondi, muti),
            )
        conn.commit()
        conn.close()
        yield c.get(RIPRESI).json()["objects"]


def test_what_i_shot_comes_with_its_hours_the_most_first(ripresi):
    """Ogni oggetto ripreso col suo posto; la Luna no, che un posto fisso non ce l'ha, e M 1 mai
    ripreso nemmeno."""
    assert [(o["label"], o["integration_s"]) for o in ripresi] == [
        ("M 31", 36000), ("M 42", 7200), ("Mio", 900), ("NGC 1", 0),
    ]  # fmt: skip
    m31 = ripresi[0]
    assert (m31["key"], m31["group"]) == ("m-31", SkyGroup.MESSIER)
    assert (m31["ra_deg"], m31["dec_deg"], m31["size_major_arcmin"]) == (10.7, 41.3, 190.0)


def test_an_object_whose_frames_do_not_say_their_time_says_it(ripresi):
    """Zero ore e «non lo sappiamo» non sono la stessa cosa."""
    muto = ripresi[-1]
    assert (muto["frames"], muto["untimed"]) == (5, 5)


def test_the_whole_sky_asks_the_same_route_as_the_photo(db_path_col_catalogo):
    """La cupola chiede gli oggetti di `/sky/objects` su tutto il cielo: il catalogo vero, un posto
    di 6 gradi, non tutti e 22.000 e da un polo all'altro."""
    q = {"ra_deg": 0, "dec_deg": 0, "radius_deg": 180, "spacing_deg": 6,
         "group": [str(g) for g in SkyGroup]}  # fmt: skip
    with TestClient(create_app(db_path_col_catalogo), base_url="http://localhost") as c:
        visti = c.get("/api/v1/sky/objects", params=q).json()["objects"]
    assert 100 < len(visti) < 2000
    assert min(o["dec_deg"] for o in visti) < -60
    assert max(o["dec_deg"] for o in visti) > 60
