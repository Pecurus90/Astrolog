"""Aerosol (550 nm) and dust from Open-Meteo Air Quality (CAMS data); `judge` reads aerosol on
NASA's scale, dust stays unjudged; a `null` hour stays unknown."""

from typing import Any

from . import openmeteo

URL = "https://air-quality-api.open-meteo.com/v1/air-quality"  # Open-Meteo air quality, CAMS
# Open-Meteo air quality variable -> our hourly field: aerosol optical depth, dust in ug/m3.
VARIABLES = {"aerosol_optical_depth": "aerosol_optical_depth", "dust": "dust_ugm3"}


def url(latitude: float, longitude: float) -> str:
    """Request of a site's hourly aerosol and dust, yesterday to seven days ahead."""
    return openmeteo.url(URL, latitude, longitude, VARIABLES, past_days=1, forecast_days=7)


def parse(payload: Any) -> openmeteo.Series:
    """Hourly aerosol and dust from the air quality answer; BadAnswerError when incomplete."""
    return openmeteo.parse_single(payload, VARIABLES)
