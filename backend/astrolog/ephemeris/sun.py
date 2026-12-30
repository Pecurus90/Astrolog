"""The Sun's altitude through the night and the sky bands it yields, sent already split (contract:
docs/domini/effemeridi.md, "Le fasce arrivano gia' divise")."""

import datetime as dt
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from enum import StrEnum
from itertools import pairwise

from ..clock import spans_s
from . import (
    ASTRO_DEG,
    CIVIL_DEG,
    GRID_STEP_MIN,
    NAUTICAL_DEG,
    RISESET_DEG,
    TRACK_STEP_MIN,
    bodies,
)
from .grid import between


class Sky(StrEnum):
    """How dark the Sun leaves the sky: day, civil, nautical or astronomical twilight, or dark."""

    DAY = "day"
    CIVIL = "civil"
    NAUTICAL = "nautical"
    ASTRONOMICAL = "astronomical"
    DARK = "dark"


# Brightest to darkest, each with the floor that holds it up; below the last floor it is dark.
FLOORS = (
    (Sky.DAY, RISESET_DEG),
    (Sky.CIVIL, CIVIL_DEG),
    (Sky.NAUTICAL, NAUTICAL_DEG),
    (Sky.ASTRONOMICAL, ASTRO_DEG),
)


@dataclass(frozen=True, slots=True)
class SkyBand:
    """A stretch of the night under one sky state, from start to end."""

    starts_at: dt.datetime
    ends_at: dt.datetime
    kind: Sky


def altitudes(instants: Sequence[dt.datetime], latitude: float, longitude: float) -> list[float]:
    """The Sun's altitude from the site at each instant, degrees."""
    return bodies.body_altitudes("sun", instants, latitude, longitude)


def night_bands(
    start: dt.datetime, latitude: float, longitude: float, hours: float
) -> list[SkyBand]:
    """The bands of a whole night, back in the zone they were asked in."""
    instants, alts = bodies.sampled_night("sun", start, latitude, longitude, hours)
    return bands_of(instants, alts, start.tzinfo)


def bands_of(
    instants: Sequence[dt.datetime], alts: Sequence[float], zone: dt.tzinfo | None
) -> list[SkyBand]:
    """The bands of a sampled Sun, in `zone`: who keeps the samples pays the Sun once."""
    return [
        SkyBand(b.starts_at.astimezone(zone), b.ends_at.astimezone(zone), b.kind)
        for b in sky_bands(instants, alts)
    ]


@dataclass(frozen=True, slots=True)
class SunDay:
    """The Sun over a civil day: its bands, the first rise and the last set (None: not in this
    day), how long it is up, and when nothing more of it is left in the day."""

    bands: list[SkyBand]
    sunrise: dt.datetime | None
    sunset: dt.datetime | None
    up_s: int
    over_at: dt.datetime
    # the altitude every `TRACK_STEP_MIN` minutes from midnight, to the tenth, for the chart
    curve: list[tuple[dt.datetime, float]]


def civil_day(start: dt.datetime, latitude: float, longitude: float, hours: float) -> SunDay:
    """The day from its midnight (`clock.day_window`), read off one sampling of the Sun. Above the
    polar circles it may rise, set, both or neither."""
    instants, alts = bodies.sampled_night("sun", start, latitude, longitude, hours)
    bands = bands_of(instants, alts, start.tzinfo)
    stride = TRACK_STEP_MIN // GRID_STEP_MIN
    pairs = list(pairwise(bands))
    rises = [b.starts_at for a, b in pairs if b.kind == Sky.DAY != a.kind]
    sets = [b.starts_at for a, b in pairs if a.kind == Sky.DAY != b.kind]
    up = [(b.starts_at, b.ends_at) for b in bands if b.kind == Sky.DAY]
    return SunDay(
        bands=bands,
        sunrise=rises[0] if rises else None,
        sunset=sets[-1] if sets else None,
        up_s=round(spans_s(up)),
        over_at=up[-1][1] if up else bands[-1].ends_at,
        curve=[
            (at.astimezone(start.tzinfo), round(alt, 1))
            for at, alt in zip(instants[::stride], alts[::stride], strict=True)
        ],
    )


@dataclass(frozen=True, slots=True)
class ChartWindow:
    """The span a night chart covers, with dark start and end and every dark stretch in order."""

    starts_at: dt.datetime
    ends_at: dt.datetime
    dark_from: dt.datetime | None
    dark_until: dt.datetime | None
    # noon to noon in the dark (above 84 degrees): no start nor end to tell
    dark_all_night: bool
    # in time order: twilight can break the dark when the clock's noon is far from the Sun's
    dark: tuple[tuple[dt.datetime, dt.datetime], ...] = ()


_HALF_HOUR = dt.timedelta(minutes=30)  # [T] chart margin, Design board v37


def chart_window(bands: Sequence[SkyBand]) -> ChartWindow | None:
    """From half before the sunset's hour to half after the sunrise's nearest hour: whole hours sit
    mid-column (board v37), so both stay inside. Without a sunset or a sunrise, the whole window."""
    if not bands:
        return None

    def hour(instant: dt.datetime) -> dt.datetime:
        return instant.replace(minute=0, second=0, microsecond=0)

    first, last = bands[0], bands[-1]
    sets = first.kind == Sky.DAY and len(bands) > 1
    rises = last.kind == Sky.DAY and len(bands) > 1
    dark = [b for b in bands if b.kind == Sky.DARK]
    return ChartWindow(
        starts_at=hour(first.ends_at) - _HALF_HOUR if sets else first.starts_at,
        ends_at=hour(last.starts_at + _HALF_HOUR) + _HALF_HOUR if rises else last.ends_at,
        dark_from=dark[0].starts_at if dark else None,
        dark_until=dark[-1].ends_at if dark else None,
        dark_all_night=all(b.kind == Sky.DARK for b in bands),
        dark=tuple((b.starts_at, b.ends_at) for b in dark),
    )


_YEAR = 366  # [T] any latitude gets dark within a year, poles included
_AROUND_MIDNIGHT = range(-30, 31, 10)  # [T] minutes; equation of time stays within 17


def dark_returns(night: str, latitude: float, longitude: float) -> str | None:
    """The first night from `night` on with astronomical dark: the Sun's lowest point is near
    solar midnight, sampled around it. None if it never comes within a year."""
    first = dt.date.fromisoformat(night)
    nights = [first + dt.timedelta(days=i) for i in range(_YEAR)]
    shift = dt.timedelta(hours=longitude / 15)
    instants = [
        dt.datetime.combine(d + dt.timedelta(days=1), dt.time(), dt.UTC)
        - shift
        + dt.timedelta(minutes=m)
        for d in nights
        for m in _AROUND_MIDNIGHT
    ]
    alts = altitudes(instants, latitude, longitude)
    per_night = len(_AROUND_MIDNIGHT)
    for i, d in enumerate(nights):
        if _band_of(min(alts[i * per_night : (i + 1) * per_night])) == Sky.DARK:
            return d.isoformat()
    return None


def sky_at(instants: Sequence[dt.datetime], latitude: float, longitude: float) -> list[Sky]:
    """The band of each instant, without paying for a sampled night."""
    return [_band_of(a) for a in altitudes(instants, latitude, longitude)]


def sky_bands(instants: Sequence[dt.datetime], alts: Sequence[float]) -> list[SkyBand]:
    """Read from altitudes, not crossings, so polar cases come out by themselves. The first band
    starts and the last ends at the window's edges: an unfinished dark still counts."""
    if len(instants) < 2:
        return []
    bands = []
    start, kind = instants[0], _band_of(alts[0])
    for i in range(len(instants) - 1):
        for edge, after in _crossings(instants[i], instants[i + 1], alts[i], alts[i + 1]):
            bands.append(SkyBand(start, edge, kind))
            start, kind = edge, after
    bands.append(SkyBand(start, instants[-1], kind))
    return bands


@dataclass(frozen=True, slots=True)
class SunEvents:
    """None: not in this night. Evening is the first crossing down, morning the last up: a dark
    broken by twilight does not make a second evening."""

    sunset: dt.datetime | None
    civil_dusk: dt.datetime | None
    nautical_dusk: dt.datetime | None
    astronomical_dusk: dt.datetime | None
    astronomical_dawn: dt.datetime | None
    nautical_dawn: dt.datetime | None
    civil_dawn: dt.datetime | None
    sunrise: dt.datetime | None


_RANK = {kind: i for i, kind in enumerate(Sky)}  # brightest first
_EVENING = ("sunset", "civil_dusk", "nautical_dusk", "astronomical_dusk")  # by floor crossed
# Names of the morning Sun events, indexed by the band floor the Sun crosses while rising.
_MORNING = ("sunrise", "civil_dawn", "nautical_dawn", "astronomical_dawn")


def sun_events(bands: Sequence[SkyBand]) -> SunEvents:
    """Read off the band edges, so the Sun is sampled once (contract: one body, one sampling)."""
    found: dict[str, dt.datetime] = {}
    for before, after in zip(bands, bands[1:], strict=False):
        a, b = _RANK[before.kind], _RANK[after.kind]
        if a < b:  # going down across the floors of bands a..b-1
            for floor in range(a, b):
                found.setdefault(_EVENING[floor], after.starts_at)
        for floor in range(b, a):  # going up: the last one wins
            found[_MORNING[floor]] = after.starts_at
    return SunEvents(**{name: found.get(name) for name in _EVENING + _MORNING})


def at_least(kind: Sky, darkest_from: Sky) -> bool:
    """A sky at least as dark as `darkest_from`: the same test `sky_spans` cuts with."""
    return _RANK[kind] >= _RANK[darkest_from]


def sky_spans(bands: Sequence[SkyBand], darkest_from: Sky) -> list[tuple[dt.datetime, dt.datetime]]:
    """The stretches with a sky at least as dark as `darkest_from`, touching bands joined: the
    dark, or the dark with the twilights a filter allows (planner.md, "Crepuscolo ammesso")."""
    out: list[tuple[dt.datetime, dt.datetime]] = []
    for band in bands:
        if not at_least(band.kind, darkest_from):
            continue
        if out and out[-1][1] == band.starts_at:
            out[-1] = (out[-1][0], band.ends_at)
        else:
            out.append((band.starts_at, band.ends_at))
    return out


def _band_of(altitude: float) -> Sky:
    """Sky band of a Sun altitude in degrees: the first whose floor it is above, else dark."""
    for name, floor in FLOORS:
        if altitude > floor:
            return name
    return Sky.DARK


def _crossings(
    t0: dt.datetime, t1: dt.datetime, a0: float, a1: float
) -> Iterator[tuple[dt.datetime, Sky]]:
    """Every threshold crossed between two samples, in crossing order: a coarse step can jump a
    whole band, and a rule that holds only on a fine grid is not a rule."""
    falling = a1 < a0
    thresholds = [s for _, s in FLOORS if min(a0, a1) <= s < max(a0, a1)]
    for threshold in sorted(thresholds, reverse=falling):
        # The threshold lies strictly between the two altitudes, so the denominator is not zero.
        at = between(t0, t1, (threshold - a0) / (a1 - a0))
        yield at, _band_of(threshold if falling else threshold + _HAIR)


# A threshold is the floor of the band above and `_band_of` compares with `>`: rising, the band
# above is asked for by stepping just over the threshold.
_HAIR = 1e-9  # [T]
