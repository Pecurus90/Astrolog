"""NEO e comete di un sito (passo 44.6.8, ricerca.md): il giro intero contro un MPC finto, con
sigle inventate; la copia che resta, chi esce, cosa si manda del sito, le rotte."""

import json
import urllib.error
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from astrolog.api import orbits as api_orbits
from astrolog.clock import iso_z
from astrolog.db.connect import connect
from astrolog.research import moving
from astrolog.site_of import home_site
from group_bench import luogo

ORA = datetime(2026, 12, 24, 20, 0, tzinfo=UTC)
CASA = ("Casa", 45.5455, -11.5354, "Europe/Rome")
TESTA = "              **** 01  1       0.00      0.00        0         0         0                  9.0  4.0"  # noqa: E501
COMETA = "0002P         2027 02  9.9885  0.339000  0.848300  187.3000  334.0000   11.4000  20261224  {h:>4}  6.0  2P/Encke"  # noqa: E501


def _listato(nome, dec, mag):
    return {"Temp_Desig": nome, "R.A.": 2.0, "Decl.": dec, "V": mag, "Not_Seen_dys": 1.0}


def _aiuto(*righe):
    corpo = "\n".join(
        f'<p><input type="checkbox" name="Obj" VALUE="x"> {n}      Pos = (07 59, {d}), V = 17.0, '
        f'El. = 137.8, 1-sig unc. =     {s}", b = +10.2, Mot. =   13.08"/min, 1-opp Apollo'
        for n, d, s in righe
    )
    return f"The following object(s) (count = {len(righe)}) were selected:\n{corpo}"


def _percorso(titolo, riga=True):
    tabella = "2026 12 24 170000 03 25 50.7 +20 37 24   0.097   1.082  117.3   9.4  18.4   +1.56    +0.33    047  +08   -04   0.99   171  +00        45 120.7 / Map"  # noqa: E501
    return (
        f"<b> {titolo}</b>\n<p>Further observations?</a>  Useful for orbit improvement.\n"
        f"<pre>\n{tabella if riga else '... Suppressed ...'}\n</pre>\n"
    )


def _da_confermare(nome):
    riga = "2026 12 24 2030   10 20.67  +43 40.6   125.7  19.3   -4.81   7.79  229  +21   -50    0.99  044  +42   Map"  # noqa: E501
    return f"<b>{nome}</b><pre>\n{riga}\n</pre>"


class Mpc:
    """Un MPC finto: risponde per indirizzo, e ricorda cosa gli e' stato chiesto."""

    def __init__(self):
        self.lista = [_listato("ZZ00001", 10, 19.0)]
        self.aiuto = _aiuto(("2026 AB1", "+20.0", "24.7"))
        self.comete = f"{TESTA}\n{COMETA.format(h=5.0)}\n"
        self.chieste = []
        self.guasto = None
        self.pagine = {}

    def __call__(self, url, form=None):
        self.chieste.append((url, form))
        if url in self.pagine:
            return self.pagine[url]
        if self.guasto and self.guasto[0] in url:
            raise self.guasto[1]
        if url == moving.TO_CONFIRM_URL:
            return self.lista
        if url == moving.WANTED_URL:
            return self.aiuto
        if url == moving.COMETS_URL:
            return self.comete
        if url == moving.CONFIRM_PATH_URL:
            return _da_confermare(form["obj"])
        return "".join(_percorso(n) for n in form["TextArea"].split("\r\n"))

    def moduli(self, url):
        return [f for u, f in self.chieste if u == url]


@pytest.fixture
def mpc(monkeypatch):
    finto = Mpc()
    monkeypatch.setattr(moving, "_fetch", finto)
    return finto


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c, CASA)
    yield c
    c.close()


def _righe(db):
    campi = "kind, source, name, title, sigma_arcsec, wanted"
    return [tuple(r) for r in db.execute(f"SELECT {campi} FROM moving_targets ORDER BY id")]  # noqa: S608


def test_a_round_writes_who_asks_for_observations_with_its_path(db, mpc):
    assert moving.refresh(db, home_site(db), ORA) == "ok"
    assert _righe(db) == [
        ("neo", "mpc", "2026 AB1", "2026 AB1", 24.7, 1),
        ("cometa", "mpc", "2P/Encke", "2P/Encke", None, 1),
        ("neo", "neocp", "ZZ00001", "ZZ00001", None, None),
    ]
    (punto,) = json.loads(db.execute("SELECT path_json FROM moving_targets").fetchone()[0])
    assert punto[0] == "2026-12-24T17:00:00.000Z"
    assert punto[1:3] == pytest.approx([51.46125, 20.62333], abs=1e-4)
    assert (punto[3], punto[5]) == (18.4, 15)


def test_the_site_goes_out_rounded_to_a_kilometre_and_to_the_paths_alone(db, mpc):
    db.execute("UPDATE sites SET elevation_m = 123.6, elevation_source = 'declared'")
    moving.refresh(db, home_site(db), ORA)
    posto = {"long": "348.46", "lat": "45.55", "alt": "124"}
    for url in (moving.PATHS_URL, moving.CONFIRM_PATH_URL):
        (modulo,) = mpc.moduli(url)
        assert modulo | posto == modulo
    (aiuto,) = mpc.moduli(moving.WANTED_URL)
    assert aiuto["date"] == "20261224"
    assert not {"lat", "long"} & set(aiuto)


def test_who_never_rises_or_is_too_faint_is_not_asked_for(db, mpc):
    mpc.lista += [
        _listato("BASSO", -24.6, 18.0),
        _listato("GIUSTO", -24.4, 21.0),
        _listato("FIOCO", 10, 21.1),
    ]
    mpc.aiuto = _aiuto(("2026 AB1", "+20.0", "24.7"), ("2026 CD2", "-24.6", "9.0"))
    moving.refresh(db, home_site(db), ORA)
    assert [f["obj"] for f in mpc.moduli(moving.CONFIRM_PATH_URL)] == ["ZZ00001", "GIUSTO"]
    assert mpc.moduli(moving.PATHS_URL)[0]["TextArea"] == "2026 AB1\r\n2P/Encke"


def test_only_so_many_are_followed_the_brightest_first(db, mpc):
    mpc.lista = [_listato(f"ZZ{k:05}", 10, 20 - k / 100) for k in range(12)]
    moving.refresh(db, home_site(db), ORA)
    chiesti = [f["obj"] for f in mpc.moduli(moving.CONFIRM_PATH_URL)]
    assert chiesti == [f"ZZ{k:05}" for k in range(11, 1, -1)]


def test_a_comet_fainter_than_the_limit_is_left_out(db, mpc):
    mpc.comete = f"{TESTA}\n{COMETA.format(h=25.0)}\n"
    moving.refresh(db, home_site(db), ORA)
    assert [r[0] for r in _righe(db)] == ["neo", "neo"]


def test_nothing_is_asked_where_the_mpc_lets_no_program_in(db, mpc):
    """robots.txt dell'MPC, letto il 26/12/2026: `Disallow: /iau/Ephemerides/Comets/`."""
    assert moving.refresh(db, home_site(db), ORA) == "ok"
    assert [u for u, _ in mpc.chieste if "/iau/Ephemerides/" in u] == []


@pytest.mark.parametrize(
    "titolo, seguita",
    [
        ("3D/Biela", False),
        ("3D-A/Biela", False),
        ("D/1884 O1 (Barnard)", False),
        ("C/2026 D1 (Prova)", True),
        ("P/2026 D1-D (Prova)", True),
    ],
)
def test_a_comet_the_mpc_gives_as_lost_is_not_followed(db, mpc, titolo, seguita):
    """L'elenco intero tiene anche le comete perdute, con la magnitudine di quando c'erano."""
    mpc.comete = f"{TESTA}\n{COMETA.format(h=5.0).replace('2P/Encke', titolo)}\n"
    moving.refresh(db, home_site(db), ORA)
    assert ("cometa" in [r[0] for r in _righe(db)]) is seguita


def test_the_whole_list_is_chosen_from_without_following_the_planets(db, mpc, monkeypatch):
    """Migliaia di comete a passi di un giorno: secondi, per una scelta che non cambia."""

    def mai(*_):
        raise AssertionError("integrata")

    monkeypatch.setattr(moving.minor.nbody, "at_instants", mai)
    moving.refresh(db, home_site(db), ORA)
    assert mpc.moduli(moving.PATHS_URL)[0]["TextArea"] == "2026 AB1\r\n2P/Encke"


def test_a_name_the_mpc_does_not_know_does_not_lose_the_others(db, mpc, monkeypatch):
    """Per un nome solo l'MPC rifiuta tutta la lista: si richiede senza quello."""

    def risponde(url, form=None):
        if url == moving.PATHS_URL and "2026 AB1" in form["TextArea"]:
            mpc.chieste.append((url, form))
            return "No object found with the name</a> 2026 AB1, please reenter it"
        return mpc(url, form)

    monkeypatch.setattr(moving, "_fetch", risponde)
    assert moving.refresh(db, home_site(db), ORA) == "ok"
    assert [f["TextArea"] for f in mpc.moduli(moving.PATHS_URL)] == [
        "2026 AB1\r\n2P/Encke", "2P/Encke",
    ]  # fmt: skip
    assert [r[2] for r in _righe(db)] == ["2P/Encke", "ZZ00001"]


def test_a_list_of_unknown_names_alone_gives_no_path(mpc):
    mpc.pagine[moving.PATHS_URL] = "No object found with the name</a> 433, please reenter it"
    assert moving._paths(["433"], {}) == []
    assert len(mpc.chieste) == 1


def test_a_comet_that_never_rises_leaves_its_place(db, mpc):
    """Da un sito dell'altro emisfero la cometa del banco non passa mai i 20 gradi."""
    (orbita,) = moving.mpc_pages.comets(mpc.comete)
    (vista,) = moving.minor.minor_seen([orbita], [ORA], [None], [moving._WHOLE_SKY])
    lontano = vista[0].dec_deg - 71 if vista[0].dec_deg > 0 else vista[0].dec_deg + 71
    db.execute("UPDATE sites SET latitude = ?", (lontano,))
    assert moving._bright_comets([orbita], ORA, home_site(db)) == []


def test_the_limits_are_in(db, mpc, monkeypatch):
    """Chi sta proprio sul limite, di altezza o di luce, si segue."""
    db.execute("UPDATE sites SET latitude = 45.5, elevation_m = NULL, elevation_source = NULL")
    mpc.lista = [_listato("BORDO", -24.5, 21.0)]
    moving.refresh(db, home_site(db), ORA)
    (modulo,) = mpc.moduli(moving.CONFIRM_PATH_URL)
    assert (modulo["obj"], modulo["alt"]) == ("BORDO", "0")
    (orbita,) = moving.mpc_pages.comets(mpc.comete)
    (vista,) = moving.minor.minor_seen(
        [replace(orbita, perturbed=False)], [ORA], [None], [moving._WHOLE_SKY]
    )
    monkeypatch.setattr(moving, "FAINTEST", vista[0].magnitude)
    assert moving._bright_comets([orbita], ORA, home_site(db)) == ["2P/Encke"]


@pytest.mark.parametrize(
    "longitudine, scritta", [(-0.001, "0.00"), (-0.01, "359.99"), (11, "11.00")]
)
def test_the_longitude_goes_east_from_zero(db, longitudine, scritta):
    db.execute("UPDATE sites SET longitude = ?", (longitudine,))
    assert moving._place(home_site(db))["long"] == scritta


def test_the_id_stays_and_who_left_the_lists_goes(db, mpc):
    casa = home_site(db)
    moving.refresh(db, casa, ORA)
    prima = dict(db.execute("SELECT name, id FROM moving_targets").fetchall())
    mpc.lista = []  # confermato, o svanito: una lista vuota e' una lista
    assert moving.refresh(db, casa, ORA) == "ok"
    dopo = dict(db.execute("SELECT name, id FROM moving_targets").fetchall())
    assert dopo == {k: v for k, v in prima.items() if k != "ZZ00001"}


def _http(codice):
    return urllib.error.HTTPError("https://x", codice, "x", None, None)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "dove, guasto, esito",
    [
        ("neocp.json", _http(503), "unreachable"),
        ("neaobs", _http(429), "limited"),
        ("AllCometEls", _http(403), "refused"),
        ("mpeph2", TimeoutError(), "unreachable"),
        ("confirmeph2", TimeoutError(), "unreachable"),
    ],
)
def test_a_round_that_fails_anywhere_leaves_the_copy_and_stops_there(db, mpc, dove, guasto, esito):
    casa = home_site(db)
    moving.refresh(db, casa, ORA)
    prima = _righe(db)
    mpc.lista, mpc.guasto, mpc.chieste = [_listato("NUOVO", 10, 18.0)], (dove, guasto), []
    dopo = ORA + timedelta(hours=6)
    assert moving.refresh(db, casa, dopo) == esito
    assert _righe(db) == prima
    assert dove in mpc.chieste[-1][0]
    riga = dict(db.execute("SELECT * FROM moving_targets_fetch").fetchone())
    assert riga == {
        "site_id": casa.id, "attempted_at": iso_z(dopo), "status": esito,
        "succeeded_at": iso_z(ORA), "next_at": iso_z(dopo + timedelta(hours=1)),
    }  # fmt: skip


@pytest.mark.parametrize(
    "campo, risposta",
    [("lista", "<html>"), ("aiuto", "Error from WebCS Script"), ("comete", "<html>")],
)
def test_a_service_that_changed_is_a_bad_answer_not_an_empty_night(db, mpc, campo, risposta):
    casa = home_site(db)
    moving.refresh(db, casa, ORA)
    prima = _righe(db)
    setattr(mpc, campo, risposta)
    assert moving.refresh(db, casa, ORA) == "bad_answer"
    assert _righe(db) == prima


@pytest.mark.parametrize("via", [moving.PATHS_URL, moving.CONFIRM_PATH_URL])
def test_a_path_page_that_changed_is_a_bad_answer_too(db, mpc, via):
    casa = home_site(db)
    moving.refresh(db, casa, ORA)
    prima = _righe(db)
    mpc.pagine[via] = "Error from WebCS Script"
    assert moving.refresh(db, casa, ORA) == "bad_answer"
    assert _righe(db) == prima


def test_one_gone_from_the_page_since_the_list_does_not_stop_the_round(db, mpc):
    mpc.pagine[moving.CONFIRM_PATH_URL] = (
        "I can find no record of an object designated <b>ZZ00001</b>."
    )
    assert moving.refresh(db, home_site(db), ORA) == "ok"
    assert [r[2] for r in _righe(db)] == ["2026 AB1", "2P/Encke"]


def test_nobody_designated_asks_for_no_path(db, mpc):
    mpc.aiuto, mpc.comete = _aiuto(), f"{TESTA}\n{COMETA.format(h=25.0)}\n"
    assert moving.refresh(db, home_site(db), ORA) == "ok"
    assert mpc.moduli(moving.PATHS_URL) == []
    assert [r[2] for r in _righe(db)] == ["ZZ00001"]


def test_a_new_object_never_takes_the_id_of_one_gone(db, mpc):
    """Il piano salvato nomina l'oggetto col numero: il blocco di chi e' uscito cadra'."""
    casa = home_site(db)
    moving.refresh(db, casa, ORA)
    (vecchio,) = db.execute("SELECT id FROM moving_targets WHERE name = 'ZZ00001'").fetchone()
    for mpc.lista in ([], [_listato("ZZ00002", 10, 19.0)]):
        moving.refresh(db, casa, ORA)
    (nuovo,) = db.execute("SELECT id FROM moving_targets WHERE name = 'ZZ00002'").fetchone()
    assert nuovo > vecchio


def test_the_round_goes_by_itself_only_for_the_sites_once_asked(db, mpc):
    altrove = luogo(db, ("Altrove", -30.0, 20.0, "Africa/Johannesburg"), casa=False)
    moving.step(db, ORA)
    assert mpc.chieste == []
    moving.refresh(db, home_site(db), ORA)
    mpc.chieste = []
    moving.step(db, ORA + timedelta(hours=6) - timedelta(seconds=1))
    assert mpc.chieste == []
    moving.step(db, ORA + timedelta(hours=6))
    assert len(mpc.chieste) == 5
    assert (
        db.execute("SELECT COUNT(*) FROM moving_targets WHERE site_id = ?", (altrove,)).fetchone()[
            0
        ]
        == 0
    )


def test_the_routes_say_never_asked_then_how_it_went(client_vuoto, db, mpc):
    via = "/api/v1/research/moving"
    casa = home_site(db).id
    mai = client_vuoto.get(via).json()
    assert (mai["site_id"], mai["status"], mai["next_at"], mai["neos"]) == (casa, None, None, 0)
    fatto = client_vuoto.post(f"{via}/refresh").json()
    assert (fatto["status"], fatto["neos"], fatto["comets"]) == ("ok", 2, 1)
    assert fatto["source"] == "Minor Planet Center"
    assert client_vuoto.get(f"{via}?site_id={casa}").json() == fatto
    mpc.guasto = ("neocp", TimeoutError())
    r = client_vuoto.post(f"{via}/refresh")
    assert (r.status_code, r.json()["status"], r.json()["neos"]) == (200, "unreachable", 2)
    assert client_vuoto.get(f"{via}?site_id=999").json()["detail"]["code"] == "site_not_found"


def test_the_hourly_loop_takes_them_along(db, db_path, mpc, monkeypatch):
    db.execute(
        "INSERT INTO research_lists (key, attempted_at, status, next_at)"
        " VALUES ('binaries', 'x', 'ok', '2000')"
    )
    binarie = []
    monkeypatch.setattr(api_orbits.lists, "refresh", lambda c, what, now: binarie.append(what.key))
    db.execute(
        "INSERT INTO moving_targets_fetch (site_id, attempted_at, status, next_at)"
        " VALUES (?, 'x', 'ok', '2000')",
        (home_site(db).id,),
    )
    db.commit()
    api_orbits.round_once(SimpleNamespace(db_path=db_path))  # type: ignore[arg-type]
    assert len(_righe(db)) == 3
    assert binarie == ["binaries"]
