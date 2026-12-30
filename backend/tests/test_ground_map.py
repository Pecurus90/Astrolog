"""The street map under a strip (eventi.md): OpenStreetMap's tiles pass from here and stay on disk.
No test touches the network: the door is `sky_maps._download`."""

import os
import urllib.error

import pytest
from fastapi.testclient import TestClient

from astrolog import ground_map, sky_maps
from astrolog.api.app import TOKEN_HEADER, create_app
from astrolog.sky_maps import Miss

PNG = b"\x89PNG\r\n\x1a\n a tile"
KEY = "a-key"


class Osm:
    """OpenStreetMap as it answers: a tile, or silent when `off`."""

    def __init__(self):
        self.off = False
        self.tile = PNG
        self.asked: list[str] = []

    def __call__(self, url, dest, timeout_s=None):
        self.asked.append(url)
        if self.off:
            raise urllib.error.URLError("no network")
        dest.write_bytes(self.tile)
        return dest


@pytest.fixture
def osm(monkeypatch):
    fake = Osm()
    monkeypatch.setattr(sky_maps, "_download", fake)
    return fake


@pytest.fixture
def tiles(tmp_path):
    return ground_map.Tiles(tmp_path / "ground")


def test_a_tile_is_asked_once_at_the_address_of_the_policy(osm, tiles):
    assert tiles.read(9, 272, 183) == PNG
    assert tiles.read(9, 272, 183) == PNG
    assert osm.asked == ["https://tile.openstreetmap.org/9/272/183.png"]


@pytest.mark.parametrize(
    ("z", "x", "y"), [(4, 0, 0), (18, 0, 0), (5, 32, 0), (5, 0, 32), (5, -1, 0), (5, 0, -1)]
)
def test_what_is_not_a_tile_is_asked_to_nobody(osm, tiles, z, x, y):
    assert tiles.read(z, x, y) is Miss.NO_TILE
    assert osm.asked == []


@pytest.mark.parametrize(("z", "x", "y"), [(5, 0, 0), (5, 31, 31), (17, 0, 131071)])
def test_the_last_tiles_of_a_zoom_are_there(osm, tiles, z, x, y):
    assert tiles.read(z, x, y) == PNG


def test_after_a_month_it_is_asked_again_and_the_old_one_stays_when_nobody_answers(osm, tiles):
    tiles.read(9, 272, 183)
    file = tiles.folder / "9/272/183.png"
    written = file.stat().st_mtime
    os.utime(file, (written, written - ground_map.KEPT_S + 60))
    tiles.read(9, 272, 183)
    assert len(osm.asked) == 1
    os.utime(file, (written, written - ground_map.KEPT_S - 60))
    osm.off = True
    assert tiles.read(9, 272, 183) == PNG
    assert len(osm.asked) == 2
    osm.off = False
    osm.tile = PNG + b" new"
    # after a failure one waits: the old one, without asking
    assert tiles.read(9, 272, 183) == PNG
    assert len(osm.asked) == 2


def test_a_page_in_place_of_the_tile_is_not_kept(osm, tiles):
    osm.tile = b"<html>log in</html>"
    assert tiles.read(9, 272, 183) is Miss.UNREACHABLE
    assert not (tiles.folder / "9/272/183.png").exists()


def test_the_page_reads_the_tiles_and_who_to_thank(osm, db_path):
    app = create_app(db_path, token=KEY)
    here = {"base_url": "http://localhost", "client": ("127.0.0.1", 50000)}
    with TestClient(app, headers={TOKEN_HEADER: KEY}, **here) as c:
        about = c.get("/api/v1/planner/ground").json()
        assert about == {
            "zoom_min": 5,
            "zoom_max": 17,
            "credit": "© OpenStreetMap contributors",
            "credit_url": "https://www.openstreetmap.org/copyright",
        }
        r = c.get("/api/v1/planner/ground/9/272/183")
        assert (r.status_code, r.content, r.headers["content-type"]) == (200, PNG, "image/png")
        # the place where one lives is nobody else's: a shared cache does not keep it
        assert r.headers["cache-control"].startswith("private")
        gone = c.get("/api/v1/planner/ground/99/0/0")
        assert (gone.status_code, gone.json()["detail"]["code"]) == (404, "no_tile")
        osm.off = True
        down = c.get("/api/v1/planner/ground/9/1/1")
        assert (down.status_code, down.json()["detail"]["code"]) == (504, "map_unreachable")
