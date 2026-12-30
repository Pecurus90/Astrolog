"""Nights of a service's hourly series, noon to noon in the site's timezone. Whole or not depends
on the source: a sky source whose series starts late still gives the night under way."""

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta, tzinfo
from typing import Any

from ..clock import night_window, spans_s
from ..ephemeris import sun
from ..units import SECONDS_PER_HOUR
from .verdict import Hour

# A night's date and its hours as `(index in the series, instant)`.
type Night = tuple[str, list[tuple[int, datetime]]]


def covered(
    timezone: str,
    times: Sequence[datetime],
    first: str,
    *,
    whole: bool,
    window: Callable[[str, str], tuple[datetime, float]] = night_window,
) -> list[Night]:
    """From `first` on. `whole` stops at the first incomplete night; otherwise a night enters with
    whatever hours the series has. With `clock.day_window` the cuts are civil days, for the Sun."""
    if not times:
        return []
    index = {t: i for i, t in enumerate(times)}
    found = []
    day = date.fromisoformat(first)
    while True:
        start, count = window(day.isoformat(), timezone)
        instants = [start.astimezone(UTC) + timedelta(hours=h) for h in range(round(count))]
        pairs = [(index[t], t) for t in instants if t in index]
        if whole and len(pairs) < len(instants):
            return found
        if not whole and instants[0] > times[-1]:
            return found
        if pairs:
            found.append((day.isoformat(), pairs))
        day += timedelta(days=1)


@dataclass(frozen=True, slots=True)
class HourSky:
    """The band at the hour's instant; the share of the hour in the dark, with the Sun
    below -12 and with the Sun set."""

    band: sun.Sky
    dark: float
    down: float
    nautical: float


def hours(
    series: Mapping[str, Sequence[Any]],
    pairs: Sequence[tuple[int, datetime]],
    tz: tzinfo | None,
    sky: Mapping[datetime, HourSky] | None = None,
) -> list[Hour]:
    """`sky` adds each hour's band and shares, looked up by instant."""
    return [
        Hour(
            at=instant.astimezone(tz).isoformat(),
            sky=None if sky is None else sky[instant].band,
            values={name: values[i] for name, values in series.items()},
            dark=None if sky is None else sky[instant].dark,
            down=None if sky is None else sky[instant].down,
            nautical=None if sky is None else sky[instant].nautical,
        )
        for i, instant in pairs
    ]


def hours_json(night: Sequence[Hour]) -> str:
    """A night's hours as the JSON `weather_nights.hourly_json` holds."""
    return json.dumps([h.row() for h in night])


def empty(night: Sequence[Hour]) -> bool:
    """No hour carries a value: such a night is not written."""
    return all(v is None for h in night for v in h.values.values())


# An hourly value stands for the hour around its instant; its shares are read on this grid. [T]
_STEP_MIN = 5
# Grid points across an hour, as offsets from its instant: both edges included.
_EDGES = [timedelta(minutes=-30 + _STEP_MIN * k) for k in range(60 // _STEP_MIN + 1)]  # [T]


def sky(
    latitude: float, longitude: float, night_list: Sequence[Night], *, shares: bool = True
) -> dict[datetime, HourSky]:
    """Every hour's band and shares in a single ephemeris call. Without `shares` the band stands
    for the whole hour: twelve times fewer Sun lookups, for whoever reads only the band."""
    instants = [t for _, pairs in night_list for _, t in pairs]
    bands = sun.sky_at(instants, latitude, longitude)
    if not shares:
        return {
            t: HourSky(
                b,
                float(b == sun.Sky.DARK),
                float(b != sun.Sky.DAY),
                float(b in (sun.Sky.ASTRONOMICAL, sun.Sky.DARK)),
            )
            for t, b in zip(instants, bands, strict=True)
        }
    grid = [t + d for t in instants for d in _EDGES]
    alts = sun.altitudes(grid, latitude, longitude)
    n = len(_EDGES)
    out = {}
    for i, t in enumerate(instants):
        # shares read off the band edges inside the hour, as Tonight reads the night (#141)
        hour = sun.sky_bands(grid[i * n : (i + 1) * n], alts[i * n : (i + 1) * n])
        out[t] = HourSky(
            bands[i],
            _share(hour, sun.Sky.DARK),
            _share(hour, sun.Sky.CIVIL),
            _share(hour, sun.Sky.ASTRONOMICAL),
        )
    return out


def _share(hour: Sequence[sun.SkyBand], darkest_from: sun.Sky) -> float:
    """Share of the hour with a sky at least as dark as `darkest_from`."""
    inside = spans_s(sun.sky_spans(hour, darkest_from))
    return inside / SECONDS_PER_HOUR
