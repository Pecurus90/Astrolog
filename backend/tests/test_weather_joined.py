"""Cio' che le notti e i giorni del Sole hanno in comune una volta scritti: le ore con le fonti del
cielo unite, i segni di ogni ora, l'accordo dei modelli (docs/domini/meteo.md)."""

import json

from astrolog.ephemeris.sun import Sky
from astrolog.levels import MoonRule, Verdict
from astrolog.weather import dew, forecast, joined
from astrolog.weather.verdict import Hour
from test_weather_forecast import SITO, db  # noqa: F401 - `db` e' una fixture

PRIMA, DOPO = "2026-09-26T08:00:00+02:00", "2026-09-26T09:00:00+02:00"
RIGA = "INSERT INTO weather_nights VALUES(?, '2026-09-26', ?, ?, 't', ?, NULL)"


def scrivi(conn, kind, source, ore, site=1):
    conn.execute(RIGA, (site, kind, source, json.dumps(ore)))


def test_the_hours_join_every_source_of_their_kind_at_their_instant(db):  # noqa: F811
    modello = [
        {"at": PRIMA, "sky": "day", "dark": 0.0, "down": 0.25, "nautical": 0.5,
         "temperature_c": 12.0, "dew_point_c": 8.0, "cloud_total_pct": 0.0, "wind_kmh": 0.0},
        {"at": DOPO, "sky": "day", "temperature_c": 13.0},
    ]  # fmt: skip
    scrivi(db, "day", "open-meteo/best_match", modello)
    scrivi(db, "day", "open-meteo/sconosciuto", modello)
    scrivi(db, "forecast", "open-meteo/icon_seamless", modello)
    scrivi(db, "day", "cams", [{"at": PRIMA, "aerosol_optical_depth": 0.2, "dust_ugm3": None}])
    scrivi(db, "day", "meteoblue", [{"at": PRIMA, "seeing_arcsec": 1.4}])
    scrivi(db, "forecast", "cams", [{"at": DOPO, "aerosol_optical_depth": 0.9}])
    righe = joined.model_rows(db, 1, forecast.DAY)
    assert [joined.model_of(r) for r in righe] == ["best_match"]
    ((riga, ore),) = joined.hours_of(db, SITO, forecast.DAY, righe, {PRIMA: 62})
    assert riga["night_date"] == "2026-09-26"
    prima, dopo = ore
    assert (prima.at, prima.sky, prima.dark, prima.down, prima.nautical) == (
        PRIMA, "day", 0.0, 0.25, 0.5,
    )  # fmt: skip
    assert prima.values == {
        "temperature_c": 12.0,
        "dew_point_c": 8.0,
        "cloud_total_pct": 0.0,
        "wind_kmh": 0.0,
        "seeing_arcsec": 1.4,
        "aerosol_optical_depth": 0.2,
        "dust_ugm3": None,
        "moon_illumination_pct": 62,
        "dew_threshold_c": dew.threshold_c(8.0, 0.0, 0.0, SITO.elevation_m),
    }
    assert prima.values["dew_threshold_c"] is not None
    assert (dopo.dark, dopo.down, dopo.nautical) == (None, None, None)
    # l'aerosol delle 09 sta fra le notti: nei giorni non c'e'
    assert (dopo.values["aerosol_optical_depth"], dopo.values["moon_illumination_pct"]) == (
        None, None,
    )  # fmt: skip


def test_an_hour_carries_its_word_and_its_marks():
    valori = {
        "cloud_total_pct": 20.04,
        "temperature_c": 12.0,
        "dew_point_c": 8.0,
        "dew_threshold_c": 4.96,
        "wind_kmh": 21.0,
    }
    ore = [Hour(at=PRIMA, sky=Sky.DAY, values=valori), Hour(at=DOPO, sky=Sky.DAY, values={})]
    segni = joined.Marks(shown={PRIMA, DOPO}, judged={PRIMA}, clear={PRIMA}, exposure={PRIMA: 90})
    prima, dopo = json.loads(joined.hours_json(ore, MoonRule(), segni))
    assert (prima["at"], prima["sky"], prima["cloud_total_pct"]) == (PRIMA, "day", 20.0)
    assert (prima["transparency"], prima["verdict"]) == (80.0, "go")
    assert (prima["dew_spread_c"], prima["dew_threshold_c"]) == (4.0, 5.0)
    assert (prima["levels"]["wind"], prima["levels"]["condensation"]) == ("marginal", "marginal")
    assert [prima[k] for k in ("shown", "judged", "clear", "exposure_s")] == [True, True, True, 90]
    assert [dopo[k] for k in ("shown", "judged", "clear", "exposure_s")] == [
        True, False, False, None,
    ]  # fmt: skip
    assert (dopo["transparency"], dopo["verdict"], dopo["dew_spread_c"]) == (None, None, None)


def test_the_word_of_an_hour_is_the_one_of_its_written_number():
    """69,96 si scrive 70,0 e a schermo e' «buona»: la parola segue il numero scritto."""
    ora = Hour(at=PRIMA, sky=Sky.DAY, values={"cloud_total_pct": 30.04})
    assert joined.light(ora) == {"transparency": 70.0, "verdict": Verdict.GO}
    ora = Hour(at=PRIMA, sky=Sky.DAY, values={"cloud_total_pct": 30.06})
    assert joined.light(ora) == {"transparency": 69.9, "verdict": Verdict.MARGINAL}


def test_a_model_that_wrote_nothing_does_not_know():
    assert joined.agreement([Verdict.GO, None]) == {
        "go": 1, "marginal": 0, "nogo": 0, "unknown": 3, "total": 4,
    }  # fmt: skip
    assert joined.agreement([Verdict.NOGO] * 4)["unknown"] == 0
