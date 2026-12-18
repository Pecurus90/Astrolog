"""The forecast on the night plan's grid (piano-della-notte.md, rule 6 and "La linea del tempo"; ADR
0034): each cell takes the light and the word of the hour around it, as the Meteo wrote them."""

import datetime as dt
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from ..levels import Verdict
from ..site_of import Site
from .project_tonight import HALF_HOUR, forecast_hours

# The word of a Meteo stretch whose hour has no transparency.
UNKNOWN = "unknown"
# A stretch of the Meteo row: start, end, the word of its unbroken hours (Verdict or UNKNOWN).
type Stretch = tuple[dt.datetime, dt.datetime, str]


@dataclass(frozen=True)
class NightWeather:
    """The night's forecast per grid cell: light 0-1 (nan unknown), whether the hour is "non
    adatta" (no-go; unknown never is), and the Meteo row."""

    light: np.ndarray
    poor: np.ndarray
    spans: tuple[Stretch, ...]


def of(hours: Sequence[dict], instants: Sequence[dt.datetime]) -> NightWeather | None:
    """The hours laid on the grid, each over [at - 30 min, at + 30 min); None without hours."""
    if not hours:
        return None
    by_hour = {dt.datetime.fromisoformat(h["at"]).astimezone(dt.UTC): h for h in hours}
    light = np.full(len(instants), np.nan)
    poor = np.zeros(len(instants), dtype=bool)
    for i, t in enumerate(instants):
        h = by_hour.get((t + HALF_HOUR).astimezone(dt.UTC).replace(minute=0, second=0))
        if h is None:
            continue
        if h.get("transparency") is not None:
            light[i] = h["transparency"] / 100
        poor[i] = h.get("verdict") == Verdict.NOGO
    return NightWeather(light, poor, _spans(hours))


def _spans(hours: Sequence[dict]) -> tuple[Stretch, ...]:
    """Consecutive hours with one word, joined."""
    out: list[Stretch] = []
    for h in hours:
        at = dt.datetime.fromisoformat(h["at"])
        word = h.get("verdict") or UNKNOWN
        if out and out[-1][2] == word and out[-1][1] == at - HALF_HOUR:
            out[-1] = (out[-1][0], at + HALF_HOUR, word)
        else:
            out.append((at - HALF_HOUR, at + HALF_HOUR, word))
    return tuple(out)


def read(
    conn: sqlite3.Connection, site: Site, day: str, instants: Sequence[dt.datetime]
) -> NightWeather | None:
    """The site's forecast of that night, from the model the Impostazioni chose; None without."""
    return of(forecast_hours(conn, site.id, day), instants)
