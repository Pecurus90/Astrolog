"""La rotta del meteo: legge le notti scritte per il modello scelto, e chiede a richiesta.

Le prove che leggono soltanto partono da una previsione scritta **una volta** (`letto`): passare
ognuna dalla scrittura non prova niente in piu', e fa girare tutte queste prove a ogni sabotaggio di
chi scrive -- misurato, e' cio' che portava il cancello sopra il suo tetto. Sulla scrittura restano
le prove che la provano davvero: il pulsante, il giro in sottofondo, il servizio muto.
"""

import json
import logging
import shutil
import sqlite3
import threading
import time
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from astrolog.api import sky_events
from astrolog.api.app import create_app
from astrolog.api.models_weather import WeatherBriefOut
from astrolog.api.weather import brief_of
from astrolog.db import config
from astrolog.db.connect import connect, create_database
from astrolog.site_of import home_site, home_tonight
from astrolog.spine import moon_calendar
from astrolog.weather import forecast, openmeteo, rounds, sky, view
from conftest import wait_until
from test_weather_forecast import Finto, risposta

# i servizi che una prova non finge da se' non rispondono: e' il sito buio
pytestmark = pytest.mark.usefixtures("offline", "senza_luna", "senza_eventi")


@pytest.fixture
def senza_luna(monkeypatch):
    """Il calendario della Luna ha i suoi test (test_moon_calendar): nel giro costerebbe 6 s."""
    monkeypatch.setattr(moon_calendar, "step", lambda conn, site, night: False)


@pytest.fixture
def senza_eventi(monkeypatch):
    """Anche gli eventi del cielo (test_planner_events): nel giro costerebbero 15 s."""
    monkeypatch.setattr(sky_events, "step", lambda conn, site, now: False)


def attorno_ad_adesso():
    """Una risposta che copre la notte in corso e le prossime, qualunque giorno giri la prova."""
    inizio = (datetime.now(UTC) - timedelta(days=2)).strftime("%Y-%m-%dT00:00")
    return risposta(inizio=inizio, ore=12 * 24)


def metti_casa(db_path, timezone: str | None = "Europe/Rome"):
    c = connect(db_path)
    c.execute(
        "INSERT INTO sites(id, name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES(1, 'Casa', 45.55, 11.55, ?, 1, '2026-09-01T00:00:00Z')",
        (timezone,),
    )
    c.close()


@pytest.fixture
def con_casa(db_path, client_vuoto):
    metti_casa(db_path)
    return client_vuoto


def test_without_a_home_site_the_page_says_so_and_asks_nothing(client_vuoto, monkeypatch):
    finto = Finto(risposta())
    monkeypatch.setattr(forecast, "_fetch", finto)
    detto = client_vuoto.get("/api/v1/weather").json()
    assert detto["site"] is None
    assert detto["nights"] == []
    assert detto["models"] == list(openmeteo.MODELS)
    assert client_vuoto.post("/api/v1/weather/refresh").json() == {"status": "no_site"}
    assert finto.chiesti == []


def test_before_any_forecast_the_page_has_no_nights_and_no_time(con_casa):
    detto = con_casa.get("/api/v1/weather").json()
    assert detto["site"] == "Casa"
    assert detto["fetched_at"] is None
    assert detto["nights"] == []


def test_the_button_asks_and_the_page_reads_the_nights_of_the_chosen_model(con_casa, monkeypatch):
    monkeypatch.setattr(forecast, "_fetch", Finto(attorno_ad_adesso()))
    assert con_casa.post("/api/v1/weather/refresh").json() == {"status": "ok"}
    detto = con_casa.get("/api/v1/weather").json()
    assert detto["model"] == "best_match"
    assert detto["fetched_at"]
    notte = detto["nights"][0]
    assert notte["verdict"] == "go"
    assert len(notte["hours"]) in (23, 24, 25)
    assert {"at", "sky", "cloud_low_pct", "dew_point_c", "wind_gust_kmh"} <= set(notte["hours"][0])
    date = [n["night"] for n in detto["nights"]]
    assert date == sorted(date)


def test_the_switch_reads_another_model_without_asking_again(letto, monkeypatch, db_path):
    finto = Finto(attorno_ad_adesso())
    monkeypatch.setattr(forecast, "_fetch", finto)
    c = connect(db_path)
    c.execute(
        "UPDATE weather_view SET summary_json = json_set(summary_json, '$.verdict', 'nogo')"
        " WHERE model = 'icon_seamless'",
    )
    c.close()
    letto.patch("/api/v1/settings", json={"values": {"weather_model": "icon_seamless"}})
    detto = letto.get("/api/v1/weather").json()
    assert detto["model"] == "icon_seamless"
    assert {n["verdict"] for n in detto["nights"]} == {"nogo"}
    assert finto.chiesti == []


def test_a_model_outside_the_list_is_refused(con_casa):
    risposta_ = con_casa.patch("/api/v1/settings", json={"values": {"weather_model": "windy"}})
    assert risposta_.status_code == 422


def test_a_silent_service_says_why_and_the_last_forecast_stays(con_casa, monkeypatch):
    monkeypatch.setattr(forecast, "_fetch", Finto(attorno_ad_adesso()))
    con_casa.post("/api/v1/weather/refresh")
    prima = con_casa.get("/api/v1/weather").json()
    assert prima["last_request"]["status"] == "ok"
    monkeypatch.setattr(forecast, "_fetch", Finto(TimeoutError()))
    assert con_casa.post("/api/v1/weather/refresh").json() == {"status": "unreachable"}
    dopo = con_casa.get("/api/v1/weather").json()
    # la previsione resta com'era; l'ultima richiesta dice che non ha avuto risposta, e quando
    assert dopo["last_request"]["status"] == "unreachable"
    assert {**dopo, "last_request": None} == {**prima, "last_request": None}


def test_the_forecast_renews_itself_in_the_background(db_path, monkeypatch):
    """Con la cadenza accesa la previsione arriva da sola, subito e poi a ogni giro, col cielo."""
    metti_casa(db_path)
    finto = dintorni_del_cielo()
    monkeypatch.setattr(forecast, "_fetch", finto)
    monkeypatch.setattr(sky, "_fetch", finto)
    app = create_app(db_path, weather_every_s=3600)
    with TestClient(app, base_url="http://localhost") as c:
        assert wait_until(lambda: c.get("/api/v1/weather").json()["sources"])
        # il giro non tiene aperto il processo quando l'app si chiude
        giri = [t for t in threading.enumerate() if t.name == "astrolog-weather"]
        assert giri and all(t.daemon for t in giri)
    assert len([u for u in finto.chiesti if "/v1/forecast" in u]) == 1


def test_a_home_site_declared_later_gets_its_forecast_without_waiting_the_full_round(
    db_path, monkeypatch, caplog
):
    """Il giro guarda il sito predefinito spesso: chi lo dichiara ora non aspetta tre ore."""
    from astrolog.api import app as fabbrica

    # Issue #83: se cade in CI, il log dice cosa ha visto ogni giro e con che esito
    caplog.set_level(logging.DEBUG, logger="astrolog")
    monkeypatch.setattr(fabbrica, "_WEATHER_TICK_S", 0.05)
    finto = Finto(attorno_ad_adesso())
    monkeypatch.setattr(forecast, "_fetch", finto)
    app = create_app(db_path, weather_every_s=3600)
    with TestClient(app, base_url="http://localhost") as c:
        assert c.get("/api/v1/weather").json()["nights"] == []
        metti_casa(db_path)
        arrivata = wait_until(lambda: c.get("/api/v1/weather").json()["nights"])
        logging.getLogger("astrolog").debug("test: attesa finita a %.2f", time.monotonic())
        assert arrivata
    assert len(finto.chiesti) == 1


def test_the_time_of_the_forecast_is_of_the_site_even_when_a_model_brought_no_night(letto, db_path):
    """Un modello che l'ultima risposta non portava non fa dire "nessuna previsione ancora"."""
    c = connect(db_path)
    c.execute("DELETE FROM weather_nights WHERE source = ?", (forecast.source_of("gfs_seamless"),))
    c.execute("DELETE FROM weather_view WHERE model = 'gfs_seamless'")
    c.close()
    letto.patch("/api/v1/settings", json={"values": {"weather_model": "gfs_seamless"}})
    detto = letto.get("/api/v1/weather").json()
    assert detto["nights"] == []
    assert detto["fetched_at"]


def test_a_home_site_without_a_timezone_is_said(db_path, client_vuoto):
    metti_casa(db_path, timezone=None)
    detto = client_vuoto.get("/api/v1/weather").json()
    assert detto["site"] == "Casa"
    assert detto["missing"] == "no_timezone"


def dintorni_del_cielo():
    """I tre servizi, con risposte intorno ad adesso qualunque giorno giri la prova. Il vento in
    quota e' diverso per modello e per livello: una colonna letta dal posto sbagliato si vede."""
    from test_weather_sky import Instradato, aria

    adesso = datetime.now(UTC)
    inizio = (adesso - timedelta(days=2)).strftime("%Y-%m-%dT00:00")
    return Instradato(**{
        "/v1/forecast": risposta(
            inizio=inizio,
            ore=12 * 24,
            wind_250hpa_kmh=150.0,
            visibility_km=12000.0,
            per_modello={"icon_seamless": {"wind_250hpa_kmh": 90.0}},
        ),
        "air-quality": aria(inizio=inizio, ore=10 * 24),
    })  # fmt: skip


def test_the_route_says_how_often_it_retries_a_silent_service(letto):
    """Ogni quanto si richiede un servizio che tace esce dalla rotta: la Dashboard lo scrive
    ("Riprovo da solo ogni 15 minuti") e il numero ha una casa sola, il backend che riprova."""
    from astrolog.weather import forecast

    assert letto.get("/api/v1/weather").json()["retry_s"] == forecast.RETRY_S


def test_three_nights_are_full_and_the_following_are_a_trend(letto):
    notti = letto.get("/api/v1/weather").json()["nights"]
    assert len(notti) > 3
    assert [n["trend"] for n in notti[:3]] == [False, False, False]
    assert all(n["hours"] and n["measures"] for n in notti[:3])
    # the trend keeps only the Moon: an ephemeris, not a forecast (tavola v82, Luna in tendenza)
    assert all(n["trend"] and not n["hours"] for n in notti[3:])
    # il racconto della notte si legge dalle ore: solo nelle notti piene
    assert all(n["events"] for n in notti[:3]) and not any(n["events"] for n in notti[3:])
    assert all({m["code"] for m in n["measures"]} <= {"moon"} for n in notti[3:])
    assert all(n["verdict"] and n["agreement"] for n in notti[3:])
    # la tendenza non porta cio' che si legge dalle ore, e le notti si fermano alla settima
    assert all(n["usable_hours"] is None and n["usable_since"] is None for n in notti[3:])
    assert all(n["cloud_total_pct"] is not None and n["window_hours"] > 0 for n in notti[3:])
    assert len(notti) == 7
    detto = letto.get("/api/v1/weather").json()
    assert detto["full_nights"] == 3
    assert {f["source"] for f in detto["sources"]} == {"cams"}


def test_a_planet_s_event_comes_named_in_the_app_s_language(letto):
    """Il sorgere di Giove arriva col nome nella lingua dell'app, letto da `vocab/bodies`; un
    evento senza pianeta non ha nome."""
    eventi = [e for n in letto.get("/api/v1/weather").json()["nights"] for e in n["events"]]
    nomi = {e["body"]: e["body_name"] for e in eventi if e["body"]}
    assert nomi.get("jupiter") == "Giove", nomi
    assert all(e["body_name"] is None for e in eventi if not e["body"])

    assert letto.patch("/api/v1/settings", json={"values": {"language": "en"}}).is_success
    eventi = [e for n in letto.get("/api/v1/weather").json()["nights"] for e in n["events"]]
    assert {e["body_name"] for e in eventi if e["body"] == "jupiter"} == {"Jupiter"}


def test_a_trend_night_keeps_the_moon_as_written(letto, db_path):
    """La Luna non e' una previsione: anche la tendenza dice cosa permette (tavola v82, 344)."""
    notti = letto.get("/api/v1/weather").json()["nights"]
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        scritte = {
            r["night_date"]: json.loads(r["summary_json"])
            for r in conn.execute("SELECT night_date, summary_json FROM weather_view")
        }
    for n in notti[3:]:
        luna = [m for m in scritte[n["night"]]["measures"] if m["code"] == "moon"]
        assert [m["code"] for m in n["measures"]] == [m["code"] for m in luna]


def test_every_night_brings_its_sky_bands_as_written(letto):
    """Le fasce del crepuscolo per il grafico: scritte con la previsione, anche nella tendenza."""
    notti = letto.get("/api/v1/weather").json()["nights"]
    for n in notti:
        assert n["sky_bands"], n["night"]
        assert {f["kind"] for f in n["sky_bands"]} <= {
            "day", "civil", "nautical", "astronomical", "dark"
        }  # fmt: skip


def test_the_sky_aloft_joins_the_wind_of_the_model_and_the_seeing_of_its_hour(letto):
    notte = letto.get("/api/v1/weather").json()["nights"][1]
    assert {o["wind_250hpa_kmh"] for o in notte["hours"]} == {150.0}
    assert {o["visibility_km"] for o in notte["hours"]} == {12.0}
    # senza chiave Meteoblue il seeing non c'e': nessuna fonte lo stima al suo posto
    assert {o["seeing_arcsec"] for o in notte["hours"]} == {None}
    assert all("transparency_from" not in o for o in notte["hours"])
    assert {o["aerosol_optical_depth"] for o in notte["hours"]} == {0.12}
    # 150 km/h a 250 hPa: oltre i 126 di meteoblue, la corrente a getto pesa
    assert {o["levels"]["jet"] for o in notte["hours"]} == {"nogo"}
    (getto,) = [m for m in notte["measures"] if m["code"] == "jet"]
    assert (getto["level"], getto["weighs"], getto["value"]) == ("nogo", True, 150.0)
    assert notte["measures"][0]["code"] == "cloud"


def test_the_page_gets_the_thresholds_the_judgement_used(letto):
    """Le soglie arrivano dal backend, le stesse del giudizio: la pagina le disegna, non le sa."""
    scale = {s["code"]: s["steps"] for s in letto.get("/api/v1/weather").json()["scales"]}
    assert scale["jet"] == [{"level": "nogo", "bound": 126.0, "strict": False}]
    assert scale["seeing"][1] == {"level": "marginal", "bound": 2.0, "strict": True}
    # la condensa si conta verso il basso: lo dice il dato, non una nota
    verso = {s["code"]: s["lower_is_worse"] for s in letto.get("/api/v1/weather").json()["scales"]}
    assert verso["condensation"] is True
    assert verso["jet"] is False


def test_each_hour_carries_its_dew_threshold_and_the_site_elevation_moves_it_at_once(letto):
    """Beysens 2016, Eq. 25: la soglia cresce con la quota. Senza quota il sito e' al livello del
    mare e la notte lo dice; scritta la quota, la previsione si riscrive senza un nuovo giro."""

    def notte():
        return letto.get("/api/v1/weather").json()["nights"][1]

    prima = notte()
    assert prima["elevation_known"] is False
    soglie = [o["dew_threshold_c"] for o in prima["hours"] if o["dew_threshold_c"] is not None]
    assert soglie
    assert prima["dew_threshold_top_c"] is not None
    assert letto.patch("/api/v1/sites/1", json={"elevation_m": 2000.0}).status_code == 200
    dopo = notte()
    assert dopo["elevation_known"] is True
    alte = [o["dew_threshold_c"] for o in dopo["hours"] if o["dew_threshold_c"] is not None]
    assert sum(alte) > sum(soglie)


def test_only_a_new_elevation_of_the_home_site_rewrites_the_forecast(
    con_casa, db_path, monkeypatch
):
    """La soglia legge la quota del sito predefinito: un nome nuovo o la quota di un altro sito
    non riscrivono la previsione."""
    c = connect(db_path)
    c.execute(
        "INSERT INTO sites(id, name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES(2, 'Collina', 45.70, 11.40, 'Europe/Rome', 0, '2026-09-01T00:00:00Z')"
    )
    c.close()
    riscritte = []
    monkeypatch.setattr(view, "rebuild", lambda conn, site: riscritte.append(site.id))
    assert con_casa.patch("/api/v1/sites/1", json={"name": "Casa nuova"}).status_code == 200
    assert con_casa.patch("/api/v1/sites/2", json={"elevation_m": 800.0}).status_code == 200
    assert riscritte == []
    assert con_casa.patch("/api/v1/sites/1", json={"elevation_m": 2000.0}).status_code == 200
    assert riscritte == [1]


def test_the_wind_aloft_is_the_one_of_the_chosen_model(letto):
    letto.patch("/api/v1/settings", json={"values": {"weather_model": "icon_seamless"}})
    notte = letto.get("/api/v1/weather").json()["nights"][1]
    assert {o["wind_250hpa_kmh"] for o in notte["hours"]} == {90.0}


def test_the_time_of_the_forecast_is_the_one_of_the_models_not_of_the_sky(letto, db_path):
    prima = letto.get("/api/v1/weather").json()["fetched_at"]
    c = connect(db_path)
    c.execute(
        "UPDATE weather_nights SET fetched_at = '2999-01-01T00:00:00.000Z' WHERE source = 'cams'"
    )
    c.close()
    assert letto.get("/api/v1/weather").json()["fetched_at"] == prima


@pytest.fixture(scope="session")
def _meteo_scritto(tmp_path_factory):
    """Un DB col sito predefinito e un giro del meteo gia' scritto, dai servizi finti: si copia."""
    percorso = tmp_path_factory.mktemp("meteo") / "scritto.db"
    create_database(percorso)
    metti_casa(percorso)
    c = connect(percorso)
    try:
        assert rounds.refresh(c, home_site(c), fetch=dintorni_del_cielo()) == "ok"
    finally:
        c.close()
    return percorso


@pytest.fixture
def letto(db_path, _meteo_scritto):
    """La rotta davanti a una previsione gia' scritta: una copia di file, non un giro."""
    shutil.copy(_meteo_scritto, db_path)
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        yield c


def test_the_history_arrives_by_itself_in_the_background(db_path, monkeypatch):
    """Dopo la scansione non si chiede niente: il giro in sottofondo porta lo storico da solo."""
    from astrolog.weather import history
    from test_weather_history import archivio

    metti_casa(db_path)
    c = connect(db_path)
    c.execute("INSERT INTO nights(site_id, night_date, created_at) VALUES(1, '2026-03-10', 'x')")
    c.close()
    finto = Finto(archivio())
    monkeypatch.setattr(history, "_fetch", finto)
    monkeypatch.setattr(forecast, "_fetch", Finto(attorno_ad_adesso()))
    monkeypatch.setattr(sky, "_fetch", Finto(TimeoutError()))
    app = create_app(db_path, weather_every_s=3600)
    with TestClient(app, base_url="http://localhost") as cliente:
        assert wait_until(
            lambda: cliente.get("/api/v1/nights").json()["items"][0]["weather"]["state"] == "ok"
        )


def test_the_first_forecast_already_compares_the_wind_with_the_site(db_path, monkeypatch):
    """Il solito del sito si chiede prima della previsione: al primo avvio la previsione esce gia'
    col confronto, invece di aspettare il giro dopo, tre ore piu' tardi."""
    from astrolog.weather import climate
    from test_weather_climate import anno

    metti_casa(db_path)
    monkeypatch.setattr(climate, "_fetch", Finto(anno()))
    monkeypatch.setattr(forecast, "_fetch", Finto(attorno_ad_adesso()))
    monkeypatch.setattr(sky, "_fetch", Finto(TimeoutError()))
    app = create_app(db_path, weather_every_s=3600)
    with TestClient(app, base_url="http://localhost") as c:
        assert wait_until(lambda: c.get("/api/v1/weather").json()["nights"])
        assert c.get("/api/v1/weather").json()["nights"][0]["wind_700hpa_tenths"] == 0


def test_tonight_tells_the_weather_of_the_night_under_way(letto):
    """Stanotte legge il riassunto scritto della notte in corso, dal modello scelto."""
    detto = letto.get("/api/v1/tonight").json()
    assert detto["weather"]["verdict"] == "go"
    assert detto["weather"]["agreement"]["total"] == 4
    assert detto["weather"]["wind_700hpa_tenths"] is None  # la climatologia non c'e' ancora
    notti = letto.get("/api/v1/weather").json()["nights"]
    assert detto["night"] == notti[0]["night"]


def test_the_brief_of_a_night_is_its_written_summary_from_the_chosen_model(db_path, _meteo_scritto):
    """Chiamato diretto: la rotta gira su un altro filo, che mutmut non vede."""
    shutil.copy(_meteo_scritto, db_path)
    c = connect(db_path)
    try:
        modello = config.read(c).weather_model
        notte, testo = c.execute(
            "SELECT night_date, summary_json FROM weather_view WHERE site_id = 1 AND model = ?"
            " ORDER BY night_date DESC LIMIT 1",
            (modello,),
        ).fetchone()
        assert brief_of(c, 1, notte) == WeatherBriefOut(**json.loads(testo))
        assert brief_of(c, 2, notte) is None
    finally:
        c.close()


def test_tonight_without_a_forecast_says_nothing_of_the_weather(con_casa):
    assert con_casa.get("/api/v1/tonight").json()["weather"] is None
    assert con_casa.get("/api/v1/tonight").json()["next_good"] is None


def _giudica(db_path, esiti: list[str]) -> list[str]:
    """Riscrive il verdetto delle notti scritte, dalla notte in corso in poi, una per esito."""
    c = connect(db_path)
    notti = [
        r[0] for r in c.execute("SELECT DISTINCT night_date FROM weather_view ORDER BY night_date")
    ]
    notti = notti[notti.index(home_tonight(c).isoformat()) :]
    for notte, esito in zip(notti, esiti, strict=False):
        c.execute(
            "UPDATE weather_view SET summary_json = json_set(summary_json, '$.verdict', ?)"
            " WHERE night_date = ?",
            (esito, notte),
        )
    c.commit()
    c.close()
    return notti


def test_tonight_names_the_first_good_night_after_it_with_its_exposure(letto, db_path):
    """Dopo stanotte, la prima notte giudicata buona fra quelle del Meteo, con le sue ore di posa
    come la previsione le ha scritte: la Dashboard la dice a notte non adatta."""
    attuale = letto.get("/api/v1/tonight").json()["night"]
    notti = [n["night"] for n in letto.get("/api/v1/weather").json()["nights"]]
    assert notti[0] == attuale
    _giudica(db_path, ["go", "nogo", "go", "go"])
    detto = letto.get("/api/v1/tonight").json()["next_good"]
    terza = letto.get("/api/v1/weather").json()["nights"][2]
    assert detto == {"night": notti[2], "exposure_s": terza["exposure_s"]}


def test_a_good_night_in_the_trend_carries_no_exposure(letto, db_path):
    """La tendenza non porta cio' che si legge dalle ore: la notte buona c'e', le ore di posa no."""
    notti = [n["night"] for n in letto.get("/api/v1/weather").json()["nights"]]
    _giudica(db_path, ["nogo", "nogo", "marginal", "go"])
    detto = letto.get("/api/v1/tonight").json()["next_good"]
    assert detto == {"night": notti[3], "exposure_s": None}


def test_without_a_good_night_in_the_forecast_tonight_names_none(letto, db_path):
    """Una notte buona oltre le sette del Meteo non si dice: la pagina non la mostra."""
    notti = _giudica(db_path, ["nogo"] * 7 + ["go"] * 3)
    assert len(notti) > 7  # c'e' una notte buona oltre le sette, o la prova non prova il taglio
    assert letto.get("/api/v1/tonight").json()["next_good"] is None


def test_the_sky_aloft_carries_the_wind_at_700_hpa(letto):
    notte = letto.get("/api/v1/weather").json()["nights"][1]
    assert {o["wind_700hpa_kmh"] for o in notte["hours"]} == {0.0}


def test_a_trend_night_does_not_carry_the_wind_aloft(letto):
    tendenza = [n for n in letto.get("/api/v1/weather").json()["nights"] if n["trend"]][0]
    assert tendenza["wind_700hpa_kmh"] is None
    assert tendenza["wind_700hpa_tenths"] is None


def test_a_trend_night_carries_no_setup_and_no_usable_end_even_when_written(letto, db_path):
    """I setup si giudicano col seeing delle ore: la tendenza non ne ha."""
    date = [n["night"] for n in letto.get("/api/v1/weather").json()["nights"] if n["trend"]]
    with sqlite3.connect(db_path) as conn:
        righe = conn.execute("SELECT rowid, night_date, summary_json FROM weather_view").fetchall()
        for rowid, notte, testo in righe:
            if notte not in date:
                continue
            scritto = json.loads(testo) | {"usable_until": "2026-11-25T05:00+01:00"}
            scritto["setups"] = [{"rig_id": 1}]
            conn.execute(
                "UPDATE weather_view SET summary_json = ? WHERE rowid = ?",
                (json.dumps(scritto), rowid),
            )
    tendenza = [n for n in letto.get("/api/v1/weather").json()["nights"] if n["trend"]]
    assert tendenza and all(n["setups"] == [] for n in tendenza)
    assert all(n["usable_until"] is None for n in tendenza)


def test_a_locked_database_skips_one_weather_round_not_all(db_path, monkeypatch):
    """Il database tenuto da un'altra scrittura al primo giro: il giro salta, il meteo resta vivo
    e il giro dopo lavora."""
    import sqlite3

    import astrolog.api.app as app_mod

    vera = app_mod.connect
    aperture = []

    def bloccata_alla_prima(path):
        aperture.append(path)
        if len(aperture) == 1:
            raise sqlite3.OperationalError("database is locked")
        return vera(path)

    giri = []
    monkeypatch.setattr(app_mod, "connect", bloccata_alla_prima)
    monkeypatch.setattr(app_mod, "_WEATHER_TICK_S", 0.05)
    monkeypatch.setattr(app_mod.history, "step", lambda conn: giri.append(conn))
    stop = threading.Event()
    filo = threading.Thread(target=app_mod._weather_scheduler, args=(str(db_path), 3600, stop))
    filo.start()
    try:
        assert wait_until(lambda: giri != [])
    finally:
        stop.set()
        filo.join(timeout=5)


def giro_senza_servizi(monkeypatch):
    """Il giro meteo coi passi che chiedono fuori fermi: torna i siti per cui ha chiesto la
    previsione."""
    import astrolog.api.app as app_mod

    chieste = []
    monkeypatch.setattr(app_mod.climate, "step", lambda conn, site: None)
    monkeypatch.setattr(app_mod.history, "step", lambda conn: None)
    monkeypatch.setattr(app_mod.satellites, "step", lambda conn, now: False)
    monkeypatch.setattr(app_mod.sun_card, "step", lambda conn, site, now: False)
    monkeypatch.setattr(app_mod.sky_events, "step", lambda conn, site, now: False)
    monkeypatch.setattr(
        app_mod.weather, "weather_round", lambda conn, site: chieste.append(site.id) or "ok"
    )
    return app_mod._weather_round, chieste


def test_a_round_without_a_home_site_asks_nothing_and_falls_nowhere(db_path, monkeypatch, caplog):
    giro, chieste = giro_senza_servizi(monkeypatch)
    giro(str(db_path), forecast.Cadence(3600))
    assert chieste == []
    assert [r.getMessage() for r in caplog.records if r.levelname == "ERROR"] == []


def test_the_forecast_waits_its_cadence_from_one_round_to_the_next(db_path, monkeypatch, caplog):
    """Il giro passa ogni minuto, la previsione si chiede una volta per cadenza."""
    metti_casa(db_path)
    giro, chieste = giro_senza_servizi(monkeypatch)
    cadenza = forecast.Cadence(3600)
    giro(str(db_path), cadenza)
    giro(str(db_path), cadenza)
    assert chieste == [1]
    assert [r.getMessage() for r in caplog.records if r.levelname == "ERROR"] == []


def test_a_round_writes_the_setups_into_the_nights_for_good(db_path, monkeypatch):
    """Un setup cambiato arriva alle notti scritte al giro dopo: si legge da un'altra
    connessione."""
    from test_weather_setups import _scrivi_notte, _scrivi_setup, seeing

    with sqlite3.connect(db_path) as conn:
        _scrivi_notte(conn, seeing(2.0, picco=1.2))
        _scrivi_setup(conn)
    giro, _ = giro_senza_servizi(monkeypatch)
    giro(str(db_path), forecast.Cadence(3600))
    with sqlite3.connect(db_path) as conn:
        (riga,) = conn.execute("SELECT summary_json FROM weather_view").fetchall()
    assert [s["name"] for s in json.loads(riga[0])["setups"]] == ["Notte in quota"]


def test_a_fallen_setups_step_is_said_and_the_forecast_still_goes(db_path, monkeypatch, caplog):
    import astrolog.api.app as app_mod

    def cade(conn):
        raise RuntimeError("setup illeggibile")

    metti_casa(db_path)
    giro, chieste = giro_senza_servizi(monkeypatch)
    monkeypatch.setattr(app_mod.setups, "step", cade)
    giro(str(db_path), forecast.Cadence(3600))
    assert chieste == [1]
    errori = [r.getMessage() for r in caplog.records if r.levelname == "ERROR"]
    assert errori == ["meteo: i setup delle notti non riscritti"]
