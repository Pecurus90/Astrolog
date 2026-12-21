"""The Moon: phase and illumination (geocentric, the same for everyone on Earth), rise, set and
the night's curve (topocentric), and how high it can ever climb from a site."""

import datetime as dt
import itertools
import math
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Literal, NewType, cast

import numpy as np
from skyfield.framelib import ecliptic_frame
from skyfield.positionlib import Apparent

from ..clock import midnight_of, night_span, seconds_between, spans_s
from ..units import SECONDS_PER_HOUR, angular_separations_deg
from . import (
    ASTRO_DEG,
    CALENDAR_STEP_MIN,
    CEILING_STEP_DEG,
    GRID_STEP_MIN,
    MAX_DECLINATION_DEG,
    RISESET_DEG,
    SYNODIC_MONTH_DAYS,
    TRACK_STEP_MIN,
    bodies,
    sun,
)
from .grid import between, first_crossing, night_grid


class MoonPhase(StrEnum):
    """In the order of the lunar month: the closed list of what this module can answer."""

    NEW = "new"
    WAXING_CRESCENT = "waxing_crescent"
    FIRST_QUARTER = "first_quarter"
    WAXING_GIBBOUS = "waxing_gibbous"
    FULL = "full"
    WANING_GIBBOUS = "waning_gibbous"
    LAST_QUARTER = "last_quarter"
    WANING_CRESCENT = "waning_crescent"


PHASES = tuple(MoonPhase)  # every phase name, in the order of the lunar month
# Phases lit on the right as seen from the northern hemisphere.
_WAXING = frozenset({MoonPhase.WAXING_CRESCENT, MoonPhase.FIRST_QUARTER, MoonPhase.WAXING_GIBBOUS})

# Main phases are instants: the night holding one takes its name, between them half lit splits.
# [C USNO https://aa.usno.navy.mil/faq/moon_phases: phase angle 0, 90, 180, 270; crescent < half]
_MAIN_PHASES = ((0, MoonPhase.NEW), (90, MoonPhase.FIRST_QUARTER), (180, MoonPhase.FULL),
                (270, MoonPhase.LAST_QUARTER))  # fmt: skip
# Lit percent of the Moon: only `phases` makes one, a reader takes it (glossario, colonna casa).
MoonLitPct = NewType("MoonLitPct", int)


@dataclass(frozen=True, slots=True)
class Phase:
    """The Moon's phase name and lit percent at one instant."""

    phase_key: MoonPhase
    illumination_pct: MoonLitPct


@dataclass(frozen=True, slots=True)
class TrackPoint:
    """One sample of an altitude track: the instant and the altitude in degrees."""

    at: dt.datetime
    altitude_deg: float


@dataclass(frozen=True, slots=True)
class MoonNight:
    """A None rise or set means "not in this window", not "never"; `highest` is always there.
    `grid` is every sample, unrounded; `track` picks from it."""

    rise: dt.datetime | None
    set: dt.datetime | None
    highest: TrackPoint
    track: list[TrackPoint]
    grid: list[TrackPoint]


def phase_name(start_deg: float, end_deg: float, lit_fraction: float) -> MoonPhase:
    """Moon-Sun longitude difference at night's start and end (end excluded), lit at the instant.
    Public so rule is tested directly."""
    start = start_deg % 360
    span = (end_deg - start_deg) % 360
    for centre, name in _MAIN_PHASES:
        if (centre - start) % 360 < span:
            return name
    if start < 180:
        return MoonPhase.WAXING_CRESCENT if lit_fraction < 0.5 else MoonPhase.WAXING_GIBBOUS
    return MoonPhase.WANING_CRESCENT if lit_fraction < 0.5 else MoonPhase.WANING_GIBBOUS


def _ecliptic_longitudes(body: Apparent) -> Any:
    """Degrees, one per instant asked, on the true ecliptic of date: in the Moon-Sun difference
    the equinox, true or mean, cancels out."""
    _, lon, _ = body.frame_latlon(ecliptic_frame)
    return lon.degrees


def phase(instant: dt.datetime) -> Phase:
    """Geocentric, so it takes no site."""
    return phases([instant])[0]


def _offsets_and_elongations(instants: Sequence[dt.datetime]) -> tuple[Any, Any]:
    """Per instant, Moon minus Sun ecliptic longitude and their separation, degrees, geocentric."""
    sun, moon = bodies.observed("sun", instants), bodies.observed("moon", instants)
    offsets = _ecliptic_longitudes(moon) - _ecliptic_longitudes(sun)
    return offsets, sun.separation_from(moon).degrees


def midnight_phases(
    nights: Iterable[tuple[str, str | None]],
) -> dict[tuple[str, str | None], Phase]:
    """Each (night, zone) at its midnight (effemeridi.md), one ephemeris call; none without a zone
    or outside the ephemeris (a header's wrong clock)."""
    when = {k: midnight_of(*k) for k in set(nights)}
    known = {k: q for k, q in when.items() if q is not None and bodies.covers(q)}
    return dict(zip(known, phases(list(known.values())), strict=True))


def phases(instants: Sequence[dt.datetime]) -> list[Phase]:
    """All in one ephemeris call, with each instant's night ends. Empty in, empty out: nothing
    to ask the ephemeris."""
    if not instants:
        return []
    spans = [night_span(i) for i in instants]
    n = len(instants)
    offsets, elongations = _offsets_and_elongations(
        [*instants, *(s for s, _ in spans), *(e for _, e in spans)]
    )
    out = []
    for start, end, elongation in zip(offsets[n : 2 * n], offsets[2 * n :], elongations[:n],
                                      strict=True):  # fmt: skip
        lit = _lit(elongation)
        pct = MoonLitPct(round(lit * 100))
        out.append(Phase(phase_name(float(start), float(end), lit), pct))
    return out


def lit_fractions(instants: Sequence[dt.datetime]) -> list[float]:
    """0-1, unrounded: the light of `phases` without the name. Empty in, empty out."""
    if not instants:
        return []
    _, elongations = _offsets_and_elongations(instants)
    return [_lit(e) for e in elongations]


def _lit(elongation: Any) -> float:
    """Illuminated fraction from elongation: 0 with Moon and Sun together, 1 when opposite."""
    return (1 - math.cos(math.radians(float(elongation)))) / 2


def altitudes(instants: Sequence[dt.datetime], latitude: float, longitude: float) -> list[float]:
    """The Moon's altitude from the site at each instant, degrees."""
    return bodies.body_altitudes("moon", instants, latitude, longitude)


def lit_side(phase_key: str, latitude: float) -> Literal["left", "right"]:
    """`"left"` or `"right"`: waxing is lit on the right, mirrored from the southern hemisphere,
    where the Moon is seen upside down."""
    waxing = phase_key in _WAXING
    return "right" if waxing != (latitude < 0) else "left"


def sky_ceiling(latitude: float) -> int:
    """The night chart's top: the highest the Moon can ever reach from this latitude, rounded up to
    the tick, capped at the zenith. It depends on the site only, so nights compare at a glance."""
    beyond_deg = max(0.0, abs(latitude) - MAX_DECLINATION_DEG)
    return math.ceil((90 - beyond_deg) / CEILING_STEP_DEG) * CEILING_STEP_DEG


def night_track(start: dt.datetime, latitude: float, longitude: float, hours: float) -> MoonNight:
    """The Moon over one window from the site: rise, set, highest point and altitude curve."""
    return night_tracks([(start, hours)], latitude, longitude)[0]


def night_tracks(
    windows: Sequence[tuple[dt.datetime, float]], latitude: float, longitude: float
) -> list[MoonNight]:
    """Each window (start, hours) from one sampling for all: one ephemeris call per night, forty
    nights one by one, took seconds with astropy (#87)."""
    grids = [night_grid(start, hours=h, step_min=GRID_STEP_MIN) for start, h in windows]
    alts = bodies.body_altitudes("moon", [i for g in grids for i in g], latitude, longitude)
    out, at = [], 0
    for (start, _), grid in zip(windows, grids, strict=True):
        out.append(_track(start, grid, alts[at : at + len(grid)]))
        at += len(grid)
    return out


def _track(start: dt.datetime, instants: list[dt.datetime], alts: list[float]) -> MoonNight:
    """A window's Moon from its sampled altitudes: rise, set, highest, thinned curve, full grid."""

    # Computed in UTC, answered in the caller's zone, where astimezone knows about DST.
    def local(instant: dt.datetime | None) -> dt.datetime | None:
        return instant.astimezone(start.tzinfo) if instant else None

    def point(i: int) -> TrackPoint:
        return TrackPoint(instants[i].astimezone(start.tzinfo), round(alts[i], 1))

    # The last sample always closes the curve; a set, so a step that already lands on it adds no
    # duplicate point.
    stride = TRACK_STEP_MIN // GRID_STEP_MIN
    picked = sorted({*range(0, len(instants), stride), len(instants) - 1})

    return MoonNight(
        rise=local(first_crossing(instants, alts, RISESET_DEG, "up")),
        set=local(first_crossing(instants, alts, RISESET_DEG, "down")),
        highest=point(alts.index(max(alts))),
        track=[point(i) for i in picked],
        grid=[
            TrackPoint(at.astimezone(start.tzinfo), alt)
            for at, alt in zip(instants, alts, strict=True)
        ],
    )


def moonless_dark_left_s(
    night: MoonNight, dark: Sequence[tuple[dt.datetime, dt.datetime]], floor_deg: float
) -> list[int]:
    """For each track point: dark with the Moon below `floor_deg` from there to the end, read off
    `dark_spans` so both numbers of Tonight are one."""
    # in UTC: one zone compares by the wall clock, wrong in the hour the clocks repeat
    moonless = [(a.astimezone(dt.UTC), b) for a, b in dark_spans(night, dark, floor_deg).moonless]
    return [
        round(
            sum(max(0.0, seconds_between(max(p.at.astimezone(dt.UTC), a), b)) for a, b in moonless)
        )
        for p in night.track
    ]


Stretch = tuple[dt.datetime, dt.datetime]


@dataclass(frozen=True, slots=True)
class DarkSpans:
    """The dark split by the Moon: below the rule's floor, and above it."""

    moonless: list[Stretch]
    moon_up: list[Stretch]


def _join(spans: list[Stretch], start: dt.datetime, end: dt.datetime) -> None:
    """Appends a stretch, merging it into the last one when they touch."""
    if spans and spans[-1][1] == start:
        spans[-1] = (spans[-1][0], end)
    else:
        spans.append((start, end))


def dark_spans(
    night: MoonNight, dark: Sequence[tuple[dt.datetime, dt.datetime]], floor_deg: float
) -> DarkSpans:
    """The dark split where the Moon crosses `floor_deg`, the crossing interpolated as the Sun's
    band edges are: the one home of the moonless dark (#141)."""
    return dark_spans_on(
        [p.at for p in night.grid], [p.altitude_deg for p in night.grid], dark, floor_deg
    )


def dark_spans_on(
    instants: Sequence[dt.datetime],
    altitudes: Sequence[float],
    dark: Sequence[tuple[dt.datetime, dt.datetime]],
    floor_deg: float,
) -> DarkSpans:
    """`dark_spans` on any grid of Moon altitudes: the night plan's, every five minutes."""
    steps = [
        (t0, float(a0), t1, float(a1))
        for (t0, a0), (t1, a1) in itertools.pairwise(zip(instants, altitudes, strict=True))
    ]
    zone = instants[0].tzinfo if instants else None
    return _split(steps, dark, floor_deg, zone or dt.UTC)


def stretches[K](spans: DarkSpans, up: K, down: K) -> list[tuple[dt.datetime, dt.datetime, K]]:
    """The dark in time order, moonless as `down`, Moon up as `up`; neighbours of one kind join,
    so a Moon that changes nothing adds no seam (Tonight's strip, the Piano della notte's)."""
    marked = sorted(
        [(a, b, down) for a, b in spans.moonless] + [(a, b, up) for a, b in spans.moon_up],
        key=lambda x: x[0],
    )
    out: list[tuple[dt.datetime, dt.datetime, K]] = []
    for a, b, kind in marked:
        if out and out[-1][2] == kind and out[-1][1] == a:
            out[-1] = (out[-1][0], b, kind)
        else:
            out.append((a, b, kind))
    return out


type Step = tuple[dt.datetime, float, dt.datetime, float]


def _split(
    steps: Sequence[Step],
    dark: Sequence[Stretch],
    floor_deg: float,
    zone: dt.tzinfo,
) -> DarkSpans:
    """Moon steps (instant, altitude, next instant, altitude) against the dark, in UTC: the hour
    the clocks repeat has two instants with one wall-clock key. Answered in `zone`."""
    utc = [(a.astimezone(dt.UTC), b.astimezone(dt.UTC)) for a, b in dark]
    out = DarkSpans([], [])
    for t0, t1, below in _moon_sides(steps, floor_deg):
        side = out.moonless if below else out.moon_up
        for a, b in utc:
            start, end = max(t0, a), min(t1, b)
            if start < end:
                _join(side, start, end)
    return DarkSpans(
        [(a.astimezone(zone), b.astimezone(zone)) for a, b in out.moonless],
        [(a.astimezone(zone), b.astimezone(zone)) for a, b in out.moon_up],
    )


def _moon_sides(
    steps: Sequence[Step], floor_deg: float
) -> Iterator[tuple[dt.datetime, dt.datetime, bool]]:
    """Each step in UTC, cut where the Moon crosses the floor; True below it."""
    for t0, a0, t1, a1 in steps:
        u0, u1 = t0.astimezone(dt.UTC), t1.astimezone(dt.UTC)
        below0, below1 = a0 < floor_deg, a1 < floor_deg
        if below0 == below1:
            yield u0, u1, below0
            continue
        # the floor lies between the two altitudes, so the denominator is not zero
        cut = between(u0, u1, (floor_deg - a0) / (a1 - a0))
        yield u0, cut, below0
        yield cut, u1, below1


# The sixteen compass points, clockwise from north.
_COMPASS = ("N","NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
            "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW")  # fmt: skip


def compass(azimuth_deg: float) -> str:
    """The sixteen points, each 22.5 degrees wide and centred on its direction."""
    return _COMPASS[int(((azimuth_deg + 11.25) % 360) // 22.5)]


def azimuth_deg(instant: dt.datetime, latitude: float, longitude: float) -> float:
    """The Moon's azimuth from the site at an instant, degrees."""
    return bodies.body_azimuths("moon", [instant], latitude, longitude)[0]


def age_days(instant: dt.datetime) -> float:
    """Days since new Moon, from the phase angle on the mean synodic month: good to about half a
    day, and the screen says whole days."""
    return ages_days([instant])[0]


def ages_days(instants: Sequence[dt.datetime]) -> list[float]:
    """`age_days` for many instants, one ephemeris call."""
    offsets, _ = _offsets_and_elongations(instants)
    return [float(o) % 360 / 360 * SYNODIC_MONTH_DAYS for o in offsets]


def avoidance_deg(distance_deg: float, half_days: float, age: float) -> float:
    """Target Scheduler's Lorentzian (planner.md, "Luna per oggetto"): the full distance at full
    Moon, half of it `half_days` away from full."""
    # [C Target Scheduler AstrometryUtils.GetMoonAvoidanceLorentzianSeparation]
    from_full = abs(age - SYNODIC_MONTH_DAYS / 2)
    return distance_deg / (1 + (from_full / half_days) ** 2)


def separations_deg(
    instants: Sequence[dt.datetime], ra_deg: float, dec_deg: float, site: tuple[float, float]
) -> list[float]:
    """Moon to a J2000 point, from the site: the Moon's parallax is nearly a degree. Astrometric,
    so both sit in ICRS like the catalogue."""
    ra, dec, _ = cast(Any, bodies.astrometric("moon", instants, site).radec())
    seps = angular_separations_deg(np.asarray(ra.degrees), np.asarray(dec.degrees), ra_deg, dec_deg)
    return [float(s) for s in seps]


def separations_many_deg(
    instant: dt.datetime, ra_deg: np.ndarray, dec_deg: np.ndarray, site: tuple[float, float]
) -> np.ndarray:
    """The same, one instant and many points: the catalogue at midnight."""
    ra, dec, _ = cast(Any, bodies.astrometric("moon", [instant], site).radec())
    return angular_separations_deg(float(ra.degrees[0]), float(dec.degrees[0]), ra_deg, dec_deg)


def distance_km(instant: dt.datetime) -> float:
    """Between the centres (geocentric), the figure the almanacs publish."""
    return float(np.asarray(bodies.astrometric("moon", [instant]).distance().km)[0])


@dataclass(frozen=True, slots=True)
class PhaseEvent:
    """A new or full Moon and the instant it happens."""

    kind: Literal["new", "full"]
    at: dt.datetime


def main_phases(start: dt.datetime, end: dt.datetime) -> list[PhaseEvent]:
    """New and full Moon between two instants: the phase angle crossing 0 and 180, on an hourly
    grid and interpolated. In UTC."""
    hours = int(seconds_between(start, end) // SECONDS_PER_HOUR)
    instants = [start.astimezone(dt.UTC) + dt.timedelta(hours=h) for h in range(hours + 1)]
    offsets, _ = _offsets_and_elongations(instants)
    angles = [float(o) % 360 for o in offsets]
    events = []
    for i in range(1, len(angles)):
        before, after = angles[i - 1], angles[i]
        if before > 270 and after < 90:
            kind, gap = "new", (360 - before) / (360 - before + after)
        elif before < 180 <= after:
            kind, gap = "full", (180 - before) / (after - before)
        else:
            continue
        at = instants[i - 1] + (instants[i] - instants[i - 1]) * gap
        events.append(PhaseEvent(cast(Literal["new", "full"], kind), at))
    return events


@dataclass(frozen=True, slots=True)
class CalendarNight:
    """One night of the Moon calendar: phase, lit percent, dark and moonless dark seconds, Sun-down
    span."""

    night: str
    phase_key: MoonPhase
    illumination_pct: MoonLitPct
    dark_s: int
    moonless_dark_s: int
    # Sun under the rise/set line inside the window; None when it never sets (midnight sun)
    sun_down: tuple[dt.datetime, dt.datetime] | None


def calendar_nights(
    nights: Sequence[tuple[str, dt.datetime, float]],
    latitude: float,
    longitude: float,
    floor_deg: float,
) -> list[CalendarNight]:
    """For each night (date, window start, hours): the Moon at midnight, and how long the sky is
    astronomically dark with the Moon below `floor_deg`. One call per body for all."""
    if not nights:
        return []
    skies = _night_skies(nights, latitude, longitude, floor_deg)
    # at the night's midnight in the site's zone, as Tonight and Nights (effemeridi.md, #141)
    keys = [(date, str(start.tzinfo)) for date, start, _ in nights]
    found = midnight_phases(keys)
    middles = [found[k] for k in keys]
    return [
        CalendarNight(date, p.phase_key, p.illumination_pct, dark_s, moonless_s, down)
        for (date, _, _), p, (dark_s, moonless_s, down) in zip(nights, middles, skies, strict=True)
    ]


def dark_seconds(
    nights: Sequence[tuple[str, dt.datetime, float]],
    latitude: float,
    longitude: float,
    floor_deg: float,
) -> list[tuple[int, int]]:
    """For each night: seconds of astronomical dark, and of those with the Moon below the floor."""
    return [(d, m) for d, m, _ in _night_skies(nights, latitude, longitude, floor_deg)]


def _night_skies(
    nights: Sequence[tuple[str, dt.datetime, float]],
    latitude: float,
    longitude: float,
    floor_deg: float,
) -> list[tuple[int, int, tuple[dt.datetime, dt.datetime] | None]]:
    """Dark, moonless dark (read as Tonight reads them, #141) and the Sun-down span; one ephemeris
    call per body, the Moon only on steps touching the dark: it costs three times the Sun (#87)."""
    grids = [night_grid(start, hours=h, step_min=CALENDAR_STEP_MIN) for _, start, h in nights]
    everything = [i for g in grids for i in g]
    if not everything:
        return [(0, 0, None) for _ in nights]
    suns = bodies.body_altitudes("sun", everything, latitude, longitude)
    per_night, at = [], 0
    for grid in grids:
        mine = suns[at : at + len(grid)]
        per_night.append((grid, mine, _touching_dark(mine)))
        at += len(grid)
    wanted = [grid[k] for grid, _, ks in per_night for k in ks]
    moons = iter(bodies.body_altitudes("moon", wanted, latitude, longitude) if wanted else [])
    out = []
    for grid, mine, ks in per_night:
        moon_at = {k: next(moons) for k in ks}
        bands = sun.sky_bands(grid, mine)
        dark = sun.sky_spans(bands, sun.Sky.DARK)
        steps = [(grid[k], moon_at[k], grid[k + 1], moon_at[k + 1]) for k in ks if k + 1 in moon_at]
        moonless = _split(steps, dark, floor_deg, dt.UTC).moonless
        out.append((round(spans_s(dark)), round(spans_s(moonless)), _sun_down(bands)))
    return out


def _touching_dark(suns: Sequence[float]) -> list[int]:
    """Both ends of each step with the Sun at or below the dark's floor at either end."""
    found = {
        j
        for k, (a, b) in enumerate(itertools.pairwise(suns))
        if min(a, b) <= ASTRO_DEG
        for j in (k, k + 1)
    }
    return sorted(found)


def _sun_down(bands: Sequence[sun.SkyBand]) -> tuple[dt.datetime, dt.datetime] | None:
    """From sunset to sunrise; the window's edges where the Sun never rises."""
    down = [b for b in bands if b.kind != sun.Sky.DAY]
    return (down[0].starts_at, down[-1].ends_at) if down else None
