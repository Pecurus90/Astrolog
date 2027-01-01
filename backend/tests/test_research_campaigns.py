"""Le campagne dell'AAVSO (passo 44.6.6, ricerca.md): l'elenco letto con la chiave, chi e' vivo e
chi aspetta, i filtri della ruota, il blocco, la pagina e il plugin. Righe e chiave finte."""

import datetime as dt
from dataclasses import replace
from zlib import crc32

import pytest
from fastapi.testclient import TestClient

from astrolog import net
from astrolog.api.app import create_app
from astrolog.clock import iso_z
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.research import campaigns, lists
from astrolog.site_of import home_site
from astrolog.spine import (
    announced_arrival,
    backup,
    night_plan,
    research_campaigns,
    research_search,
    research_view,
    research_words,
)
from astrolog.spine import research_events as events
from group_bench import luogo
from test_api_night_plan import PIANO
from test_research_binaries import _http
from test_research_events import CIRCOMPOLARE, GIORNO, MEZZANOTTE, _setup, _stella
from test_research_tonight import _posa
from test_research_visits import _mira

MIN = dt.timedelta(minutes=1)
GIORNI = dt.timedelta(days=1)
ORA = dt.datetime(2026, 12, 24, 16, 0, tzinfo=dt.UTC)
MEZZOGIORNO = dt.datetime(2026, 12, 24, 11, tzinfo=dt.UTC)
CHIAVE = "chiave-finta-1234"
RICERCA = "/api/v1/research/tonight"
ROTTA = "/api/v1/research/campaigns-key"
RUOTA = (("V", "G"), ("B", "B"), ("Ha", "HA"))


def _riga(nome="CH Cyg", filtro="V", *, giorni=6.0, **altro):
    """Una riga del Target Tool, con l'ultima osservazione tanti giorni prima della notte."""
    quando = None if giorni is None else (MEZZOGIORNO - giorni * GIORNI).timestamp()
    return {
        "star_name": nome, "ra": CIRCOMPOLARE[0] + crc32(nome.encode()) % 1000 / 1e6,
        "dec": CIRCOMPOLARE[1], "constellation": "Cyg",
        "var_type": "ZAND+SR", "min_mag": 14.0, "min_mag_band": "V", "max_mag": 10.0,
        "max_mag_band": "V", "period": None, "obs_cadence": 3.0, "obs_mode": "All",
        "obs_section": ["Alerts / Campaigns"], "filter": filtro, "other_info": "",
        "priority": False, "last_data_point": quando, "observability_times": [],
        "solar_conjunction": False,
    } | altro  # fmt: skip


@pytest.fixture(autouse=True)
def _poche(monkeypatch):
    monkeypatch.setattr(campaigns, "LEAST_STARS", 1)


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    yield c
    c.close()


def _elenco(db, *righe, chiave=CHIAVE):
    """Le campagne lette e scritte come dal servizio."""
    config.write(db, "campaigns_key", chiave)
    trovate = campaigns.campaigns({"targets": list(righe)})
    campaigns.write(db, trovate)
    db.execute("INSERT OR REPLACE INTO research_lists VALUES ('campaigns', 'x', 'ok', 'x', 1, 'y')")
    db.commit()


def _notte(db, key, giorno=GIORNO):
    return night_plan.research(db, key, home_site(db), giorno)


def _nomi(db, key, giorno=GIORNO):
    return [c.name for c in _notte(db, key, giorno).candidates if c.campaign]


def _fatta(db, nome, sera):
    db.execute("INSERT INTO research_done VALUES ('campagna', ?, 'x', ?)", (nome, sera))


def test_a_star_is_one_campaign_with_its_filters_and_its_notice():
    testo = (
        "B and V especially needed\r\n[[altrove http://esempio.test/x]]"
        "\r\n[[Alert Notice 639 https://www.aavso.org/aavso-alert-notice-639]]"
        "\r\n[[Alert Notice 454 https://www.aavso.org/aavso-alert-notice-454]]"
    )
    (c,) = campaigns.campaigns(
        {
            "targets": [
                _riga(other_info=testo, obs_cadence=5.0),
                _riga(filtro="B", giorni=None, priority=True, obs_cadence=3.0),
                _riga(filtro="Visual"),
                _riga(filtro="Spectroscopy"),
            ]
        }
    )
    assert (c.name, c.type, c.mag_max, c.mag_min) == ("CH Cyg", "ZAND+SR", 10.0, 14.0)
    assert (c.cadence_d, c.priority, c.note) == (3.0, True, "B and V especially needed")
    assert c.notice == "Alert Notice 639"
    assert c.notice_url == "https://www.aavso.org/aavso-alert-notice-639"
    assert c.last == {"V": iso_z(MEZZOGIORNO - 6 * GIORNI), "B": None}


def test_a_star_only_for_the_eye_or_without_a_number_stays_out():
    righe = [
        _riga("occhio", "Visual"),
        _riga("senza massimo", max_mag=None),
        _riga("senza cadenza", obs_cadence=None),
        _riga("nuova", min_mag=None, var_type=None, other_info=None),
        "testo",
    ]
    (c,) = campaigns.campaigns({"targets": righe})
    assert (c.name, c.mag_min, c.type, c.note, c.notice) == ("nuova", None, "", "", None)


def test_a_star_under_two_names_is_one_campaign(db):
    """Una sera la chiude per tutt'e due i nomi; quello di variabile resta, l'altro la trova."""
    doppia = {"ra": 10.5, "dec": 80.0}
    _, key = _setup(db, *RUOTA)
    _elenco(
        db,
        _riga("HD 1", giorni=9.0, other_info="= V452 Cyg (host)", **doppia),
        _riga("V452 Cyg", giorni=2.0, other_info="= HD 1 (host)", priority=True, **doppia),
        _riga("V452 Cyg", "B", ra=10.5, dec=80.001),
        _riga("N Cyg 2023", ra=10.5, dec=80.001),
        _riga("Q  Cyg", giorni=1.0),
        _riga("Q Cyg", "B", ra=_riga("Q  Cyg")["ra"]),
    )
    una, altra = research_campaigns.named(db)
    assert (una["name"], una["priority"]) == ("V452 Cyg", 1)
    assert una["note"] == "= HD 1 (host) = N Cyg 2023"
    assert (altra["name"], altra["note"]) == ("Q Cyg", "")
    ultima = "SELECT last_at FROM campaign_filters WHERE campaign_id = ? AND band = 'V'"
    assert db.execute(ultima, (una["id"],)).fetchone()[0] == iso_z(MEZZOGIORNO - 2 * GIORNI)
    for nome in ("HD 1", "hd1", "n cyg 2023", "V452 Cyg"):
        assert _detta(db, key, nome)["name"] == "V452 Cyg"
    assert _detta(db, key, "HD")["kind"] is None
    _fatta(db, "V452 Cyg", GIORNO)
    domani = (dt.date.fromisoformat(GIORNO) + GIORNI).isoformat()
    assert _nomi(db, key, domani) == ["Q Cyg"]


def _avviso(n):
    return f"[[Alert Notice {n} https://www.aavso.org/aavso-alert-notice-{n}]]"


@pytest.mark.parametrize(
    ("testo", "nota"),
    [
        (f"CV too\n{_avviso(716)}\nnot active {_avviso(656)}\nnot active {_avviso(654)}", "CV too"),
        (f"{_avviso(796)}\nnot active:\n{_avviso(758)}", ""),
        (f"{_avviso(845)}\r\nthe following are no longer active:\r\n{_avviso(810)}", ""),
        (f"also CV\n{_avviso(832)}\ncompleted/postponed\n{_avviso(795)}", "also CV"),
        (f"also g\n{_avviso(723)}\n{_avviso(710)} not current", "also g"),
        (f"{_avviso(858)} - not active\r\n{_avviso(730)} - not active", "not active"),
        (f"green\nnot active - {_avviso(840)}\nnot active - {_avviso(791)}", "green; not active"),
        ("not active", "not active"),
        ("[[Alert Notice 771 https:www.aavso.org/x]]\nnot active:\n[[A https:b]]", ""),
        (f"but the campaign in AN 440 is concluded\n{_avviso(440)}",
         "but the campaign in AN 440 is concluded"),
    ],
)  # fmt: skip
def test_not_active_is_said_of_the_old_notices_not_of_the_campaign(testo, nota):
    (c,) = campaigns.campaigns({"targets": [_riga(other_info=testo)]})
    assert c.note == nota


def test_what_is_not_the_list_is_refused(monkeypatch):
    for risposta in ("<html>", {}, {"targets": "x"}):
        with pytest.raises(ValueError, match="^AAVSO: non e' l'elenco$"):
            campaigns.campaigns(risposta)
    monkeypatch.setattr(campaigns, "LEAST_STARS", 2)
    with pytest.raises(ValueError, match="^solo 1 campagne$"):
        campaigns.campaigns({"targets": [_riga()]})


def _servizio(monkeypatch, risposte):
    """Il Target Tool finto: indirizzo -> risposta o errore; torna le chiamate."""
    chiesti = []

    def risponde(url, *, auth):
        chiesti.append((url, auth))
        r = risposte[url]
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(campaigns, "_fetch", risponde)
    return chiesti


def test_the_list_is_read_with_the_key_and_ids_stay(db, monkeypatch):
    righe = [_riga(), _riga("AG Dra", "B")]
    chiesti = _servizio(monkeypatch, {campaigns.TARGETS_URL: {"targets": righe}})
    assert lists.refresh(db, campaigns.LIST, ORA) == "refused" and chiesti == []  # nessuna chiave
    config.write(db, "campaigns_key", CHIAVE)
    assert lists.refresh(db, campaigns.LIST, ORA) == "ok"
    assert chiesti == [(campaigns.TARGETS_URL, (CHIAVE, "api_token"))]
    assert lists.state(db, campaigns.LIST)["rows"] == 2
    prima = dict(tuple(r) for r in db.execute("SELECT name, id FROM campaigns"))
    righe[:] = [_riga("AG Dra", "V"), _riga("RT Cru")]
    assert lists.step(db, campaigns.LIST, ORA + GIORNI) == "ok"
    dopo = dict(tuple(r) for r in db.execute("SELECT name, id FROM campaigns"))
    assert dopo["AG Dra"] == prima["AG Dra"] and set(dopo) == {"AG Dra", "RT Cru"}
    assert dopo["RT Cru"] not in prima.values()
    filtri = db.execute(
        "SELECT band FROM campaign_filters WHERE campaign_id = ?", (dopo["AG Dra"],)
    )
    assert [r[0] for r in filtri] == ["V"]


def test_the_key_travels_in_the_header_and_never_in_the_address(monkeypatch):
    viste = []

    class Risposta:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self):
            return b'{"a": 1}'

    def apre(req, timeout):
        viste.append((req.full_url, req.get_header("Authorization"), dict(req.headers)))
        return Risposta()

    monkeypatch.setattr(net.urllib.request, "urlopen", apre)
    assert net.fetch("https://esempio.test/x", auth=("utente", "parola")) == {"a": 1}
    ((url, autorizza, normali),) = viste
    assert (url, autorizza) == ("https://esempio.test/x", "Basic dXRlbnRlOnBhcm9sYQ==")
    assert "Authorization" not in normali  # un rinvio a un altro sito non la porta con se'


def test_the_key_is_tried_saved_and_removed_with_its_list(client_vuoto, db_path, monkeypatch):
    risposte = {
        campaigns.CHECK_URL: {"latitude": 1.0},
        campaigns.TARGETS_URL: {"targets": [_riga()]},
    }
    chiesti = _servizio(monkeypatch, risposte)

    def manda(chiave):
        r = client_vuoto.put(ROTTA, json={"key": chiave})
        assert CHIAVE not in r.text
        return r.json()

    def stato():
        return client_vuoto.get("/api/v1/research/lists/campaigns").json()

    risposte[campaigns.CHECK_URL] = _http(401)
    assert manda(CHIAVE) == {"status": "refused", "hint": None}
    assert stato()["status"] is None
    risposte[campaigns.CHECK_URL] = {"altro": 1}
    assert manda(CHIAVE)["status"] == "bad_answer"
    risposte[campaigns.CHECK_URL] = {"latitude": 1.0}
    assert manda(f"  {CHIAVE}\n") == {"status": "ok", "hint": "...1234"}
    assert {auth for _, auth in chiesti} == {(CHIAVE, "api_token")}
    assert (stato()["status"], stato()["rows"]) == ("ok", 1)
    risposte[campaigns.CHECK_URL] = _http(401)
    assert manda("un'altra") == {"status": "refused", "hint": "...1234"}  # resta quella di prima
    impostazioni = client_vuoto.get("/api/v1/settings").json()["values"]
    assert impostazioni["campaigns_key"] == "...1234"
    assert manda("") == {"status": "removed", "hint": None}
    assert (stato()["status"], stato()["rows"]) == (None, 0)
    c = connect(db_path)
    assert c.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0] == 0
    c.close()


def test_the_backup_file_follows_the_key_saved_and_removed(db_path, monkeypatch):
    """Una chiave tolta non resta nel file delle risposte accanto al database."""
    elenco = {"targets": [_riga()]}
    _servizio(monkeypatch, {campaigns.CHECK_URL: {"latitude": 1}, campaigns.TARGETS_URL: elenco})
    with TestClient(create_app(str(db_path)), base_url="http://localhost") as c:
        for chiave in (CHIAVE, ""):
            assert c.put(ROTTA, json={"key": chiave}).status_code == 200
            scritto = backup.read(backup.path_for(str(db_path)))
            assert scritto is not None
            assert (scritto["config"].get("campaigns_key") or "") == chiave


def test_a_key_out_of_requests_is_kept(client_vuoto, monkeypatch):
    _servizio(monkeypatch, {campaigns.CHECK_URL: _http(429), campaigns.TARGETS_URL: _http(429)})
    detto = client_vuoto.put(ROTTA, json={"key": CHIAVE}).json()
    assert detto == {"status": "limited", "hint": "...1234"}


def test_what_the_campaigns_lack_is_said(db):
    _, key = _setup(db, *RUOTA)
    assert _notte(db, key).campaign_gap == events.Gap.NO_KEY
    config.write(db, "campaigns_key", CHIAVE)
    assert _notte(db, key).campaign_gap == events.Gap.NO_LIST
    _elenco(db, _riga())
    assert _notte(db, key).campaign_gap is None


def test_without_any_of_the_filters_it_is_said(db):
    _, key = _setup(db, ("Ha", "HA"))
    _elenco(db, _riga())
    assert _notte(db, key).campaign_gap == events.Gap.NO_FILTER


def test_every_filter_asked_that_the_wheel_has_gets_its_frames(db):
    _, key = _setup(db, *RUOTA, download_s=10, filter_s=5)
    _elenco(db, *(_riga(filtro=f) for f in ("V", "B", "R", "I")))
    (c,) = _notte(db, key).candidates
    x = c.campaign
    assert (x.bands, [ln.filter_name for ln in c.lines]) == (("V", "B"), ["V", "B"])
    assert (x.exposure_s, x.length, x.most_s) == (60, 10 * MIN, 85)  # tre giri da 150 secondi
    assert c.allowed.shape[1] == 2 and (c.allowed[:, 0] == c.allowed[:, 1]).all()
    n = _notte(db, key)
    (b,) = research_view.page(n, night_plan.opened(db, n))["campaign_blocks"]
    assert (b["filter"], b["exposure_s"], b["exposure_from"], b["frames"]) == (
        "V, B",
        60,
        "start",
        8,
    )


@pytest.mark.parametrize(
    "filtro, nome, banda, entra",
    [
        ("V", "Verde", "G", True),  # il verde di un gruppo a colori vale TG
        ("R", "R", "R", True),
        ("I", "Cousins I", "UNKNOWN", True),
        ("I", "Ic", "UNKNOWN", True),
        ("U", "Johnson U", "UNKNOWN", True),
        ("I", "IR 742", "UNKNOWN", False),
        ("V", "L", "L", False),
        ("B", "V", "G", False),
    ],
)
def test_which_glass_stands_for_each_filter(db, filtro, nome, banda, entra):
    _, key = _setup(db, (nome, banda))
    _elenco(db, _riga(filtro=filtro))
    assert bool(_nomi(db, key)) is entra


def test_a_campaign_nobody_observes_any_more_stays_out(db):
    _, key = _setup(db, *RUOTA)
    _elenco(
        db, _riga("viva", giorni=364.0), _riga("ferma", giorni=367.0), _riga("mai", giorni=None),
        _riga("altrove", giorni=900.0), _riga("altrove", "Visual"),
        _riga("altrove", "I", giorni=2.0),
    )  # fmt: skip
    assert sorted(_nomi(db, key)) == ["altrove", "viva"]


def test_wanted_first_then_who_waits_the_most(db):
    _, key = _setup(db, *RUOTA)
    _elenco(
        db, _riga("fresca", giorni=1.0), _riga("aspetta", giorni=9.0),
        _riga("urgente", giorni=1.0, priority=True),
        _riga("a meta'", giorni=1.0), _riga("a meta'", "B", giorni=6.0),  # conta il filtro indietro
        _riga("da mesi", giorni=100.0), _riga("da anni", giorni=300.0, max_mag=9.5),
    )  # fmt: skip
    attese = ["urgente", "da anni", "da mesi", "aspetta", "a meta'", "fresca"]
    assert _nomi(db, key) == attese
    ritardi = [c.campaign.late for c in _notte(db, key).candidates]
    assert ritardi == pytest.approx([1 / 3, 10, 10, 3, 2, 1 / 3], abs=0.02)


def test_a_campaign_shot_comes_back_after_its_cadence(db):
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga())
    _fatta(db, "CH Cyg", "2026-12-22")
    assert _nomi(db, key) == []
    assert _nomi(db, key, "2026-12-25") == ["CH Cyg"]
    vuoto = night_plan.Saved((), None, "x", None)
    r = research_search.search(db, _notte(db, key), vuoto, "ch cyg")
    assert (r["kind"], r["done"], r["due"], r["back"]) == (
        "campagna",
        "2026-12-22",
        None,
        "2026-12-25",
    )
    r = research_search.search(db, _notte(db, key, "2026-12-25"), vuoto, "CH Cyg")
    assert r["due"] is not None and r["back"] is None


@pytest.mark.parametrize(
    "chiara, debole, posa",
    [(10.5, 12.0, 15), (9.0, 14.0, None), (13.0, 14.0, 60), (14.0, 19.0, None), (10.5, None, 15)],
)
def test_the_exposure_spares_its_brightest_and_measures_halfway(db, chiara, debole, posa):
    """Nessuno dice quant'e' stanotte: la posa regge il massimo, il segnale si conta a meta'."""
    _, key = _setup(db, *RUOTA)
    db.execute("UPDATE instruments SET e_per_adu = 0.5 WHERE kind = 'camera'")
    _elenco(db, _riga(max_mag=chiara, min_mag=debole))
    assert [c.campaign.exposure_s for c in _notte(db, key).candidates] == ([posa] if posa else [])


def test_the_shortest_exposure_of_the_filters_is_for_all(db, monkeypatch):
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga(), _riga(filtro="B"))
    piena = {"V": 0.0012, "B": 1.0}
    monkeypatch.setattr(
        events.research_exposure,
        "reach",
        lambda _c, _r, nome: events.research_exposure.Reach(piena[nome], 1e9, 8.0),
    )
    (c,) = _notte(db, key).candidates
    assert (c.campaign.exposure_s, c.campaign.computed) == (10, True)
    assert [ln.exposure_s for ln in c.lines] == [10, 10]
    assert [ln.binning for ln in c.lines] == [2, 2]


def test_the_plan_takes_five_new_ones_and_the_hours_a_minimum_leaves(db):
    _, key = _setup(db, *RUOTA)
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    _elenco(db, *(_riga(f"c{k}") for k in range(7)))
    n = _notte(db, key)
    assert len(n.offered) == 8 and len(n.automatic) == 6
    assert sorted({b.kind for b in n.fill(n.automatic, [])}) == ["campagna", "minimo"]


def test_three_frames_make_it_done_and_a_saved_one_no_longer_due_is_counted(db):
    rig, key = _setup(db, *RUOTA)
    _elenco(db, _riga())
    n = _notte(db, key)
    piano = night_plan.opened(db, n)
    (b,) = piano.blocks
    meta = {"block": "campagna", "object_name": "CH Cyg", "setup_id": rig, "exposure_s": 60.0}
    for k in range(3):
        assert db.execute("SELECT COUNT(*) FROM research_done").fetchone()[0] == 0
        announced_arrival.arrive(db, _posa(b.start + k * MIN, id=str(k), **meta))
    assert db.execute("SELECT kind, name FROM research_done").fetchone()["name"] == "CH Cyg"
    _fatta(db, "CH Cyg", "2026-12-23")
    dopo = _notte(db, key)
    p = research_view.page(dopo, piano)
    assert (p["campaigns_dropped"], p["visits_dropped"], p["dropped"]) == (1, 0, 0)
    _, tolti = night_plan.live(dopo, piano)
    detto = [x for x in research_words.warnings(dopo, [], tolti) if x.startswith("Blocchi tolti")]
    assert detto == ["Blocchi tolti: 1, campagne che non sono piu' da riprendere."]


def test_the_page_says_what_the_aavso_asks(db):
    _, key = _setup(db, *RUOTA)
    avviso = "[[Alert Notice 639 https://www.aavso.org/aavso-alert-notice-639]] in V"
    _elenco(db, _riga(other_info=avviso, priority=True))
    n = _notte(db, key)
    p = research_view.page(n, night_plan.opened(db, n))
    (c,), (b,) = p["campaigns"], p["campaign_blocks"]
    comune = {
        "kind": "campagna", "name": "CH Cyg", "type": "ZAND+SR", "mag_max": 10.0, "mag_min": 14.0,
        "bands": ["V"], "cadence_days": 3.0, "series_h": None, "priority": True,
        "last": None, "note": "in V",
        "lately": iso_z(MEZZOGIORNO - 6 * GIORNI),
        "notice": {"title": "Alert Notice 639", "url": "https://www.aavso.org/aavso-alert-notice-639"},
    }  # fmt: skip
    for x in (c, b):
        assert {k: x[k] for k in comune} == comune
    assert (c["planned"], c["room"], p["campaign_gap"]) == (True, False, None)


@pytest.mark.parametrize(
    "altro, serie",
    [
        ({"obs_cadence": 0.1}, True),
        ({"obs_cadence": 1.0}, False),
        ({"other_info": "time series S/N=75 or better"}, True),
        ({"other_info": "Time-series - see Alert Notice"}, True),
        ({"other_info": "1+ long light curve/month/observer"}, True),
        ({"other_info": "cadence <10 min"}, True),
        ({"other_info": "Nightly snapshot or time series"}, False),
        ({"other_info": "see Alert Notice for cadence"}, False),
        ({"other_info": None}, False),
    ],
)
def test_who_wants_to_be_followed_for_hours(altro, serie):
    (c,) = campaigns.campaigns({"targets": [_riga(**altro)]})
    assert (c.series, c.period_d) == (serie, None)


@pytest.mark.parametrize(
    "periodo, minuti, massima",
    [
        (None, 145, 164),  # 0,1 giorni, 50 punti
        (3 / 24, 180, 98),  # un ciclo, 100 punti
        (1 / 24, 60, 26),  # i due estremi del ciclo intero
        (5 / 24, 300, 170),
        (0.5 / 24, 145, 8),  # troppo corto: ne entrano quasi cinque, cento punti l'uno
        (5.1 / 24, 145, 164),
        (300.0, 145, 164),
    ],
)
def test_a_series_lasts_a_cycle_or_the_shortest_cadence(db, periodo, minuti, massima):
    _, key = _setup(db, *RUOTA, download_s=10)
    _elenco(db, _riga(obs_cadence=0.1, period=periodo), _riga(filtro="B"))
    trovate = _notte(db, key).candidates
    if massima < 10:  # nessuna posa sta sotto
        assert trovate == ()
        return
    (c,) = trovate
    x = c.campaign
    assert (x.series, x.bands, x.length, x.most_s) == (True, ("V",), minuti * MIN, massima)
    assert (len(c.lines), c.lines[0].to_shoot_s) == (1, minuti * 60)


@pytest.mark.parametrize(
    "filtri, usato",
    [
        (("R", "B"), "B"),
        (("U", "R"), "R"),
        (("I", "R", "U"), "I"),
        (("B", "V"), "V"),
        (("U",), "U"),
    ],
)
def test_a_series_is_shot_in_the_best_filter_asked(db, filtri, usato):
    ruota = (("V", "G"), ("B", "B"), ("R", "R"), ("Ic", "I"), ("U", "U"))
    _, key = _setup(db, *ruota)
    _elenco(db, *(_riga(filtro=f, obs_cadence=0.1) for f in filtri))
    (c,) = _notte(db, key).candidates
    assert c.campaign.bands == (usato,)


def test_a_series_is_exposed_by_what_the_setup_measured(db, monkeypatch):
    """Coi frame misurati oltre il minuto, e lo si dice; senza scaricamento non si toglie niente."""
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga(obs_cadence=0.1))
    (c,) = _notte(db, key).candidates
    assert (c.campaign.exposure_s, c.campaign.most_s, c.campaign.computed) == (60, 174, False)
    luce = events.research_exposure.Reach(full_s=1.0, snr_1s=1e9, fwhm_px=3.0)
    monkeypatch.setattr(events.research_exposure, "reach", lambda *_: luce)
    (c,) = _notte(db, key).candidates
    assert (c.campaign.exposure_s, c.campaign.computed) == (120, True)


def test_three_rounds_ask_for_their_frames_alone(db):
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga(), _riga(filtro="B"))
    (c,) = _notte(db, key).candidates
    assert [x.to_shoot_s for x in c.lines] == [180, 180]


def test_a_series_out_of_reach_or_too_long_for_the_night_stays_out(db):
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga(obs_cadence=0.1, max_mag=4.0, min_mag=5.0))
    assert _nomi(db, key) == []


def test_a_series_is_done_when_its_block_is_and_not_after_three_frames(db):
    rig, key = _setup(db, *RUOTA)
    _elenco(db, _riga(obs_cadence=0.1))
    (b,) = night_plan.opened(db, _notte(db, key)).blocks
    meta = {"block": "campagna", "object_name": "CH Cyg", "setup_id": rig, "exposure_s": 300.0}

    def fatta():
        return db.execute("SELECT COUNT(*) FROM research_done").fetchone()[0]

    for k in range(26):  # 2 h 10 su 2 h 25: meno di nove decimi
        announced_arrival.arrive(db, _posa(b.start + 5 * k * MIN, id=str(k), **meta))
    assert fatta() == 0
    announced_arrival.arrive(db, _posa(b.start + 130 * MIN, id="ultima", **meta))
    assert fatta() == 1


def test_a_saved_block_of_three_rounds_gives_way_when_a_series_is_wanted(db):
    """L'AAVSO cambia la richiesta a piano gia' salvato: cinque minuti non sono una serie."""
    _, key = _setup(db, *RUOTA)
    _elenco(db, _riga())
    piano = night_plan.opened(db, _notte(db, key))
    _elenco(db, _riga(obs_cadence=0.1))
    n = _notte(db, key)
    vivi, tolti = night_plan.live(n, piano)
    assert (vivi, [b.kind for b in tolti]) == ([], ["campagna"])
    lunga = n.fill(n.automatic, [])
    assert [b.end - b.start for b in lunga] == [145 * MIN]
    saldo = replace(piano, blocks=tuple(lunga))
    assert night_plan.live(n, saldo) == (lunga, [])
    _elenco(db, _riga())
    (corta,), via = night_plan.live(_notte(db, key), saldo)
    assert (corta.end - corta.start, via) == (5 * MIN, [])


def test_the_page_and_the_plugin_get_the_series(client_vuoto, db, monkeypatch):
    for modulo in ("api", "spine"):
        monkeypatch.setattr(f"astrolog.{modulo}.night_plan.now_iso", lambda: iso_z(ORA))
    rig, _ = _setup(db, *RUOTA)
    _elenco(db, _riga(obs_cadence=0.1, period=0.125), _riga(filtro="B"))
    r = client_vuoto.post(RICERCA, json={"setup_id": rig, "night_id": GIORNO}).json()
    (b,), (c,) = r["campaign_blocks"], r["campaigns"]
    assert (b["series_h"], c["series_h"], b["bands"], b["frames"]) == (3.0, 3.0, ["V"], 180)
    casa = {"lat": 45.5455, "lon": 11.5354}
    chiesta = {"setup_id": rig, "notte": "ricerca", "night_id": GIORNO, "nina": casa}
    (v,) = client_vuoto.post(PIANO, json={**chiesta, "tipi": ["campagna"]}).json()["blocchi"]
    assert (v["tipo"], v["guida"], v["flip"]) == ("campagna", True, False)
    # un ciclo di tre ore in cento punti: 108 s; la stella chiara non c'e': niente sfocatura
    assert (v["posa_max_s"], v["picco_pct"], v["sfocare"]) == (108, 45, False)
    assert v["preparazione"] < v["inizio"] == v["fasce"][0]["inizio"]
    (fascia,) = v["fasce"]
    assert [(r["filtro"], r["posa_s"], r["pose_per_giro"]) for r in fascia["righe"]] == [
        ("V", 60, 1)
    ]


def test_the_words_for_the_campaigns(db):
    _, key = _setup(db, *RUOTA)
    n = _notte(db, key)

    def dice(**campi):
        return research_words._no_campaign(replace(n, **campi))

    assert dice()[0].startswith("Niente campagne AAVSO: serve la chiave del Target Tool")
    assert dice(campaign_gap=events.Gap.NOT_ASKED) == []
    assert dice(campaign_gap=events.Gap.NO_LIST) == [
        "Mancano le campagne AAVSO: scaricale in AstroLog, Ricerca."
    ]
    assert dice(campaign_gap=None) == [
        "Niente campagne AAVSO: stanotte nessuna e' alla portata di questo setup."
    ]
    _elenco(db, _riga())
    assert research_words._no_campaign(_notte(db, key)) == []


def test_the_page_adds_one_and_the_plugin_gets_a_row_a_filter(client_vuoto, db, monkeypatch):
    for modulo in ("api", "spine"):
        monkeypatch.setattr(f"astrolog.{modulo}.night_plan.now_iso", lambda: iso_z(ORA))
    rig, _ = _setup(db, *RUOTA)
    _elenco(db, _riga(), _riga(filtro="B"))

    def chiedi(**altro):
        r = client_vuoto.post(RICERCA, json={"setup_id": rig, "night_id": GIORNO, **altro})
        return r.json()

    (b,) = chiedi()["campaign_blocks"]
    assert chiedi(action="remove", block_id=b["id"])["campaign_blocks"] == []
    nuovo = {"action": "add", "kind": "campagna", "star_id": b["star_id"]}
    assert len(chiedi(**nuovo)["campaign_blocks"]) == 1
    casa = {"lat": 45.5455, "lon": 11.5354}
    chiesta = {"setup_id": rig, "notte": "ricerca", "night_id": GIORNO, "nina": casa}
    (v,) = client_vuoto.post(PIANO, json={**chiesta, "tipi": ["campagna"]}).json()["blocchi"]
    assert (v["tipo"], v["nome"], v["guida"], v["flip"]) == ("campagna", "CH Cyg", False, False)
    assert not {"preparazione", "posa_max_s", "picco_pct", "sfocare"} & set(v)
    (fascia,) = v["fasce"]
    assert [(r["filtro"], r["posa_s"], r["pose_per_giro"]) for r in fascia["righe"]] == [
        ("V", 60, 1), ("B", 60, 1),
    ]  # fmt: skip


def test_the_longest_exposure_by_hand_leaves_three_rounds(client_vuoto, db, monkeypatch):
    """Il cambio filtro e' nel conto: alla posa massima i giri restano tre."""
    for modulo in ("api", "spine"):
        monkeypatch.setattr(f"astrolog.{modulo}.night_plan.now_iso", lambda: iso_z(ORA))
    rig, _ = _setup(db, *RUOTA, download_s=3, filter_s=10)
    _elenco(db, _riga(), _riga(filtro="B"))
    chiesta = {"setup_id": rig, "night_id": GIORNO}
    (b,) = client_vuoto.post(RICERCA, json=chiesta).json()["campaign_blocks"]
    posa = {"action": "exposure", "block_id": b["id"], "exposure_s": b["exposure_most_s"]}
    (b,) = client_vuoto.post(RICERCA, json=chiesta | posa).json()["campaign_blocks"]
    assert (b["exposure_s"], b["frames"]) == (posa["exposure_s"], 6)


def _detta(db, key, nome="RZ Cas"):
    vuoto = night_plan.Saved((), None, "x", None)
    return research_search.search(db, _notte(db, key), vuoto, nome)


def test_a_minimum_answers_before_the_campaign_of_its_star(db):
    """La campagna non nasconde perche' il minimo non c'e' ne' il prossimo."""
    _, key = _setup(db, *RUOTA)
    _stella(db, "RZ Cas", MEZZANOTTE + 2 * GIORNI, dove=CIRCOMPOLARE)
    da_solo = _detta(db, key)
    assert (da_solo["kind"], da_solo["miss"], da_solo["due"]) == ("minimo", "no_minimum", None)
    assert da_solo["next"] is not None
    _elenco(db, _riga("RZ Cas", giorni=800.0))
    assert _detta(db, key) == da_solo  # campagna finita
    _elenco(db, _riga("RZ Cas"))
    (c,) = research_campaigns.named(db)
    assert _detta(db, key) == da_solo | {"due": c["id"]}
    db.execute("DELETE FROM periodic_stars")
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    r = _detta(db, key)
    assert (r["kind"], r["tonight"]["clash"], r["due"]) == ("minimo", None, None)


def test_a_minimum_without_its_filter_leaves_the_answer_to_the_campaign(db):
    _, key = _setup(db, ("B", "B"))
    _stella(db, "RZ Cas", MEZZANOTTE, dove=CIRCOMPOLARE)
    assert _notte(db, key).gap is not None
    r = _detta(db, key)
    assert (r["kind"], r["name"], r["miss"]) == ("minimo", "RZ Cas", None)
    _elenco(db, _riga("RZ Cas", "B"))
    r = _detta(db, key)
    assert r["kind"] == "campagna" and r["due"] is not None


def test_a_variable_due_answers_before_a_campaign_that_is_not(db):
    _, key = _setup(db, *RUOTA)
    chi = _mira(db, "R Leo")
    _elenco(db, _riga("R Leo", giorni=800.0))
    r = _detta(db, key, "R Leo")
    assert (r["kind"], r["due"]) == ("variabile", chi)
    _elenco(db, _riga("R Leo"))
    assert _detta(db, key, "R Leo")["kind"] == "campagna"


def test_one_already_shot_asks_again_on_the_night_its_cadence_ends(db):
    _setup(db)
    _elenco(db, _riga(obs_cadence=2.5))
    (r,) = research_campaigns.named(db)
    assert research_campaigns.back(db, r, GIORNO) is None
    _fatta(db, "CH Cyg", "2026-12-22")
    assert research_campaigns.back(db, r, GIORNO) == "2026-12-25"
    assert research_campaigns.back(db, r, "2026-12-25") is None
