"""I progetti del Sistema solare (sistema-solare.md, "Salvato in Progetti"): un corpo con le scelte
del Planner, senza ore; una zona segue il suo posto sul corpo da una notte all'altra."""

import datetime as dt
import math
from dataclasses import replace

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from astrolog.api import solar_projects as rotta
from astrolog.api.app import create_app
from astrolog.api.backup import is_user_write
from astrolog.api.models_solar_projects import SolarProjectEdit, SolarProjectIn
from astrolog.catalog import globes
from astrolog.clock import now_iso
from astrolog.db.connect import connect
from astrolog.ephemeris import globe
from astrolog.spine import backup, rigs, solar_projects
from astrolog.spine.body_frame import PlanetaryFilter, Zone
from astrolog.spine.solar_projects import Choices, Pinned

pytestmark = pytest.mark.usefixtures("offline")
URL = "/api/v1/solar-projects"
CASA = (45.0, 11.0)
# Primo quarto passato da tre giorni; due settimane dopo la Luna mostra un'altra librazione.
QUANDO = "2027-02-17T20:00:00+01:00"
DOPO = "2027-03-26T04:00:00+01:00"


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


@pytest.fixture
def rig(conn):
    """Due setup: il secondo e' quello dei progetti."""
    ids = []
    for ottica, focale in (("Askar 103Apo", 700.0), ("C9.25", 2350.0)):
        o = conn.execute(
            "INSERT INTO instruments(kind, name, created_at) VALUES ('optics', ?, ?)",
            (ottica, now_iso()),
        ).lastrowid
        k = conn.execute(
            "INSERT INTO instruments(kind, name, created_at) VALUES ('camera', ?, ?)",
            (f"Camera {ottica}", now_iso()),
        ).lastrowid
        ids.append(
            conn.execute(
                "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
                " VALUES (?, ?, ?, 1, ?)",
                (o, k, focale, now_iso()),
            ).lastrowid
        )
    conn.commit()
    return ids[1]


def _luna(quando):
    return globe.globes("moon", [dt.datetime.fromisoformat(quando)], CASA)[0]


def _sole(quando):
    return globe.globes("sun", [dt.datetime.fromisoformat(quando)], CASA)[0]


def _adesso(monkeypatch, quando):
    """L'istante di «adesso» per la rotta; un istante chiesto resta quello."""
    vera = rotta.asked_instant
    monkeypatch.setattr(
        rotta, "asked_instant", lambda at: vera(at or dt.datetime.fromisoformat(quando))
    )


def _salva(conn, rig, **campi):
    chiesto = {"body": "jupiter", "rig_id": rig, "at": QUANDO, **campi}
    return rotta.create_solar_project(SolarProjectIn.model_validate(chiesto), conn)


def _mezzo(z):
    return (z.x0 + z.x1) / 2, (z.y0 + z.y1) / 2


# --- un posto sul disco, avanti e indietro


@pytest.mark.parametrize(("x", "y"), [(0, 0), (300, -200), (-512, 640), (5, 900)])
def test_a_place_of_the_moon_goes_back_where_it_was_touched(x, y):
    g = _luna(QUANDO)
    posto = globe.place_on_disc(g, x, y)
    assert posto is not None
    assert globe.point_of_place(g, *posto) == pytest.approx((x, y), abs=1e-6)


def test_a_place_gone_behind_the_limb_stays_on_the_limb():
    g = _luna(QUANDO)
    x, y = globe.point_of_place(g, 0, g.meridian_deg + 100)
    assert math.hypot(x, y) == pytest.approx(g.diameter_arcsec / 2)
    assert x > 0  # la longitudine est della Luna cresce verso ovest nel cielo


def test_every_place_of_a_tilted_globe_is_where_it_is_seen():
    """Un globo inclinato di 40 gradi: chi sta davanti torna al suo luogo, chi sta dietro e' sul
    bordo. Davanti = a meno di un quarto di giro dal centro del disco, misurato sulla corda."""
    g = replace(_luna(QUANDO), latitude_deg=40, meridian_deg=10)

    def verso(lat, lon):
        a, o = math.radians(lat), math.radians(lon)
        return math.cos(a) * math.cos(o), math.cos(a) * math.sin(o), math.sin(a)

    for lat in range(-80, 81, 10):
        for lon in range(-175, 180, 10):
            x, y = globe.point_of_place(g, lat, lon)
            if math.dist(verso(lat, lon), verso(40, 10)) < math.sqrt(2):
                assert globe.place_on_disc(g, x, y) == pytest.approx((lat, lon), abs=1e-6)
            else:
                assert math.hypot(x, y) == pytest.approx(g.diameter_arcsec / 2)


# --- la zona fissata sul corpo


def test_a_zone_of_the_moon_follows_its_crater():
    """Copernico: due settimane dopo la librazione l'ha spostato, la zona lo segue."""
    ora, poi = _luna(QUANDO), _luna(DOPO)
    copernico = next(n for n in globes.moon_names() if n.name == "Copernicus")
    luogo = (copernico.latitude_deg, copernico.longitude_deg)
    x, y = globe.point_of_place(ora, *luogo)
    fissata = solar_projects.pin("moon", ora, Zone(x + 150, y - 90, x - 150, y + 90))
    assert (fissata.latitude_deg, fissata.longitude_deg) == pytest.approx(luogo, abs=1e-4)
    assert fissata.reach == 1
    dopo = solar_projects.unpin("moon", poi, fissata)
    la = globe.point_of_place(poi, *luogo)
    assert _mezzo(dopo) == pytest.approx(la, abs=0.01)
    assert math.dist(la, (x, y)) > 60  # non e' rimasta ferma nel cielo
    misura = poi.diameter_arcsec / ora.diameter_arcsec
    assert dopo.x1 - dopo.x0 == pytest.approx(300 * misura)
    assert dopo.y1 - dopo.y0 == pytest.approx(180 * misura)


def test_a_zone_of_the_sun_keeps_its_place_on_the_disc():
    """Il Sole gira in 27 giorni: cio' che si salva e' il posto sul disco, non la macchia."""
    ora, poi = _sole(QUANDO), _sole("2027-02-24T12:00:00+01:00")
    zona = Zone(100, 200, 500, 700)
    fissata = solar_projects.pin("sun", ora, zona)
    assert -90 < fissata.longitude_deg < 90
    assert _mezzo(solar_projects.unpin("sun", ora, fissata)) == pytest.approx((300, 450), abs=0.01)
    dopo = _mezzo(solar_projects.unpin("sun", poi, fissata))
    assert math.dist(dopo, (300, 450)) < 80  # l'asse si e' girato di poco
    girato = globe.point_of_place(
        poi, fissata.latitude_deg, fissata.longitude_deg + ora.meridian_deg
    )
    assert math.dist(girato, (300, 450)) > 300


def test_a_zone_past_the_limb_comes_back_past_it():
    """Una protuberanza sta fuori dal disco: la zona resta la' fuori."""
    g = _sole(QUANDO)
    r = g.diameter_arcsec / 2
    fissata = solar_projects.pin("sun", g, Zone(-60, -r * 1.2 - 50, 60, -r * 1.2 + 50))
    assert fissata.reach == pytest.approx(1.2)
    x, y = _mezzo(solar_projects.unpin("sun", g, fissata))
    assert (x, y) == pytest.approx((0, -r * 1.2), abs=0.2)
    storta = solar_projects.pin("sun", g, Zone(r, r, r + 90, r + 60))
    assert _mezzo(solar_projects.unpin("sun", g, storta)) == pytest.approx(
        (r + 45, r + 30), abs=0.2
    )


def _scelte(**campi):
    base = Choices("moon", "a|b|1", 1, PlanetaryFilter.NONE, 0, 20, Pinned(9.6, -20.1, 1, 0.2, 0.1))
    return replace(base, **campi)


def test_a_zone_is_called_as_the_crater_in_its_middle():
    assert solar_projects.place_name(_scelte()) == "Copernicus"
    assert solar_projects.place_name(_scelte(zone=None)) is None
    assert solar_projects.place_name(_scelte(body="sun")) is None
    assert solar_projects.place_name(_scelte(zone=Pinned(9.6, -20.1, 1.1, 0.2, 0.1))) is None
    assert solar_projects.place_name(_scelte(zone=Pinned(-60, -53, 1, 0.2, 0.1))) is None


# --- salvare


def test_a_planet_is_saved_with_what_the_planner_showed(conn, rig):
    r = _salva(
        conn, rig, factor=2.5, filter="ir685", rotation_deg=270,
        mosaic={"zone": None, "overlap_pct": 30},
    )  # fmt: skip
    assert r.model_dump(exclude={"created_at"}) == {
        "id": 1,
        "body": "jupiter",
        "rig_id": rig,
        "rig_title": rigs.titles(conn)[rig],
        "factor": 2.5,
        "filter": "ir685",
        "rotation_deg": 270,
        "mosaic": None,  # un pianeta non ha mosaico
        "zone": None,
    }
    assert dt.datetime.fromisoformat(r.created_at).tzinfo is not None
    letto = rotta.solar_project_detail(r.id, conn=conn)
    assert letto == r
    assert solar_projects.rows(conn)[0].choices.rig_key == rigs.key_of(conn, rig)


def test_a_zone_of_the_sun_is_saved_by_its_place_on_the_disc(conn, rig):
    """Dalla rotta: una settimana dopo la zona e' quasi li', non un quarto di giro piu' in la'."""
    zona = {"x0": 100, "y0": 200, "x1": 500, "y1": 700}
    p = _salva(conn, rig, body="sun", mosaic={"zone": zona})
    fissata = solar_projects.rows(conn)[0].choices.zone
    assert fissata is not None
    assert fissata == solar_projects.pin("sun", _sole(QUANDO), Zone(**zona))
    dopo = dt.datetime.fromisoformat("2027-02-24T12:00:00+01:00")
    letta = rotta.solar_project_detail(p.id, dopo, conn).zone
    assert letta is not None
    assert math.dist(_mezzo(letta), (300, 450)) < 80


def test_the_whole_moon_and_a_zone_of_it_are_two_projects(conn, rig, monkeypatch):
    intera = _salva(conn, rig, body="moon", mosaic={"zone": None, "overlap_pct": 20})
    assert intera.mosaic is not None
    assert intera.mosaic.model_dump() == {"overlap_pct": 20, "whole": True, "place": None}
    assert intera.zone is None
    x, y = globe.point_of_place(_luna(QUANDO), 9.6, -20.1)
    zona = {"x0": x - 100, "y0": y - 50, "x1": x + 100, "y1": y + 50}
    una = _salva(conn, rig, body="moon", mosaic={"zone": zona, "overlap_pct": 10})
    assert una.mosaic is not None
    assert una.mosaic.model_dump() == {"overlap_pct": 10, "whole": False, "place": "Copernicus"}
    # salvata, la zona resta dove l'ho disegnata
    assert una.zone is not None
    assert _mezzo(una.zone) == pytest.approx((x, y), abs=0.01)
    # riaperta, sta dov'e' il cratere a quell'ora, vista da casa; senza ora, adesso
    la = pytest.approx(globe.point_of_place(_luna(DOPO), 9.6, -20.1), abs=0.01)
    for at in (dt.datetime.fromisoformat(DOPO), None):
        aperta = rotta.solar_project_detail(una.id, at, conn).zone
        assert aperta is not None
        assert _mezzo(aperta) == la
        _adesso(monkeypatch, DOPO)
    elenco = rotta.solar_project_list(conn).projects
    assert [p.id for p in elenco] == [una.id, intera.id]  # l'ultimo salvato in cima


def test_the_same_choices_are_the_same_project(conn, rig):
    zona = {"x0": -100, "y0": -50, "x1": 100, "y1": 50}
    for campi in (
        {},
        {"filter": "r"},
        {"factor": 2},
        {"rotation_deg": 90},
        {"body": "sun", "mosaic": {"overlap_pct": 20}},
        {"body": "sun", "mosaic": {"overlap_pct": 25}},
        {"body": "sun", "mosaic": {"overlap_pct": 20, "zone": zona}},
        {"body": "sun"},
    ):
        primo = _salva(conn, rig, **campi)
        with pytest.raises(HTTPException) as e:
            _salva(conn, rig, **campi)
        assert e.value.status_code == 409
        assert e.value.detail == {"code": "project_exists", "project_id": primo.id}
    assert len(rotta.solar_project_list(conn).projects) == 8


def test_the_database_itself_refuses_a_double(conn):
    """Due richieste insieme: l'indice tiene anche con le caselle vuote."""
    import sqlite3

    scelte = _scelte(zone=None, overlap_pct=None)
    solar_projects.insert(conn, scelte)
    with pytest.raises(sqlite3.IntegrityError):
        solar_projects.insert(conn, scelte)


def test_a_zone_without_a_side_is_refused(conn, rig):
    for zona in (
        {"x0": 10, "y0": 0, "x1": 10, "y1": 50},
        {"x0": 0, "y0": 5, "x1": 10, "y1": 5},
    ):
        with pytest.raises(HTTPException) as e:
            _salva(conn, rig, body="moon", mosaic={"zone": zona})
        assert (e.value.status_code, e.value.detail) == (422, {"code": "empty_zone"})


def test_only_a_rig_of_attrezzatura_is_saved(conn, rig):
    with pytest.raises(HTTPException) as e:
        _salva(conn, rig + 100)
    assert (e.value.status_code, e.value.detail) == (404, {"code": "rig_not_found"})
    with pytest.raises(ValidationError):
        SolarProjectIn.model_validate({"body": "moon", "rig_id": rig, "trial": {}})
    with pytest.raises(ValidationError):
        SolarProjectIn.model_validate({"body": "moon"})


def test_without_a_home_site_a_zone_is_seen_from_the_middle_of_the_earth(conn, rig):
    conn.execute("DELETE FROM sites")
    conn.commit()
    zona = {"x0": -100, "y0": -50, "x1": 100, "y1": 50}
    r = _salva(conn, rig, body="moon", mosaic={"zone": zona})
    assert r.zone is not None
    assert _mezzo(r.zone) == pytest.approx((0, 0), abs=0.01)
    assert r.zone.x1 == pytest.approx(100, abs=0.01)


# --- cambiare, togliere, seguire il setup


def test_a_project_takes_the_new_choices_of_the_planner(conn, rig):
    primo, secondo = _salva(conn, rig), _salva(conn, rig, filter="r")

    def cambia(chi, **campi):
        chiesto = {"body": "jupiter", "rig_id": rig, "at": QUANDO, **campi}
        return rotta.replace_solar_project(chi, SolarProjectEdit.model_validate(chiesto), conn)

    dopo = cambia(primo.id, factor=2, filter="g")
    assert (dopo.id, dopo.factor, dopo.filter) == (primo.id, 2, "g")
    assert dopo.created_at == primo.created_at
    assert rotta.solar_project_detail(secondo.id, conn=conn) == secondo
    assert cambia(primo.id, factor=2, filter="g") == dopo  # uguale a se stesso, non un doppione
    with pytest.raises(HTTPException) as e:
        cambia(primo.id, filter="r")
    assert e.value.status_code == 409
    assert e.value.detail == {"code": "project_exists", "project_id": secondo.id}
    with pytest.raises(HTTPException) as e:
        cambia(99)
    assert (e.value.status_code, e.value.detail) == (404, {"code": "project_not_found"})


def test_an_update_does_not_move_a_zone_behind_the_limb(conn, rig):
    """Mare Orientale, visto con la librazione giusta; aggiornato quando e' dietro il bordo."""
    in_vista, dietro = "2027-01-12T03:00:00+01:00", "2027-01-01T03:00:00+01:00"
    x, y = globe.point_of_place(_luna(in_vista), -19.4, -92.8)
    zona = {"x0": x - 60, "y0": y - 60, "x1": x + 60, "y1": y + 60}
    p = _salva(conn, rig, body="moon", at=in_vista, mosaic={"zone": zona})
    prima = solar_projects.rows(conn)[0].choices.zone
    letta = rotta.solar_project_detail(p.id, dt.datetime.fromisoformat(dietro), conn).zone

    def aggiorna(**campi):
        chiesto = {
            "body": "moon", "rig_id": rig, "at": dietro, "filter": "r",
            "mosaic": {"zone": letta, "overlap_pct": 30}, **campi,
        }  # fmt: skip
        asked = SolarProjectEdit.model_validate(chiesto)
        r = rotta.replace_solar_project(p.id, asked, conn)
        return r, solar_projects.rows(conn)[0].choices.zone

    r, dopo = aggiorna(same_zone=True)
    assert dopo == prima
    assert (r.filter, r.zone) == ("r", letta)
    assert r.mosaic is not None
    assert (r.mosaic.place, r.mosaic.overlap_pct) == ("Mare Orientale", 30)
    spostata = aggiorna()[1]  # ridisegnata li': vale il posto nuovo, lontano dal vecchio
    assert prima is not None and spostata is not None
    assert abs(spostata.longitude_deg - prima.longitude_deg) > 5
    assert aggiorna(same_zone=True, mosaic=None)[1] is None  # senza mosaico niente zona
    assert aggiorna(same_zone=True, body="sun", mosaic={"zone": zona})[1] != prima


def test_a_project_deleted_is_gone_alone(conn, rig):
    primo, secondo = _salva(conn, rig), _salva(conn, rig, filter="r")
    assert rotta.delete_solar_project(primo.id, conn).project_id == primo.id
    assert [p.id for p in rotta.solar_project_list(conn).projects] == [secondo.id]
    for gesto in (rotta.delete_solar_project, rotta.solar_project_detail):
        with pytest.raises(HTTPException) as e:
            gesto(primo.id, conn=conn)
        assert (e.value.status_code, e.value.detail) == (404, {"code": "project_not_found"})


def test_a_renamed_camera_carries_its_projects(conn, rig):
    _salva(conn, rig)
    conn.execute("UPDATE instruments SET name = 'Nuova' WHERE name = 'Camera C9.25'")
    assert rotta.solar_project_list(conn).projects[0].rig_id is None  # nessuno ha piu' la chiave
    rigs.follow_rename(conn, "Camera C9.25", "Nuova", now_iso())
    letto = rotta.solar_project_list(conn).projects[0]
    assert (letto.rig_id, letto.rig_title) == (rig, rigs.titles(conn)[rig])


# --- il file delle risposte


def test_the_projects_come_back_from_the_answers_file(conn, rig, tmp_path):
    _salva(conn, rig, factor=2.5, filter="ch4")
    zona = {"x0": -100, "y0": -50, "x1": 100, "y1": 50}
    _salva(conn, rig, body="moon", mosaic={"zone": zona})
    prima = solar_projects.rows(conn)
    dati = backup.load(backup.json_text(backup.collect(conn, this_machine=False)))
    assert len(dati["solar_projects"]) == 2
    solo = {"solar_projects": dati["solar_projects"]}
    assert backup.has_answers(solo)
    assert backup.summary(solo)["answers"] == 2

    backup.restore(conn, dati)  # gia' qui: restano loro, col loro numero
    assert solar_projects.rows(conn) == prima

    from astrolog.db.connect import ensure_database

    nuovo = tmp_path / "nuovo.db"
    ensure_database(nuovo)
    altrove = connect(nuovo)
    backup.restore(altrove, dati, this_machine=False)
    tornati = solar_projects.rows(altrove)
    assert sorted((p.choices for p in tornati), key=str) == sorted(
        (p.choices for p in prima), key=str
    )
    assert {p.created_at for p in tornati} == {p.created_at for p in prima}
    altrove.close()


def test_every_gesture_goes_into_the_backup():
    assert is_user_write("POST", URL)
    assert is_user_write("PUT", f"{URL}/3")
    assert is_user_write("DELETE", f"{URL}/3")
    assert not is_user_write("GET", URL)


# --- dalla porta


def test_over_http(conn, rig, db_path):
    conn.commit()
    with TestClient(create_app(db_path), base_url="http://localhost") as client:
        fatto = client.post(URL, json={"body": "saturn", "rig_id": rig})
        assert fatto.status_code == 201
        i = fatto.json()["id"]
        assert client.get(f"{URL}/{i}").json() == fatto.json()
        cambiato = client.put(f"{URL}/{i}", json={"body": "saturn", "rig_id": rig, "factor": 3})
        assert cambiato.json()["factor"] == 3
        assert [p["id"] for p in client.get(URL).json()["projects"]] == [i]
        assert client.get("/api/v1/projects").json()["projects"] == []  # non contano ore ne' mesi
        assert client.delete(f"{URL}/{i}").json() == {"project_id": i, "deleted": True}
        assert client.get(URL).json() == {"projects": []}
