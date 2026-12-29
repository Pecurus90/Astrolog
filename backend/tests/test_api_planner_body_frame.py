"""Un corpo nel campo di un setup, la rotta (sistema-solare.md, "Nel campo del setup"). I conti si
provano in `test_body_frame.py`: qui cio' che entra e cio' che esce."""

import datetime as dt
import json

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from astrolog.api import planner_body
from astrolog.api.app import create_app
from astrolog.api.models_planner_body_frame import BodyFrameIn
from astrolog.db.connect import connect
from astrolog.ephemeris import globe
from astrolog.spine import body_frame

pytestmark = pytest.mark.usefixtures("offline")
C925 = {"focal_mm": 2350, "pixel_um": 2.9, "width_px": 1936, "height_px": 1096, "aperture_mm": 235}
# Primo quarto passato da tre giorni: la Luna e' gibbosa.
QUANDO = "2027-02-17T20:00:00+01:00"
CASA = (45.0, 11.0)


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


def _chiedi(conn, corpo, **campi):
    asked = BodyFrameIn.model_validate({"at": QUANDO, "trial": C925, **campi})
    return planner_body.planner_body_frame(corpo, asked, conn)


def _faccia(corpo):
    return globe.globes(corpo, [dt.datetime.fromisoformat(QUANDO)], CASA)[0]


def test_jupiter_in_the_field_of_a_trial_setup(conn):
    r = _chiedi(conn, "jupiter")
    assert (r.rig_id, r.name) == (None, None)
    assert (r.focal_mm, r.focal_ratio) == (2350, 10)
    assert r.pixel_um == pytest.approx(2.9, abs=0.01)
    assert r.scale_arcsec_px == pytest.approx(0.2545, abs=0.001)
    assert r.width_arcsec == pytest.approx(1936 * 0.2545, rel=0.005)
    assert r.height_arcsec == pytest.approx(1096 * 0.2545, rel=0.005)
    assert r.diameter_px == pytest.approx(_faccia("jupiter").diameter_arcsec / r.scale_arcsec_px)
    assert r.fits is True
    assert r.critical.reached is False
    assert r.critical.factor_needed == pytest.approx(1.45, abs=0.01)
    assert r.longest_clip_s == body_frame.longest_clip_s(
        "jupiter", _faccia("jupiter").diameter_arcsec, r.scale_arcsec_px
    )
    assert r.mosaic is None and r.km_per_px is None
    assert {f.key: f.wavelength_nm for f in r.filters}["none"] == 400
    assert len(r.filters) == 10


def test_the_barlow_moves_every_number_and_the_filter_the_critical_ratio(conn):
    nuda, due = _chiedi(conn, "jupiter"), _chiedi(conn, "jupiter", factor=2, filter="ha")
    assert (due.focal_mm, due.focal_ratio) == (4700, 20)
    assert due.scale_arcsec_px == pytest.approx(nuda.scale_arcsec_px / 2)
    assert due.diameter_px == pytest.approx(nuda.diameter_px * 2)
    assert due.critical.ratio == pytest.approx(8.84, abs=0.05)
    assert due.critical.reached is True and due.critical.factor_needed is None


def test_the_moon_does_not_fit_and_says_its_mosaic_and_its_kilometres(conn):
    r = _chiedi(conn, "moon", rotation_deg=20)
    luna = _faccia("moon")
    assert r.fits is False and r.longest_clip_s is None
    assert r.km_per_px == pytest.approx(body_frame.km_per_px(r.scale_arcsec_px, luna.distance_km()))
    atteso = body_frame.mosaic(
        body_frame.Optics(2350, r.scale_arcsec_px, r.width_arcsec, r.height_arcsec, 10),
        "moon",
        body_frame.Disc(luna.diameter_arcsec, luna.lit_fraction, luna.bright_limb_deg),
        body_frame.Mosaic(rotation_deg=20),
    )
    assert r.mosaic is not None
    assert (r.mosaic.cols, r.mosaic.rows, r.mosaic.count) == (
        atteso.cols, atteso.rows, atteso.count,
    )  # fmt: skip
    assert r.mosaic.panels == atteso.panels
    # il rettangolo del sensore sta al centro, girato come i pannelli
    assert r.field == body_frame.field(
        body_frame.Optics(2350, r.scale_arcsec_px, r.width_arcsec, r.height_arcsec, 10), 20
    )


def test_a_zone_and_its_overlap_reach_the_panels(conn):
    zona = {"x0": 0, "y0": -100, "x1": 600, "y1": 100}
    stretta = _chiedi(conn, "sun", mosaic={"zone": zona, "overlap_pct": 0}).mosaic
    larga = _chiedi(conn, "sun", mosaic={"zone": zona, "overlap_pct": 50}).mosaic
    assert stretta is not None and larga is not None
    assert (stretta.cols, stretta.rows, stretta.count) == (2, 1, 2)
    assert (larga.cols, larga.rows, larga.count) == (2, 1, 2)
    assert larga.panels != stretta.panels


def test_a_rig_of_the_gear_answers_with_its_name(conn):
    conn.execute("INSERT INTO rigs (id, focal_mm, created_at) VALUES (1, 400.0, 'now')")
    numeri = {
        "field": {"width": 3.5, "height": 2.5, "missing": None},
        "sampling": {"value": 1.94, "seeing_from": 3.88, "seeing_to": 5.82, "missing": None},
        "focal_ratio": {"value": 5.0, "missing": None},
        "label": {"name": "RedCat · 2600"},
    }
    conn.execute(
        "INSERT OR REPLACE INTO gear_numbers (subject, subject_id, numbers_json)"
        " VALUES ('rig', 1, ?)",
        (json.dumps(numeri),),
    )
    r = _chiedi(conn, "moon", trial=None, rig_id=1)
    assert (r.rig_id, r.name, r.focal_ratio) == (1, "RedCat · 2600", 5.0)
    assert (r.width_arcsec, r.height_arcsec) == (3.5 * 3600, 2.5 * 3600)
    assert r.fits is True and r.mosaic is not None and r.mosaic.count == 1


def test_what_cannot_be_framed_says_why(conn):
    with pytest.raises(HTTPException) as no_rig:
        _chiedi(conn, "moon", trial=None, rig_id=9)
    assert (no_rig.value.status_code, no_rig.value.detail) == (
        404,
        {"code": "no_rig", "rig_id": 9},
    )
    with pytest.raises(HTTPException) as fuori:
        _chiedi(conn, "moon", at="2150-01-01T00:00:00Z")
    assert (fuori.value.status_code, fuori.value.detail) == (422, {"code": "out_of_ephemeris"})
    conn.execute("DELETE FROM sites")
    with pytest.raises(HTTPException) as no_site:
        _chiedi(conn, "moon")
    assert (no_site.value.status_code, no_site.value.detail) == (409, {"code": "no_site"})


@pytest.mark.parametrize("campi", [{"trial": None}, {"rig_id": 1}])
def test_one_setup_and_one_only(campi):
    with pytest.raises(ValidationError, match="serve rig_id oppure trial, uno solo"):
        BodyFrameIn.model_validate({"trial": C925, **campi})


@pytest.mark.parametrize("x", [3601, -3601, float("inf"), float("nan")])
def test_a_zone_off_the_body_is_refused(x):
    zona = {"x0": 0, "y0": 0, "x1": x, "y1": 1}
    with pytest.raises(ValidationError, match="the zone leaves the body"):
        BodyFrameIn.model_validate({"trial": C925, "mosaic": {"zone": zona}})


def test_a_rig_without_its_field_says_which(conn):
    conn.execute("INSERT INTO rigs (id, focal_mm, created_at) VALUES (1, 400.0, 'now')")
    conn.execute(
        "INSERT OR REPLACE INTO gear_numbers (subject, subject_id, numbers_json)"
        " VALUES ('rig', 1, '{}')"
    )
    with pytest.raises(HTTPException) as no_field:
        _chiedi(conn, "moon", trial=None, rig_id=1)
    assert (no_field.value.status_code, no_field.value.detail) == (
        409,
        {"code": "no_field", "rig_id": 1},
    )


def test_the_route_answers_over_http(conn, db_path):
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        r = c.post("/api/v1/planner/bodies/sun/frame", json={"at": QUANDO, "trial": C925})
        assert r.status_code == 200, r.text
        assert r.json()["mosaic"]["count"] > 1
        assert c.post("/api/v1/planner/bodies/pluto/frame", json={"trial": C925}).status_code == 422
