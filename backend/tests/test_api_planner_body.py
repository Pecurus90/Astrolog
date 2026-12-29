"""Il Sistema solare del Planner, la rotta (sistema-solare.md): un corpo a un istante dal sito di
casa. Le effemeridi si provano contro Horizons in `test_ephemeris_globe.py`."""

import datetime as dt
import json
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.db import config
from astrolog.db.connect import connect

pytestmark = pytest.mark.usefixtures("offline")
CORPO = "/api/v1/planner/bodies/{}"
# Giove verso l'opposizione dell'11/2/2027: alto tutta la notte da 45 gradi nord.
SERA = "2027-02-11T20:00:00+01:00"
ROMA = ZoneInfo("Europe/Rome")


def _sito(conn, **campi):
    valori = {"latitude": 45.0, "longitude": 11.0, "timezone": "Europe/Rome", **campi}
    conn.execute(
        "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', :latitude, :longitude, :timezone, 1, 'now')",
        valori,
    )
    conn.commit()


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    yield c
    c.close()


@pytest.fixture
def client(conn, db_path):
    with TestClient(create_app(db_path), base_url="http://localhost") as c:
        yield c


def _chiedi(client, corpo, at=SERA):
    r = client.get(CORPO.format(corpo), params={"at": at})
    assert r.status_code == 200, r.text
    return r.json()


def _ora(testo):
    return dt.datetime.fromisoformat(testo)


def _previsione(conn, notte, seeing):
    """Una notte di seeing ora per ora, da mezzogiorno; `seeing(ora)` in secondi d'arco o None."""
    inizio = dt.datetime.combine(dt.date.fromisoformat(notte), dt.time(12), ROMA)
    ore = [inizio + dt.timedelta(hours=i) for i in range(24)]
    conn.execute(
        "INSERT INTO weather_view VALUES (1, ?, ?, 'now', ?, '{}')",
        (
            notte,
            config.read(conn).weather_model,
            json.dumps([{"at": t.isoformat(), "seeing_arcsec": seeing(t)} for t in ore]),
        ),
    )
    conn.commit()


def test_without_a_site_the_page_knows_why(client):
    r = _chiedi(client, "jupiter")
    assert r["state"] == "no_site"
    assert r["here"] is None and r["face"] is None and r["bodies"] == []


def test_a_site_without_a_zone_has_no_night(conn, client):
    _sito(conn, timezone=None)
    r = _chiedi(client, "jupiter")
    assert (r["state"], r["site"], r["timezone"]) == ("no_site", "Casa", None)


def test_an_unknown_body_and_an_instant_without_offset_are_refused(client):
    assert client.get(CORPO.format("pluto")).status_code == 422
    assert client.get(CORPO.format("mars"), params={"at": "2027-02-11T20:00"}).status_code == 422
    r = client.get(CORPO.format("mars"), params={"at": "2150-01-01T00:00:00Z"})
    assert (r.status_code, r.json()["detail"]["code"]) == (422, "out_of_ephemeris")


def test_jupiter_at_opposition_is_best_at_its_transit(conn, client):
    """Senza previsione vince il punto piu' alto: declinazione +15,2 (Horizons), quindi 60,2."""
    _sito(conn)
    r = _chiedi(client, "jupiter")
    qui = r["here"]
    meglio = qui["best"]
    assert r["state"] == "ready"
    assert _ora(meglio["moment"]["at"]).hour in (0, 23)
    assert meglio["moment"]["altitude_deg"] == pytest.approx(60.2, abs=0.1)
    assert meglio["moment"]["seeing"] is None
    assert qui["seeing_state"] == "no_key"
    assert meglio["moment"]["altitude_deg"] == pytest.approx(
        max(p["altitude_deg"] for p in qui["curve"]), abs=0.2
    )
    # la finestra comincia all'istante chiesto o quando passa i 30 gradi, e finisce quando scende
    inizio, fine = _ora(meglio["starts_at"]), _ora(meglio["ends_at"])
    assert _ora(SERA) <= inizio < _ora(meglio["moment"]["at"]) < fine
    assert meglio["minutes"] == round((fine - inizio).total_seconds() / 60)
    assert r["season"]["kind"] == "opposition"


def test_the_seeing_chooses_the_hour_and_worsens_with_the_air_mass(conn, client):
    _sito(conn)
    config.write(conn, "meteoblue_key", "una-chiave")
    _previsione(conn, "2027-02-11", lambda t: 1.0 if t.hour == 3 else 3.0)
    _previsione(conn, "2027-02-12", lambda _t: 3.0)
    qui = _chiedi(client, "jupiter")["here"]
    meglio = qui["best"]["moment"]
    assert qui["seeing_state"] == "known"
    assert dt.time(2, 30) <= _ora(meglio["at"]).time() <= dt.time(3, 30)
    assert meglio["altitude_deg"] < 50
    # 1 secondo allo zenit, peggiorato di X^0,6 a quell'altezza
    assert 1.0 < meglio["seeing"]["arcsec"] < 1.5
    assert meglio["seeing"]["level"] == "go"


def test_half_a_forecast_does_not_choose_the_hour(conn, client):
    """Un'ora sola prevista, la peggiore: vince lo stesso il punto piu' alto."""
    _sito(conn)
    config.write(conn, "meteoblue_key", "una-chiave")
    _previsione(conn, "2027-02-11", lambda t: 1.0 if t.hour == 21 else None)
    qui = _chiedi(client, "jupiter")["here"]
    assert _ora(qui["best"]["moment"]["at"]).hour in (0, 23)
    assert qui["seeing_state"] == "no_forecast"


def test_a_forecast_on_the_highest_point_alone_did_not_choose_it(conn, client):
    """Previste le 23, le 0 e le 3, la migliore: vince il piu' alto, e lo stato non dice seeing."""
    _sito(conn)
    config.write(conn, "meteoblue_key", "una-chiave")
    _previsione(conn, "2027-02-11", lambda t: {23: 3.0, 0: 3.0, 3: 1.0}.get(t.hour))
    qui = _chiedi(client, "jupiter")["here"]
    assert _ora(qui["best"]["moment"]["at"]).hour in (0, 23)
    assert qui["best"]["moment"]["seeing"]["arcsec"] > 3
    assert qui["seeing_state"] == "no_forecast"


def test_a_night_body_waits_for_the_sun_to_set_and_venus_does_not(conn, client):
    """Venere il 3/1/2027 e' a 47 gradi dal Sole, di mattina: si riprende anche a Sole alto."""
    _sito(conn)
    giove = _chiedi(client, "jupiter", "2027-02-11T12:30:00+01:00")["here"]
    assert not any(p["usable"] for p in giove["curve"] if 9 <= _ora(p["at"]).hour < 17)
    config.write(conn, "planner_solar_alt_deg", 20)  # a 45 gradi nord Venere culmina a 28
    conn.commit()
    venere = _chiedi(client, "venus", "2027-01-03T06:00:00+01:00")
    assert venere["here"]["daylight"] is False
    ore = {_ora(p["at"]).hour for p in venere["here"]["curve"] if p["usable"]}
    assert {8, 9, 10} & ore
    assert venere["face"]["elongation_deg"] == pytest.approx(-47, abs=0.5)
    # la sua giornata va da mezzanotte a mezzanotte
    assert _ora(venere["here"]["curve"][0]["at"]).time() == dt.time(0)


def test_five_days_ahead_the_first_only_with_what_is_left(conn, client):
    _sito(conn)
    giorni = _chiedi(client, "sun", "2027-02-11T18:30:00+01:00")["here"]["days"]
    assert [g["date"] for g in giorni] == [f"2027-02-{d}" for d in range(11, 16)]
    # a Sole tramontato oggi non resta niente; domani culmina verso le 12:30, a 31 gradi
    assert giorni[0]["best"] is None
    assert _ora(giorni[1]["best"]["at"]).hour == 12
    notti = _chiedi(client, "jupiter", "2027-02-12T03:00:00+01:00")["here"]["days"]
    assert notti[0]["date"] == "2027-02-11"
    assert _ora(notti[0]["best"]["at"]) == _ora("2027-02-12T03:00:00+01:00")


def test_the_lowest_altitude_is_the_settings_one(conn, client):
    _sito(conn)
    config.write(conn, "planner_solar_alt_deg", 70)
    conn.commit()
    r = _chiedi(client, "jupiter")
    assert r["here"]["best"] is None
    assert r["here"]["seeing_state"] == "not_visible"
    assert all(g["best"] is None for g in r["here"]["days"])
    assert r["min_altitude_deg"] == 70


def test_the_site_edges_cut_the_window(conn, client):
    """Un muro alto 50 gradi a est e un tetto a 60: si riprende solo fra i due."""
    _sito(conn)
    muro = [[0, 0], [90, 50], [179, 50], [180, 0], [360, 0]]
    tetto = [[0, 60], [360, 60]]
    conn.execute(
        "UPDATE sites SET horizon_window_json = ?",
        (json.dumps({"floor": muro, "ceiling": tetto}),),
    )
    conn.commit()
    usabili = [p for p in _chiedi(client, "jupiter")["here"]["curve"] if p["usable"]]
    assert usabili
    assert all(30 <= p["floor_deg"] <= p["altitude_deg"] <= 60 for p in usabili)
    assert any(p["floor_deg"] > 45 for p in _chiedi(client, "jupiter")["here"]["curve"])


def test_the_face_of_the_moon_and_of_jupiter(conn, client):
    _sito(conn)
    luna = _chiedi(client, "moon")["face"]
    # primo quarto il 14/2/2027: tre giorni prima il Sole sorge a est del centro
    assert 0 < luna["lit_pct"] < 50
    assert 300 < luna["colongitude_deg"] < 360
    assert luna["distance_km"] == pytest.approx(luna["distance_au"] * 149597870.7)
    assert luna["second_system_deg"] is None and luna["red_spot_deg"] is None
    giove = _chiedi(client, "jupiter")["face"]
    # 91 gradi al 1/6/2026, 1,75 al mese: otto mesi e un terzo dopo
    assert giove["red_spot_deg"] == pytest.approx(91 + 1.75 * 8.38, abs=0.1)
    assert giove["flattening"] == pytest.approx(0.0649, abs=1e-4)
    assert giove["colongitude_deg"] is None


def test_the_red_spot_passes_when_the_disc_says_so(conn, client):
    _sito(conn)
    passaggi = _chiedi(client, "jupiter")["here"]["red_spot"]
    assert 2 <= len(passaggi) <= 3
    for p in passaggi:
        faccia = _chiedi(client, "jupiter", p["at"])["face"]
        scarto = (faccia["second_system_deg"] - faccia["red_spot_deg"] + 180) % 360 - 180
        assert abs(scarto) < 0.7  # l'ora e' al minuto: 0,6 gradi
    alti = [p for p in passaggi if p["usable"]]
    assert alti and all(p["altitude_deg"] >= 30 for p in alti)
    assert _chiedi(client, "mars")["here"]["red_spot"] == []


def test_the_night_the_clock_changes_counts_its_true_minutes(conn, client):
    """25 ottobre 2026, l'ora si ripete: la finestra dura quanto dicono i suoi due orari."""
    _sito(conn)
    meglio = _chiedi(client, "moon", "2026-10-24T20:00:00+02:00")["here"]["best"]
    inizio, fine = _ora(meglio["starts_at"]), _ora(meglio["ends_at"])
    assert inizio.utcoffset() != fine.utcoffset()
    assert meglio["minutes"] == pytest.approx((fine - inizio).total_seconds() / 60, abs=1)


def test_low_bodies_ask_for_the_corrector_the_sun_never(conn, client):
    _sito(conn)
    bassa = _chiedi(client, "jupiter", "2027-02-11T19:00:00+01:00")["here"]
    assert 0 < bassa["altitude_deg"] < 35 and bassa["corrector"] is True
    assert _chiedi(client, "jupiter", "2027-02-12T00:30:00+01:00")["here"]["corrector"] is False
    sole = _chiedi(client, "sun", "2027-02-11T10:00:00+01:00")["here"]
    assert 0 < sole["altitude_deg"] < 35
    assert sole["corrector"] is False and sole["daylight"] is True


def test_every_body_can_be_chosen_with_its_altitude(conn, client):
    _sito(conn)
    r = _chiedi(client, "jupiter")
    assert len(r["bodies"]) == 9
    altezze = {b["key"]: b for b in r["bodies"]}
    assert altezze["jupiter"]["altitude_deg"] == pytest.approx(r["here"]["altitude_deg"])
    assert altezze["sun"]["usable"] is False


def test_without_an_instant_it_is_now(conn, client):
    _sito(conn)
    r = client.get(CORPO.format("moon")).json()
    assert abs(_ora(r["at"]) - dt.datetime.now(dt.UTC)) < dt.timedelta(minutes=5)


@pytest.mark.parametrize(
    ("corpo", "at", "meglio"),
    [
        # di ottobre la notte dura un'ora in piu': domani alla stessa ora sono 25 ore
        ("moon", "2026-10-24T22:30:00+02:00", "2026-10-24T23:55+02:00"),
        # di marzo una in meno: alle 13:20 di domani sono passate 23 ore e 50
        ("sun", "2027-03-27T12:30:00+01:00", "2027-03-28T13:20+02:00"),
    ],
)
def test_the_next_24_hours_are_24_when_the_clock_changes(conn, client, corpo, at, meglio):
    _sito(conn)
    assert _chiedi(client, corpo, at)["here"]["best"]["moment"]["at"] == meglio


def test_an_instant_at_the_edge_of_the_calendar_is_refused_not_an_error(client):
    r = client.get(CORPO.format("mars"), params={"at": "0001-01-02T00:00:00Z"})
    assert (r.status_code, r.json()["detail"]["code"]) == (422, "out_of_ephemeris")


@pytest.mark.parametrize("giorno", ["ieri", "20261001", "2026-W40-4"])
def test_a_day_of_the_red_spot_must_be_a_day(conn, giorno):
    config.write(conn, "planner_spot_on", "2026-10-01")
    with pytest.raises(ValueError):
        config.write(conn, "planner_spot_on", giorno)
