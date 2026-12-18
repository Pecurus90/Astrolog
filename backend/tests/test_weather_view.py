"""Le notti pronte per la pagina: ogni modello con le fonti del cielo e la Luna unite ora per ora,
ogni misura giudicata, l'accordo dei modelli contato. Le scrive chi scrive, chi legge non conta.
"""

import itertools
import json
from datetime import datetime

from astrolog.ephemeris import RISESET_DEG
from astrolog.weather import forecast, rounds, view
from test_weather_forecast import (  # noqa: F401 - `db` e' una fixture
    ADESSO,
    SITO,
    Finto,
    db,
    risposta,
)
from test_weather_sky import aria, tutti


def vista(conn, modello="best_match"):
    return conn.execute(
        "SELECT night_date, model, fetched_at, hours_json, summary_json FROM weather_view"
        " WHERE model = ? ORDER BY night_date",
        (modello,),
    ).fetchall()


def riassunto(riga):
    return json.loads(riga["summary_json"])


def notte_di(conn, data, modello="best_match"):
    (riga,) = [r for r in vista(conn, modello) if r["night_date"] == data]
    return riga


def scritta(conn, fetch):
    forecast.refresh(conn, SITO, fetch=fetch, now=ADESSO)
    view.rebuild(conn, SITO)


def test_the_summary_is_written_with_the_forecast(db):  # noqa: F811
    """Chi legge non ricalcola: il verdetto si scrive quando arriva la previsione."""
    scritta(db, Finto(risposta(cloud_total_pct=80.0)))
    assert vista(db)
    for modello in ("best_match", "ecmwf_ifs025", "icon_seamless", "gfs_seamless"):
        assert all(riassunto(r)["verdict"] == "nogo" for r in vista(db, modello))


def test_a_night_without_the_total_cloud_is_written_without_a_verdict(db):  # noqa: F811
    scritta(db, Finto(risposta(cloud_total_pct=None)))
    assert vista(db)
    assert all(riassunto(r)["verdict"] is None for r in vista(db))


def test_each_night_says_how_many_models_agree(db):  # noqa: F811
    """L'accordo si scrive con la previsione, uguale in ogni modello: chi legge non conta."""
    diversi = {"ecmwf_ifs025": {"cloud_total_pct": 40.0}, "gfs_seamless": {"cloud_total_pct": None}}
    scritta(db, Finto(risposta(per_modello=diversi)))
    for modello in ("best_match", "ecmwf_ifs025"):
        assert riassunto(notte_di(db, "2026-09-25", modello))["agreement"] == {
            "go": 2, "marginal": 1, "nogo": 0, "unknown": 1, "total": 4
        }  # fmt: skip


def test_a_model_that_says_nothing_on_a_night_counts_among_those_that_do_not_know(db):  # noqa: F811
    vuoto = {nostro: None for nostro in forecast.openmeteo.VARIABLES.values()}
    scritta(db, Finto(risposta(per_modello={"gfs_seamless": vuoto})))
    assert riassunto(notte_di(db, "2026-09-25"))["agreement"] == {
        "go": 3, "marginal": 0, "nogo": 0, "unknown": 1, "total": 4
    }  # fmt: skip


def test_each_night_has_its_own_agreement(db):  # noqa: F811
    """ECMWF vede nuvole solo la prima notte: la seconda i modelli sono tutti d'accordo."""
    prima_notte = {"cloud_total_pct": lambda i: 40.0 if i < 24 + 36 else 0.0}
    scritta(db, Finto(risposta(per_modello={"ecmwf_ifs025": prima_notte})))
    accordi = {r["night_date"]: riassunto(r)["agreement"]["go"] for r in vista(db)}
    assert (accordi["2026-09-25"], accordi["2026-09-26"]) == (3, 4)


def test_the_round_writes_the_nights_with_the_sky_sources_joined_and_judged(db):  # noqa: F811
    """L'aerosol di CAMS entra nelle ore del modello, e il suo giudizio con lui: la notte e'
    "molto fosca" senza che chi legge sappia da dove viene l'aerosol."""
    rounds.refresh(db, SITO, fetch=tutti(**{"air-quality": aria(aod=1.2)}), now=ADESSO)
    riga = notte_di(db, "2026-09-25")
    ore = json.loads(riga["hours_json"])
    buio = [o for o in ore if o["sky"] == "dark"]
    assert {o["aerosol_optical_depth"] for o in buio} == {1.2}
    assert {o["levels"]["aerosol"] for o in buio} == {"nogo"}
    (aerosol,) = [m for m in riassunto(riga)["measures"] if m["code"] == "aerosol"]
    assert (aerosol["level"], aerosol["weighs"], aerosol["value"]) == ("nogo", True, 1.2)


def test_the_moon_up_brings_its_lit_part_and_down_brings_nothing(db):  # noqa: F811
    """La notte del 3/10/2026 la Luna calante, al 48%, sorge verso le 00 locali: le prime ore buie
    non la hanno, le ultime si'."""
    adesso = ADESSO.replace(month=10, day=3)
    forecast.refresh(db, SITO, fetch=Finto(risposta(inizio="2026-10-02T00:00")), now=adesso)
    view.rebuild(db, SITO)
    ore = json.loads(notte_di(db, "2026-10-03")["hours_json"])
    su = {o["moon_illumination_pct"] for o in ore if o["sky"] == "dark"}
    assert None in su
    assert any(v is not None and 0 < v < 100 for v in su)


def notte_di_ottobre(db):  # noqa: F811
    adesso = ADESSO.replace(month=10, day=3)
    forecast.refresh(db, SITO, fetch=Finto(risposta(inizio="2026-10-02T00:00")), now=adesso)
    view.rebuild(db, SITO)
    return notte_di(db, "2026-10-03")


def test_each_night_carries_the_moon_every_quarter_hour_over_the_drawn_hours(db):  # noqa: F811
    """La linea tratteggiata della Luna delle prossime notti, ogni 15 minuti come la tavola (#65):
    la notte del 3/10/2026 sotto l'orizzonte all'inizio, sopra alla fine."""
    detto = riassunto(notte_di_ottobre(db))
    traccia = detto["moon_track"]
    assert (traccia[0]["at"][:16], traccia[-1]["at"][:16]) == (
        detto["shown_from"][:16],
        detto["shown_until"][:16],
    )
    passi = {
        (datetime.fromisoformat(b["at"]) - datetime.fromisoformat(a["at"])).total_seconds()
        for a, b in itertools.pairwise(traccia)
    }
    assert passi == {15 * 60}
    assert traccia[0]["altitude_deg"] < RISESET_DEG < traccia[-1]["altitude_deg"]


def test_each_night_says_when_the_moon_rises_inside_the_drawn_hours(db):  # noqa: F811
    """«Luna sorge 00:10» sopra la curvetta (#65): la notte del 3/10/2026 sorge verso le 00."""
    detto = riassunto(notte_di_ottobre(db))
    assert detto["moon_event"] == "rise"
    assert detto["shown_from"] < detto["moon_event_at"] < detto["shown_until"]
    assert detto["moon_event_at"][11:13] in {"22", "23", "00", "01"}


def test_each_night_carries_its_events_from_sunset_to_sunrise_with_the_moon_and_the_planets(db):  # noqa: F811
    """Il racconto della notte (passo 13.1) scritto con la previsione: la notte del 3/10/2026 ha
    tramonto, buio, alba, il sorgere della Luna e almeno un pianeta, in ordine d'istante."""
    detto = riassunto(notte_di_ottobre(db))
    lista = detto["events"]
    tipi = [e["kind"] for e in lista]
    assert (tipi[0], tipi[-1]) == ("sunset", "sunrise")
    assert {"dark_start", "dark_end", "moon_rise"} <= set(tipi)
    assert any(e["group"] == "planet" for e in lista)
    istanti = [datetime.fromisoformat(e["at"]) for e in lista]
    assert istanti == sorted(istanti)
    (sorge,) = [e for e in lista if e["kind"] == "moon_rise"]
    assert sorge["at"] == detto["moon_event_at"] and sorge["value"] > 0


def test_each_night_carries_its_sky_bands_to_the_minute_over_the_drawn_hours(db):  # noqa: F811
    """Le fasce del crepuscolo sul grafico del Meteo (tavola v82), al minuto e non all'ora: dal
    primo all'ultimo istante disegnato, contigue, giorno ai due capi e buio in mezzo a ottobre."""
    detto = riassunto(notte_di_ottobre(db))
    fasce = detto["sky_bands"]
    assert (fasce[0]["starts_at"][:16], fasce[-1]["ends_at"][:16]) == (
        detto["shown_from"][:16],
        detto["shown_until"][:16],
    )
    assert all(a["ends_at"] == b["starts_at"] for a, b in itertools.pairwise(fasce))
    tipi = [f["kind"] for f in fasce]
    assert (tipi[0], tipi[-1]) == ("day", "day")
    assert "dark" in tipi
    assert any(f["starts_at"][14:16] != "00" for f in fasce)


def test_each_hour_carries_its_exposure_weighed_by_its_dark_and_they_add_up_to_the_night(db):  # noqa: F811
    """Il lettore del grafico dice le ore di posa di un'ora: scritte qui, pesate per il buio
    dell'ora come il numero grande, cosi' sommate lo ritrovano; fuori dal buio non ci sono."""
    detto = notte_di_ottobre(db)
    ore = json.loads(detto["hours_json"])
    contate = [o["exposure_s"] for o in ore if o["exposure_s"] is not None]
    # ogni ora arrotondata al secondo: la somma scarta al piu' mezzo secondo per ora
    assert abs(sum(contate) - riassunto(detto)["exposure_s"]) <= len(contate)
    assert {o["exposure_s"] for o in ore if o["sky"] == "day"} == {None}
    bordo = [o for o in ore if o["exposure_s"] and o["sky"] != "dark"]
    assert all(o["exposure_s"] < (o["transparency"] or 0) * 36 for o in bordo)


def test_the_moon_event_follows_the_moon_at_the_first_drawn_hour(db):  # noqa: F811
    """Su all'inizio: tramonta o resta tutta la notte; giu': sorge o non sorge."""
    scritta(db, Finto(risposta()))
    for riga in vista(db):
        detto = riassunto(riga)
        prima = detto["moon_track"][0]["altitude_deg"]
        attesi = {"set", "up"} if prima > RISESET_DEG else {"rise", "down"}
        assert detto["moon_event"] in attesi, riga["night_date"]
        assert (detto["moon_event_at"] is None) == (detto["moon_event"] in {"up", "down"})


def test_every_hour_carries_the_judgement_of_each_judged_measure(db):  # noqa: F811
    scritta(db, Finto(risposta(wind_kmh=22.0, temperature_c=9.0, dew_point_c=7.5)))
    ore = json.loads(notte_di(db, "2026-09-25")["hours_json"])
    assert {o["levels"]["wind"] for o in ore} == {"marginal"}
    # scarto 1,5 col vento a 6,1 m/s, oltre i 4,4 di Beysens: soglia quasi zero, niente rugiada
    assert {o["dew_spread_c"] for o in ore} == {1.5}
    assert {o["dew_threshold_c"] for o in ore} == {0.0}
    assert {o["levels"]["condensation"] for o in ore} == {"go"}
    assert {o["levels"]["cloud"] for o in ore} == {"go"}


def test_every_hour_carries_its_transparency(db):  # noqa: F811
    """La linea «Trasparenza della notte» della Dashboard, ora per ora: 30% di nuvole e niente
    aerosol lasciano il 70% della luce."""
    scritta(db, Finto(risposta(cloud_total_pct=30.0)))
    ore = json.loads(notte_di(db, "2026-09-25")["hours_json"])
    assert {o["transparency"] for o in ore if o["shown"]} == {70.0}


def test_every_hour_carries_the_word_of_its_transparency(db):  # noqa: F811
    """La riga Meteo del Piano della notte, ora per ora, con le soglie della notte (ADR 0034):
    70 e' buona, 60 incerta, 30 non adatta; senza nuvole nessuna parola."""
    for nuvole, parola in ((30.0, "go"), (40.0, "marginal"), (70.0, "nogo"), (None, None)):
        scritta(db, Finto(risposta(cloud_total_pct=nuvole)))
        ore = json.loads(notte_di(db, "2026-09-25")["hours_json"])
        assert {o["verdict"] for o in ore if o["shown"]} == {parola}


def test_the_word_of_an_hour_follows_its_written_transparency(db):  # noqa: F811
    """Al bordo: 69,96 si scrive 70,0, e 70,0 e' buona; numero e parola non si contraddicono."""
    scritta(db, Finto(risposta(cloud_total_pct=30.04)))
    ore = [o for o in json.loads(notte_di(db, "2026-09-25")["hours_json"]) if o["shown"]]
    assert {(o["transparency"], o["verdict"]) for o in ore} == {(70.0, "go")}


def test_every_hour_writes_its_values_as_the_night_does_on_the_side_of_their_word(db):  # noqa: F811
    """Un'ora si scrive con le cifre della sua misura, come la notte; il numero resta dal lato
    della soglia dove sta il valore vero, e la parola dell'ora viene dal valore vero."""
    scritta(db, Finto(risposta(
        wind_kmh=19.6, wind_250hpa_kmh=125.6, precip_mm=0.04, temperature_c=9.4,
        dew_point_c=6.3, humidity_pct=87.3, cloud_total_pct=12.7,
    )))  # fmt: skip
    (ora, *_) = [o for o in json.loads(notte_di(db, "2026-09-25")["hours_json"]) if o["shown"]]
    detto = {k: ora[k] for k in (
        "wind_kmh", "wind_250hpa_kmh", "precip_mm", "temperature_c", "dew_point_c",
        "humidity_pct", "cloud_total_pct", "dew_spread_c",
    )}  # fmt: skip
    assert detto == {
        "wind_kmh": 19.0, "wind_250hpa_kmh": 125.0, "precip_mm": 0.1, "temperature_c": 9.0,
        "dew_point_c": 6.0, "humidity_pct": 87.0, "cloud_total_pct": 13.0, "dew_spread_c": 3.1,
    }  # fmt: skip
    # lo scarto al decimale, come arriva; la soglia per difetto, perche' lo scarto le sta sopra
    assert ora["dew_threshold_c"] == 0.0
    assert (ora["levels"]["wind"], ora["levels"]["jet"], ora["levels"]["rain"]) == (
        "go", "go", "nogo"
    )  # fmt: skip


def test_the_clear_hours_are_an_interval_and_the_page_window_follows_the_season(db):  # noqa: F811
    scritta(db, Finto(risposta()))
    detto = riassunto(notte_di(db, "2026-09-25"))
    assert detto["usable_hours"] == detto["window_hours"] > 0
    assert detto["usable_since"] < detto["usable_until"]
    assert detto["shown_from"] < detto["usable_since"]


def test_a_rebuild_leaves_the_other_sites_alone(db):  # noqa: F811
    db.execute(
        "INSERT INTO sites(id, name, latitude, longitude, timezone, created_at)"
        " VALUES(2, 'Altrove', 40.0, 10.0, 'Europe/Rome', '2026-09-01T00:00:00Z')"
    )
    db.execute("INSERT INTO weather_view VALUES(2, '2026-09-20', 'best_match', 't', '[]', '{}')")
    scritta(db, Finto(risposta()))
    restano = db.execute("SELECT site_id FROM weather_view WHERE site_id = 2").fetchall()
    assert len(restano) == 1


def test_every_hour_says_whether_the_page_draws_it(db):  # noqa: F811
    """La pagina disegna dall'ultima ora di giorno prima del crepuscolo alla prima dopo l'alba."""
    scritta(db, Finto(risposta()))
    riga = notte_di(db, "2026-09-25")
    ore, detto = json.loads(riga["hours_json"]), riassunto(riga)
    disegnate = [o["at"] for o in ore if o["shown"]]
    assert disegnate[0] == detto["shown_from"]
    assert disegnate[-1] == detto["shown_until"]
    assert not ore[0]["shown"]


def test_an_hour_says_whether_it_is_a_clear_hour_of_the_night(db):  # noqa: F811
    """Il tratto sereno del cielo: le ore della finestra che il verdetto direbbe serene, le stesse
    che contano le ore utili."""
    scritta(db, Finto(risposta(cloud_total_pct=lambda i: 80.0 if i % 2 else 0.0)))
    riga = notte_di(db, "2026-09-25")
    ore, detto = json.loads(riga["hours_json"]), riassunto(riga)
    assert sum(o["clear"] for o in ore) == detto["usable_hours"] > 0
    assert not any(o["clear"] for o in ore if o["sky"] == "day")


def test_a_night_without_every_cloud_has_no_clear_hours_as_it_has_no_usable_hours(db):  # noqa: F811
    """Un'ora serena e' un'ora che conta fra le utili: dove le utili non si sanno, nemmeno lei."""
    scritta(db, Finto(risposta(cloud_total_pct=lambda i: None if i == 45 else 0.0)))
    riga = notte_di(db, "2026-09-25")
    assert riassunto(riga)["usable_hours"] is None
    assert not any(o["clear"] for o in json.loads(riga["hours_json"]))


def test_each_night_says_its_sky_in_okta_classes(db):  # noqa: F811
    """La parola del cielo dalla copertura media nel buio, in okta (WMO 2700, classi dei METAR;
    Marco, 15/10/2026): 0 sereno, 1-4 nubi sparse, 5-7 nuvoloso, 8 coperto."""
    for pct, parola in ((0.0, "clear"), (40.0, "scattered"), (75.0, "broken"), (100.0, "overcast")):
        scritta(db, Finto(risposta(cloud_total_pct=pct)))
        assert riassunto(notte_di(db, "2026-09-25"))["sky_word"] == parola, pct


def test_only_a_bare_sky_is_clear_and_only_a_full_one_overcast(db):  # noqa: F811
    """WMO 2700: 1 okta e' "1/8 o meno, ma non zero", 7 e' "7/8 o piu', ma non 8/8" (Marco,
    21/10/2026): un velo del 5% non e' sereno, un 95% non e' coperto."""
    for pct, parola in ((5.0, "scattered"), (95.0, "broken")):
        scritta(db, Finto(risposta(cloud_total_pct=pct)))
        assert riassunto(notte_di(db, "2026-09-25"))["sky_word"] == parola, pct


def test_a_night_without_its_clouds_has_no_sky_word(db):  # noqa: F811
    scritta(db, Finto(risposta(cloud_total_pct=None)))
    assert riassunto(notte_di(db, "2026-09-25"))["sky_word"] is None


def test_each_night_counts_its_moonless_dark_hours(db):  # noqa: F811
    """Il buio con la Luna sotto il pavimento della regola, quello buono per la banda larga: la
    notte del 3/10/2026 la Luna sorge verso le 00: meno di tutto il buio, e piu' di zero. In
    secondi, tagliato come Stanotte (#141)."""
    adesso = ADESSO.replace(month=10, day=3)
    forecast.refresh(db, SITO, fetch=Finto(risposta(inizio="2026-10-02T00:00")), now=adesso)
    view.rebuild(db, SITO)
    riga = notte_di(db, "2026-10-03")
    ore = json.loads(riga["hours_json"])
    buio_s = sum(o["dark"] for o in ore) * 3600
    assert 0 < riassunto(riga)["moonless_dark_s"] < buio_s
