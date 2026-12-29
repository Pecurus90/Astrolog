"""Il Sole di oggi (sistema-solare.md, "Le immagini"): una domanda all'ora, l'ultima foto tenuta sul
disco, e la rete che manca detta senza errori. Il servizio e' finto."""

import datetime as dt
import urllib.error
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from astrolog import sun_pictures
from astrolog.api import planner_globes
from astrolog.sun_pictures import SunLight, SunPictures

ORA = dt.datetime(2026, 12, 29, 9, 30, tzinfo=dt.UTC)
MINUTO, SECONDO = dt.timedelta(minutes=1), dt.timedelta(seconds=1)
PNG = b"\x89PNG\r\n\x1a\nfoto"


class Servizio:
    """Helioviewer finto: l'ora della foto piu' vicina, il file, o il silenzio."""

    def __init__(self, monkeypatch):
        self.data = "2026-12-29 08:59:02"
        self.corpo = PNG
        self.giu = self.senza_foto = False
        self.domande = []
        monkeypatch.setattr(sun_pictures, "_fetch", self.vicina)
        monkeypatch.setattr(sun_pictures, "_download", self.scarica)

    def vicina(self, url):
        self.domande.append(url)
        if self.giu:
            raise urllib.error.URLError("rete assente")
        return {"date": self.data} if self.data else {"error": "no image"}

    def scarica(self, url, dest, *, timeout_s):
        self.domande.append(url)
        assert timeout_s == 10
        if self.giu or self.senza_foto:
            raise urllib.error.URLError("rete assente")
        dest.write_bytes(self.corpo)
        return dest


@pytest.fixture
def servizio(monkeypatch):
    return Servizio(monkeypatch)


@pytest.fixture
def foto(tmp_path):
    return SunPictures(tmp_path / "sun")


def test_the_last_picture_is_brought_and_kept_with_its_instant(servizio, foto):
    assert foto.kept(SunLight.HA) is None
    p = foto.latest(SunLight.HA, ORA.astimezone(dt.timezone(dt.timedelta(hours=5))))
    assert p is not None
    assert p.at == dt.datetime(2026, 12, 29, 8, 59, 2, tzinfo=dt.UTC)
    assert p.file.read_bytes() == PNG and p.file.name == "20261229085902.png"
    assert foto.kept(SunLight.HA) == p
    assert foto.kept(SunLight.WHITE) is None
    vicina, immagine = (parse_qs(urlparse(u).query) for u in servizio.domande)
    assert vicina == {"date": ["2026-12-29T09:30:00.000Z"], "sourceId": ["94"]}
    # il disco intero al centro, senza marchi: 1024 pixel da 2 secondi
    assert immagine == {
        "date": ["2026-12-29T08:59:02.000Z"], "imageScale": ["2"], "layers": ["[94,1,100]"],
        "x0": ["0"], "y0": ["0"], "width": ["1024"], "height": ["1024"], "display": ["true"],
        "watermark": ["false"],
    }  # fmt: skip
    assert [f.name for f in p.file.parent.iterdir()] == ["20261229085902.png"]


def test_it_is_asked_once_an_hour_each_light_on_its_own(servizio, foto):
    foto.latest(SunLight.HA, ORA)
    foto.latest(SunLight.HA, ORA)
    foto.latest(SunLight.HA, ORA + 59 * MINUTO)
    assert len(servizio.domande) == 2
    foto.latest(SunLight.WHITE, ORA)
    assert len(servizio.domande) == 4 and "sourceId=18" in servizio.domande[2]
    foto.latest(SunLight.HA, ORA + 60 * MINUTO)  # la stessa foto: non si riscarica
    assert len(servizio.domande) == 5
    foto.latest(SunLight.HA, ORA + 62 * MINUTO)  # e vale un'altra ora
    assert len(servizio.domande) == 5


def test_a_restart_does_not_ask_again_within_the_hour(servizio, foto):
    foto.latest(SunLight.HA, ORA)
    SunPictures(foto.folder).latest(SunLight.HA, ORA)
    SunPictures(foto.folder).latest(SunLight.HA, ORA + 59 * MINUTO)
    assert len(servizio.domande) == 2
    SunPictures(foto.folder).latest(SunLight.HA, ORA + 60 * MINUTO)
    assert len(servizio.domande) == 3
    # un orologio tornato indietro non ferma le domande per sempre
    SunPictures(foto.folder).latest(SunLight.HA, ORA - 60 * MINUTO)
    assert len(servizio.domande) == 4


def test_a_new_picture_takes_the_place_of_the_ones_before(servizio, foto):
    cartella = Path()
    for i, data in enumerate(("2026-12-29 08:00:00", "2026-12-29 09:00:00", "2026-12-29 10:00:00")):
        servizio.data = data
        p = foto.latest(SunLight.WHITE, ORA + 61 * i * MINUTO)
        assert p is not None and p.at.hour == 8 + i
        cartella = p.file.parent
    # la penultima resta: una pagina puo' averla appena chiesta
    assert sorted(f.stem[8:10] for f in cartella.iterdir()) == ["09", "10"]


def test_an_old_picture_in_use_does_not_stop_the_new_one(servizio, foto, monkeypatch):
    """Su Windows un file aperto non si cancella: resta li' fino alla volta dopo."""
    vera = Path.unlink

    def occupata(self, missing_ok=False):
        if self.suffix == ".png":
            raise PermissionError
        vera(self, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", occupata)
    for i, data in enumerate(("2026-12-29 08:00:00", "2026-12-29 09:00:00", "2026-12-29 10:00:00")):
        servizio.data = data
        p = foto.latest(SunLight.WHITE, ORA + 61 * i * MINUTO)
        assert p is not None and p.at.hour == 8 + i


def test_without_network_the_kept_one_and_a_try_a_minute(servizio, foto):
    prima = foto.latest(SunLight.HA, ORA)
    servizio.giu = True
    dopo = ORA + 60 * MINUTO
    assert foto.latest(SunLight.HA, dopo) == prima
    fatte = len(servizio.domande)
    foto.latest(SunLight.HA, dopo + 59 * SECONDO)
    assert len(servizio.domande) == fatte
    foto.latest(SunLight.HA, dopo + 60 * SECONDO)
    assert len(servizio.domande) == fatte + 1


def test_a_picture_that_does_not_arrive_is_tried_again_in_a_minute(servizio, foto):
    """La foto c'e' ma il file no: conta come un silenzio, non come un'ora gia' chiesta."""
    prima = foto.latest(SunLight.HA, ORA)
    servizio.senza_foto, servizio.data = True, "2026-12-29 10:00:00"
    assert foto.latest(SunLight.HA, ORA + 60 * MINUTO) == prima
    fatte = len(servizio.domande)
    foto.latest(SunLight.HA, ORA + 60 * MINUTO + 59 * SECONDO)
    assert len(servizio.domande) == fatte
    servizio.senza_foto = False
    nuova = foto.latest(SunLight.HA, ORA + 61 * MINUTO)
    assert nuova is not None and nuova.at.hour == 10


@pytest.mark.parametrize("guasto", ["giu", "data", "corpo"])
def test_a_service_that_does_not_answer_well_leaves_nothing(servizio, foto, guasto):
    if guasto == "giu":
        servizio.giu = True
    elif guasto == "data":
        servizio.data = None
    else:
        servizio.corpo = b"<html>accedi</html>"
    assert foto.latest(SunLight.HA, ORA) is None
    assert not [f for f in foto.folder.rglob("*") if f.is_file()]


def test_the_disc_fills_the_same_part_of_every_picture():
    """960 pixel su 1024, misurati sulle due foto vere del 29/12/2026."""
    assert pytest.approx(960 / 1024, abs=0.001) == sun_pictures.DISC_FRACTION


def test_the_sun_over_http(servizio, client_vuoto):
    base = "/api/v1/planner/sun/"
    assert planner_globes.SunLight is SunLight
    prima = client_vuoto.get(base + "ha/picture")
    assert (prima.status_code, prima.json()["detail"]) == (404, {"code": "not_found"})
    r = client_vuoto.get(base + "ha").json()
    assert r["at"] == "2026-12-29T08:59:02Z" and "GONG" in r["credit"]
    foto = client_vuoto.get(r["url"])
    assert (foto.status_code, foto.content) == (200, PNG)
    assert foto.headers["content-type"] == "image/png"
    assert r["disc_fraction"] == sun_pictures.DISC_FRACTION
    servizio.giu = True
    senza = client_vuoto.get(base + "white")
    assert (senza.status_code, senza.json()["detail"]) == (504, {"code": "sun_unreachable"})
    assert client_vuoto.get(base + "calcium").status_code == 422
