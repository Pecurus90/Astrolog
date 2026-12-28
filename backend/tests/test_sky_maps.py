"""Il cielo fotografato (carta.md, ADR 0006 e 0057): le tessere passano da qui e restano sul disco.

Nessuna prova tocca il CDS: `_download` e' finto, e conta quante volte lo si chiama."""

import os
import urllib.error
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from astrolog import net, sky_maps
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
        self.attese: list[float | None] = []

    def __call__(self, url, dest, timeout_s=None):
        self.chiesti.append(url)
        self.attese.append(timeout_s)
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
        ("properties", b"\n  <!DOCTYPE html>", False),
        ("properties", b"", False),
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


def _riempi(tiles, cds, quante, byte):
    """`quante` tessere gia' sul disco, da prima della piu' vecchia; la prossima da chiedere."""
    cartella = tiles.folder / "dss2" / "Norder6" / "Dir0"
    cartella.mkdir(parents=True)
    for i in range(1, quante + 1):
        (cartella / f"Npix{i}.jpg").write_bytes(b"\xff\xd8" + b"x" * (byte - 2))
        os.utime(cartella / f"Npix{i}.jpg", (1000 + i, 1000 + i))
    cds.file["Npix99.jpg"] = b"\xff\xd8" + b"x" * (byte - 2)
    return cartella


@pytest.mark.parametrize(
    ("tetto", "byte", "quante", "restano"),
    [
        (400, 100, 3, ["1", "2", "3", "99"]),  # al tetto esatto non esce niente
        (300, 100, 3, ["3", "99"]),  # oltre, si scende al 90%: due vie, non una
        (200, 90, 2, ["2", "99"]),  # al 90% esatto ci si ferma
        (250, 100, 5, ["5", "99"]),  # quante ne servono
    ],
)
def test_past_the_ceiling_it_makes_room_and_no_more(
    tiles, cds, monkeypatch, tetto, byte, quante, restano
):
    monkeypatch.setattr(sky_maps, "CEILING_BYTES", tetto)
    cartella = _riempi(tiles, cds, quante, byte)
    tiles.read(SkyMap.DSS2, "Norder6/Dir0/Npix99.jpg")
    assert sorted(f.stem.removeprefix("Npix") for f in cartella.iterdir()) == restano


def test_the_folder_is_counted_again_only_past_the_ceiling(tiles, cds, monkeypatch):
    """Rileggere migliaia di file a ogni tessera costerebbe piu' della tessera."""
    monkeypatch.setattr(sky_maps, "CEILING_BYTES", 300)
    conti = []
    vero = sky_maps.Tiles._files
    monkeypatch.setattr(sky_maps.Tiles, "_files", lambda self: conti.append(1) or vero(self))
    quanti = []
    for i in range(1, 6):
        cds.file[f"Npix{i}.jpg"] = b"\xff\xd8" + b"x" * 98
        tiles.read(SkyMap.DSS2, f"Norder6/Dir0/Npix{i}.jpg")
        quanti.append(len(conti))
    # la prima volta, poi solo alla quarta, che passa il tetto; dopo riparte da cio' che resta
    assert quanti == [1, 1, 1, 2, 2]


def test_a_tile_still_coming_is_neither_counted_nor_taken_away(tiles, cds, monkeypatch):
    """Aladin chiede piu' tessere insieme: la pulizia di una non tocca il file di un'altra."""
    monkeypatch.setattr(sky_maps, "CEILING_BYTES", 250)
    cartella = _riempi(tiles, cds, 1, 100)
    in_arrivo = cartella / "Npix7.jpg.123.part"
    in_arrivo.write_bytes(b"x" * 500)
    os.utime(in_arrivo, (1, 1))
    tiles.read(SkyMap.DSS2, "Norder6/Dir0/Npix99.jpg")
    assert sorted(f.name for f in cartella.iterdir()) == [
        "Npix1.jpg",
        "Npix7.jpg.123.part",
        "Npix99.jpg",
    ]


def test_a_file_in_use_does_not_lose_the_tile_asked(tiles, cds, monkeypatch):
    """Su Windows un file aperto non si cancella: esce il prossimo, e la tessera arriva."""
    monkeypatch.setattr(sky_maps, "CEILING_BYTES", 300)
    cartella = _riempi(tiles, cds, 3, 100)
    vero = Path.unlink

    def occupato(self, missing_ok=False):
        if self.name == "Npix1.jpg":
            raise PermissionError(13, "in uso")
        vero(self, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", occupato)
    letto = tiles.read(SkyMap.DSS2, "Norder6/Dir0/Npix99.jpg")
    assert letto == cds.file["Npix99.jpg"]
    assert sorted(f.stem for f in cartella.iterdir()) == ["Npix1", "Npix99"]


def test_a_tile_that_cannot_be_kept_is_given_all_the_same(tiles, cds, monkeypatch):
    def occupato(self, _):
        raise PermissionError(13, "in uso")

    monkeypatch.setattr(Path, "replace", occupato)
    assert tiles.read(SkyMap.DSS2, TESSERA) == JPEG
    assert [f for f in tiles.folder.rglob("*") if f.is_file()] == []


def test_a_tile_someone_watches_does_not_wait_past_ten_seconds(tiles, cds):
    tiles.read(SkyMap.DSS2, TESSERA)
    assert cds.attese == [net.WATCHED_TIMEOUT_S]


def test_a_fresh_start_and_an_answer_leave_no_silence(tiles, cds, monkeypatch):
    """L'orologio monotono puo' partire da zero, come appena acceso il computer."""
    monkeypatch.setattr(sky_maps, "_clock", lambda: 0.0)
    assert tiles.read(SkyMap.DSS2, TESSERA) == JPEG
    cds.spento = True
    assert tiles.read(SkyMap.DSS2, "Norder6/Dir0/Npix1.jpg") is Miss.UNREACHABLE
    cds.spento = False
    assert tiles.read(SkyMap.HA, "properties") == PROPRIETA
    assert tiles.read(SkyMap.DSS2, "Norder6/Dir0/Npix1.jpg") is Miss.NO_TILE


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
    assert [m["key"] for m in mappe if m["covered"]] == ["dss2", "ha_south", "dust"]
    assert mappe[0] == {
        "key": "dss2",
        "url": "/api/v1/sky/hips/dss2",
        "format": "jpeg",
        "covered": True,
        "credit": "Digitized Sky Survey · STScI/NASA, CDS",
        "look": None,
    }
    assert mappe[2]["format"] == "png"
    assert "CC BY-NC-SA 4.0" in mappe[2]["credit"]


def test_the_dust_comes_as_measures_with_how_to_draw_them(client, cds):
    """Le jpeg di WSSA appiattiscono i cirri: si chiedono i FITS, e si dice come disegnarli."""
    r = client.get("/api/v1/sky/maps", params={"dec_deg": -89}, headers={TOKEN_HEADER: CHIAVE})
    polveri = r.json()["maps"][-1]
    assert (polveri["key"], polveri["format"], polveri["covered"]) == ("dust", "fits", True)
    assert "Meisner & Finkbeiner" in polveri["credit"]
    assert polveri["look"] == {"low": 0.0, "high": 6000.0, "stretch": "log"}
    fits = "Norder7/Dir190000/Npix196607.fits"  # l'ultima dell'ordine 7: 12 * 4^7 - 1
    cds.file[fits] = b"SIMPLE  = una tessera"
    t = client.get(f"/api/v1/sky/hips/dust/{fits}", headers={"accept-encoding": "gzip"})
    assert (t.status_code, t.headers["content-type"]) == (200, "application/fits")
    assert cds.chiesti == [f"https://alasky.cds.unistra.fr/WSSA/{fits}"]
    assert sky_maps.address(SkyMap.DUST, fits.replace(".fits", ".jpg")) is None


def test_a_fits_tile_is_not_compressed(client, cds):
    """Un megabyte di misure non si stringe: comprimerlo spenderebbe solo la CPU del NAS."""
    cds.file["Norder3/Dir0/Npix100.fits"] = b"SIMPLE  = " + b" " * 5000
    r = client.get(
        "/api/v1/sky/hips/dust/Norder3/Dir0/Npix100.fits", headers={"accept-encoding": "gzip"}
    )
    assert r.status_code == 200
    assert "content-encoding" not in r.headers
