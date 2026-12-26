"""Le notifiche ad app chiusa (passo 44.7.1.2, notifiche.md par. 3): la chiave, i dispositivi, una
prova mandata per davvero a un servizio finto su questa macchina, che la decifra; il backup."""

import base64
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import http_ece
import pytest
import requests
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from py_vapid import Vapid

from astrolog.api import notifications as api_notifications
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.db.transaction import transaction
from astrolog.notify import devices, push, words
from astrolog.spine import backup

VIA = "/api/v1/notifications"
FCM = "https://fcm.googleapis.com/fcm/send/un-indirizzo-finto-lungo-abbastanza"
CHROME = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"  # noqa: E501
MESSAGGIO = push.Message("Titolo", "Testo è", "/torre", "t", 90, urgent=True)
VERO = push._fetch  # il recinto lo sostituisce


def _b64(grezzo: bytes) -> str:
    return base64.urlsafe_b64encode(grezzo).decode().rstrip("=")


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    yield c
    c.close()


@pytest.fixture
def mandate(monkeypatch):
    """Cosa sarebbe uscito, e cosa risponde il servizio di ogni indirizzo."""

    class Uscite(list):
        stato: dict = {}

    uscite = Uscite()

    def fetch(device, data, key, message):
        uscite.append((device.endpoint, json.loads(data), key, message))
        esito = uscite.stato.get(device.endpoint, 201)
        if isinstance(esito, Exception):
            raise esito
        return esito

    uscite.stato = {}
    monkeypatch.setattr(push, "_fetch", fetch)
    return uscite


def _iscrivi(client, endpoint=FCM, agente=CHROME):
    return client.post(
        f"{VIA}/devices",
        json={"endpoint": endpoint, "p256dh": "P", "auth": "A"},
        headers={"User-Agent": agente},
    )


def test_a_browser_subscribes_and_finds_itself_in_the_list(client_vuoto):
    vuoto = client_vuoto.get(VIA).json()
    assert vuoto["devices"] == []
    grezza = base64.urlsafe_b64decode(vuoto["public_key"] + "=")
    assert (len(grezza), grezza[0]) == (65, 4)  # P-256, punto non compresso (RFC 8292 3.2)
    (d,) = _iscrivi(client_vuoto).json()["devices"]
    assert (d["browser"], d["system"]) == ("Chrome", "Windows")
    assert d["endpoint_end"] == FCM[-16:]
    assert FCM not in client_vuoto.get(VIA).text
    assert client_vuoto.get(VIA).json()["public_key"] == vuoto["public_key"]


def test_the_same_address_is_the_same_device_with_its_new_keys(client_vuoto, db):
    _iscrivi(client_vuoto)
    client_vuoto.post(
        f"{VIA}/devices",
        json={"endpoint": FCM, "p256dh": "P2", "auth": "A2"},
        headers={"User-Agent": "sconosciuto"},
    )
    (d,) = devices.every(db)
    assert (d.p256dh, d.auth, d.browser, d.system) == ("P2", "A2", None, None)


@pytest.mark.parametrize("campo", ["endpoint", "p256dh", "auth"])
@pytest.mark.parametrize("lungo, stato", [(0, 422), (api_notifications._LONGEST, 200), (2001, 422)])
def test_what_a_browser_gives_is_never_empty_nor_endless(client_vuoto, campo, lungo, stato):
    corpo = {"endpoint": FCM, "p256dh": "P", "auth": "A"}
    corpo[campo] = (corpo[campo] + "x" * 2001)[:lungo]
    assert client_vuoto.post(f"{VIA}/devices", json=corpo).status_code == stato


def test_a_device_is_taken_off(client_vuoto):
    (d,) = _iscrivi(client_vuoto).json()["devices"]
    assert client_vuoto.delete(f"{VIA}/devices/{d['id']}").json()["devices"] == []
    r = client_vuoto.delete(f"{VIA}/devices/{d['id']}")
    assert (r.status_code, r.json()["detail"]["code"]) == (404, "device_not_found")


@pytest.mark.parametrize(
    "indirizzo, noto",
    [
        (FCM, True),
        ("https://updates.push.services.mozilla.com/wpush/v2/x", True),
        ("https://web.push.apple.com/x", True),
        ("https://wns2-am3p.notify.windows.com/w/?token=x", True),
        ("https://jmt17.google.com/fcm/send/x", True),
        ("https://google.com/x", False),
        # per urllib l'host e' tutto, per chi manda finisce alla barra rovescia
        ("https://192.168.1.1\\.fcm.googleapis.com/x", False),
        ("https://192.168.1.1#.fcm.googleapis.com/x", False),
        ("https://fcm.googleapis.com/x y", False),
        ("https://fcm.googleapis.com/x\n", False),
        ("http://fcm.googleapis.com/x", False),
        ("https://fcm.googleapis.com:8443/x", False),
        ("https://io@fcm.googleapis.com/x", False),
        ("https://fintogoogleapis.com/x", False),
        ("https://googleapis.com.altrove.it/x", False),
        ("https://192.168.1.1/x", False),
        ("https://[x", False),
        ("https://fcm.googleapis.com:porta/x", False),
        ("https:", False),
    ],
)
def test_only_the_known_services_are_ever_called(client_vuoto, indirizzo, noto):
    r = _iscrivi(client_vuoto, indirizzo)
    assert r.status_code == (200 if noto else 422)
    if not noto:
        assert r.json()["detail"]["code"] == "unknown_push_service"
        assert client_vuoto.get(VIA).json()["devices"] == []


@pytest.mark.parametrize(
    "agente, browser, sistema",
    [
        (CHROME, "Chrome", "Windows"),
        (CHROME + " Edg/143.0.0.0", "Edge", "Windows"),
        (CHROME + " OPR/120.0.0.0", "Opera", "Windows"),
        ("(X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0", "Firefox", "Linux"),
        ("(Macintosh; Intel Mac OS X 10_15_7) Version/19.0 Safari/605.1.15", "Safari", "Mac"),
        ("(iPhone; CPU iPhone OS 18_7 like Mac OS X) Mobile/15E148", "Safari", "iPhone"),
        ("(iPad; CPU OS 16_4 like Mac OS X) CriOS/143.0 Safari/604.1", "Chrome", "iPad"),
        ("(Linux; Android 16) SamsungBrowser/29.0 Chrome/136.0 Mobile Safari/537.36",
         "Samsung Internet", "Android"),
        ("curl/8", None, None),
    ],
)  # fmt: skip
def test_a_device_is_named_by_what_its_browser_says(client_vuoto, agente, browser, sistema):
    (d,) = _iscrivi(client_vuoto, agente=agente).json()["devices"]
    assert (d["browser"], d["system"]) == (browser, sistema)


def test_a_try_goes_to_everyone_in_the_apps_language_and_drops_who_is_gone(
    client_vuoto, db, mandate
):
    andato, rifiuta, giu = (f"https://web.push.apple.com/{x}" for x in ("via", "no", "giu"))
    for indirizzo in (FCM, andato, rifiuta, giu):
        _iscrivi(client_vuoto, indirizzo)
    mandate.stato = {andato: 410, rifiuta: 403, giu: TimeoutError()}
    with transaction(db):
        config.write(db, "language", "en")
    esiti = client_vuoto.post(f"{VIA}/test").json()["tried"]
    assert [e["outcome"] for e in esiti] == ["sent", "gone", "refused", "unreachable"]
    assert [d.endpoint for d in devices.every(db)] == [FCM, rifiuta, giu]
    assert [e["id"] for e in esiti if e["outcome"] != "gone"] == [d.id for d in devices.every(db)]
    indirizzo, dati, chiave, messaggio = mandate[0]
    assert (indirizzo, chiave) == (FCM, devices.private_key(db))
    assert dati == {
        "title": "AstroLog test", "body": "Notifications reach this device.",
        "path": "/impostazioni/notifiche", "tag": "try",
    }  # fmt: skip
    assert (messaggio.lasts_s, messaggio.urgent) == (60, False)


def test_the_try_speaks_every_language_of_the_app():
    assert all(all(words.trial(lingua)) for lingua in config.LANGUAGES)
    assert words.trial("it")[0] == "Prova di AstroLog"


@pytest.mark.parametrize(
    "stato, esito",
    [(200, "sent"), (201, "sent"), (399, "sent"), (400, "refused"), (403, "refused"),
     (404, "gone"), (410, "gone"), (413, "refused"), (429, "unreachable"), (499, "refused"),
     (500, "unreachable"), (503, "unreachable")],
)  # fmt: skip
def test_what_a_services_answer_means(stato, esito):
    assert push._outcome(stato) == esito


@pytest.fixture
def servizio():
    """Un servizio push finto su questa macchina: tiene l'ultima richiesta, risponde `stato`."""

    class Finto(BaseHTTPRequestHandler):
        def do_POST(self):
            corpo = self.rfile.read(int(self.headers["Content-Length"]))
            testate = {k.lower(): v for k, v in self.headers.items()}
            server.arrivate.append((self.path, testate, corpo))
            self.send_response(server.stato)
            if 300 <= server.stato < 400:
                self.send_header("Location", "/altrove")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", 0), Finto)
    server.arrivate, server.stato = [], 201
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def _dispositivo(servizio) -> tuple[devices.Device, ec.EllipticCurvePrivateKey, bytes]:
    """Un browser con le sue chiavi vere: solo lui puo' leggere cio' che gli arriva."""
    segreta, auth = ec.generate_private_key(ec.SECP256R1()), b"sedici byte qui."
    pubblica = segreta.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
    porta = servizio.server_address[1]
    d = devices.Device(
        1, f"http://127.0.0.1:{porta}/x", _b64(pubblica), _b64(auth), None, None, "2026"
    )
    return d, segreta, auth


def test_what_leaves_is_readable_by_the_device_alone_and_signed(db, servizio, monkeypatch):
    monkeypatch.setattr(push, "_fetch", VERO)
    with transaction(db):
        devices.ensure_key(db)
    d, segreta, auth = _dispositivo(servizio)
    assert push.send(d, devices.private_key(db), MESSAGGIO) == "sent"
    ((_, testate, corpo),) = servizio.arrivate
    assert b"Titolo" not in corpo
    letto = http_ece.decrypt(corpo, private_key=segreta, auth_secret=auth, version="aes128gcm")
    assert json.loads(letto) == {
        "title": "Titolo", "body": "Testo è", "path": "/torre", "tag": "t",
    }  # fmt: skip
    assert (testate["ttl"], testate["urgency"]) == ("90", "high")
    assert testate["content-encoding"] == "aes128gcm"
    firma = testate["authorization"]
    assert Vapid.verify(firma)
    assert firma.endswith(f"k={devices.public_key(db)}")
    parti = firma.split("t=")[1].split(",")[0].split(".")[1]
    detto = json.loads(base64.urlsafe_b64decode(parti + "=="))
    assert detto["sub"] == "https://github.com"
    assert detto["aud"] == d.endpoint.removesuffix("/x")


def test_an_answer_that_sends_elsewhere_is_not_followed(db, servizio, monkeypatch):
    """L'indirizzo e' stato controllato quando il browser si e' iscritto; un altro no."""
    monkeypatch.setattr(push, "_fetch", VERO)
    with transaction(db):
        devices.ensure_key(db)
    d, _, _ = _dispositivo(servizio)
    servizio.stato = 307
    assert push.send(d, devices.private_key(db), MESSAGGIO) == "unreachable"
    assert [via for via, _, _ in servizio.arrivate] == ["/x"]
    servizio.stato = 410
    assert push.send(d, devices.private_key(db), MESSAGGIO) == "gone"


def test_a_message_not_urgent_says_so_and_waits_no_longer_than_someone_watches(monkeypatch):
    chiesto = {}

    def webpush(*_, **chiavi):
        chiesto.update(chiavi)
        return requests.Response()

    monkeypatch.setattr("pywebpush.webpush", webpush)
    d = devices.Device(1, FCM, "P", "A", None, None, "2026")
    VERO(d, "{}", "k", push.Message("a", "b", "/", "t", 5))
    assert (chiesto["headers"], chiesto["timeout"]) == ({"Urgency": "normal"}, 10)


def test_keys_that_do_not_read_stop_that_device_alone(monkeypatch):
    monkeypatch.setattr(push, "_fetch", VERO)
    d = devices.Device(1, FCM, "non e' una chiave", "A", None, None, "2026")
    assert push.send(d, "neanche questa", MESSAGGIO) == "unreachable"


def test_the_key_is_made_once(db):
    with transaction(db):
        devices.ensure_key(db)
        prima = devices.private_key(db)
        devices.ensure_key(db)
    assert devices.private_key(db) == prima


def _due_archivi(client, db, db_path, tmp_path):
    """Il file delle risposte di questo archivio, e un archivio nuovo dove riportarlo."""
    from astrolog.db.connect import create_database

    _iscrivi(client)
    dati = backup.read(backup.path_for(db_path))
    assert dati is not None
    create_database(tmp_path / "nuovo.db")
    nuovo = connect(tmp_path / "nuovo.db")
    with transaction(nuovo):
        devices.ensure_key(nuovo)
    return dati, nuovo


def test_a_new_database_takes_the_devices_back_with_their_key(client_vuoto, db, db_path, tmp_path):
    dati, nuovo = _due_archivi(client_vuoto, db, db_path, tmp_path)
    assert backup.has_answers({"push_devices": dati["push_devices"]})
    assert backup.summary({"push_devices": dati["push_devices"]})["answers"] == 1
    backup.restore(nuovo, dati)
    assert devices.private_key(nuovo) == devices.private_key(db)
    assert devices.public_key(nuovo) == devices.public_key(db)
    assert [d.endpoint for d in devices.every(nuovo)] == [FCM]
    nuovo.close()


def test_who_said_yes_to_the_new_key_keeps_it(client_vuoto, db, db_path, tmp_path):
    """Il file di prima porterebbe un'altra chiave: chi si e' iscritto a questa ammutolirebbe."""
    dati, nuovo = _due_archivi(client_vuoto, db, db_path, tmp_path)
    altro = "https://web.push.apple.com/nuovo"
    devices.add(nuovo, altro, "P", "A", "")
    sua = devices.private_key(nuovo)
    backup.restore(nuovo, dati)
    assert devices.private_key(nuovo) == sua
    assert [d.endpoint for d in devices.every(nuovo)] == [altro]
    nuovo.close()


def test_the_exported_file_has_no_key_and_an_imported_one_brings_none(
    client_vuoto, db, db_path, tmp_path
):
    dati, nuovo = _due_archivi(client_vuoto, db, db_path, tmp_path)
    esportato = client_vuoto.get("/api/v1/backup/export").text
    assert "push_key" not in esportato
    assert FCM not in esportato
    sua = devices.private_key(nuovo)
    backup.restore(nuovo, dati, this_machine=False)
    assert (devices.private_key(nuovo), devices.every(nuovo)) == (sua, [])
    nuovo.close()
