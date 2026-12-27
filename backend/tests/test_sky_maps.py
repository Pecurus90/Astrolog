"""Il cielo fotografato (carta.md, ADR 0006 e 0057): le tessere passano da qui e restano sul disco.

Nessuna prova tocca il CDS: `_download` e' finto, e conta quante volte lo si chiama."""

import os
import urllib.error

import pytest
from fastapi.testclient import TestClient

from astrolog import sky_maps
from astrolog.api.app import TOKEN_HEADER, create_app
from astrolog.db.paths import cache_dir
from astrolog.sky_maps import Miss, SkyMap

CHIAVE = "gettone-di-prova"
JPEG = b"\xff\xd8\xff\xe0 una tessera"
PNG = b"\x89PNG\r\n\x1a\n una tessera"
PROPRIETA = b"creator_did = ivo://CDS/P/DSS2/color\nhips_order = 9\n"
TESSERA = "Norder6/Dir0/Npix2710.jpg"


class Cds:
    """Il CDS finto: risponde coi `file`, 404 su cio' che non ha, muto quando `spento`."""

    def __init__(self):
        self.file = {TESSERA: JPEG, "properties": PROPRIETA}
        self.spento = False
        self.chiesti: list[str] = []

    def __call__(self, url, dest, **_):
        self.chiesti.append(url)
        if self.spento:
            raise urllib.error.URLError("nessuna rete")
        for nome, dati in self.file.items():
            if url.endswith("/" + nome):
                dest.write_bytes(dati)
                return dest
        raise urllib.error.HTTPError(url, 404, "Not Found", None, None)


@pytest.fixture
def cds(monkeypatch):
    finto = Cds()
    monkeypatch.setattr(sky_maps, "_download", finto)
    return finto


@pytest.fixture
def tiles(tmp_path):
    return sky_maps.Tiles(tmp_path / "hips")


@pytest.mark.parametrize(
    ("percorso", "vale"),
    [
        ("properties", True),
        ("Moc.fits", True),
        ("Norder3/Allsky.jpg", True),
        (TESSERA, True),
        ("Norder6/Dir40000/Npix49151.jpg", True),  # l'ultima dell'ordine 6: 12 * 4^6 - 1
        ("Norder6/Dir40000/Npix49152.jpg", False),
        ("Norder6/Dir10000/Npix2710.jpg", False),  # la cartella non e' la sua
        ("Norder9/Dir0/Npix1.jpg", True),
        ("Norder10/Dir0/Npix1.jpg", False),  # DSS2 si ferma all'ordine 9
        ("Norder6/Dir0/Npix2710.png", False),  # non e' il suo formato
        ("Norder6/Dir0/../../segreto.jpg", False),
        ("../properties", False),
        ("Norder6/Dir0/Npix2710.jpg\n", False),
        ("index.html", False),
        ("", False),
    ],
)
def test_only_a_file_a_hips_has_is_asked(percorso, vale):
    """Il proxy non e' aperto: host fissi, e solo i nomi che la specifica HiPS da' ai suoi file."""
    assert (sky_maps.address(SkyMap.DSS2, percorso) is not None) is vale


def test_a_tile_is_asked_at_its_map_s_address():
    assert sky_maps.address(SkyMap.DSS2, TESSERA) == (
        "https://alasky.cds.unistra.fr/DSS/DSSColor/" + TESSERA
    )


def test_every_map_is_asked_over_https():
    for m in SkyMap:
        assert (sky_maps.address(m, "properties") or "").startswith(
            "https://alasky.cds.unistra.fr/"
        )


def test_a_tile_is_downloaded_once_and_then_read_from_the_disk(tiles, cds):
    assert tiles.read(SkyMap.DSS2, TESSERA) == JPEG
    cds.spento = True
    assert tiles.read(SkyMap.DSS2, TESSERA) == JPEG
    assert len(cds.chiesti) == 1


def test_a_place_the_map_does_not_cover_is_not_a_fault(tiles, cds):
    """404 di una tessera: la' la mappa non ha cielo, e la rete funziona."""
    assert tiles.read(SkyMap.DSS2, "Norder6/Dir0/Npix1.jpg") is Miss.NO_TILE
    assert tiles.read(SkyMap.DSS2, TESSERA) == JPEG


def test_a_path_no_hips_has_is_never_asked(tiles, cds):
    assert tiles.read(SkyMap.DSS2, "../segreto") is Miss.NO_TILE
    assert cds.chiesti == []


def test_without_network_the_next_tiles_do_not_wait(tiles, cds, monkeypatch):
    """Una rete muta costa un'attesa, non una per tessera; passato il silenzio si richiede."""
    ora = [100.0]
    monkeypatch.setattr(sky_maps, "_clock", lambda: ora[0])
    cds.spento = True
    assert tiles.read(SkyMap.DSS2, TESSERA) is Miss.UNREACHABLE
    assert tiles.read(SkyMap.DSS2, "Norder6/Dir0/Npix2711.jpg") is Miss.UNREACHABLE
    assert len(cds.chiesti) == 1
    cds.spento = False
    ora[0] += sky_maps.SILENCE_S
    assert tiles.read(SkyMap.DSS2, TESSERA) == JPEG
    assert len(cds.chiesti) == 2


def test_the_map_s_own_card_is_asked_even_in_the_silence(tiles, cds):
    """«Riprova» ricomincia dalla scheda della mappa: chiede davvero, e se arriva riapre a tutti."""
    cds.spento = True
    assert tiles.read(SkyMap.DSS2, TESSERA) is Miss.UNREACHABLE
    cds.spento = False
    assert tiles.read(SkyMap.DSS2, "properties") == PROPRIETA
    assert tiles.read(SkyMap.DSS2, TESSERA) == JPEG


def test_a_login_page_in_place_of_a_tile_is_not_kept(tiles, cds):
    """La rete di un albergo risponde 200 con la sua pagina: non e' una tessera."""
    cds.file[TESSERA] = b"<html>Accedi</html>"
    assert tiles.read(SkyMap.DSS2, TESSERA) is Miss.UNREACHABLE
    assert not (tiles.folder / "dss2" / TESSERA).exists()
    assert list(tiles.folder.rglob("*.part")) == []


@pytest.mark.parametrize(
    ("percorso", "dati", "buono"),
    [
        ("properties", PROPRIETA, True),
        ("properties", b"<html>hips</html>", False),
        ("Moc.fits", b"SIMPLE  =                    T", True),
        ("Moc.fits", b"<html></html>", False),
        ("Norder3/Allsky.png", PNG, True),
        ("Norder3/Allsky.png", JPEG, False),
    ],
)
def test_each_file_is_known_by_its_first_bytes(tiles, cds, percorso, dati, buono):
    cds.file[percorso] = dati
    letto = tiles.read(SkyMap.HA, percorso)
    assert letto == (dati if buono else Miss.UNREACHABLE)


def test_past_the_ceiling_the_tiles_seen_longest_ago_go(tiles, cds, monkeypatch):
    """Il tetto si tiene a ogni scrittura, e una tessera riguardata oggi non e' vecchia."""
    monkeypatch.setattr(sky_maps, "CEILING_BYTES", 250)
    for i in range(1, 4):
        cds.file[f"Npix{i}.jpg"] = b"\xff\xd8" + b"x" * 98
    nomi = [f"Norder6/Dir0/Npix{i}.jpg" for i in range(1, 4)]
    for quando, nome in enumerate(nomi[:2]):
        tiles.read(SkyMap.DSS2, nome)
        os.utime(tiles.folder / "dss2" / nome, (1000 + quando, 1000 + quando))
    tiles.read(SkyMap.DSS2, nomi[0])  # riguardata: ora la piu' vecchia e' la seconda
    tiles.read(SkyMap.DSS2, nomi[2])
    restano = [n for n in nomi if (tiles.folder / "dss2" / n).exists()]
    assert restano == [nomi[0], nomi[2]]


@pytest.mark.parametrize(
    ("mappa", "dec", "coperto"),
    [
        (SkyMap.DSS2, -89.0, True),
        (SkyMap.PANSTARRS, -30.0, True),
        (SkyMap.PANSTARRS, -30.1, False),
        (SkyMap.HA, -16.0, True),
        (SkyMap.OHS, -16.1, False),
        (SkyMap.HA_SOUTH, 15.0, True),
        (SkyMap.HA_SOUTH, 15.1, False),
    ],
)
def test_a_map_says_whether_it_covers_a_declination(mappa, dec, coperto):
    assert sky_maps.covers(mappa, dec) is coperto


# --------------------------------------------------------------------------- la rotta


@pytest.fixture
def client(db_path, cds):
    app = create_app(db_path, token=CHIAVE)
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 50000)) as c:
        yield c


def test_the_page_asks_the_tiles_without_the_key(client):
    """Aladin chiede le tessere da se', senza intestazioni: sono immagini pubbliche."""
    r = client.get(f"/api/v1/sky/hips/dss2/{TESSERA}")
    assert (r.status_code, r.content) == (200, JPEG)
    assert r.headers["content-type"] == "image/jpeg"
    assert r.headers["cache-control"] == f"public, max-age={sky_maps.KEPT_S}"
    assert r.headers["x-content-type-options"] == "nosniff"
    assert (cache_dir() / "hips" / "dss2" / TESSERA).is_file()


def test_the_maps_themselves_want_the_key(client):
    """Aperte sono le tessere e basta."""
    assert client.get("/api/v1/sky/maps", params={"dec_deg": 41}).status_code == 401
    assert client.get("/api/v1/sky/hips").status_code == 401


def test_another_device_does_not_get_the_tiles(db_path, cds):
    """Dal desktop un telefono vede la Torre, e il proxy delle tessere non e' suo."""
    app = create_app(db_path, token=CHIAVE)
    with TestClient(app, base_url="http://localhost", client=("192.168.1.9", 50000)) as c:
        assert c.get(f"/api/v1/sky/hips/dss2/{TESSERA}").status_code == 403


@pytest.mark.parametrize(
    ("percorso", "spento", "stato", "codice"),
    [
        ("Norder6/Dir0/Npix1.jpg", False, 404, "no_tile"),
        ("segreto.html", False, 404, "no_tile"),
        (TESSERA, True, 504, "map_unreachable"),
    ],
)
def test_why_a_tile_is_missing(client, cds, percorso, spento, stato, codice):
    cds.spento = spento
    r = client.get(f"/api/v1/sky/hips/dss2/{percorso}")
    assert (r.status_code, r.json()["detail"]["code"]) == (stato, codice)


@pytest.mark.parametrize(
    ("percorso", "tipo"),
    [("properties", "text/plain; charset=utf-8"), ("Moc.fits", "application/fits")],
)
def test_the_other_files_say_their_type(client, cds, percorso, tipo):
    cds.file["Moc.fits"] = b"SIMPLE  ="
    assert client.get(f"/api/v1/sky/hips/dss2/{percorso}").headers["content-type"] == tipo


def test_the_maps_come_with_their_tiles_and_whether_they_cover_the_place(client):
    r = client.get("/api/v1/sky/maps", params={"dec_deg": -40}, headers={TOKEN_HEADER: CHIAVE})
    mappe = r.json()["maps"]
    assert [m["key"] for m in mappe] == [m.value for m in SkyMap]
    assert [m["key"] for m in mappe if m["covered"]] == ["dss2", "ha_south"]
    assert mappe[0] == {
        "key": "dss2",
        "url": "/api/v1/sky/hips/dss2",
        "format": "jpeg",
        "covered": True,
        "credit": "Digitized Sky Survey · STScI/NASA, CDS",
    }
    assert mappe[2]["format"] == "png"
    assert "CC BY-NC-SA 4.0" in mappe[2]["credit"]
