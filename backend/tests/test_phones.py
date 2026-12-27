"""Il telefono (passo 44.7.1.4, ADR 0056): entra solo dalla porta https di questa macchina, si
abbina una volta con un codice, e la sua chiave apre la Torre e le sue notifiche, nient'altro."""

import datetime as dt
import re
import sqlite3

import pytest
from fastapi.testclient import TestClient

from astrolog import home_net
from astrolog.api import access, page
from astrolog.api import phones as api_phones
from astrolog.api.app import TOKEN_HEADER, create_app
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.db.transaction import transaction
from astrolog.notify import devices, push
from astrolog.spine import backup, nina_computers, phones
from group_bench import luogo

AVVIO = "la-chiave-di-avvio"
TS = "pc.rete.ts.net"
PORTA_PROXY = 8766
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) Mobile/15E148"
CARTA, ABBINA = "/api/v1/settings/phones", "/api/v1/phones/pair"
NOTIFICHE = "/api/v1/notifications"
FCM = "https://fcm.googleapis.com/fcm/send/"
ORA = dt.datetime(2026, 12, 27, 10, tzinfo=dt.UTC)


@pytest.fixture
def web(tmp_path):
    cartella = tmp_path / "web"
    (cartella / "assets").mkdir(parents=True)
    (cartella / "index.html").write_text("<html><head></head></html>", encoding="utf-8")
    (cartella / "sw.js").write_text("1", encoding="utf-8")
    return cartella


@pytest.fixture
def app(db_path, web):
    return create_app(
        db_path, token=AVVIO, web_dir=web, hosts=["astro.casa.it"], proxy_port=PORTA_PROXY
    )


@pytest.fixture
def qui(app):
    """Il browser di questo PC."""
    return TestClient(app, base_url="http://localhost", client=("127.0.0.1", 50000),
                      headers={TOKEN_HEADER: AVVIO})  # fmt: skip


def _telefono(app, chiave=None, nome=TS, da="100.70.1.2", **testate):
    """Un telefono dietro Tailscale Serve: uvicorn mette l'indirizzo di `X-Forwarded-For`."""
    testate = {"User-Agent": IPHONE, "X-Forwarded-For": da, "X-Forwarded-Proto": "https", **testate}
    if chiave:
        testate[TOKEN_HEADER] = chiave
    return TestClient(app, base_url=f"https://{nome}", client=(da, 40000), headers=testate)


def _abbinato(app, qui):
    codice = qui.post(f"{CARTA}/code").json()["code"]
    return _telefono(app, _telefono(app).post(ABBINA, json={"code": codice}).json()["key"])


@pytest.fixture
def db(app, db_path):
    c = connect(db_path)
    yield c
    c.close()


def test_a_phone_pairs_once_with_the_code_on_the_screen(app, qui):
    assert qui.get(CARTA).json() == {"pairs": True, "proxy_port": 8766, "phones": []}
    r = qui.post(f"{CARTA}/code").json()
    assert re.fullmatch(r"\d{6}", r["code"])
    tel = _telefono(app)
    chiave = tel.post(ABBINA, json={"code": f" {r['code']} "}).json()["key"]
    assert len(chiave) > 40
    (t,) = qui.get(CARTA).json()["phones"]
    assert (t["browser"], t["system"], t["heard_at"]) == ("Safari", "iPhone", None)
    assert chiave not in qui.get(CARTA).text
    di_nuovo = tel.post(ABBINA, json={"code": r["code"]})
    assert (di_nuovo.status_code, di_nuovo.json()["detail"]["code"]) == (403, "wrong_code")
    assert _telefono(app, chiave).get("/api/v1/tower").status_code == 200
    assert qui.get(CARTA).json()["phones"][0]["heard_at"] is not None


def test_without_a_code_on_the_screen_nobody_pairs(app):
    assert _telefono(app).post(ABBINA, json={"code": ""}).status_code == 403


def test_a_new_code_cancels_the_one_before(app, qui, monkeypatch):
    codici = iter([7, 123456])
    monkeypatch.setattr(
        phones.secrets, "randbelow", lambda n: next(codici) if n == 10**6 else 1 / 0
    )
    primo = qui.post(f"{CARTA}/code").json()["code"]
    assert primo == "000007"
    qui.post(f"{CARTA}/code")
    tel = _telefono(app)
    assert tel.post(ABBINA, json={"code": primo}).status_code == 403
    assert tel.post(ABBINA, json={"code": "123456"}).status_code == 200


@pytest.mark.parametrize("sbagliati, entra", [(4, True), (5, False)])
def test_few_wrong_tries_wear_the_code(sbagliati, entra):
    p = phones.Pairing("123456", ORA + dt.timedelta(minutes=1))
    assert not any(p.takes("000000", ORA) for _ in range(sbagliati))
    assert p.takes("123456", ORA) is entra


@pytest.mark.parametrize("dopo_s, entra", [(599, True), (600, False)])
def test_the_code_lasts_ten_minutes(dopo_s, entra):
    p = phones.new_pairing(ORA)
    assert p.takes(p.code, ORA + dt.timedelta(seconds=dopo_s)) is entra


def test_letters_and_strange_signs_are_a_wrong_code():
    assert not phones.Pairing("123456", ORA + dt.timedelta(minutes=1)).takes("١٢", ORA)


def test_the_page_a_phone_gets_has_no_key_and_says_it_is_a_phone(app, qui):
    assert AVVIO in qui.get("/").text
    for via in ("/", "/torre-di-controllo"):
        r = _telefono(app).get(via)
        assert r.status_code == 200
        assert AVVIO not in r.text
        assert page.PHONE_META in r.text
    assert page.PHONE_META not in qui.get("/").text
    assert _telefono(app).get("/sw.js").status_code == 200


@pytest.mark.parametrize(
    "nome, testate",
    [
        (TS, {}),  # un proxy che dice solo il nome
        ("localhost", {"X-Forwarded-For": "100.70.1.2"}),  # o solo per chi chiama
        ("localhost", {"X-Forwarded-Proto": "https"}),
        ("localhost", {"X-Forwarded-Host": TS}),
        ("localhost", {"Forwarded": "for=100.70.1.2"}),
        ("127.0.0.1", {"Tailscale-User-Login": "io@esempio.it"}),
        ("astro.casa.it", {}),
    ],
)
def test_what_comes_through_a_proxy_of_this_pc_is_never_this_pc(app, nome, testate):
    """Anche se il proxy non dice da chi viene, e l'indirizzo sembra quello di qui."""
    c = TestClient(app, base_url=f"http://{nome}", client=("127.0.0.1", 40000), headers=testate)
    assert AVVIO not in c.get("/").text
    r = c.get("/api/v1/settings", headers={TOKEN_HEADER: AVVIO})
    assert (r.status_code, r.json()["detail"]["code"]) == (403, "phone_only")


def test_a_proxy_that_says_nothing_is_known_by_its_port(app):
    """nginx senza configurazione: chiama `127.0.0.1` e non aggiunge niente."""
    c = TestClient(app, base_url=f"http://127.0.0.1:{PORTA_PROXY}", client=("127.0.0.1", 40000))
    assert AVVIO not in c.get("/").text
    r = c.get("/api/v1/settings", headers={TOKEN_HEADER: AVVIO})
    assert (r.status_code, r.json()["detail"]["code"]) == (403, "phone_only")
    qui = TestClient(app, base_url="http://127.0.0.1:8765", client=("127.0.0.1", 40000))
    assert AVVIO in qui.get("/").text


@pytest.mark.parametrize("nome", ["localhost", "LOCALHOST", "127.0.0.1"])
def test_this_pc_is_known_by_its_own_names(app, nome):
    c = TestClient(app, base_url=f"http://{nome}", client=("127.0.0.1", 40000))
    assert AVVIO in c.get("/").text


def test_what_is_added_to_the_page_goes_once_at_the_heads_start(app, qui, web):
    pagina = web / "index.html"
    pagina.write_text("<head></head>\u00e8 <head>", encoding="utf-8")
    assert _telefono(app).get("/").text == f"<head>{page.PHONE_META}</head>\u00e8 <head>"
    pagina.write_text("senza testa", encoding="utf-8")
    assert _telefono(app).get("/").text == f"{page.PHONE_META}senza testa"
    pagina.unlink()
    r = qui.get("/")
    assert (r.status_code, r.json()) == (404, {"detail": {"code": "page_not_built"}})


def test_a_foreign_name_is_still_refused(app):
    c = TestClient(app, base_url="http://cattivo.it", client=("127.0.0.1", 40000))
    assert c.get("/").status_code == 400


def test_from_the_internet_nobody_enters_not_even_by_the_proxy(app, qui):
    """Tailscale Funnel, o un proxy aperto sul router."""
    chiave = _abbinato(app, qui).headers[TOKEN_HEADER]
    r = _telefono(app, chiave, da="8.8.8.8").get("/api/v1/tower")
    assert (r.status_code, r.json()["detail"]["code"]) == (403, "outside_home")


@pytest.mark.parametrize(
    "catena, chi",
    [
        ("100.70.1.2", access.Caller.PHONE),
        ("100.70.1.2, 192.168.1.5", access.Caller.PHONE),
        ("8.8.8.8", access.Caller.OUTSIDE),
        ("8.8.8.8, 192.168.1.5", access.Caller.OUTSIDE),
        ("", access.Caller.OUTSIDE),
        (None, access.Caller.HOME),
    ],
)
def test_a_proxy_in_a_container_says_for_whom_it_calls(catena, chi):
    """Uvicorn legge `X-Forwarded-For` solo dal loopback: da un container lo si guarda qui."""
    testate = [] if catena is None else [(b"x-forwarded-for", catena.encode())]
    scope = {"type": "http", "client": ("172.18.0.2", 40000), "headers": testate}  # niente app
    assert access.caller(scope) == chi


def test_another_pc_straight_is_no_phone(app, qui):
    chiave = _abbinato(app, qui).headers[TOKEN_HEADER]
    c = TestClient(app, base_url="http://192.168.1.20", client=("192.168.1.30", 40000))
    r = c.get("/api/v1/tower", headers={TOKEN_HEADER: chiave})
    assert (r.status_code, r.json()["detail"]["code"]) == (403, "plugin_only")


APERTE = {
    ("GET", "/api/v1/tower"), ("GET", "/api/v1/tower/head"), ("GET", "/api/v1/tower/1/charts"),
    ("GET", "/api/v1/tower/1/picture"), ("GET", NOTIFICHE), ("GET", "/api/v1/phones/home"),
    ("POST", f"{NOTIFICHE}/devices"), ("POST", f"{NOTIFICHE}/test"),
    ("DELETE", f"{NOTIFICHE}/devices/1"),
}  # fmt: skip


def test_a_phones_key_opens_the_tower_and_the_notifications_and_nothing_else(app, qui):
    """Ogni rotta dell'API, una per una: quelle fuori dall'elenco sono 403 anche con la chiave."""
    tel, muto = _abbinato(app, qui), _telefono(app)
    viste = set()
    for via, metodi in app.openapi()["paths"].items():
        concreta = re.sub(r"\{\w+\}", "1", via)
        for metodo in (m.upper() for m in metodi):
            if (metodo, concreta) in APERTE:
                viste.add((metodo, concreta))
                assert muto.request(metodo, concreta).status_code == 401, via
                continue
            if (metodo, concreta) == ("POST", ABBINA) or (metodo, via) in access.PLUGIN_ROUTES:
                continue
            r = tel.request(metodo, concreta)
            assert (r.status_code, r.json()["detail"]["code"]) == (403, "phone_only"), via
    assert viste == APERTE
    for via in access.OPEN_PATHS:
        assert tel.get(via).status_code == 403
    assert tel.get("/api/v1/tower/head").status_code == 200


def test_the_plugin_may_come_through_the_proxy_too_with_its_own_key(app, qui, db):
    with transaction(db):
        chiave = nina_computers.add(db, "Osservatorio")
    assert _telefono(app, chiave).get("/api/v1/stanotte/setup").status_code == 200
    tel = _abbinato(app, qui)
    assert tel.get("/api/v1/stanotte/setup").status_code == 401  # quella di un telefono no


def test_a_phone_is_turned_off_with_its_notifications(app, qui, db):
    tel = _abbinato(app, qui)
    corpo = {"endpoint": FCM + "telefono", "p256dh": "P", "auth": "A"}
    assert tel.post(f"{NOTIFICHE}/devices", json=corpo).status_code == 200
    (t,) = qui.get(CARTA).json()["phones"]
    assert qui.delete(f"{CARTA}/{t['id']}").json()["phones"] == []
    assert devices.every(db) == []
    r = tel.get("/api/v1/tower")
    assert (r.status_code, r.json()["detail"]["code"]) == (401, "token_required")
    r = qui.delete(f"{CARTA}/{t['id']}")
    assert (r.status_code, r.json()["detail"]["code"]) == (404, "phone_not_found")


def test_a_phone_sees_tries_and_removes_only_its_own_notifications(app, qui, monkeypatch):
    provati = []
    monkeypatch.setattr(push, "_fetch", lambda d, *_: provati.append(d.endpoint) or 201)
    uno, due = _abbinato(app, qui), _abbinato(app, qui)
    for c, nome in ((qui, "pc"), (uno, "uno"), (due, "due")):
        c.post(f"{NOTIFICHE}/devices", json={"endpoint": FCM + nome, "p256dh": "P", "auth": "A"})
    assert len(qui.get(NOTIFICHE).json()["devices"]) == 3
    (suo,) = uno.get(NOTIFICHE).json()["devices"]
    assert suo["system"] == "iPhone"
    uno.post(f"{NOTIFICHE}/test")
    assert provati == [FCM + "uno"]
    (altrui,) = due.get(NOTIFICHE).json()["devices"]
    assert uno.delete(f"{NOTIFICHE}/devices/{altrui['id']}").status_code == 404
    assert uno.delete(f"{NOTIFICHE}/devices/{suo['id']}").json()["devices"] == []
    assert len(qui.get(NOTIFICHE).json()["devices"]) == 2


def test_a_phone_dresses_as_the_app(app, qui, db):
    with transaction(db):
        config.write(db, "language", "en")
        config.write(db, "theme_accent", "corallo")
    r = _abbinato(app, qui).get("/api/v1/phones/home")
    assert r.json() == {"language": "en", "theme_accent": "corallo"}


def test_on_the_nas_a_phone_opens_the_whole_app(db_path, web):
    c = TestClient(create_app(db_path, web_dir=web), base_url=f"https://{TS}",
                   headers={"X-Forwarded-For": "100.70.1.2"})  # fmt: skip
    assert page.PHONE_META not in c.get("/").text
    assert c.get(CARTA).json()["pairs"] is False
    assert c.get("/api/v1/settings").status_code == 200


def test_the_phones_come_back_with_their_notifications_and_stay_out_of_the_export(
    app, qui, db, db_path, tmp_path
):
    from astrolog.db.connect import create_database

    tel = _abbinato(app, qui)
    tel.post(f"{NOTIFICHE}/devices", json={"endpoint": FCM + "t", "p256dh": "P", "auth": "A"})
    dati = backup.read(backup.path_for(db_path))
    assert dati is not None
    assert backup.summary({"phones": dati["phones"]})["answers"] == 1
    assert '"phones"' not in qui.get("/api/v1/backup/export").text
    create_database(tmp_path / "nuovo.db")
    nuovo = connect(tmp_path / "nuovo.db")
    luogo(nuovo)
    backup.restore(nuovo, dati)
    chiave = tel.headers[TOKEN_HEADER]
    id_ = phones.of_key(nuovo, chiave)
    assert id_ is not None
    assert [d.phone_id for d in devices.every(nuovo)] == [id_]
    # un telefono gia' abbinato qui: il file di prima non lo tocca, e non porta i suoi
    nuovo.execute("DELETE FROM phones")
    mia = phones.add(nuovo, "Chrome", "Android")
    backup.restore(nuovo, dati)
    assert phones.of_key(nuovo, mia) is not None
    assert phones.of_key(nuovo, chiave) is None
    nuovo.close()


def test_a_busy_database_does_not_keep_a_phone_out(db, monkeypatch):
    chiave = phones.add(db, None, None)

    class Occupato:
        def execute(self, sql, *args):
            if sql.startswith("UPDATE"):
                raise sqlite3.OperationalError("database is locked")
            return db.execute(sql, *args)

    assert phones.of_key(Occupato(), chiave) == phones.of_key(db, chiave)


def test_a_phone_that_calls_often_is_written_once_a_minute(db, monkeypatch):
    chiave = phones.add(db, None, None)
    ore = iter(f"2026-12-27T10:0{m}:00.000Z" for m in ("0", "0", "1"))
    monkeypatch.setattr(phones, "now_iso", lambda: next(ore))
    cambi = []
    for _ in range(3):
        prima = db.total_changes
        phones.of_key(db, chiave)
        cambi.append(db.total_changes - prima)
    assert cambi == [1, 0, 1]


def test_a_call_is_dated_once_a_minute():
    uno = "2026-12-27T10:00:00.000Z"
    assert nina_computers.is_new_call(None, uno)
    assert not nina_computers.is_new_call(uno, "2026-12-27T10:00:59.999Z")
    assert nina_computers.is_new_call(uno, "2026-12-27T10:01:00.000Z")


def test_a_proxy_is_told_by_name_or_by_header():
    assert home_net.is_proxied({"host": "altro:8765"}, ("localhost",))
    assert home_net.is_proxied({}, ("localhost",))
    assert not home_net.is_proxied({"host": "localhost:8765"}, ("localhost",))


def test_the_card_has_what_the_page_reads():
    assert set(api_phones.Phone.model_fields) == {
        "id", "browser", "system", "added_at", "heard_at",
    }  # fmt: skip
