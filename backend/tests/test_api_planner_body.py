"""Il Sistema solare del Planner, la rotta (sistema-solare.md): un corpo a un istante dal sito di
casa. Le effemeridi si provano contro Horizons in `test_ephemeris_globe.py`."""

import datetime as dt
import json
from zoneinfo import ZoneInfo

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from astrolog.api import planner_body
from astrolog.api.app import create_app
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.ephemeris import RISESET_DEG, bodies, globe
from astrolog.spine import body_sky
from astrolog.spine.planner_setups import SeeingState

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


def _chiedi(conn, corpo, at=SERA):
    """La rotta chiamata direttamente, come la vede la pagina: i mutanti della CI la seguono."""
    return planner_body.planner_body(corpo, _ora(at), conn).model_dump(mode="json")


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


def test_without_a_site_the_page_knows_why(conn):
    r = _chiedi(conn, "jupiter")
    assert r["state"] == "no_site"
    assert r["here"] is None and r["face"] is None and r["bodies"] == []


def test_a_site_without_a_zone_has_no_night(conn):
    _sito(conn, timezone=None)
    r = _chiedi(conn, "jupiter")
    assert (r["state"], r["site"], r["timezone"]) == ("no_site", "Casa", None)


def test_an_unknown_body_and_an_instant_without_offset_are_refused(client):
    assert client.get(CORPO.format("pluto")).status_code == 422
    assert client.get(CORPO.format("mars"), params={"at": "2027-02-11T20:00"}).status_code == 422
    r = client.get(CORPO.format("mars"), params={"at": "2150-01-01T00:00:00Z"})
    assert (r.status_code, r.json()["detail"]["code"]) == (422, "out_of_ephemeris")


def test_jupiter_at_opposition_is_best_at_its_transit(conn):
    """Senza previsione vince il punto piu' alto: declinazione +15,2 (Horizons), quindi 60,2."""
    _sito(conn)
    r = _chiedi(conn, "jupiter")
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


def test_the_seeing_chooses_the_hour_and_worsens_with_the_air_mass(conn):
    _sito(conn)
    config.write(conn, "meteoblue_key", "una-chiave")
    _previsione(conn, "2027-02-11", lambda t: 1.0 if t.hour == 3 else 3.0)
    _previsione(conn, "2027-02-12", lambda _t: 3.0)
    qui = _chiedi(conn, "jupiter")["here"]
    meglio = qui["best"]["moment"]
    assert qui["seeing_state"] == "known"
    assert dt.time(2, 30) <= _ora(meglio["at"]).time() <= dt.time(3, 30)
    assert meglio["altitude_deg"] < 50
    # 1 secondo allo zenit, peggiorato di X^0,6 a quell'altezza
    assert 1.0 < meglio["seeing"]["arcsec"] < 1.5
    assert meglio["seeing"]["level"] == "go"


def test_half_a_forecast_does_not_choose_the_hour(conn):
    """Un'ora sola prevista, la peggiore: vince lo stesso il punto piu' alto."""
    _sito(conn)
    config.write(conn, "meteoblue_key", "una-chiave")
    _previsione(conn, "2027-02-11", lambda t: 1.0 if t.hour == 21 else None)
    qui = _chiedi(conn, "jupiter")["here"]
    assert _ora(qui["best"]["moment"]["at"]).hour in (0, 23)
    assert qui["seeing_state"] == "no_forecast"


def test_a_forecast_on_the_highest_point_alone_did_not_choose_it(conn):
    """Previste le 23, le 0 e le 3, la migliore: vince il piu' alto, e lo stato non dice seeing."""
    _sito(conn)
    config.write(conn, "meteoblue_key", "una-chiave")
    _previsione(conn, "2027-02-11", lambda t: {23: 3.0, 0: 3.0, 3: 1.0}.get(t.hour))
    qui = _chiedi(conn, "jupiter")["here"]
    assert _ora(qui["best"]["moment"]["at"]).hour in (0, 23)
    assert qui["best"]["moment"]["seeing"]["arcsec"] > 3
    assert qui["seeing_state"] == "no_forecast"


def test_a_night_body_waits_for_the_sun_to_set_and_venus_does_not(conn):
    """Venere il 3/1/2027 e' a 47 gradi dal Sole, di mattina: si riprende anche a Sole alto."""
    _sito(conn)
    giove = _chiedi(conn, "jupiter", "2027-02-11T12:30:00+01:00")["here"]
    assert not any(p["usable"] for p in giove["curve"] if 9 <= _ora(p["at"]).hour < 17)
    config.write(conn, "planner_solar_alt_deg", 20)  # a 45 gradi nord Venere culmina a 28
    conn.commit()
    venere = _chiedi(conn, "venus", "2027-01-03T06:00:00+01:00")
    assert venere["here"]["daylight"] is False
    ore = {_ora(p["at"]).hour for p in venere["here"]["curve"] if p["usable"]}
    assert {8, 9, 10} & ore
    assert venere["face"]["elongation_deg"] == pytest.approx(-47, abs=0.5)
    # la sua giornata va da mezzanotte a mezzanotte
    assert _ora(venere["here"]["curve"][0]["at"]).time() == dt.time(0)


def test_five_days_ahead_the_first_only_with_what_is_left(conn):
    _sito(conn)
    giorni = _chiedi(conn, "sun", "2027-02-11T18:30:00+01:00")["here"]["days"]
    assert [g["date"] for g in giorni] == [f"2027-02-{d}" for d in range(11, 16)]
    # a Sole tramontato oggi non resta niente; domani culmina verso le 12:30, a 31 gradi
    assert giorni[0]["best"] is None
    assert _ora(giorni[1]["best"]["at"]).hour == 12
    notti = _chiedi(conn, "jupiter", "2027-02-12T03:00:00+01:00")["here"]["days"]
    assert notti[0]["date"] == "2027-02-11"
    assert _ora(notti[0]["best"]["at"]) == _ora("2027-02-12T03:00:00+01:00")


def test_the_sun_too_low_has_its_highest_hour_all_the_same(conn):
    """A fine dicembre a 45 gradi nord culmina a 21,7: sotto soglia, ma si riprende lo stesso."""
    _sito(conn)
    qui = _chiedi(conn, "sun", "2026-12-29T08:00:00+01:00")["here"]
    meglio = qui["best"]
    assert meglio["low"] is True
    assert meglio["moment"] == qui["highest"]
    assert meglio["moment"]["altitude_deg"] == pytest.approx(21.7, abs=0.3)
    assert _ora(meglio["moment"]["at"]).hour == 12
    # la finestra e' quella in cui il sito lo vede, da adesso al tramonto
    assert _ora(meglio["starts_at"]).hour == 8
    assert _ora(meglio["ends_at"]).hour == 16
    assert all(_ora(g["best"]["at"]).hour == 12 for g in qui["days"])
    sera = _chiedi(conn, "sun", "2026-12-29T18:00:00+01:00")["here"]
    # tramontato, ma oggi e' sorto: la riga del giorno non dice "non sorge"
    assert sera["days"][0]["best"] is None
    piu_alto = sera["days"][0]["highest"]
    assert piu_alto["at"].startswith("2026-12-29T12:")
    assert piu_alto["at"].endswith("+01:00")
    assert piu_alto["altitude_deg"] == pytest.approx(21.7, abs=0.3)
    assert sera["days"][0]["highest"] == qui["days"][0]["highest"]
    assert _ora(sera["best"]["moment"]["at"]).day == 30


def test_a_sun_that_never_rises_has_no_hour_nor_height(conn):
    """La notte polare: a 80 gradi nord a fine dicembre non sorge mai."""
    _sito(conn, latitude=80.0)
    qui = _chiedi(conn, "sun", "2026-12-29T08:00:00+01:00")["here"]
    assert (qui["best"], qui["highest"]) == (None, None)
    assert [(g["best"], g["highest"]) for g in qui["days"]] == [(None, None)] * 5


def test_the_sun_high_enough_and_the_others_low_keep_the_usable_rule(conn):
    _sito(conn)
    assert _chiedi(conn, "sun", "2027-06-21T08:00:00+02:00")["here"]["best"]["low"] is False
    assert _chiedi(conn, "jupiter")["here"]["best"]["low"] is False
    config.write(conn, "planner_solar_alt_deg", 40)
    conn.commit()
    venere = _chiedi(conn, "venus", "2026-12-29T03:00:00+01:00")["here"]
    assert venere["best"] is None
    assert venere["highest"]["altitude_deg"] == pytest.approx(30.3, abs=0.5)


def test_the_lowest_altitude_is_the_settings_one(conn):
    _sito(conn)
    config.write(conn, "planner_solar_alt_deg", 70)
    conn.commit()
    r = _chiedi(conn, "jupiter")
    assert r["here"]["best"] is None
    assert r["here"]["seeing_state"] == "not_visible"
    assert all(g["best"] is None for g in r["here"]["days"])
    assert r["min_altitude_deg"] == 70


def test_the_site_edges_cut_the_window(conn):
    """Un muro alto 50 gradi a est e un tetto a 60: si riprende solo fra i due."""
    _sito(conn)
    muro = [[0, 0], [90, 50], [179, 50], [180, 0], [360, 0]]
    tetto = [[0, 60], [360, 60]]
    conn.execute(
        "UPDATE sites SET horizon_window_json = ?",
        (json.dumps({"floor": muro, "ceiling": tetto}),),
    )
    conn.commit()
    usabili = [p for p in _chiedi(conn, "jupiter")["here"]["curve"] if p["usable"]]
    assert usabili
    assert all(30 <= p["floor_deg"] <= p["altitude_deg"] <= 60 for p in usabili)
    assert any(p["floor_deg"] > 45 for p in _chiedi(conn, "jupiter")["here"]["curve"])


def test_the_face_of_the_moon_and_of_jupiter(conn):
    _sito(conn)
    luna = _chiedi(conn, "moon")["face"]
    # primo quarto il 14/2/2027: tre giorni prima il Sole sorge a est del centro
    assert 0 < luna["lit_pct"] < 50
    assert 300 < luna["colongitude_deg"] < 360
    assert luna["distance_km"] == pytest.approx(luna["distance_au"] * 149597870.7)
    assert luna["second_system_deg"] is None and luna["red_spot_deg"] is None
    giove = _chiedi(conn, "jupiter")["face"]
    # 91 gradi al 1/6/2026, 1,75 al mese: otto mesi e un terzo dopo
    assert giove["red_spot_deg"] == pytest.approx(91 + 1.75 * 8.38, abs=0.1)
    assert giove["flattening"] == pytest.approx(0.0649, abs=1e-4)
    assert giove["colongitude_deg"] is None


def test_the_face_is_the_one_of_the_site_in_percent(conn):
    _sito(conn)
    config.write(conn, "planner_spot_deg", 359)
    quando = _ora("2027-02-20T20:00:00+01:00")
    for corpo in ("moon", "jupiter"):
        faccia = _chiedi(conn, corpo, "2027-02-20T20:00:00+01:00")["face"]
        vera = globe.globes(corpo, [quando], (45.0, 11.0))[0]
        assert faccia["meridian_deg"] == pytest.approx(vera.meridian_deg, abs=1e-9)
        assert faccia["lit_pct"] == pytest.approx(vera.lit_fraction * 100)
        if corpo == "moon":  # quasi piena: il Sole e' gia' oltre i 90 gradi di colongitudine zero
            somma = faccia["colongitude_deg"] + faccia["sun_meridian_deg"]
            assert somma == pytest.approx(90) or somma == pytest.approx(450)
            assert 0 <= faccia["colongitude_deg"] < 360
        else:
            assert faccia["second_system_deg"] == pytest.approx(
                globe.jupiter_second_system([quando], (45.0, 11.0))[0], abs=1e-9
            )
            assert faccia["red_spot_deg"] == pytest.approx(359 + 1.75 * 8.68 - 360, abs=0.1)


def test_the_map_is_turned_to_what_is_in_the_middle_of_the_disc(conn):
    """La mappa conta verso est: l'ovest cambia segno; quella di Giove parte dalla Macchia."""
    _sito(conn)
    luna, marte = (_chiedi(conn, c)["face"] for c in ("moon", "mars"))
    assert (luna["map_east_deg"] - luna["meridian_deg"]) % 360 == pytest.approx(0, abs=1e-9)
    assert (marte["map_east_deg"] + marte["meridian_deg"]) % 360 == pytest.approx(0, abs=1e-9)
    passaggio = _chiedi(conn, "jupiter")["here"]["red_spot"][0]["at"]
    assert abs(_chiedi(conn, "jupiter", passaggio)["face"]["map_east_deg"]) < 0.7
    # un'ora prima la Macchia deve ancora arrivare: al centro c'e' cio' che le sta a est
    prima = (_ora(passaggio) - dt.timedelta(hours=1)).isoformat()
    assert _chiedi(conn, "jupiter", prima)["face"]["map_east_deg"] == pytest.approx(36, abs=1)


def test_the_colongitude_stays_within_a_turn_past_full_moon(conn):
    """Luna del 25/2/2027, calante: il Sole le sta sopra a ovest, 90 - 330 fa 120."""
    _sito(conn)
    faccia = _chiedi(conn, "moon", "2027-02-25T04:00:00+01:00")["face"]
    assert faccia["sun_meridian_deg"] > 270
    assert faccia["colongitude_deg"] == pytest.approx(450 - faccia["sun_meridian_deg"])


def _stagioni(conn, monkeypatch, corpo, adesso="2026-12-29T00:00:00+00:00"):
    monkeypatch.setattr(planner_body, "now_iso", lambda: adesso)
    return planner_body.planner_body_seasons(corpo, conn).model_dump(mode="json")


def test_the_season_tells_the_body_of_that_day_in_the_site_zone(conn, monkeypatch):
    _sito(conn, timezone="Asia/Kolkata")
    stagione = _stagioni(conn, monkeypatch, "venus")["seasons"][0]
    allora = _ora(stagione["at"])
    assert allora.utcoffset() == dt.timedelta(hours=5, minutes=30)
    assert stagione["elongation_deg"] == pytest.approx(-47, abs=0.1)


@pytest.mark.parametrize("corpo", ["mercury", "venus", "mars"])
def test_a_season_says_the_numbers_the_page_shows_after_the_click(conn, monkeypatch, corpo):
    """Stesso istante e stesso posto della pagina: nemmeno l'ultima cifra cambia."""
    _sito(conn)
    for s in _stagioni(conn, monkeypatch, corpo)["seasons"]:
        pagina = _chiedi(conn, corpo, s["top_at"])
        faccia, qui = pagina["face"], pagina["here"]
        assert s["top_altitude_deg"] == pytest.approx(qui["altitude_deg"], abs=1e-6)
        for campo in ("diameter_arcsec", "lit_pct", "elongation_deg"):
            assert s[campo] == pytest.approx(faccia[campo], abs=1e-6)


def test_a_season_is_low_or_high_from_the_site_and_in_its_hours(conn, monkeypatch):
    """Marte basso nel 2033 (17,2 gradi da 45 nord, Horizons) e alto nel 2037."""
    _sito(conn)
    r = _stagioni(conn, monkeypatch, "mars")
    assert r["min_altitude_deg"] == 30
    assert len(r["seasons"]) == 12
    per_anno = {_ora(s["at"]).year: s for s in r["seasons"]}
    assert per_anno[2033]["top_altitude_deg"] == pytest.approx(17.18, abs=0.01)
    assert [per_anno[a]["usable"] for a in (2033, 2035, 2037)] == [False, True, True]
    for s in r["seasons"][:5]:
        assert _ora(s["top_at"]).utcoffset() in (dt.timedelta(hours=1), dt.timedelta(hours=2))


def test_a_season_as_high_as_the_lowest_altitude_is_usable(conn, monkeypatch):
    _sito(conn)
    monkeypatch.setattr(bodies, "body_altitudes", lambda *_: [30.0, 29.99] * 6)
    assert [s["usable"] for s in _stagioni(conn, monkeypatch, "mars")["seasons"][:2]] == [
        True, False]  # fmt: skip


def test_the_sun_and_the_moon_have_no_season(conn, monkeypatch):
    _sito(conn)
    assert _stagioni(conn, monkeypatch, "moon")["seasons"] == []
    assert _stagioni(conn, monkeypatch, "sun")["seasons"] == []


@pytest.mark.parametrize("sito", [None, {"timezone": None}])
def test_without_a_site_or_its_zone_there_are_no_heights(conn, monkeypatch, sito):
    if sito:
        _sito(conn, **sito)
    with pytest.raises(HTTPException) as senza:
        _stagioni(conn, monkeypatch, "mars")
    assert (senza.value.status_code, senza.value.detail) == (409, {"code": "no_site"})


def test_the_seasons_have_their_address(client, conn):
    _sito(conn)
    r = client.get(CORPO.format("mars") + "/seasons")
    assert r.status_code == 200
    assert {s["kind"] for s in r.json()["seasons"]} == {"opposition"}


@pytest.mark.parametrize(
    ("altezza", "serve"), [(0, False), (0.5, True), (34.9, True), (35, False), (-1, False)]
)
def test_the_corrector_serves_from_the_horizon_to_its_altitude(conn, altezza, serve):
    cielo = body_sky.BodySky(altezza, 180, None, None, SeeingState.NOT_VISIBLE, [], [], [], [], [])
    qui = planner_body._here(cielo, "mars", config.read(conn), RISESET_DEG)
    assert qui.corrector is serve
    assert qui.daylight is False  # tramontato proprio adesso


def test_the_curve_carries_its_seeing(conn):
    _sito(conn)
    _previsione(conn, "2027-02-11", lambda _t: 2.0)
    curva = _chiedi(conn, "jupiter")["here"]["curve"]
    su = [p for p in curva if p["altitude_deg"] > 0]
    assert all(p["seeing_arcsec"] > 2 for p in su[1:-1])


@pytest.mark.parametrize(
    ("chiave", "valore", "detto"),
    [
        ("planner_nessuna", 1, "sconosciuta: planner_nessuna"),
        ("planner_adc_deg", "35", "planner_adc_deg vuole int, non '35'"),
        ("theme_mode", "viola", "theme_mode vuole uno di"),
        ("planner_spot_on", "20261001", "planner_spot_on vuole YYYY-MM-DD, non '20261001'"),
        ("planner_adc_deg", 91, "^planner_adc_deg$"),
        ("planner_adc_deg", -1, "^planner_adc_deg$"),
        ("planner_new_min", 45, "planner_new_min vuole un multiplo di 30, non 45"),
    ],
)
def test_a_refused_setting_says_which_and_why(conn, chiave, valore, detto):
    with pytest.raises((KeyError, ValueError), match=detto):
        config.write(conn, chiave, valore)


def test_a_setting_takes_the_ends_of_its_range_and_its_step(conn):
    for chiave, valore in (
        ("planner_adc_deg", 0),
        ("planner_adc_deg", 90),
        ("planner_new_min", 90),
    ):
        config.write(conn, chiave, valore)
        assert getattr(config.read(conn), chiave) == valore
    config.write(conn, "user_name", "Ada")
    config.write(conn, "user_name", None)
    assert config.read(conn).user_name is None


def test_the_red_spot_passes_when_the_disc_says_so(conn):
    _sito(conn)
    passaggi = _chiedi(conn, "jupiter")["here"]["red_spot"]
    assert 2 <= len(passaggi) <= 3
    for p in passaggi:
        faccia = _chiedi(conn, "jupiter", p["at"])["face"]
        scarto = (faccia["second_system_deg"] - faccia["red_spot_deg"] + 180) % 360 - 180
        assert abs(scarto) < 0.7  # l'ora e' al minuto: 0,6 gradi
    alti = [p for p in passaggi if p["usable"]]
    assert alti and all(p["altitude_deg"] >= 30 for p in alti)
    assert _chiedi(conn, "mars")["here"]["red_spot"] == []


def test_the_moons_do_in_the_picture_what_the_list_says(conn):
    """A ogni ora che la lista propone, il disegno mostra quella luna in quel posto."""
    _sito(conn)
    notte = _chiedi(conn, "jupiter")["here"]["moons"]
    assert [(m["moon"], m["kind"]) for m in notte] == [
        ("io", "front"), ("io", "shadow"), ("europa", "behind"), ("europa", "eclipsed"),
    ]  # fmt: skip
    for voce in notte:
        for quando in (voce["go_at"], voce["ends_at"]):
            lune = _chiedi(conn, "jupiter", quando)["face"]["moons"]
            assert len(lune) == 4
            (luna,) = (m for m in lune if m["moon"] == voce["moon"])
            if voce["kind"] == "shadow":
                assert luna["shadow"] is not None
            else:
                assert luna["doing"] == voce["kind"]
    lune = _chiedi(conn, "jupiter", notte[0]["go_at"])["face"]["moons"]
    (io,) = (m for m in lune if m["moon"] == "io")
    assert io["diameter_arcsec"] == pytest.approx(1.157, abs=0.01)
    assert max(map(abs, io["place"])) < 23
    marte = _chiedi(conn, "mars")
    assert (marte["face"]["moons"], marte["here"]["moons"]) == ([], [])


def test_the_night_the_clock_changes_counts_its_true_minutes(conn):
    """25 ottobre 2026, l'ora si ripete: la finestra dura quanto dicono i suoi due orari."""
    _sito(conn)
    meglio = _chiedi(conn, "moon", "2026-10-24T20:00:00+02:00")["here"]["best"]
    inizio, fine = _ora(meglio["starts_at"]), _ora(meglio["ends_at"])
    assert inizio.utcoffset() != fine.utcoffset()
    assert meglio["minutes"] == pytest.approx((fine - inizio).total_seconds() / 60, abs=1)


def test_low_bodies_ask_for_the_corrector_the_sun_never(conn):
    _sito(conn)
    bassa = _chiedi(conn, "jupiter", "2027-02-11T19:00:00+01:00")["here"]
    assert 0 < bassa["altitude_deg"] < 35 and bassa["corrector"] is True
    assert _chiedi(conn, "jupiter", "2027-02-12T00:30:00+01:00")["here"]["corrector"] is False
    sole = _chiedi(conn, "sun", "2027-02-11T10:00:00+01:00")["here"]
    assert 0 < sole["altitude_deg"] < 35
    assert sole["corrector"] is False and sole["daylight"] is True


def test_every_body_can_be_chosen_with_its_altitude(conn):
    _sito(conn)
    r = _chiedi(conn, "jupiter")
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
def test_the_next_24_hours_are_24_when_the_clock_changes(conn, corpo, at, meglio):
    _sito(conn)
    assert _chiedi(conn, corpo, at)["here"]["best"]["moment"]["at"] == meglio


@pytest.mark.parametrize("giorni", [2, -2])
def test_the_whole_answer_must_lie_in_the_ephemeris(giorni):
    """A due giorni dai suoi estremi l'istante c'e', ma non le notti che seguono o precedono."""
    primo, ultimo = bodies.covered()
    istante = (primo if giorni > 0 else ultimo) + dt.timedelta(days=giorni)
    assert bodies.covers(istante)
    with pytest.raises(HTTPException) as fuori:
        planner_body.asked_instant(istante)
    assert fuori.value.status_code == 422


def test_an_instant_at_the_edge_of_the_calendar_is_refused_not_an_error(client):
    r = client.get(CORPO.format("mars"), params={"at": "0001-01-02T00:00:00Z"})
    assert (r.status_code, r.json()["detail"]["code"]) == (422, "out_of_ephemeris")


@pytest.mark.parametrize("giorno", ["ieri", "20261001", "2026-W40-4"])
def test_a_day_of_the_red_spot_must_be_a_day(conn, giorno):
    config.write(conn, "planner_spot_on", "2026-10-01")
    with pytest.raises(ValueError):
        config.write(conn, "planner_spot_on", giorno)
