"""Issue #141, group 1, "Buio senza Luna": one night, one moonless dark for Tonight
(`moon.dark_spans`), the Moon calendar (Nights, Dashboard Luna) and the weather summary."""

import datetime as dt
import json
import zoneinfo

import pytest

from astrolog.clock import night_window, seconds_between
from astrolog.db import config
from astrolog.ephemeris import RISESET_DEG, moon, sun
from astrolog.weather import forecast, view
from test_weather_forecast import (  # noqa: F401 - `db` e' una fixture
    ADESSO,
    SITO,
    Finto,
    db,
    risposta,
)

LAT, LON, TZ = 45.5005, 11.5357, "Europe/Rome"
FLOOR = 0.0
# a month of nights, Moon rising and setting inside the dark; the clock change on 10-24
NIGHTS = [f"2026-10-{d:02d}" for d in range(1, 32, 2)]


def _tonight_moonless_s(night: str, lat: float, lon: float, tz: str | None, floor: float) -> float:
    start, hours = night_window(night, tz)
    dark = sun.sky_spans(sun.night_bands(start, lat, lon, hours=hours), sun.Sky.DARK)
    spans = moon.dark_spans(moon.night_track(start, lat, lon, hours=hours), dark, floor)
    return sum(seconds_between(a, b) for a, b in spans.moonless)


@pytest.mark.parametrize("night", NIGHTS)
def test_the_moon_calendar_moonless_dark_is_tonight_moonless_dark(night: str) -> None:
    start, hours = night_window(night, TZ)
    [(_, moonless_s)] = moon.dark_seconds([(night, start, hours)], LAT, LON, floor_deg=FLOOR)
    assert moonless_s == pytest.approx(_tonight_moonless_s(night, LAT, LON, TZ, FLOOR), abs=10)


def test_the_moonless_dark_splits_where_the_moon_crosses_the_floor() -> None:
    """Not at the grid step: the Moon's crossing is interpolated, as the Sun's band edges are."""
    start, hours = night_window("2026-10-29", TZ)
    dark = sun.sky_spans(sun.night_bands(start, LAT, LON, hours=hours), sun.Sky.DARK)
    track = moon.night_track(start, LAT, LON, hours=hours)
    spans = moon.dark_spans(track, dark, RISESET_DEG)
    rise = track.rise
    assert rise is not None and dark[0][0] < rise < dark[-1][1]
    edges = [b for _, b in spans.moonless] + [a for a, _ in spans.moon_up]
    assert any(abs(seconds_between(rise, e)) < 2 for e in edges), (rise, edges)


def test_the_dark_in_stretches_joins_neighbours_of_one_kind() -> None:
    """One home for Tonight's strip and the Piano della notte's: moonless and Moon-up dark in
    time order, a Moon up that changes nothing adds no seam."""
    start, hours = night_window("2026-10-29", TZ)
    dark = sun.sky_spans(sun.night_bands(start, LAT, LON, hours=hours), sun.Sky.DARK)
    spans = moon.dark_spans(moon.night_track(start, LAT, LON, hours=hours), dark, RISESET_DEG)
    tratti = moon.stretches(spans, up="stretta", down="larga")
    assert [k for _, _, k in tratti] == ["larga", "stretta"]
    assert tratti[0][0] == dark[0][0] and tratti[-1][1] == dark[-1][1]
    assert [k for _, _, k in moon.stretches(spans, up="larga", down="larga")] == ["larga"]


def test_the_dark_splits_on_a_grid_of_altitudes_as_on_the_track() -> None:
    """The night plan's grid of Moon altitudes splits the dark as the Moon's track does."""
    start, hours = night_window("2026-10-29", TZ)
    dark = sun.sky_spans(sun.night_bands(start, LAT, LON, hours=hours), sun.Sky.DARK)
    track = moon.night_track(start, LAT, LON, hours=hours)
    su_griglia = moon.dark_spans_on(
        [p.at for p in track.grid], [p.altitude_deg for p in track.grid], dark, RISESET_DEG
    )
    assert su_griglia == moon.dark_spans(track, dark, RISESET_DEG)


def test_the_weather_summary_moonless_dark_is_tonight_moonless_dark(db) -> None:  # noqa: F811
    forecast.refresh(db, SITO, fetch=Finto(risposta()), now=ADESSO)
    view.rebuild(db, SITO)
    floor = config.moon_rule(config.read(db)).floor_deg
    rows = db.execute(
        "SELECT night_date, summary_json FROM weather_view WHERE model = 'best_match'"
    ).fetchall()
    assert rows
    for r in rows:
        said = json.loads(r["summary_json"])["moonless_dark_s"]
        night = r["night_date"]
        expected = _tonight_moonless_s(night, SITO.latitude, SITO.longitude, SITO.timezone, floor)
        assert said == pytest.approx(expected, abs=10), night


def test_the_moonless_dark_left_keeps_falling_through_the_repeated_hour() -> None:
    """25/10/2026, Rome: 02:00-03:00 comes twice. The Moon sets at 00:35 UTC; from each point the
    moonless dark left only shrinks, the second 02:xx included."""
    zone, base = zoneinfo.ZoneInfo(TZ), dt.datetime(2026, 10, 25, tzinfo=dt.UTC)
    points = [
        moon.TrackPoint((base + dt.timedelta(minutes=10 * i)).astimezone(zone), 5.0 - 10 * (i >= 4))
        for i in range(10)
    ]
    night = moon.MoonNight(None, None, points[0], points, points)
    left = moon.moonless_dark_left_s(night, [(points[0].at, points[-1].at)], 0.0)
    assert left == [3300, 3300, 3300, 3300, 3000, 2400, 1800, 1200, 600, 0]
