"""La rotta del campo dell'oggetto (planner.md, "Il setup" e "I giudizi"; tavola v84
Planner:940-965): setup di Attrezzatura o di prova, giudizio del campo, forme, campionamento col
seeing previsto delle ore visibili."""

import datetime as dt
import json

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.clock import now_iso
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.site_of import home_tonight
from astrolog.spine import planner_object
from astrolog.spine.project_panels import MOSAIC_MAX
from test_api_planner_list import _prepara

FRAME = "/api/v1/planner/object/{}/frame"
PROVA = {"focal_mm": 530, "pixel_um": 3.76, "width_px": 6248, "height_px": 4176, "aperture_mm": 106}


def _rig(conn):
    conn.execute("INSERT INTO rigs (id, focal_mm, created_at) VALUES (1, 400.0, ?)", (now_iso(),))
    numeri = {
        "field": {"width": 3.5, "height": 2.5, "missing": None},
        "sampling": {"value": 1.94, "seeing_from": 3.88, "seeing_to": 5.82, "missing": None},
        "focal_ratio": {"value": 5.0, "missing": None},
        "label": {"name": "RedCat · 2600"},
    }
    conn.execute(
        "UPDATE gear_numbers SET numbers_json = ? WHERE subject = 'rig' AND subject_id = 1",
        (json.dumps(numeri),),
    )


def _previsione(conn, seeing):
    """Ore di seeing attorno alla finestra di M 31 stanotte, la prima diversa."""
    notte = home_tonight(conn)
    card = planner_object.card(conn, "m-31", altitude_deg=30, moon="none", night=notte)
    assert card is not None and card.window is not None and card.night is not None
    inizio, fine = (dt.datetime.fromisoformat(t) for t in card.window)
    ore, t = [], inizio.replace(minute=0, second=0)
    while t <= fine + dt.timedelta(hours=1):
        ore.append({"at": t.isoformat(), "seeing_arcsec": seeing})
        t += dt.timedelta(hours=1)
    ore[0]["seeing_arcsec"] = 9.0
    conn.execute(
        "INSERT INTO weather_view VALUES (1, ?, ?, ?, ?, '{}')",
        (card.night, config.read(conn).weather_model, now_iso(), json.dumps(ore)),
    )


@pytest.fixture
def client(db_path, tmp_path):
    _prepara(db_path, tmp_path)
    conn = connect(db_path)
    try:
        _rig(conn)
        conn.commit()
    finally:
        conn.close()
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        yield c


def test_a_rig_frames_m31_and_says_it_fits_turned(client):
    body = client.post(FRAME.format("m-31"), json={"rigs": [1], "rotation_deg": 125}).json()
    (s,) = body["setups"]
    assert s["rig_id"] == 1 and s["name"] == "RedCat · 2600" and s["fit"] == "fits"
    assert s["focal_ratio"] == 5.0 and len(s["panels"]) == 1 and len(s["panels"][0]) == 4
    assert len(body["outline"]) == 72
    turned = client.post(FRAME.format("m-31"), json={"rigs": [1], "rotation_deg": 35}).json()
    assert turned["setups"][0]["fit"] == "fits_rotated"


def test_the_mosaic_gives_its_panels_and_whole_field(client):
    body = client.post(FRAME.format("m-31"), json={"rigs": [1], "cols": 2, "rows": 3}).json()
    s = body["setups"][0]
    assert len(s["panels"]) == 6
    assert s["total_width_deg"] == pytest.approx(3.5 * 1.8)
    assert s["total_height_deg"] == pytest.approx(2.5 * 2.6)


def test_the_trial_setup_comes_first_and_is_never_a_rig(client):
    body = client.post(FRAME.format("m-31"), json={"rigs": [1], "trial": PROVA}).json()
    prova, rig = body["setups"]
    assert prova["rig_id"] is None and rig["rig_id"] == 1
    assert prova["scale_arcsec_px"] == pytest.approx(206.265 * 3.76 / 530, rel=1e-3)
    assert prova["focal_ratio"] == pytest.approx(5.0)
    ridotto = client.post(FRAME.format("m-31"), json={"trial": {**PROVA, "factor": 0.8}}).json()[
        "setups"
    ][0]
    assert ridotto["width_deg"] > prova["width_deg"] * 1.2
    # «Virtuale {f} mm» (tavola v84:522): the focal with the reducer, from the API
    assert (prova["focal_mm"], ridotto["focal_mm"]) == (pytest.approx(530), pytest.approx(424))


def test_the_mosaic_limit_is_the_one_cols_and_rows_take(client):
    assert client.post(FRAME.format("m-31"), json={"rigs": [1]}).json()["mosaic_max"] == MOSAIC_MAX
    oltre = {"rigs": [1], "cols": MOSAIC_MAX + 1}
    assert client.post(FRAME.format("m-31"), json=oltre).status_code == 422


def test_without_a_key_the_sampling_has_no_judgement(client):
    body = client.post(FRAME.format("m-31"), json={"rigs": [1]}).json()
    assert body["seeing_state"] == "no_key" and body["seeing_arcsec"] is None
    sampling = body["setups"][0]["sampling"]
    assert sampling["seeing_class"] is None and sampling["bin2_scale"] == pytest.approx(3.88)


def test_with_the_forecast_the_median_of_the_visible_hours_judges(client, db_path):
    conn = connect(db_path)
    try:
        config.write(conn, "meteoblue_key", "prova")
        _previsione(conn, 4.0)
        conn.commit()
    finally:
        conn.close()
    body = client.post(FRAME.format("m-31"), json={"rigs": [1]}).json()
    assert body["seeing_state"] == "known" and body["seeing_arcsec"] == 4.0
    sampling = body["setups"][0]["sampling"]
    assert sampling["seeing_class"] == "ideal"  # 4,0 fra 3,9 e 5,8
    assert sampling["pixel_max_um"] == pytest.approx(2.0 * 400 / 206.265)


def test_an_object_never_visible_has_no_seeing(client, db_path):
    conn = connect(db_path)
    try:
        config.write(conn, "meteoblue_key", "prova")
        conn.commit()
    finally:
        conn.close()
    body = client.post(FRAME.format("ngc-2070"), json={"rigs": [1]}).json()
    assert body["seeing_state"] == "not_visible"
    assert body["setups"][0]["fit"] == "unknown" and body["outline"] == []


def test_errors_say_which(client):
    assert client.post(FRAME.format("nessuno"), json={}).json()["detail"]["code"] == "not_found"
    r = client.post(FRAME.format("m-31"), json={"rigs": [9]})
    assert r.status_code == 404 and r.json()["detail"] == {"code": "no_rig", "rig_id": 9}
    assert client.post(FRAME.format("m-31"), json={"rigs": [1, 1, 1]}).status_code == 422
    assert client.post(FRAME.format("m-31"), json={"overlap_pct": 95}).status_code == 422
    assert client.post(FRAME.format("m-31"), json={"altitude_deg": 200}).status_code == 422


def test_a_rig_without_its_field_is_409(client, db_path):
    conn = connect(db_path)
    try:
        conn.execute(
            "INSERT INTO rigs (id, focal_mm, created_at) VALUES (2, 500.0, ?)", (now_iso(),)
        )
        conn.commit()
    finally:
        conn.close()
    r = client.post(FRAME.format("m-31"), json={"rigs": [2]})
    assert r.status_code == 409 and r.json()["detail"] == {"code": "no_field", "rig_id": 2}
