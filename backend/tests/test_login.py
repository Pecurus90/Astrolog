"""Nome e password da un altro dispositivo (passo 44.8.2, ADR 0058): chi entra da ogni provenienza,
con e senza password, i tentativi sbagliati, i dispositivi entrati e la carta Accesso."""

import asyncio
import datetime as dt
import json
import re
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from astrolog import home_net
from astrolog.api import access, login, page, session_cookie
from astrolog.api.app import TOKEN_HEADER, create_app
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.db.transaction import transaction
from astrolog.login import account, sessions, tries
from astrolog.notify import devices
from astrolog.spine import nina_computers, phones

AVVIO = "la-chiave-di-avvio"
UTENTE, PASSWORD, ALTRA = "Marco", "una frase lunga e facile", "un'altra frase lunga"
ENTRA, ESCI, CARTA = "/api/v1/login", "/api/v1/logout", "/api/v1/settings/access"
IMPOSTAZIONI, SETUP = "/api/v1/settings", "/api/v1/stanotte/setup"
NOTIFICHE = "/api/v1/notifications/devices"
FCM = "https://fcm.googleapis.com/fcm/send/"
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) Mobile/15E148"
CASA, INTERNET, NAS = "192.168.1.30", "8.8.8.8", "nas.casa.it"


@pytest.fixture(autouse=True)
def conto_leggero(monkeypatch):
    """Il costo vero di scrypt lo prova `test_login_rules`: qui se ne fanno centinaia."""
    monkeypatch.setattr(account, "_N", 2)
    monkeypatch.setattr(account, "_P", 1)


@pytest.fixture
def web(tmp_path):
    cartella = tmp_path / "web"
    (cartella / "assets").mkdir(parents=True)
    (cartella / "assets" / "a.js").write_text("1", encoding="utf-8")
    (cartella / "index.html").write_text("<html><head></head></html>", encoding="utf-8")
    (cartella / "sw.js").write_text("1", encoding="utf-8")
    return cartella


@pytest.fixture
def pc(db_path, web):
    """Il desktop: risponde alla casa, con la porta del proxy."""
    return create_app(db_path, token=AVVIO, web_dir=web, hosts=[NAS], proxy_port=8766)


@pytest.fixture
def nas(db_path, web):
    return create_app(db_path, web_dir=web, hosts=[NAS])


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    yield c
    c.close()


def _qui(app):
    """Il browser del computer dove gira."""
    return TestClient(app, base_url="http://localhost", client=("127.0.0.1", 5000),
                      headers={TOKEN_HEADER: AVVIO})  # fmt: skip


def _da(app, indirizzo=CASA, https=False, **testate: str):
    """Un browser su un altro dispositivo: la pagina e' la nostra, e lo dice `Origin`."""
    base = f"{'https' if https else 'http'}://{NAS}"
    testate = {"Origin": base, "User-Agent": IPHONE, **testate}
    return TestClient(app, base_url=base, client=(indirizzo, 5000), headers=testate)


def _telefono(app, da="100.70.1.2"):
    """Dietro il proxy https di questo computer: uvicorn mette l'indirizzo per cui chiama."""
    c = _da(app, da, True)
    c.headers.update({"X-Forwarded-For": da, "X-Forwarded-Proto": "https"})
    return c


def _imposta(c, password=PASSWORD, **altro):
    r = c.put(CARTA, json={"user": UTENTE, "password": password, **altro})
    assert r.status_code == 200, r.text
    return r.json()


def _entra(c, utente=UTENTE, password=PASSWORD, resta=True):
    return c.post(ENTRA, json={"user": utente, "password": password, "stays": resta})


def _entrato(c, **come):
    r = _entra(c, **come)
    assert (r.status_code, r.json()["entered"]) == (200, True), r.text
    return c


def _esito(r):
    corpo = r.json()
    return r.status_code, corpo["detail"]["code"] if "detail" in corpo else None


# Chi chiama, e cosa trova: senza password, con la password ma fuori, il codice di chi non entra.
FUORI = {
    "pc da casa": ("pc", lambda a: _da(a), (403, "plugin_only")),
    "pc da internet": ("pc", lambda a: _da(a, INTERNET), (403, "outside_home")),
    "pc dal proxy": ("pc", _telefono, (403, "phone_only")),
    "pc dal proxy, da internet": ("pc", lambda a: _telefono(a, INTERNET), (403, "outside_home")),
    "nas da internet": ("nas", lambda a: _da(a, INTERNET), (403, "outside_home")),
    "nas da un proxy, da internet": (
        "nas", lambda a: _da(a, "172.18.0.2", False, **{"X-Forwarded-For": INTERNET}),
        (403, "outside_home"),
    ),
    "nas da casa": ("nas", lambda a: _da(a), (200, None)),
    "nas dallo stesso computer": (
        "nas", lambda a: TestClient(a, base_url="http://localhost", client=("127.0.0.1", 1),
                                    headers={"Origin": "http://localhost"}),
        (200, None),
    ),
}  # fmt: skip


@pytest.mark.parametrize("da", FUORI)
def test_who_is_not_here_enters_with_name_and_password_alone(da, request):
    quale, cliente, senza = FUORI[da]
    app = request.getfixturevalue(quale)
    c = cliente(app)
    assert _esito(c.get(IMPOSTAZIONI)) == senza
    _imposta(_qui(app) if quale == "pc" else _da(app))
    assert _esito(c.get(IMPOSTAZIONI)) == (401, "login_required")
    _entrato(c)
    assert c.get(IMPOSTAZIONI).status_code == 200
    assert c.patch(IMPOSTAZIONI, json={}).status_code != 403
    assert c.get("/openapi.json").status_code == 200


@pytest.mark.parametrize("da", FUORI)
def test_with_a_password_every_route_is_closed_to_who_has_not_entered(da, request):
    """Ogni rotta dell'API, una per una, da ogni provenienza."""
    quale, cliente, _ = FUORI[da]
    app = request.getfixturevalue(quale)
    _imposta(_qui(app) if quale == "pc" else _da(app))
    aperte = set(access.LOGIN_ROUTES)
    if da == "pc dal proxy":  # da li' un telefono si abbina ancora
        aperte.add(access.PAIR_ROUTE)
    rotte = {(m.upper(), via) for via, metodi in app.openapi()["paths"].items() for m in metodi}
    assert aperte < rotte
    with cliente(app) as c:  # un ciclo solo per tutte: su Windows ognuno costa una coppia di socket
        for metodo, via in sorted(rotte - aperte):
            codice = "token_required" if (metodo, via) in access.PLUGIN_ROUTES else "login_required"
            r = c.request(metodo, re.sub(r"\{\w+\}", "1", via))
            assert _esito(r) == (401, codice), (metodo, via)
        for via in access.OPEN_PATHS:
            assert _esito(c.get(via)) == (401, "login_required")


def test_this_computer_is_never_asked(pc):
    qui = _qui(pc)
    _imposta(qui)
    assert qui.get(IMPOSTAZIONI).status_code == 200
    assert "astrolog-door" not in qui.get("/").text
    assert qui.get(ENTRA).json()["entered"] is True
    qui.headers[TOKEN_HEADER] = ""
    assert _esito(qui.get(IMPOSTAZIONI)) == (401, "token_required")


@pytest.mark.parametrize("da", ["pc da casa", "pc da internet", "nas da internet"])
def test_without_a_password_the_page_says_it_is_closed(da, request):
    quale, cliente, _ = FUORI[da]
    c = cliente(request.getfixturevalue(quale))
    for via in ("/", "/impostazioni"):
        r = c.get(via)
        assert r.status_code == 403
        assert page.DOOR_META.format(door="closed") in r.text
        assert AVVIO not in r.text
        assert page.PHONE_META not in r.text
    assert c.get("/assets/a.js").status_code == 200
    assert c.get("/sw.js").status_code == 200
    assert _entra(c).status_code == 403


@pytest.mark.parametrize("da", FUORI)
def test_with_a_password_the_page_asks_for_it_until_one_is_in(da, request):
    quale, cliente, _ = FUORI[da]
    app = request.getfixturevalue(quale)
    _imposta(_qui(app) if quale == "pc" else _da(app))
    c, porta = cliente(app), page.DOOR_META.format(door="login")
    r = c.get("/")
    assert (r.status_code, porta in r.text, AVVIO in r.text) == (200, True, False)
    # il telefono dal proxy puo' ancora abbinarsi: da internet no
    assert (page.PHONE_META in r.text) is (da == "pc dal proxy")
    assert c.get("/assets/a.js").status_code == 200
    _entrato(c)
    r = c.get("/")
    assert r.status_code == 200
    assert "<meta" not in r.text


def test_a_paired_phone_keeps_its_tower_and_can_enter_whole(pc, db):
    with transaction(db):
        chiave = {TOKEN_HEADER: phones.add(db, "Safari", "iPhone")}
    _imposta(_qui(pc))
    tel = _telefono(pc)
    assert tel.get("/api/v1/tower/head", headers=chiave).status_code == 200
    assert _esito(tel.get("/api/v1/tower/head", headers={TOKEN_HEADER: "morta"})) == (
        401, "token_required")  # fmt: skip
    assert _esito(tel.get("/api/v1/tower/head")) == (401, "login_required")
    assert _esito(tel.get(IMPOSTAZIONI, headers=chiave)) == (403, "phone_only")
    # la chiave di un telefono non apre niente a chi non viene dal proxy
    assert _esito(_da(pc).get("/api/v1/tower/head", headers=chiave)) == (401, "login_required")
    _entrato(tel)
    assert tel.get(IMPOSTAZIONI, headers=chiave).status_code == 200


@pytest.mark.parametrize("da", FUORI)
def test_the_plugin_wants_its_key_and_is_never_told_to_log_in(da, request, db):
    """Un 401 a una chiave buona ferma la coda del plugin: su un'altra rotta e' un 403."""
    quale, cliente, _ = FUORI[da]
    app = request.getfixturevalue(quale)
    _imposta(_qui(app) if quale == "pc" else _da(app))
    with transaction(db):
        chiave = {TOKEN_HEADER: nina_computers.add(db, "Osservatorio")}
    c = cliente(app)
    assert c.get(SETUP, headers=chiave).status_code == 200
    assert _esito(c.get(IMPOSTAZIONI, headers=chiave)) == (403, "plugin_only")
    for morta in ({}, {TOKEN_HEADER: "morta"}):
        assert _esito(c.get(SETUP, headers=morta)) == (401, "token_required")
    _entrato(c)
    assert c.get(SETUP).status_code == 200


def test_on_an_open_nas_only_from_the_internet_the_plugin_wants_its_key(nas, db):
    assert _da(nas).get(SETUP).status_code == 200
    fuori = _da(nas, INTERNET)
    assert _esito(fuori.get(SETUP)) == (401, "token_required")
    with transaction(db):
        chiave = nina_computers.add(db, "Osservatorio")
    assert fuori.get(SETUP, headers={TOKEN_HEADER: chiave}).status_code == 200


def test_name_or_password_wrong_are_one_answer(nas):
    _imposta(_da(nas))
    c = _da(nas)
    risposte = [_entra(c, "altro"), _entra(c, UTENTE, "un'altra frase lunga"), _entra(c, "x", "")]
    assert {(r.status_code, r.text) for r in risposte} == {
        (401, '{"detail":{"code":"wrong_login"}}')
    }
    assert "set-cookie" not in risposte[0].headers
    _entrato(c, utente="  mARCO ")


def test_a_name_that_is_not_there_costs_the_same_work(nas, monkeypatch):
    _imposta(_da(nas))
    fatti = []
    vero = account.Account.takes
    monkeypatch.setattr(account.Account, "takes", lambda s, p: fatti.append(p) or vero(s, p))
    _entra(_da(nas), "nessuno")
    _entra(_da(nas), UTENTE, "sbagliata")
    assert fatti == [PASSWORD, "sbagliata"]


def _conti(db):
    return {r["who"]: r["failed"] for r in db.execute("SELECT who, failed FROM login_tries")}


def test_a_flood_of_names_does_not_tell_which_one_is_true(nas, db, monkeypatch):
    """Il conto dell'account non si risparmia: chi lo vedesse restare saprebbe il nome."""
    monkeypatch.setattr(tries, "_KEPT", 3)
    _imposta(_da(nas))
    c = _da(nas)
    for nome in (UTENTE, "Luigi"):
        for _ in range(5):
            _entra(c, nome, "no")
    for i in range(3):
        _entra(c, f"a caso {i}", "no")
    assert [_entra(c, n, "no").status_code for n in (UTENTE, "Luigi")] == [401, 401]
    assert _conti(db)["account"] == 6  # verso i cento si conta lo stesso


def test_after_five_wrong_tries_one_waits_and_the_right_password_too(nas, db):
    _imposta(_da(nas))
    c = _da(nas)
    for _ in range(5):
        assert _entra(c, UTENTE, "no").status_code == 401
    r = _entra(c)
    assert _esito(r) == (429, "too_many_tries")
    assert 0 < r.json()["detail"]["wait_s"] <= 30
    assert r.headers["retry-after"] == str(r.json()["detail"]["wait_s"])
    # chi aspetta non allunga l'attesa, e un altro nome non aspetta
    assert _conti(db) == {tries.of_user(UTENTE): 5, "account": 5}
    assert _entra(c, "altro").status_code == 401
    assert _conti(db)[tries.of_user("altro")] == _conti(db)["others"] == 1
    with transaction(db):
        db.execute("UPDATE login_tries SET last_at = '2026-01-01T00:00:00.000Z'")
    _entrato(c)
    assert _conti(db) == {tries.of_user("altro"): 1, "others": 1}


def test_after_a_hundred_only_a_new_password_opens_again(nas, db):
    dentro = _da(nas)
    _imposta(dentro)
    assert dentro.get(CARTA).json()["closed"] is False
    with transaction(db):
        # il conto del nome e' andato via con gli altri: quello dell'account no
        db.execute("INSERT INTO login_tries VALUES ('account', 100, '2026-01-01T00:00:00.000Z')")
    fuori = _da(nas)
    assert _esito(_entra(fuori)) == (403, "login_closed")
    assert _entra(fuori, "altro").status_code == 401
    assert dentro.get(CARTA).json()["closed"] is True
    assert _imposta(dentro, ALTRA, current=PASSWORD)["closed"] is False
    _entrato(fuori, password=ALTRA)


def test_the_password_of_now_is_asked_but_at_this_computer(pc, db):
    _imposta(_qui(pc))
    fuori = _entrato(_da(pc))
    nuova = {"user": UTENTE, "password": "un'altra frase lunga"}
    for via, corpo, metodo in ((CARTA, nuova, "PUT"), (f"{CARTA}/off", {}, "POST")):
        for attuale in ({}, {"current": "sbagliata"}):
            r = fuori.request(metodo, via, json={**corpo, **attuale})
            assert _esito(r) == (403, "wrong_password")
    # gli errori di chi e' gia' dentro non chiudono la porta agli altri
    assert [r["who"] for r in db.execute("SELECT who FROM login_tries")] == ["session 1"]
    assert fuori.get(CARTA).json()["asks_current"] is True
    assert _qui(pc).get(CARTA).json()["asks_current"] is False
    _imposta(_qui(pc), ALTRA)  # dimenticata: si cambia da qui
    assert _esito(fuori.get(IMPOSTAZIONI)) == (401, "login_required")
    _entrato(fuori, password=ALTRA)


@pytest.mark.parametrize(
    ("password", "codice"),
    [("corta", "password_short"), ("1q2w3e4r5t6y7u8i", "password_common"),
     ("x" * 60 + "y" * 80, "password_long")],
)  # fmt: skip
def test_a_weak_password_is_refused_with_its_reason(nas, db_path, password, codice):
    r = _da(nas).put(CARTA, json={"user": UTENTE, "password": password})
    assert _esito(r) == (422, codice)
    assert account.read(db_path) is None


def test_a_name_of_spaces_is_no_name(nas):
    r = _da(nas).put(CARTA, json={"user": "  ", "password": PASSWORD})
    assert r.status_code == 422


def test_the_section_says_what_is_set_and_who_is_in(nas, db):
    c = _da(nas)
    assert c.get(CARTA).json() == {
        "on": False, "user": "", "asks_current": False, "everywhere": True,
        "plugin_needs_key": False, "closed": False, "devices": [],
    }  # fmt: skip
    r = _imposta(c)  # chi la imposta sul NAS e' dentro, o resterebbe fuori subito
    assert [b.expires is not None for b in c.cookies.jar] == [True]  # e ci resta
    assert (r["on"], r["user"]) == (True, "Marco")
    assert (r["asks_current"], r["plugin_needs_key"]) == (True, True)
    (d,) = r["devices"]
    assert (d["browser"], d["system"], d["is_this"]) == ("Safari", "iPhone", True)
    assert PASSWORD not in json.dumps(r)
    altro = _da(nas)
    altro.headers["User-Agent"] = "Firefox/140.0 Windows"
    _entrato(altro)
    tutti = altro.get(CARTA).json()["devices"]
    assert {(d["browser"], d["is_this"]) for d in tutti} == {("Safari", False), ("Firefox", True)}
    with transaction(db):
        nina_computers.add(db, "Osservatorio")
    assert c.get(CARTA).json()["plugin_needs_key"] is False


def test_on_the_pc_the_plugin_note_is_not_shown(pc):
    r = _imposta(_qui(pc))
    assert (r["everywhere"], r["plugin_needs_key"], r["devices"]) == (False, False, [])


def test_the_nina_card_asks_for_a_key_on_a_nas_with_a_password(nas):
    c, via = _da(nas), "/api/v1/settings/nina/computers"
    assert c.get(via).json()["needs_key"] is False
    _imposta(c)
    assert (c.get(via).json()["needs_key"], c.get(via).json()["addresses"]) == (True, [])


def test_a_device_taken_off_is_out_with_its_notifications(nas, db):
    _imposta(_da(nas))
    uno, due = _entrato(_da(nas)), _entrato(_da(nas))
    for c, nome in ((uno, "uno"), (due, "due")):
        assert c.post(
            NOTIFICHE, json={"endpoint": FCM + nome, "p256dh": "P", "auth": "A"}
        ).is_success
    (suo,) = [d["id"] for d in uno.get(CARTA).json()["devices"] if d["is_this"]]
    r = due.delete(f"{CARTA}/devices/{suo}")
    assert suo not in [d["id"] for d in r.json()["devices"]]
    assert _esito(uno.get(IMPOSTAZIONI)) == (401, "login_required")
    assert [d.endpoint for d in devices.every(db)] == [FCM + "due"]
    assert _esito(due.delete(f"{CARTA}/devices/{suo}")) == (404, "device_not_found")


def test_the_first_password_on_the_nas_silences_who_came_in_without(nas, pc, db):
    a, b = _da(nas), _da(nas)
    for c, nome in ((a, "a"), (b, "b")):
        c.post(NOTIFICHE, json={"endpoint": FCM + nome, "p256dh": "P", "auth": "A"})
    _imposta(a)
    assert devices.every(db) == []
    a.post(NOTIFICHE, json={"endpoint": FCM + "a", "p256dh": "P", "auth": "A"})  # lo fa la pagina
    _entrato(b).post(f"{CARTA}/devices/clear")
    assert devices.every(db) == []


def test_a_device_over_loses_its_notifications_with_the_others(nas, db):
    """Scaduto da solo le tiene, ma chi cambia la password o scollega tutti lo toglie."""
    c = _da(nas)
    _imposta(c)
    for fai in (
        lambda: c.post(f"{CARTA}/devices/clear"),
        lambda: c.put(CARTA, json={"user": UTENTE, "password": ALTRA, "current": PASSWORD}),
    ):
        with transaction(db):
            devices.add(db, FCM + "scaduto", "P", "A", "")
        assert fai().status_code == 200
        assert devices.every(db) == []


def test_a_device_that_waited_while_the_password_was_taken_off_sets_none(nas, db):
    _imposta(_da(nas))
    richiesta: Any = SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace(account=None)),
        state=SimpleNamespace(is_here=False, entered=sessions.Entered(1, True, False)),
    )
    with pytest.raises(HTTPException) as e:
        asyncio.run(login._check_current(richiesta, db, ""))
    assert (e.value.status_code, e.value.detail) == (401, {"code": "login_required"})


def test_the_pc_keeps_its_own_notifications(pc, db):
    qui = _qui(pc)
    qui.post(NOTIFICHE, json={"endpoint": FCM + "pc", "p256dh": "P", "auth": "A"})
    _imposta(qui)
    assert [d.endpoint for d in devices.every(db)] == [FCM + "pc"]


def test_a_browser_that_says_nothing_has_no_name(nas, db):
    _imposta(_da(nas))
    muto = _da(nas)
    muto.headers["User-Agent"] = ""
    (qui,) = [d for d in _entrato(muto).get(CARTA).json()["devices"] if d["is_this"]]
    assert (qui["browser"], qui["system"]) == (None, None)
    assert db.execute("SELECT agent FROM login_sessions WHERE id = 2").fetchone()[0] == ""


def test_two_first_passwords_together_the_second_is_asked_the_first(nas):
    """Chi aspetta la fila mentre un altro imposta la password deve entrare."""

    async def prova():
        dentro, fuori = asyncio.Event(), []
        app = SimpleNamespace(state=nas.state)
        stato = SimpleNamespace(is_here=False, entered=None)
        richiesta: Any = SimpleNamespace(app=app, state=stato, headers={})

        async def primo():
            async with nas.state.turns_inside.take("None"):
                await dentro.wait()
                nas.state.account = account.made(UTENTE, PASSWORD)

        uno = asyncio.create_task(primo())
        await asyncio.sleep(0)
        corpo = login.AccessOffIn(current="")
        due = asyncio.create_task(login.access_off(corpo, richiesta, None))  # type: ignore[arg-type]
        await asyncio.sleep(0)
        dentro.set()
        await uno
        with pytest.raises(HTTPException) as e:
            await due
        fuori.append((e.value.status_code, e.value.detail))
        return fuori

    assert asyncio.run(prova()) == [(401, {"code": "login_required"})]
    assert nas.state.account is not None


def test_all_the_others_are_taken_off_together(pc, db):
    _imposta(_qui(pc))
    uno, due = _entrato(_da(pc)), _entrato(_da(pc))
    (resta,) = due.post(f"{CARTA}/devices/clear").json()["devices"]
    assert resta["is_this"] is True
    assert uno.get(IMPOSTAZIONI).status_code == 401
    assert due.get(IMPOSTAZIONI).status_code == 200
    assert _qui(pc).post(f"{CARTA}/devices/clear").json()["devices"] == []
    assert due.get(IMPOSTAZIONI).status_code == 401


def test_a_new_password_puts_the_others_out_and_keeps_who_changed_it(nas, db):
    primo = _da(nas)
    _imposta(primo)
    altro = _entrato(_da(nas), resta=False)
    for c, nome in ((primo, "primo"), (altro, "altro")):
        c.post(NOTIFICHE, json={"endpoint": FCM + nome, "p256dh": "P", "auth": "A"})
    vecchio = dict(altro.cookies)
    r = altro.put(CARTA, json={"user": "Anna", "password": "un'altra frase lunga",
                               "current": PASSWORD})  # fmt: skip
    assert [d["is_this"] for d in r.json()["devices"]] == [True]
    assert "Max-Age" not in r.headers["set-cookie"]  # non resta: come era entrato
    assert set(altro.cookies) - set(vecchio)
    assert altro.get(IMPOSTAZIONI).status_code == 200
    assert primo.get(IMPOSTAZIONI).status_code == 401
    assert [d.endpoint for d in devices.every(db)] == [FCM + "altro"]


def test_without_a_password_again_the_house_is_open_and_the_outside_closed(nas, db_path):
    c = _da(nas)
    _imposta(c)
    r = c.post(f"{CARTA}/off", json={"current": PASSWORD})
    assert (r.json()["on"], r.json()["devices"]) == (False, [])
    assert not account.path_for(db_path).exists()
    assert _da(nas).get(IMPOSTAZIONI).status_code == 200
    assert _esito(_da(nas, INTERNET).get(IMPOSTAZIONI)) == (403, "outside_home")
    assert _esito(_entra(_da(nas))) == (409, "no_login")
    assert _da(nas).get(ENTRA).json()["entered"] is True


def test_one_goes_out(nas, db):
    c = _da(nas)
    _imposta(c)
    c.post(NOTIFICHE, json={"endpoint": FCM + "c", "p256dh": "P", "auth": "A"})
    prima = dict(c.cookies)
    r = c.post(ESCI)
    assert r.status_code == 204
    # quello di https e quello di http: il primo si toglie solo con gli attributi con cui e' nato
    sicuro, chiaro = (set(b.split("; ")) for b in r.headers.get_list("set-cookie"))
    uguali = {"HttpOnly", "SameSite=strict", "Path=/", "Max-Age=0"}
    assert uguali | {"Secure"} <= sicuro
    assert uguali <= chiaro
    assert "Secure" not in chiaro
    assert any(p.startswith("__Host-astrolog-") for p in sicuro)
    assert any(p.startswith("astrolog-") for p in chiaro)
    assert not c.cookies
    assert devices.every(db) == []
    c.cookies.update(prima)
    assert c.get(IMPOSTAZIONI).status_code == 401
    assert _da(nas).post(ESCI).status_code == 204  # chi e' gia' fuori


def test_the_cookie_is_sealed(nas):
    c = _da(nas, https=True)
    _imposta(c)
    biscotto = _entra(c).headers["set-cookie"]
    nome, resto = biscotto.split("=", 1)
    assert re.fullmatch(r"__Host-astrolog-[0-9a-f]{8}", nome)
    assert {"HttpOnly", "Secure", "SameSite=strict", "Path=/", f"Max-Age={30 * 86400}"} <= set(
        resto.split("; ")
    )
    assert "Domain" not in resto
    chiaro = _da(nas)
    visita = _entra(chiaro, resta=False).headers["set-cookie"]
    assert re.match(r"astrolog-[0-9a-f]{8}=", visita)
    assert "Secure" not in visita
    assert "Max-Age" not in visita
    assert "HttpOnly" in visita


def test_a_device_in_use_keeps_its_cookie(nas, db):
    c = _da(nas, https=True)
    _imposta(c)
    assert "set-cookie" not in c.get(IMPOSTAZIONI).headers
    ieri = (dt.datetime.now(dt.UTC) - dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    with transaction(db):
        db.execute("UPDATE login_sessions SET used_at = ?", (ieri,))
    (prima,) = c.cookies.values()
    fisso = c.get("/assets/a.js")  # una cache condivisa lo darebbe a un altro
    assert "public" in fisso.headers["cache-control"]
    assert "set-cookie" not in fisso.headers
    with transaction(db):
        db.execute("UPDATE login_sessions SET used_at = ?", (ieri,))
    rinnovato = c.get(IMPOSTAZIONI).headers["set-cookie"]
    assert rinnovato.startswith("__Host-astrolog-")
    assert f"={prima};" in rinnovato
    assert "Secure" in rinnovato
    assert f"Max-Age={30 * 86400}" in rinnovato
    assert db.execute("SELECT used_at FROM login_sessions").fetchone()[0] > ieri
    with transaction(db):
        db.execute("UPDATE login_sessions SET used_at = ?", (ieri,))
    # una rotta che ne da' uno suo: resta il suo, solo
    assert len(_entra(c).headers.get_list("set-cookie")) == 1
    with transaction(db):
        db.execute("UPDATE login_sessions SET used_at = ?, stays = 0", (ieri,))
    assert "set-cookie" not in c.get(IMPOSTAZIONI).headers


@pytest.mark.parametrize(
    ("testate", "entra"),
    [
        ({"Sec-Fetch-Site": "same-origin", "Origin": "http://altro"}, True),
        ({"Sec-Fetch-Site": "none"}, True),
        ({"Sec-Fetch-Site": "same-site"}, False),
        ({"Sec-Fetch-Site": "cross-site"}, False),
        ({"Origin": f"http://{NAS}"}, True),
        ({"Origin": f"HTTP://{NAS.upper()}"}, True),
        ({"Origin": "https://fuori.it", "X-Forwarded-Host": "fuori.it"}, True),
        ({"Origin": f"http://{NAS}:9000"}, False),
        ({"Origin": "null"}, False),
        ({"Origin": ""}, False),
        ({"Origin": f"http://x://{NAS}"}, False),
    ],
)
def test_a_foreign_page_writes_nothing_with_our_cookie(nas, testate, entra):
    c = _da(nas)
    _imposta(c)
    for via in (f"{CARTA}/devices/clear", ENTRA, ESCI):
        corpo = {"user": "a", "password": "b", "stays": True}
        r = c.post(via, json=corpo, headers={"Origin": "", **testate})
        assert (_esito(r) == (403, "foreign_page")) is not entra if r.content else entra
        if entra:
            break
    # leggere si puo': la risposta la pagina straniera non la vede
    assert c.get(IMPOSTAZIONI, headers={"Origin": "", **testate}).status_code in (200, 401)


def test_the_plugins_routes_too_are_closed_to_a_foreign_page(nas):
    c = _da(nas)
    _imposta(c)
    r = c.post("/api/v1/stanotte/vivo", json={}, headers={"Origin": "http://altro"})
    assert _esito(r) == (403, "foreign_page")


@pytest.mark.parametrize(
    "testate",
    [
        {"Content-Length": "8193"},
        {"Content-Length": ""},
        {"Content-Length": "-1"},
        {"Content-Length": "1e3"},
        {"Content-Length": "2", "Transfer-Encoding": "chunked"},  # vince chunked (RFC 9112 6.3)
    ],
)
def test_a_login_without_end_is_not_read(nas, testate):
    _imposta(_da(nas))
    r = _da(nas).post(ENTRA, content=b"{}", headers=testate)
    assert _esito(r) == (413, "too_long")


def test_a_login_as_long_as_the_limit_is_read(nas):
    _imposta(_da(nas))
    r = _da(nas).post(ENTRA, content=b" " * 8192, headers={"Content-Type": "application/json"})
    assert r.status_code == 422
    r = _da(nas).post(ENTRA, content=b" " * 8193, headers={"Content-Type": "application/json"})
    assert _esito(r) == (413, "too_long")


def test_a_long_password_still_fits_the_login(nas):
    assert _esito(_entra(_da(nas), "x" * 60, "\U0001f600" * 512)) == (409, "no_login")
    _imposta(_da(nas))
    assert _esito(_entra(_da(nas), "x" * 60, "\U0001f600" * 512)) == (401, "wrong_login")


def test_the_page_that_asks_dresses_as_the_app(nas, db):
    _imposta(_da(nas))
    with transaction(db):
        config.write(db, "language", "en")
        config.write(db, "theme_accent", "corallo")
    assert _da(nas).get(ENTRA).json() == {
        "entered": False, "language": "en", "theme_accent": "corallo",
    }  # fmt: skip


def test_the_account_stays_when_the_app_starts_again_and_so_do_the_devices(nas, db_path, web):
    c = _da(nas)
    _imposta(c)
    di_nuovo = _da(create_app(db_path, web_dir=web, hosts=[NAS]))
    assert _esito(di_nuovo.get(IMPOSTAZIONI)) == (401, "login_required")
    di_nuovo.cookies.update(c.cookies)
    assert di_nuovo.get(IMPOSTAZIONI).status_code == 200


def test_the_file_deleted_by_hand_forgets_password_devices_and_tries(nas, db, db_path, web):
    c = _da(nas)
    _imposta(c)
    c.post(NOTIFICHE, json={"endpoint": FCM + "c", "p256dh": "P", "auth": "A"})
    _entra(_da(nas), UTENTE, "no")
    account.path_for(db_path).unlink()
    riaperta = create_app(db_path, web_dir=web, hosts=[NAS])
    assert db.execute("SELECT 1 FROM login_tries").fetchall() == []
    assert db.execute("SELECT 1 FROM login_sessions").fetchall() == []
    assert devices.every(db) == []
    assert _da(riaperta).get(IMPOSTAZIONI).status_code == 200


def test_a_broken_file_closes_and_does_not_open(nas, db_path, web):
    _imposta(_da(nas))
    account.path_for(db_path).write_text("{", encoding="utf-8")
    rotta = create_app(db_path, web_dir=web, hosts=[NAS])
    assert _esito(_da(rotta).get(IMPOSTAZIONI)) == (401, "login_required")
    assert _entra(_da(rotta)).status_code == 401


def test_the_password_is_in_no_backup(nas, db_path):
    c = _da(nas)
    _imposta(c)
    testo = c.get("/api/v1/backup/export").text
    assert "login_sessions" not in testo
    conto = account.read(db_path)
    assert conto is not None
    assert conto.hash not in testo


def test_who_is_in_does_not_wait_for_who_is_out(nas):
    """La fila di chi prova da fuori e' piena: chi e' dentro cambia la password lo stesso."""
    c = _da(nas)
    _imposta(c)
    nas.state.turns._waiting[CASA] = 8
    assert _esito(_entra(_da(nas))) == (429, "busy")
    assert _entra(_da(nas, "192.168.1.31")).status_code == 200
    dietro = _da(
        nas, CASA, False, **{"X-Forwarded-For": "100.70.1.2"}
    )  # un altro, dietro lo stesso proxy
    assert _entra(dietro).status_code == 200
    nas.state.turns_inside._waiting["2"] = 8  # un altro dentro occupa la sua fila, non questa
    _imposta(c, ALTRA, current=PASSWORD)
    nas.state.turns_inside._waiting["1"] = 8
    assert _esito(c.post(f"{CARTA}/off", json={"current": ALTRA})) == (429, "busy")


def test_who_is_in_waits_too_after_five_wrong_ones(nas, db):
    c = _da(nas)
    _imposta(c)
    for _ in range(4):
        assert _esito(c.post(f"{CARTA}/off", json={"current": "no"})) == (403, "wrong_password")
    _imposta(c, ALTRA, current=PASSWORD)
    for _ in range(5):
        assert _esito(c.post(f"{CARTA}/off", json={"current": "no"})) == (403, "wrong_password")
    assert _esito(c.post(f"{CARTA}/off", json={"current": ALTRA})) == (429, "too_many_tries")


def test_the_right_password_of_now_forgets_the_wrong_ones(nas, db):
    _imposta(_da(nas))
    conto = nas.state.account
    assert login._look_again(db, conto, 1, "no") is False
    assert login._look_again(db, conto, 2, "no") is False
    assert login._look_again(db, conto, 1, PASSWORD) is True
    assert _conti(db) == {"session 2": 1}


def test_one_password_at_a_time_and_eight_waiting_for_each_address():
    async def prova():
        turni, dentro, ordine = login.Turns(), asyncio.Event(), []

        async def uno(chi, aspetta=False):
            async with turni.take(chi):
                ordine.append(chi)
                if aspetta:
                    await dentro.wait()

        primo = asyncio.create_task(uno("a", aspetta=True))
        await asyncio.sleep(0)
        fila = [*"a" * 7, *"b" * 8, *"c" * 8]
        altri = [asyncio.create_task(uno(chi)) for chi in fila]
        await asyncio.sleep(0)
        for pieno in "abc":
            with pytest.raises(HTTPException) as e:
                await uno(pieno)
            assert (e.value.status_code, e.value.detail) == (429, {"code": "busy"})
        altri += [asyncio.create_task(uno(chi)) for chi in "d" * 7 + "e"]
        await asyncio.sleep(0)
        with pytest.raises(HTTPException):  # trentadue in tutto, anche per chi e' solo
            await uno("nuovo")
        assert ordine == ["a"]
        dentro.set()
        await asyncio.gather(primo, *altri)
        await uno("a")
        assert not turni._waiting
        return ordine

    assert asyncio.run(prova()) == [*"a" * 8, *"b" * 8, *"c" * 8, *"d" * 7, "e", "a"]


@pytest.mark.parametrize(
    ("chi", "per_chi", "conta"),
    [
        ("8.8.8.8", [], "8.8.8.8"),
        ("8.8.8.8", ["1.2.3.4"], "8.8.8.8"),
        ("172.18.0.2", ["9.9.9.9, 1.2.3.4"], "1.2.3.4"),
        ("172.18.0.2", ["9.9.9.9,1.2.3.4"], "1.2.3.4"),
        ("172.18.0.2", ["9.9.9.9", " 1.2.3.4 "], "1.2.3.4"),
        ("172.18.0.2", ["boh"], "172.18.0.2"),
        ("2001:db8:1:2:3::4", [], "2001:db8:1:2::/64"),
        (None, [], "None"),
    ],
)
def test_an_address_is_counted_as_its_nearest_proxy_says(chi, per_chi, conta):
    """Cio' che sta prima nella catena lo scrive chi chiama: conta l'ultimo, del proxy."""
    assert home_net.asker(chi, per_chi) == conta


@pytest.mark.parametrize(
    ("origine", "proxy"),
    [(None, False), ("http://localhost:5173", False), ("http://127.0.0.1", False),
     ("https://astro.example.org", True), ("null", True), ("x://y://localhost", True)],
)  # fmt: skip
def test_a_silent_proxy_is_told_by_the_page_that_writes(origine, proxy):
    testate = {"host": "localhost:8765"} | ({"origin": origine} if origine else {})
    assert home_net.is_proxied(testate, iter(("127.0.0.1", "localhost"))) is proxy


def test_the_https_cookie_is_read_first():
    conto = account.made(UTENTE, PASSWORD)
    richiesta: Any = SimpleNamespace(cookies={f"astrolog-{conto.id}": "chiaro"})
    assert session_cookie.key_of(richiesta, conto) == ("chiaro", False)
    vuota: Any = SimpleNamespace(cookies={})
    assert session_cookie.key_of(vuota, conto) == ("", False)
    richiesta.cookies[f"__Host-astrolog-{conto.id}"] = "chiuso"
    assert session_cookie.key_of(richiesta, conto) == ("chiuso", True)
    assert sessions.STAYS_S == 30 * 86400
