"""Issue #141, group 1, "Ore di buio": one night, one number of dark seconds for Tonight, the Moon
calendar (Nights) and the hourly weather shares (Meteo)."""

import datetime as dt

import pytest

from astrolog.clock import night_window, seconds_between
from astrolog.ephemeris import moon, sun
from astrolog.weather import nights

LAT, LON, TZ = 45.5005, 11.5357, "Europe/Rome"


def _tonight_dark_s(night: str) -> float:
    start, hours = night_window(night, TZ)
    bands = sun.night_bands(start, LAT, LON, hours=hours)
    return sum(seconds_between(a, b) for a, b in sun.sky_spans(bands, sun.Sky.DARK))


@pytest.mark.parametrize("night", ["2026-12-10", "2026-06-02", "2026-03-28", "2026-10-24"])
def test_moon_calendar_dark_is_tonight_dark(night: str) -> None:
    start, hours = night_window(night, TZ)
    [(dark_s, _)] = moon.dark_seconds([(night, start, hours)], LAT, LON, floor_deg=0.0)
    assert dark_s == pytest.approx(_tonight_dark_s(night), abs=5)


@pytest.mark.parametrize("night", ["2026-12-10", "2026-06-02", "2026-03-28", "2026-10-24"])
def test_weather_dark_shares_sum_to_tonight_dark(night: str) -> None:
    start, hours = night_window(night, TZ)
    instants = [start.astimezone(dt.UTC) + dt.timedelta(hours=h) for h in range(round(hours))]
    sky = nights.sky(LAT, LON, [(night, list(enumerate(instants)))])
    assert sum(h.dark for h in sky.values()) * 3600 == pytest.approx(_tonight_dark_s(night), abs=5)
