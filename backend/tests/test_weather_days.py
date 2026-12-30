"""I giorni del Meteo per chi riprende il Sole: le ore intere dall'alba al tramonto, giudicate con
la Trasparenza della notte, le ore buone e il loro seeing migliore (docs/domini/meteo.md).

Il 26/9/2026 a Vicenza il Sole sorge alle 07:05:34 e tramonta alle 19:03:54: USNO, che arrotonda al
minuto, scrive 07:06 e 19:04 (aa.usno.navy.mil/api/rstt/oneday).
"""

import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from astrolog.api import weather as weather_api
from astrolog.clock import day_window
from astrolog.db.connect import connect
from astrolog.ephemeris.sun import Sky
from astrolog.weather import day_view, forecast, meteoblue, rounds
from astrolog.weather.verdict import Hour
from test_weather_forecast import (  # noqa: F401 - `db` e' una fixture
    ADESSO,
    SITO,
    Finto,
    db,
    risposta,
)
from test_weather_meteoblue import con_la_chiave, seeing, servizi
from test_weather_sky import aria, tutti

GIORNO = "2026-09-26"


def ora_di(i):
    """L'ora del sito (CEST) dell'indice di una risposta che parte a mezzanotte UTC."""
    return (i + 2) % 24


def giorni(conn, modello="best_match", site_id=1):
    return {
        r["day_date"]: {**json.loads(r["summary_json"]), "over_at": r["over_at"],
                        "hours": json.loads(r["hours_json"])}
        for r in conn.execute(
            "SELECT * FROM weather_day_view WHERE model = ? AND site_id = ? ORDER BY day_date",
            (modello, site_id),
        )
    }  # fmt: skip


def giro(conn, sito=SITO, adesso=ADESSO, inizio="2026-09-24T00:00", **valori):
    fetch = tutti(
        **{"/v1/forecast": risposta(inizio=inizio, **valori), "air-quality": aria(inizio=inizio)}
    )
    assert rounds.refresh(conn, sito, fetch=fetch, now=adesso) == "ok"
    return giorni(conn)


def misura(giorno, code):
    return next(m for m in giorno["measures"] if m["code"] == code)


def test_the_days_start_today_with_the_sun_s_times_at_the_site(db):  # noqa: F811
    detti = giro(db)
    assert list(detti)[0] == "2026-09-25"  # alle 17 locali la mattina di oggi c'e' ancora
    giorno = detti[GIORNO]
    assert giorno["sunrise"] == "2026-09-26T07:05:34+02:00"
    assert giorno["sunset"] == "2026-09-26T19:03:54+02:00"
    assert abs(giorno["sun_up_s"] - (11 * 3600 + 58 * 60)) < 60
    assert giorno["over_at"].startswith("2026-09-26T17:03:54")


def test_only_the_whole_hours_with_the_sun_up_are_judged(db):  # noqa: F811
    """Dalle 08 alle 19: l'ora delle 07 comincia prima dell'alba, quella delle 19 finisce dopo il
    tramonto. Il grafico va dall'ora prima dell'alba civile a quella dopo il crepuscolo."""
    giorno = giro(db)[GIORNO]
    giudicate = [o["at"][11:13] for o in giorno["hours"] if o["judged"]]
    assert giudicate == [f"{h:02}" for h in range(8, 19)]
    assert giorno["window_hours"] == 11
    disegnate = [o["at"][11:13] for o in giorno["hours"] if o["shown"]]
    assert (disegnate[0], disegnate[-1]) == ("06", "20")
    assert (giorno["shown_from"][11:13], giorno["shown_until"][11:13]) == ("06", "20")
    assert len(giorno["hours"]) == 24


def test_a_clear_morning_and_a_cloudy_afternoon(db):  # noqa: F811
    """Coperto dalle 12: quattro ore buone, e il giorno e' buono come la sua ora migliore (Marco,
    30/12/2026), anche se la media e' bassa."""
    giorno = giro(db, cloud_total_pct=lambda i: 100.0 if ora_di(i) >= 12 else 0.0)[GIORNO]
    assert giorno["good_hours"] == 4
    assert giorno["good_spans"] == [
        {
            "level": "go",
            "since": "2026-09-26T08:00:00+02:00",
            "until": "2026-09-26T12:00:00+02:00",
            "hours": 4,
        }
    ]
    assert giorno["cloud_total_pct"] == pytest.approx(63.6)
    assert giorno["sky_word"] == "broken"
    # 4 ore limpide su 11, con l'aerosol a 0,12: 100 x 4/11 x e^(-2 x 0,02)
    assert giorno["transparency"] == 35
    assert giorno["verdict"] == "go"
    buone = [o["at"][11:13] for o in giorno["hours"] if o["clear"]]
    assert buone == ["08", "09", "10", "11"]


def test_two_clear_stretches_are_two_spans(db):  # noqa: F811
    giorno = giro(db, cloud_total_pct=lambda i: 60.0 if 10 <= ora_di(i) < 17 else 0.0)[GIORNO]
    assert [(s["since"][11:13], s["until"][11:13], s["hours"]) for s in giorno["good_spans"]] == [
        ("08", "10", 2), ("17", "19", 2),
    ]  # fmt: skip
    assert giorno["good_hours"] == 4


def test_a_good_hour_is_the_word_good_of_the_night(db):  # noqa: F811
    """Buona da 70 di Trasparenza, come il verdetto della notte: col 27% di nuvole e l'aerosol a
    0,12 fa 70,1; col 28% 69,2."""
    assert giro(db, cloud_total_pct=27.0)[GIORNO]["good_hours"] == 11
    dopo = giro(db, cloud_total_pct=28.0)[GIORNO]
    assert (dopo["good_hours"], dopo["good_spans"], dopo["verdict"]) == (0, [], "marginal")


def test_an_hour_without_clouds_leaves_the_day_without_a_verdict(db):  # noqa: F811
    giorno = giro(db, cloud_total_pct=lambda i: None if ora_di(i) == 15 else 0.0)[GIORNO]
    for campo in ("verdict", "transparency", "good_hours", "cloud_total_pct", "sky_word"):
        assert giorno[campo] is None, campo
    assert giorno["good_spans"] == []
    # di notte invece non conta
    notte = giro(db, cloud_total_pct=lambda i: None if ora_di(i) == 3 else 0.0)[GIORNO]
    assert notte["verdict"] == "go"


def test_the_measures_of_a_day_leave_out_the_dew_and_the_moon(db):  # noqa: F811
    """La temperatura e' la massima, con la sua ora: di giorno non c'e' rugiada da aspettare."""
    giorno = giro(db, temperature_c=lambda i: 20.0 if ora_di(i) == 14 else 10.0)[GIORNO]
    codici = {m["code"] for m in giorno["measures"]}
    assert not codici & {"condensation", "moon", "dew_point"}
    assert [m["code"] for m in giorno["measures"]][:2] == ["cloud", "cloud_low"]
    calda = misura(giorno, "temperature")
    assert (calda["value"], calda["peak_at"][11:13]) == (20.0, "14")
    assert calda["axis_max"] == 20.0


def test_the_wind_of_the_night_says_nothing_of_the_day(db):  # noqa: F811
    giorno = giro(db, wind_kmh=lambda i: 40.0 if ora_di(i) < 7 or ora_di(i) == 13 else 5.0)[GIORNO]
    vento = misura(giorno, "wind")
    assert vento["level"] == "nogo"
    assert [(s["since"][11:13], s["until"][11:13]) for s in vento["spans"]] == [("13", "14")]
    assert giorno["good_hours"] == 10  # il vento da 29 km/h azzera la sua ora, come di notte


def test_the_best_seeing_is_looked_for_among_the_good_hours(db):  # noqa: F811
    """Alle 16 l'aria e' piu' ferma, ma coperta: vince la prima delle 09 e delle 10, pari."""
    con_la_chiave(db)
    numeri = seeing()
    valori = {9: 1.4, 10: 1.4, 16: 0.7, 3: 0.5}
    ore = [(int(t[11:13]) + 2) % 24 for t in numeri["data_1h"]["time"]]
    numeri["data_1h"]["seeing_arcsec"] = [valori.get(h, 2.6) for h in ore]
    nuvole = risposta(cloud_total_pct=lambda i: 100.0 if ora_di(i) >= 14 else 0.0)
    fetch = servizi(**{"/v1/forecast": nuvole, "packages/seeing-1h": numeri})
    rounds.refresh(db, SITO, fetch=fetch, now=ADESSO)
    giorno = giorni(db)[GIORNO]
    assert giorno["seeing_best"] == {
        "since": "2026-09-26T09:00:00+02:00", "until": "2026-09-26T10:00:00+02:00", "arcsec": 1.4
    }  # fmt: skip
    assert misura(giorno, "seeing")["level"] == "marginal"  # 2,6": le soglie della notte
    # tolta la chiave, il seeing se ne va anche dai giorni
    meteoblue.forget(db, now=ADESSO)
    from astrolog.weather import view

    view.rebuild(db, SITO)
    senza = giorni(db)[GIORNO]
    assert senza["seeing_best"] is None
    assert misura(senza, "seeing")["known_hours"] == 0


def test_the_models_are_counted_day_by_day(db):  # noqa: F811
    diversi = {"ecmwf_ifs025": {"cloud_total_pct": 40.0}, "gfs_seamless": {"cloud_total_pct": None}}
    giorno = giro(db, per_modello=diversi)[GIORNO]
    assert giorno["agreement"] == {"go": 2, "marginal": 1, "nogo": 0, "unknown": 1, "total": 4}


def test_the_bands_and_the_sun_s_curve_cover_the_drawn_hours(db):  # noqa: F811
    giorno = giro(db)[GIORNO]
    fasce = giorno["sky_bands"]
    assert [f["kind"] for f in fasce] == [
        "astronomical", "nautical", "civil", "day", "civil", "nautical",
    ]  # fmt: skip
    assert [f["judged"] for f in fasce] == [False, False, False, True, False, False]
    assert (fasce[0]["starts_at"], fasce[-1]["ends_at"]) == (
        "2026-09-26T06:00:00+02:00", "2026-09-26T20:00:00+02:00",
    )  # fmt: skip
    curva = giorno["sun_track"]
    assert (curva[0]["at"], curva[-1]["at"]) == ("2026-09-26T06:00+02:00", "2026-09-26T20:00+02:00")
    assert len(curva) == 14 * 4 + 1
    # al passaggio al meridiano 90 - 45,55 + declinazione (-1,2)
    assert max(p["altitude_deg"] for p in curva) == pytest.approx(43.2, abs=0.2)


def test_where_the_sun_does_not_set_the_day_ends_at_midnight(db):  # noqa: F811
    nord = replace(SITO, latitude=71.2, longitude=25.8, timezone="Europe/Oslo")
    adesso = datetime(2026, 6, 20, 15, tzinfo=UTC)
    giorno = giro(db, nord, adesso, "2026-06-19T00:00")["2026-06-21"]
    assert (giorno["sunrise"], giorno["sunset"], giorno["sun_up_s"]) == (None, None, 86400)
    assert giorno["window_hours"] == 24
    assert giorno["over_at"].startswith("2026-06-21T22:00")


def test_a_sun_that_sets_after_midnight_leaves_two_spans(db):  # noqa: F811
    """A Nome il Sole tramonta all'01:47 e risorge alle 04:19 dello stesso giorno: le ore in mezzo
    non sono buone, ne' ventose."""
    nome = replace(SITO, latitude=64.5, longitude=-165.4, timezone="America/Nome")
    adesso = datetime(2027, 6, 20, 15, tzinfo=UTC)
    giorno = giro(db, nome, adesso, "2027-06-19T00:00", wind_kmh=25.0)["2027-06-21"]
    attesi = [("21T00", "21T01", 1), ("21T05", "22T00", 19)]
    for tratti in (giorno["good_spans"], misura(giorno, "wind")["spans"]):
        assert [(s["since"][8:13], s["until"][8:13], s["hours"]) for s in tratti] == attesi
    assert giorno["good_hours"] == 20


def test_where_the_sun_does_not_rise_no_hour_is_judged(db):  # noqa: F811
    nord = replace(SITO, latitude=78.2, longitude=15.6, timezone="Arctic/Longyearbyen")
    adesso = datetime(2026, 12, 20, 9, tzinfo=UTC)
    giorno = giro(db, nord, adesso, "2026-12-19T00:00")["2026-12-21"]
    assert (giorno["sunrise"], giorno["sun_up_s"], giorno["window_hours"]) == (None, 0, 0)
    assert (giorno["verdict"], giorno["good_hours"]) == (None, None)
    assert (giorno["shown_from"], giorno["sky_bands"], giorno["sun_track"]) == (None, [], [])


def test_a_day_without_a_whole_hour_keeps_the_hours_the_sun_touches():
    fasce = ((10, Sky.CIVIL, 1.0), (11, Sky.CIVIL, 0.8), (12, Sky.DAY, 0.4), (13, Sky.CIVIL, 1.0))
    ore = [
        Hour(at=f"2026-01-15T{h:02}:00:00+01:00", sky=s, values={}, down=giu) for h, s, giu in fasce
    ]
    assert [h.at[11:13] for h in day_view.window(ore)] == ["11", "12"]
    assert day_view.window([]) == []


def test_a_new_forecast_replaces_the_days_and_leaves_other_sites(db):  # noqa: F811
    db.execute(
        "INSERT INTO sites(id, name, latitude, longitude, timezone, created_at)"
        " VALUES(2, 'Altrove', 40.0, 10.0, 'Europe/Rome', '2026-09-01T00:00:00Z')"
    )
    giro(db, replace(SITO, id=2))
    giro(db)
    dopo = giro(db, adesso=ADESSO + timedelta(days=1), inizio="2026-09-25T00:00")
    assert list(dopo)[0] == GIORNO
    assert list(giorni(db, site_id=2))[0] == "2026-09-25"


def test_seven_days_are_whole_from_tomorrow_even_far_west(db):  # noqa: F811
    """Alle 19 di Los Angeles e' gia' domani in UTC: il settimo giorno da domani c'e' tutto, con le
    ore che si chiedono (`FORECAST_DAYS`)."""
    ovest = replace(SITO, latitude=34.0, longitude=-118.2, timezone="America/Los_Angeles")
    sera = datetime(2026, 9, 25, 2, tzinfo=UTC)  # il 24 sera a Los Angeles
    chiesti = forecast.openmeteo.PAST_DAYS + forecast.openmeteo.FORECAST_DAYS
    fetch = Finto(risposta(inizio="2026-09-24T00:00", ore=chiesti * 24))
    assert forecast.refresh(db, ovest, fetch=fetch, now=sera) == "ok"
    scritti = {r[0] for r in db.execute("SELECT night_date FROM weather_nights WHERE kind = 'day'")}
    assert {f"2026-09-{d}" for d in range(24, 31)} | {"2026-10-01"} <= scritti


def letti(conn, monkeypatch, adesso, modello="best_match"):
    monkeypatch.setattr(weather_api, "now_iso", lambda: adesso)
    return weather_api._days(conn, SITO, modello)


def test_today_stays_first_until_its_sunset_then_tomorrow(db, monkeypatch):  # noqa: F811
    """Chi apre alle 15 vede il pomeriggio che resta; dopo il tramonto delle 19:05 il primo e'
    domani, anche prima di mezzanotte. Sette giorni in tutti e due i casi."""
    giro(db)
    di_giorno = letti(db, monkeypatch, "2026-09-25T13:00:00.000Z")
    assert [(g.day, g.relative) for g in di_giorno[:3]] == [
        ("2026-09-25", "today"), ("2026-09-26", "tomorrow"), ("2026-09-27", None),
    ]  # fmt: skip
    di_sera = letti(db, monkeypatch, "2026-09-25T17:30:00.000Z")
    assert [(g.day, g.relative) for g in di_sera[:2]] == [
        ("2026-09-26", "tomorrow"), ("2026-09-27", None),
    ]  # fmt: skip
    assert (len(di_giorno), len(di_sera)) == (7, 7)
    # a mezzanotte passata "domani" e' gia' oggi
    assert letti(db, monkeypatch, "2026-09-25T22:30:00.000Z")[0].relative == "today"


def test_three_days_are_full_and_the_following_are_a_trend(db, monkeypatch):  # noqa: F811
    con_la_chiave(db)
    rounds.refresh(db, SITO, fetch=servizi(**{"/v1/forecast": risposta()}), now=ADESSO)
    detti = letti(db, monkeypatch, "2026-09-25T13:00:00.000Z")
    assert [g.trend for g in detti] == [False] * 3 + [True] * 4
    pieno, tendenza = detti[2], detti[3]
    assert (len(pieno.hours), pieno.good_hours, len(pieno.good_spans)) == (24, 11, 1)
    assert pieno.seeing_best is not None and pieno.measures
    assert (tendenza.hours, tendenza.measures, tendenza.good_spans) == ([], [], [])
    assert (tendenza.good_hours, tendenza.seeing_best) == (None, None)
    # della tendenza restano il verdetto, le nuvole, il Sole e l'accordo
    assert (tendenza.verdict, tendenza.sky_word) == ("go", "clear")
    assert tendenza.sun_up_s > 11 * 3600 and tendenza.agreement.go == 4


def test_each_model_has_its_days(db, monkeypatch):  # noqa: F811
    giro(db, per_modello={"icon_seamless": {"cloud_total_pct": 100.0}})
    adesso = "2026-09-25T13:00:00.000Z"
    assert letti(db, monkeypatch, adesso)[0].verdict == "go"
    assert letti(db, monkeypatch, adesso, "icon_seamless")[0].verdict == "nogo"


def test_the_route_says_the_days_and_what_the_page_opens_on(client_vuoto, db_path):
    assert client_vuoto.get("/api/v1/weather").json()["opens"] == "deep_sky"
    c = connect(db_path)
    c.execute(
        "INSERT INTO sites(id, name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES(1, 'Casa', 45.55, 11.55, 'Europe/Rome', 1, '2026-09-01T00:00:00Z')"
    )
    adesso = datetime.now(UTC)
    inizio = (adesso - timedelta(days=2)).strftime("%Y-%m-%dT00:00")
    giro(c, adesso=adesso, inizio=inizio)
    c.close()
    cambiata = {"values": {"weather_opens": "sun"}}
    assert client_vuoto.patch("/api/v1/settings", json=cambiata).status_code == 200
    sbagliata = {"values": {"weather_opens": "moon"}}
    assert client_vuoto.patch("/api/v1/settings", json=sbagliata).status_code == 422
    detto = client_vuoto.get("/api/v1/weather").json()
    assert detto["opens"] == "sun"
    assert detto["days"][0]["relative"] in ("today", "tomorrow")


def test_the_day_the_clocks_change_has_its_true_hours():
    inizio, ore = day_window("2026-10-25", "Europe/Rome")
    assert (inizio.isoformat(), ore) == ("2026-10-25T00:00:00+02:00", 25)
    assert day_window("2027-03-28", "Europe/Rome")[1] == 23
