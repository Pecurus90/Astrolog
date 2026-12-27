"""Chi entra da un altro PC (ADR 0055): solo le rotte del plugin, da qualunque rete, solo con la
chiave di un computer. La pagina, che porta la chiave di avvio, mai."""

import socket
import sqlite3
import time

import pytest
from fastapi.testclient import TestClient

from astrolog import home_net
from astrolog.api import access, nina_link
from astrolog.api.app import TOKEN_HEADER, create_app
from astrolog.db.connect import connect
from astrolog.spine import backup, night_setup, nina_computers, rigs
from group_bench import luogo
from night_bench import M31, progetto, riga, setup

AVVIO = "chiave-di-avvio"
SETUP = "/api/v1/stanotte/setup"
CARTA = "/api/v1/settings/nina/computers"
IN_CASA = "192.168.1.30"


def _da(app, indirizzo, host="192.168.1.20"):
    return TestClient(app, base_url=f"http://{host}:8765", client=(indirizzo, 50123))


@pytest.fixture
def desktop(db_path, monkeypatch, tmp_path):
    monkeypatch.setattr(home_net, "_way_out", lambda: "192.168.1.20")
    (tmp_path / "web").mkdir()
    (tmp_path / "web" / "index.html").write_text("<head></head>", encoding="utf-8")
    app = create_app(db_path, token=AVVIO, web_dir=tmp_path / "web")
    with TestClient(app, base_url="http://127.0.0.1:8765", client=("127.0.0.1", 50000)) as c:
        c.headers[TOKEN_HEADER] = AVVIO
        yield app, c


def _nuovo(c, nome="PC 1"):
    r = c.post(CARTA, json={"name": nome})
    assert r.status_code == 200
    return r.json()["key"]


@pytest.mark.parametrize("da", ["127.0.0.1", IN_CASA])
def test_a_good_key_on_another_route_is_never_a_wrong_key(desktop, da):
    """Un 401 ferma la coda del plugin finche' la chiave non cambia, pose comprese: con la chiave
    buona una rotta che non e' sua, o non c'e' ancora, e' un 403, e il plugin scarta solo quella."""
    app, c = desktop
    chiave = _nuovo(c)
    altro = _da(app, da, "localhost" if da == "127.0.0.1" else "192.168.1.20")
    for rotta in ("/api/v1/stanotte/una-di-domani", "/api/v1/projects"):
        r = altro.post(rotta, json={}, headers={TOKEN_HEADER: chiave})
        assert (r.status_code, r.json()["detail"]["code"]) == (403, "plugin_only")
    if da == "127.0.0.1":
        r = altro.post("/api/v1/projects", json={}, headers={TOKEN_HEADER: "sbagliata"})
        assert (r.status_code, r.json()["detail"]["code"]) == (401, "token_required")


@pytest.mark.parametrize(
    ("indirizzo", "in_casa"),
    [
        ("192.168.1.30", True),
        ("10.0.0.7", True),
        ("172.16.0.1", True),
        ("172.32.0.1", False),
        ("169.254.3.4", True),
        ("100.64.0.1", True),
        ("100.127.255.254", True),
        ("100.128.0.1", False),
        ("fd7a:115c:a1e0::1", True),
        ("fe80::1%17", True),
        ("::ffff:192.168.1.30", True),
        ("::ffff:8.8.8.8", False),
        ("8.8.8.8", False),
        ("2001:db8::1", False),
        ("127.0.0.1", False),
        ("testclient", False),
        ("", False),
    ],
)
def test_the_home_network_is_the_private_ranges_and_tailscale(indirizzo, in_casa):
    assert home_net.is_home(indirizzo) is in_casa


@pytest.mark.parametrize(
    ("indirizzo", "questo"),
    [("127.0.0.1", True), ("127.8.0.1", True), ("::1", True), ("::ffff:127.0.0.1", True),
     ("192.168.1.30", False), ("testclient", False)],
)  # fmt: skip
def test_this_machine_is_the_loopback_alone(indirizzo, questo):
    assert home_net.is_this_machine(indirizzo) is questo


def test_another_pc_reads_the_setups_with_its_key(desktop):
    app, c = desktop
    chiave = _nuovo(c)
    altro = _da(app, IN_CASA)
    assert altro.get(SETUP, headers={TOKEN_HEADER: chiave}).status_code == 200
    for sbagliata in ({}, {TOKEN_HEADER: "no"}, {TOKEN_HEADER: AVVIO}, {TOKEN_HEADER: ""}):
        r = altro.get(SETUP, headers=sbagliata)
        assert (r.status_code, r.json()["detail"]["code"]) == (401, "token_required")


@pytest.mark.parametrize("da", [IN_CASA, "8.8.8.8"])
@pytest.mark.parametrize("percorso", ["/", "/impostazioni", "/%09api/v1/stanotte/setup"])
def test_another_pc_gets_a_page_that_says_it_is_closed(desktop, percorso, da):
    """`%09`: l'URL perde il tab e sembra la rotta del plugin, l'instradamento serve la pagina."""
    app, c = desktop
    for k in (_nuovo(c), AVVIO):
        r = _da(app, da).get(percorso, headers={TOKEN_HEADER: k})
        assert r.status_code == 403
        assert r.text == '<head><meta name="astrolog-door" content="closed"></head>'


@pytest.mark.parametrize("percorso", ["/docs", "/openapi.json", "/api/health",
                                      "/api/v1/stanotte/piano/pagina", CARTA])  # fmt: skip
def test_another_pc_gets_nothing_but_the_plugin_routes(desktop, percorso):
    app, c = desktop
    chiave = _nuovo(c)
    for k in (chiave, AVVIO):
        r = _da(app, IN_CASA).get(percorso, headers={TOKEN_HEADER: k})
        assert (r.status_code, r.json()["detail"]["code"]) == (403, "plugin_only")
        assert AVVIO not in r.text


def test_the_method_counts_too(desktop):
    app, c = desktop
    r = _da(app, IN_CASA).put(SETUP, headers={TOKEN_HEADER: _nuovo(c)})
    assert (r.status_code, r.json()["detail"]["code"]) == (403, "plugin_only")


# Da dove chiama il plugin: chi si collega, e per chi dice di chiamare un proxy.
PROVENIENZE = {
    "questo-pc": ("127.0.0.1", None),
    "casa": (IN_CASA, None),
    "tailscale": ("100.101.102.103", None),
    "internet": ("8.8.8.8", None),
    "internet-ipv6": ("2001:db8::1", None),
    "proxy-di-questo-pc": ("8.8.8.8", "8.8.8.8"),
    "proxy-in-un-container": ("172.18.0.2", "8.8.8.8"),
}


@pytest.mark.parametrize("da", PROVENIENZE)
@pytest.mark.parametrize(("metodo", "rotta"), sorted(access.PLUGIN_ROUTES))
def test_the_plugin_enters_from_any_network_with_its_key_alone(desktop, metodo, rotta, da):
    """Marco 27/12: la rete del plugin la sceglie chi lo installa; conta solo la chiave."""
    app, c = desktop
    indirizzo, per_chi = PROVENIENZE[da]
    altro = _da(app, indirizzo, "localhost" if da == "questo-pc" else "astro.example.org")
    testate = {"X-Forwarded-For": per_chi} if per_chi else {}
    # un corpo vuoto: 200 o 422 li dice la rotta, dopo la porta
    r = altro.request(metodo, rotta, headers={**testate, TOKEN_HEADER: _nuovo(c)})
    assert r.status_code in (200, 422)
    for chiave in (None, "", "sbagliata", *([] if da == "questo-pc" else [AVVIO])):
        con = testate if chiave is None else {**testate, TOKEN_HEADER: chiave}
        r = altro.request(metodo, rotta, headers=con)
        assert (r.status_code, r.json()) == (401, {"detail": {"code": "token_required"}})


@pytest.mark.parametrize("percorso", ["/docs", "/api/health", "/api/v1/tower", CARTA])
def test_from_the_internet_the_rest_stays_closed_even_with_a_key(desktop, percorso):
    app, c = desktop
    for k in (_nuovo(c), AVVIO):
        r = _da(app, "8.8.8.8").get(percorso, headers={TOKEN_HEADER: k})
        assert (r.status_code, r.json()["detail"]["code"]) == (403, "outside_home")
        assert AVVIO not in r.text


def test_a_key_turned_off_is_refused_from_the_internet_too(desktop):
    app, c = desktop
    chiave = {TOKEN_HEADER: _nuovo(c)}
    fuori = _da(app, "8.8.8.8")
    assert fuori.get(SETUP, headers=chiave).status_code == 200
    assert c.patch(f"{CARTA}/1", json={"on": False}).status_code in (200, 204)
    r = fuori.get(SETUP, headers=chiave)
    assert (r.status_code, r.json()["detail"]["code"]) == (401, "token_required")


@pytest.mark.parametrize("host", ["192.168.1.20", "pc-studio", "pc.tail1234.ts.net"])
def test_another_pc_may_call_this_one_by_any_name(desktop, host):
    app, c = desktop
    r = _da(app, "100.101.102.103", host).get(SETUP, headers={TOKEN_HEADER: _nuovo(c)})
    assert r.status_code == 200


def test_on_this_pc_an_unknown_name_stays_refused(desktop):
    """DNS rebinding: una pagina straniera nel browser di questo PC arriva dal loopback."""
    _, c = desktop
    chiave = {TOKEN_HEADER: AVVIO, "host": "evil.example"}
    assert c.get("/api/health", headers=chiave).status_code == 403  # nemmeno con la chiave
    assert c.get("/", headers={"host": "evil.example"}).status_code == 400
    # il nome di Tailscale e' la porta dei telefoni (ADR 0056): la chiave di avvio li' non apre
    chiave = {TOKEN_HEADER: AVVIO, "host": "pc.tail1234.ts.net"}
    assert c.get("/api/health", headers=chiave).status_code == 403


def test_the_plugin_on_this_pc_enters_with_its_key_on_its_routes_alone(desktop):
    _, c = desktop
    chiave = _nuovo(c)
    assert c.get(SETUP, headers={TOKEN_HEADER: chiave}).status_code == 200
    r = c.get("/api/health", headers={TOKEN_HEADER: chiave})
    assert (r.status_code, r.json()["detail"]["code"]) == (403, "plugin_only")


def test_on_the_nas_no_key_enters_and_a_dead_one_does_not(db_path):
    # il nome Tailscale del NAS entra senza dichiararlo (Marco 13/12)
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        assert c.get(SETUP).status_code == 200
        chiave = _nuovo(c)
        assert c.get(SETUP, headers={TOKEN_HEADER: chiave}).status_code == 200
        assert c.get(SETUP, headers={TOKEN_HEADER: "vecchia"}).status_code == 401
        assert c.get(SETUP, headers={"host": "nas.tail1234.ts.net"}).status_code == 200
        assert c.get("/api/health", headers={TOKEN_HEADER: "vecchia"}).status_code == 200


def test_two_computers_each_with_its_key_one_turned_off_the_other_stays(desktop, db_path):
    app, c = desktop
    uno, due = _nuovo(c, "Osservatorio"), _nuovo(c, "Terrazzo")
    assert uno != due and len(uno) >= 32
    altro = _da(app, IN_CASA)
    righe = {q["name"]: q for q in c.get(CARTA).json()["computers"]}
    assert [righe[n]["key_end"] for n in ("Osservatorio", "Terrazzo")] == [uno[-4:], due[-4:]]
    r = c.patch(f"{CARTA}/{righe['Osservatorio']['id']}", json={"on": False})
    assert {q["name"]: q["off_at"] is None for q in r.json()["computers"]} == {
        "Osservatorio": False,
        "Terrazzo": True,
    }
    assert altro.get(SETUP, headers={TOKEN_HEADER: uno}).status_code == 401
    assert altro.get(SETUP, headers={TOKEN_HEADER: due}).status_code == 200
    c.patch(f"{CARTA}/{righe['Osservatorio']['id']}", json={"on": True})
    assert altro.get(SETUP, headers={TOKEN_HEADER: uno}).status_code == 200
    # la chiave intera non sta da nessuna parte: ne' nella risposta, ne' nel database
    assert uno not in c.get(CARTA).text
    conn = connect(db_path)
    assert uno not in str([tuple(r) for r in conn.execute("SELECT * FROM nina_computers")])
    conn.close()


def test_a_new_key_kills_the_old_one_and_turns_the_computer_on(desktop):
    app, c = desktop
    vecchia = _nuovo(c)
    (pc,) = c.get(CARTA).json()["computers"]
    c.patch(f"{CARTA}/{pc['id']}", json={"on": False})
    r = c.post(f"{CARTA}/{pc['id']}/key").json()
    assert r["name"] == "PC 1"
    altro = _da(app, IN_CASA)
    assert altro.get(SETUP, headers={TOKEN_HEADER: vecchia}).status_code == 401
    assert altro.get(SETUP, headers={TOKEN_HEADER: r["key"]}).status_code == 200


def test_a_name_is_needed_and_is_one_computer_s(desktop):
    _, c = desktop
    _nuovo(c, "  Osservatorio ")
    assert c.get(CARTA).json()["computers"][0]["name"] == "Osservatorio"
    r = c.post(CARTA, json={"name": "osservatorio"})
    assert (r.status_code, r.json()["detail"]["code"]) == (409, "name_taken")
    assert c.post(CARTA, json={"name": "  "}).status_code == 422
    for r in (c.patch(f"{CARTA}/99", json={"on": True}), c.post(f"{CARTA}/99/key")):
        assert (r.status_code, r.json()["detail"]["code"]) == (404, "computer_not_found")


def test_a_call_dates_the_computer_once_a_minute(desktop, monkeypatch):
    app, c = desktop
    chiave = _nuovo(c)
    assert c.get(CARTA).json()["computers"][0]["heard_at"] is None
    altro = _da(app, IN_CASA)
    viste = []
    for ora in ("2026-12-22T20:00:00.000Z", "2026-12-22T20:00:59.000Z", "2026-12-22T20:01:00.000Z"):
        monkeypatch.setattr(nina_computers, "now_iso", lambda ora=ora: ora)
        altro.get(SETUP, headers={TOKEN_HEADER: chiave})
        viste.append(c.get(CARTA).json()["computers"][0]["heard_at"])
    assert viste == ["2026-12-22T20:00:00.000Z"] * 2 + ["2026-12-22T20:01:00.000Z"]


def test_the_card_names_the_setup_and_the_site_of_the_last_plan(desktop, db_path):
    _, c = desktop
    _nuovo(c)
    conn = connect(db_path)
    luogo(conn)
    _, key = setup(conn)
    nina_computers.uses(conn, 1, key, 1)
    (pc,) = c.get(CARTA).json()["computers"]
    nome = conn.execute("SELECT name FROM sites").fetchone()[0]
    assert pc["setup"] == next(iter(rigs.titles(conn).values())) and pc["site"] == nome
    # il setup non c'e' piu' (ottica cambiata): la riga resta, senza nome
    nina_computers.uses(conn, 1, "altro|setup|1", 1)
    assert c.get(CARTA).json()["computers"][0]["setup"] is None
    conn.close()


def test_a_locked_database_does_not_refuse_the_plugin(desktop, monkeypatch):
    """La scansione tiene il database: la data si perde, il piano no."""
    app, c = desktop
    chiave = _nuovo(c)

    def occupato(*_a):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(nina_computers, "_date", occupato)
    assert _da(app, IN_CASA).get(SETUP, headers={TOKEN_HEADER: chiave}).status_code == 200


def test_the_plan_asked_with_its_key_writes_the_computer_s_setup(desktop, db_path):
    app, c = desktop
    chiave = _nuovo(c)
    conn = connect(db_path)
    luogo(conn)
    _, key = setup(conn)
    riga(conn, progetto(conn, key, M31), "l", 10)
    conn.close()
    r = _da(app, IN_CASA).post("/api/v1/stanotte/piano", json={}, headers={TOKEN_HEADER: chiave})
    assert r.status_code == 200
    assert c.get(CARTA).json()["computers"][0]["setup"] is not None


def test_the_computers_come_back_from_the_answers_file(desktop, db_path):
    app, c = desktop
    chiave = _nuovo(c)
    conn = connect(db_path)
    dati = backup.collect(conn, this_machine=True)
    conn.execute("DELETE FROM nina_computers")
    assert nina_computers.of_key(conn, chiave) is None
    assert backup.has_answers({"nina_computers": dati["nina_computers"]})
    assert backup.summary({"nina_computers": dati["nina_computers"]})["answers"] == 1
    backup.restore(conn, dati)
    assert nina_computers.of_key(conn, chiave) is not None
    conn.close()


def test_the_exported_file_carries_no_computer_and_an_imported_one_opens_nothing(desktop, db_path):
    """Esporta va su un'altra macchina: le chiavi restano qui, come dei servizi (ADR 0017)."""
    _, c = desktop
    chiave = _nuovo(c)
    assert "nina_computers" not in c.get("/api/v1/backup/export").json()
    conn = connect(db_path)
    night_setup.write(conn, "a|b|1", {"cool_s": 600})
    altrui = backup.collect(conn, this_machine=True)
    conn.execute("DELETE FROM nina_computers")
    conn.execute("DELETE FROM rig_night")
    assert c.post("/api/v1/backup/import", json=altrui).status_code == 200
    assert nina_computers.of_key(conn, chiave) is None
    assert night_setup.read(conn, "a|b|1").cool_s == 600  # il resto del file torna
    conn.close()


def test_an_older_file_does_not_bring_a_dead_key_back(desktop, db_path):
    """Il file delle risposte di prima di Nuova chiave e di Spegni: il computer che c'e' gia' resta
    com'e', con la sua ultima chiamata."""
    app, c = desktop
    altro = _da(app, IN_CASA)
    conn = connect(db_path)

    def entra(chiave):
        return altro.get(SETUP, headers={TOKEN_HEADER: chiave}).status_code

    vecchia = _nuovo(c)
    file = backup.collect(conn, this_machine=True)
    computer = c.get(CARTA).json()["computers"][0]["id"]
    nuova = c.post(f"{CARTA}/{computer}/key").json()["key"]
    assert (entra(vecchia), entra(nuova)) == (401, 200)
    prima = c.get(CARTA).json()["computers"]
    assert prima[0]["heard_at"] is not None
    backup.restore(conn, file)
    assert (entra(vecchia), entra(nuova)) == (401, 200)
    assert c.get(CARTA).json()["computers"] == prima

    c.patch(f"{CARTA}/{computer}", json={"on": False})
    backup.restore(conn, file)
    assert (entra(vecchia), entra(nuova)) == (401, 401)
    conn.close()


def test_a_scan_writing_delays_the_plugin_less_than_a_second(desktop, db_path):
    """La data aspetta 0,2 s il database occupato, non i 5 s delle altre scritture."""
    app, c = desktop
    chiave = _nuovo(c)
    scrive = connect(db_path)
    scrive.execute("BEGIN IMMEDIATE")
    prima = time.monotonic()
    r = _da(app, IN_CASA).get(SETUP, headers={TOKEN_HEADER: chiave})
    assert r.status_code == 200 and time.monotonic() - prima < 2.5
    scrive.execute("ROLLBACK")
    scrive.close()


def test_the_card_says_where_to_write_and_whether_a_key_is_needed(db_path, monkeypatch):
    monkeypatch.setattr(
        home_net,
        "addresses",
        lambda: [("192.168.1.20", False), ("172.20.0.1", False), ("100.70.1.2", True)],
    )
    with TestClient(
        create_app(db_path, token=AVVIO, alone=True), base_url="http://127.0.0.1", client=("::1", 1)
    ) as c:  # ASTROLOG_HOST=127.0.0.1: gli altri indirizzi non rispondono, non si scrivono
        r = c.get(CARTA, headers={TOKEN_HEADER: AVVIO}).json()
    assert r["addresses"] == [
        {"url": "http://127.0.0.1:8765", "network": nina_link.Network.HERE},
    ]
    with TestClient(
        create_app(db_path, token=AVVIO, port=9000), base_url="http://127.0.0.1", client=("::1", 1)
    ) as c:
        r = c.get(CARTA, headers={TOKEN_HEADER: AVVIO}).json()
    assert r["needs_key"] is True
    assert r["addresses"] == [
        {"url": "http://192.168.1.20:9000", "network": nina_link.Network.HOME},
        {"url": "http://172.20.0.1:9000", "network": nina_link.Network.OTHER},
        {"url": "http://100.70.1.2:9000", "network": nina_link.Network.TAILSCALE},
    ]
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        r = c.get(CARTA).json()  # sul NAS: l'indirizzo e' quello con cui si apre la pagina
    assert (r["needs_key"], r["addresses"]) == (False, [])


def test_the_addresses_are_the_way_out_first_then_tailscale(monkeypatch):
    monkeypatch.setattr(home_net, "_way_out", lambda: "192.168.1.20")
    monkeypatch.setattr(
        home_net, "_named", lambda: ["172.20.0.1", "192.168.1.20", "100.70.1.2", "8.8.8.8"]
    )
    # la VPN puo' essere la via d'uscita: gli altri indirizzi restano, dopo
    assert home_net.addresses() == [("192.168.1.20", False), ("172.20.0.1", False),
                                    ("100.70.1.2", True)]  # fmt: skip
    monkeypatch.setattr(home_net, "_way_out", lambda: None)
    assert home_net.addresses() == [("172.20.0.1", False), ("192.168.1.20", False),
                                    ("100.70.1.2", True)]  # fmt: skip
    # il traffico esce da Tailscale (exit node): non si scrive due volte
    monkeypatch.setattr(home_net, "_way_out", lambda: "100.70.1.2")
    assert home_net.addresses()[-1:] == [("100.70.1.2", True)]
    assert len(home_net.addresses()) == 3


def test_the_way_out_is_asked_to_the_system_and_the_names_to_its_resolver(monkeypatch):
    chiesto = []

    class Presa:
        def __init__(self, *come):
            chiesto.append(come)

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def connect(self, dove):
            chiesto.append(dove)

        def getsockname(self):
            return ("192.168.1.20", 50123)

    monkeypatch.setattr(home_net.socket, "socket", Presa)
    assert home_net._way_out() == "192.168.1.20"
    assert chiesto == [(socket.AF_INET, socket.SOCK_DGRAM), ("192.0.2.1", 9)]

    def nomi(*come):
        chiesto.append(come)
        return [(socket.AF_INET, 1, 0, "", ("172.20.0.1", 0))]

    monkeypatch.setattr(home_net.socket, "gethostname", lambda: "pc-studio")
    monkeypatch.setattr(home_net.socket, "getaddrinfo", nomi)
    assert home_net._named() == ["172.20.0.1"]
    assert chiesto[-1] == ("pc-studio", None, socket.AF_INET)


def test_without_a_network_there_is_no_way_out_and_no_name(monkeypatch):
    def niente(*_a):
        raise OSError

    class Presa(socket.socket):
        connect = niente

    monkeypatch.setattr(home_net.socket, "socket", Presa)
    monkeypatch.setattr(home_net.socket, "getaddrinfo", niente)
    assert (home_net._way_out(), home_net._named()) == (None, [])


@pytest.mark.parametrize(
    ("percorso", "aperto"),
    [("/", True), ("/impostazioni", True), ("/assets/app.js", True), ("/assets-x/app.js", False),
     ("/openapi.json", True), ("/api/health", False), ("/altro.json", False), ("/sw.js", True),
     ("/manifest.webmanifest", True), ("/icona-192.png", True), ("/x/sw.js", False)],
)  # fmt: skip
def test_pages_their_files_and_the_api_docs_are_open_on_this_pc(percorso, aperto):
    assert access._is_open(percorso) is aperto


def test_every_plugin_route_exists(desktop):
    app, _ = desktop
    esistono = {(m.upper(), p) for p, ops in app.openapi()["paths"].items() for m in ops}
    assert esistono >= access.PLUGIN_ROUTES
