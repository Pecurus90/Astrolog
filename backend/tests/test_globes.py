"""Le mappe dei corpi e i nomi della Luna (sistema-solare.md, "Le immagini"): i file spediti e le
loro longitudini, provati su cio' che si riconosce."""

import datetime as dt
import io
import json

import numpy as np
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from PIL import Image

from astrolog.api import planner_globes
from astrolog.api.app import create_app
from astrolog.catalog import globes
from astrolog.catalog.globes import GlobeFile
from astrolog.db.connect import connect
from astrolog.ephemeris import globe

pytestmark = pytest.mark.usefixtures("offline")
MAPPE = "/api/v1/planner/globes"
CASA = (45.0, 11.0)
ORA = dt.datetime(2027, 2, 20, 21, tzinfo=dt.UTC)


def _mappa(file):
    with Image.open(io.BytesIO(globes.read(file))) as im:
        return np.asarray(im.convert("RGB")).astype(float)


def _attorno(a, lat, lon, raggio=1.5):
    """La luce media di una zona della mappa, fra -180 e 180 a est."""
    alto, largo = a.shape[:2]
    g = alto / 180
    y, x, r = round((90 - lat) * g), round((lon + 180) * g), max(1, round(raggio * g))
    return a[y - r : y + r + 1, x - r : x + r + 1].mean(axis=(0, 1))


@pytest.mark.parametrize("file", [f for f in GlobeFile if f != GlobeFile.RINGS])
def test_a_map_is_twice_as_wide_as_high_and_has_no_holes(file):
    a = _mappa(file)
    assert a.shape[1] == 2 * a.shape[0] >= 1024
    assert (a.max(axis=2) > 8).mean() > 0.999


@pytest.mark.parametrize(
    ("file", "chiaro", "scuro"),
    [
        # gli altopiani a est di Descartes contro il Mare Cognitum, che sta dall'altra parte
        (GlobeFile.MOON, (-10, 20), (-10, -22)),
        # Arabia contro Syrtis Major (8 N, 70 E)
        (GlobeFile.MARS, (20, 25), (8, 70)),
    ],
)
def test_the_longitudes_of_a_map_are_the_real_ones(file, chiaro, scuro):
    a = _mappa(file)
    assert _attorno(a, *chiaro).mean() > _attorno(a, *scuro).mean() * 1.3
    # allo specchio non tornerebbe
    specchio = a[:, ::-1]
    assert not _attorno(specchio, *chiaro).mean() > _attorno(specchio, *scuro).mean() * 1.3


def test_the_red_spot_of_the_map_is_at_longitude_zero():
    rosso = {lon: _attorno(_mappa(GlobeFile.JUPITER), -20, lon, 3) for lon in (0, -40, 40, 120)}
    eccesso = {lon: c[0] - c[2] for lon, c in rosso.items()}
    assert eccesso[0] > 1.5 * max(v for lon, v in eccesso.items() if lon)


def test_every_picture_says_who_to_thank_and_the_notice_has_it():
    assert set(globes.CREDITS) == set(GlobeFile)
    notice = (globes.FOLDER / "NOTICE").read_text(encoding="utf-8")
    assert all(f.value in notice for f in GlobeFile) and "moon-names.json" in notice


@pytest.mark.parametrize(
    ("lat", "lon", "nome"),
    [
        (9.62, -20.08, "Copernicus"),
        (-43.3, -11.22, "Tycho"),
        (18, 59, "Mare Crisium"),
        # un cratere dentro un mare e' il cratere
        (14.57, 54.72, "Picard"),
        # la Gazetteer mette Aepinus vicino al polo, oltre il quale la longitudine salta
        (87.95, -109.7, "Aepinus"),
    ],
)
def test_a_click_finds_the_smallest_feature_that_holds_it(lat, lon, nome):
    trovato = globes.moon_name_at(lat, lon)
    assert trovato is not None
    assert trovato.name == nome


def test_a_small_crater_answers_from_around_it_and_an_empty_place_says_nothing():
    linne = next(n for n in globes.moon_names() if n.name == "Linn\u00e9")
    assert linne.diameter_km < 5
    vicino = globes.moon_name_at(linne.latitude_deg + 0.4, linne.longitude_deg)
    assert vicino is not None and vicino.name == linne.name
    vuoti = [globes.moon_name_at(lat, 10.0) for lat in range(-80, -20, 3)]
    assert None in vuoti


def test_the_names_have_no_lettered_craters_and_every_longitude_is_within_half_a_turn():
    nomi = globes.moon_names()
    assert len(nomi) > 1500
    assert not [n for n in nomi if n.name.startswith("Copernicus ")]
    assert all(-180 <= n.longitude_deg < 180 and abs(n.latitude_deg) <= 90 for n in nomi)


def _punto(lat, lon, quando=ORA):
    """Dove si vede un punto della Luna, in secondi verso ovest e verso sud: il conto inverso."""
    g = globe.globes("moon", [quando], CASA)[0]
    b, f, d = np.radians([g.latitude_deg, lat, lon - g.meridian_deg])
    destra = np.cos(f) * np.sin(d)
    su = np.sin(f) * np.cos(b) - np.cos(f) * np.sin(b) * np.cos(d)
    p, r = np.radians(g.axis_deg), g.diameter_arcsec / 2
    est, nord = su * np.sin(p) - destra * np.cos(p), su * np.cos(p) + destra * np.sin(p)
    return -est * r, -nord * r


@pytest.mark.parametrize(("lat", "lon"), [(9.62, -20.08), (-43.3, -11.2), (17, 59), (60, -40)])
def test_a_place_on_the_disc_is_the_place_on_the_moon(lat, lon):
    g = globe.globes("moon", [ORA], CASA)[0]
    assert globe.place_on_disc(g, *_punto(lat, lon)) == pytest.approx((lat, lon), abs=1e-6)


def test_the_limb_is_on_the_disc_and_nothing_past_it():
    """Un clic proprio sul bordo si arrotonda di qua o di la', mai in un errore."""
    dritta = globe.Globe(1, 20, 1, 0, 0, 0, 0, 0, 0, 0)
    assert globe.place_on_disc(dritta, 10, 0) == pytest.approx((0, 90))
    assert globe.place_on_disc(dritta, 10.001, 0) is None
    storta = globe.Globe(1, 1900, 1, 0, 0, 0, 20, 0, 0, 0)
    for t in np.linspace(0, 2 * np.pi, 500):
        globe.place_on_disc(storta, 950 * np.cos(t), 950 * np.sin(t))
    for x in (1e200, float("inf"), float("nan")):
        assert globe.place_on_disc(storta, x, 0) is None


@pytest.mark.parametrize(
    ("da", "a", "gradi"),
    [
        ((0, 0), (0, 10), 10),
        ((10, 0), (-20, 0), 30),
        # a 60 gradi un grado di longitudine vale mezzo grado
        ((60, 0), (60, 1), 0.5),
        ((60, 0), (60, 180), 60),
        ((0, 0), (0, 180), 180),
        ((0, 170), (0, -170), 20),
    ],
)
def test_two_places_are_as_far_as_the_great_circle_says(da, a, gradi):
    luogo = globes.MoonName("prova", *da, 10)
    assert globes._apart_deg(luogo, *a) == pytest.approx(gradi, abs=0.001)


def test_a_crater_reaches_its_rim_and_no_further():
    """Copernicus, 96 km: 48 km dal centro sono 1,58 gradi verso nord."""
    centro = globes.moon_name_at(9.62, -20.08)
    assert centro is not None and centro.name == "Copernicus"
    raggio = centro.diameter_km / 2 / 30.323
    dentro = globes.moon_name_at(centro.latitude_deg + raggio * 0.98, centro.longitude_deg)
    fuori = globes.moon_name_at(centro.latitude_deg + raggio * 1.02, centro.longitude_deg)
    assert dentro is not None and dentro.name == "Copernicus"
    assert fuori is None or fuori.name != "Copernicus"


def test_the_disc_has_the_seas_where_one_sees_them():
    """Mare Crisium sta verso ovest nel cielo, a destra; Tycho in basso; fuori dal disco niente."""
    assert _punto(17, 59)[0] > 500
    assert _punto(-43.3, -11.2)[1] > 400
    g = globe.globes("moon", [ORA], CASA)[0]
    assert globe.place_on_disc(g, 0, g.diameter_arcsec / 2 + 1) is None
    assert globe.place_on_disc(g, 0, 0) == pytest.approx(
        (g.latitude_deg, (g.meridian_deg + 180) % 360 - 180)
    )


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    c.execute(
        "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', 45.0, 11.0, 'Europe/Rome', 1, 'now')"
    )
    c.commit()
    yield c
    c.close()


def test_a_click_on_the_moon_says_its_name(conn):
    x, y = _punto(9.62, -20.08)
    r = planner_globes.planner_moon_name(x, y, ORA, conn)
    assert r.feature is not None and r.feature.name == "Copernicus"
    assert planner_globes.planner_moon_name(5000, 0, ORA, conn).feature is None
    conn.execute("DELETE FROM sites")
    with pytest.raises(HTTPException) as senza:
        planner_globes.planner_moon_name(x, y, ORA, conn)
    assert (senza.value.status_code, senza.value.detail) == (409, {"code": "no_site"})


def test_the_maps_over_http_with_their_credit_and_once_only(client_vuoto):
    r = client_vuoto.get(MAPPE).json()
    assert [m["key"] for m in r["maps"]] == [
        "moon", "mercury", "mars", "jupiter", "saturn", "rings",
    ]  # fmt: skip
    assert 1 < r["rings_from"] < r["rings_to"] < 2.5
    for m in r["maps"]:
        assert m["credit"]
        file = client_vuoto.get(m["url"])
        assert file.status_code == 200
        assert file.headers["content-type"] == (
            "image/png" if m["key"] == "rings" else "image/webp"
        )
        di_nuovo = client_vuoto.get(m["url"], headers={"If-None-Match": file.headers["etag"]})
        assert di_nuovo.status_code == 304
    assert client_vuoto.get(MAPPE + "/NOTICE").status_code == 422


def test_the_names_file_is_the_builder_s_shape():
    righe = json.loads((globes.FOLDER / "moon-names.json").read_text(encoding="utf-8"))
    assert all(len(r) == 4 for r in righe)


def test_the_click_goes_through_the_app(conn, db_path):
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        r = c.get("/api/v1/planner/moon/name", params={"x": 0, "y": 0})
        assert r.status_code == 200 and "feature" in r.json()
