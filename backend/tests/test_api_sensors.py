"""La rotta della lista dei sensori (planner.md, "Il setup"): gruppi per uso, pronti per il
selettore."""

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app

SENSORS = "/api/v1/planner/sensors"


@pytest.fixture
def client(db_path):
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        yield c


def test_the_list_opens_on_deep_sky_by_default(client):
    body = client.get(SENSORS).json()
    assert [g["use"] for g in body["groups"]] == ["deep_sky", "planetary", "solar", "other"]
    row = next(s for s in body["groups"][0]["sensors"] if s["id"] == "imx571")
    assert row == {
        "id": "imx571",
        "name": "IMX571",
        "pixel_um": 3.76,
        "width_px": 6224,
        "height_px": 4168,
        "width_mm": pytest.approx(23.40, abs=0.01),
        "height_mm": pytest.approx(15.67, abs=0.01),
        "color": "both",
        "url": "https://www.zwoastro.com/product/new-asi2600mm-mc-pro/",
    }


def test_the_solar_system_opens_on_its_use(client):
    body = client.get(SENSORS, params={"first": "solar"}).json()
    assert body["groups"][0]["use"] == "solar"


def test_a_use_outside_the_three_is_refused(client):
    assert client.get(SENSORS, params={"first": "other"}).status_code == 422
    assert client.get(SENSORS, params={"first": "x"}).status_code == 422
