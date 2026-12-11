"""Issue #141, group 1, "Livello della Luna per notte o per ora": one Moon level per night, the
phase at the night's midnight (`clock.midnight_of`, effemeridi.md), on Tonight and on the Meteo."""

import json

from astrolog.clock import midnight_of
from astrolog.ephemeris import moon
from astrolog.weather import forecast, view
from test_weather_forecast import (  # noqa: F401 - `db` e' una fixture
    ADESSO,
    SITO,
    Finto,
    db,
    risposta,
)


def test_every_weather_hour_with_the_moon_up_carries_the_phase_at_the_night_midnight(db):  # noqa: F811
    forecast.refresh(db, SITO, fetch=Finto(risposta()), now=ADESSO)
    view.rebuild(db, SITO)
    rows = db.execute(
        "SELECT night_date, hours_json FROM weather_view WHERE model = 'best_match'"
    ).fetchall()
    assert rows
    for r in rows:
        midnight = midnight_of(r["night_date"], SITO.timezone)
        assert midnight is not None
        expected = moon.phase(midnight).illumination_pct
        said = {o["moon_illumination_pct"] for o in json.loads(r["hours_json"])} - {None}
        assert said <= {expected}, r["night_date"]
