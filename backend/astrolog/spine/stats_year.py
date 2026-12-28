"""Statistics, one year or all of them (docs/domini/statistiche.md): the year at a glance beside
another, the calendar, the hours night by night, per filter and per setup."""

import datetime as dt
import sqlite3
from collections import defaultdict
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum

from ..measure_list import RigMeasure
from ..units import SECONDS_PER_HOUR, median
from .stats_facts import (
    Facts,
    Period,
    Shot,
    StatsAxis,
    StatsSpot,
    axis_of,
    by_use,
    in_pixels,
    period,
)
from .year import same_day

# Hours from which a night's square is darker: the first step is under two [P ADR 0024]
CALENDAR_STEPS_H = (2, 4, 6)


def _seconds(shots: Iterable[Shot]) -> float:
    """The time of some shots, counted once already by `night_rigs`."""
    return sum(s.seconds for s in shots)


@dataclass(frozen=True, slots=True)
class StatsTotals:
    """A period in numbers."""

    good: int  # nights with Transparency from 70 at the site, shot or not
    used: int  # of those, the ones with frames of the chosen setups
    seen: int  # nights whose observed weather has come
    waiting: int  # nights whose observed weather is still to come: in neither
    nights: int
    integration_s: float
    frames: int
    # time over the dark of the nights you were out, once per setup; None: no dark known
    dark_yield_pct: int | None


@dataclass(frozen=True, slots=True)
class StatsDifference:
    """How much more than the compared year, on the figures as shown: whole hours and points."""

    nights: int
    hours: int
    frames: int
    dark_yield_points: int | None


@dataclass(frozen=True, slots=True)
class StatsGlance:
    """The year at a glance, beside the compared one."""

    now: StatsTotals
    before: StatsTotals | None
    more: StatsDifference | None
    until: str  # the last night counted
    same_day: bool  # the compared year stops on the same day


def _difference(now: StatsTotals, before: StatsTotals) -> StatsDifference:
    """On rounded figures: the page never says 107 less 87 is 21."""
    points = None
    if now.dark_yield_pct is not None and before.dark_yield_pct is not None:
        points = now.dark_yield_pct - before.dark_yield_pct
    hours = [round(t.integration_s / SECONDS_PER_HOUR) for t in (now, before)]
    return StatsDifference(
        nights=now.nights - before.nights,
        hours=hours[0] - hours[1],
        frames=now.frames - before.frames,
        dark_yield_points=points,
    )


def totals(facts: Facts, days: Period, rig: int | None) -> StatsTotals:
    """Dark counts once per night and setup, as the hours do: two setups have twice the dark."""
    shots = [s for s in facts.of_rig(rig) if s.date in days]
    dates = {s.date for s in shots}
    good = {d for d, w in facts.weather.items() if w.good and d in days and d >= facts.site.opens}
    pairs = {(s.date, s.rig): s.dark_s for s in shots if s.dark_s}
    seen = sum(d in days and d >= facts.site.opens for d in facts.weather)
    dark, seconds = sum(pairs.values()), _seconds(shots)
    in_dark = _seconds(s for s in shots if (s.date, s.rig) in pairs)
    return StatsTotals(
        good=len(good),
        used=len(good & dates),
        seen=seen,
        waiting=facts.waiting(days.days()),
        nights=len(dates),
        integration_s=seconds,
        frames=sum(s.frames for s in shots),
        dark_yield_pct=round(in_dark * 100 / dark) if dark else None,
    )


def compared(facts: Facts, year: int | None, other: int | None) -> Period | None:
    """The other year, up to the same day while this one is not over."""
    if year is None or other is None:
        return None
    today = facts.clock.today
    return period(facts, other, same_day(today, other) if year == today.year else None)


def glance(facts: Facts, year: int | None, other: int | None, rig: int | None) -> StatsGlance:
    """The year at a glance and the one beside it."""
    days, theirs = period(facts, year), compared(facts, year, other)
    now = totals(facts, days, rig)
    before = None if theirs is None else totals(facts, theirs, rig)
    return StatsGlance(
        now=now,
        before=before,
        more=None if before is None else _difference(now, before),
        until=days.last.isoformat(),
        same_day=before is not None and year == facts.clock.today.year,
    )


class DayKind(StrEnum):
    """What a night of the calendar was: out with the chosen setups, out otherwise, or not out."""

    OUT = "out"
    MISSED = "missed"  # good, and no frame anywhere
    OTHER_SETUP = "other_setup"
    ELSEWHERE = "elsewhere"
    QUIET = "quiet"
    FUTURE = "future"


@dataclass(frozen=True, slots=True)
class StatsDay:
    """One square of the calendar."""

    date: str
    kind: DayKind
    integration_s: float
    step: int | None  # 0 under 2 hours, 1 from 2, 2 from 4, 3 from 6; None: not out
    transparency: int | None  # 0-100, without aerosol; None: not known


@dataclass(frozen=True, slots=True)
class StatsCalendar:
    """A year night by night, with how many you were out and how many good ones went by."""

    year: int
    nights: int
    missed: int
    waiting: int  # as in the totals: `missed` may still grow
    days: list[StatsDay]


def calendar_of(facts: Facts, year: int, rig: int | None) -> StatsCalendar:
    """The whole year, the nights to come included."""
    hours: dict[str, float] = defaultdict(float)
    for s in facts.of_rig(rig):
        hours[s.date] += s.seconds
    shot = {s.date for s in facts.shots}
    whole = Period(dt.date(year, 1, 1), dt.date(year, 12, 31), year)
    days = [_day(facts, d, hours, shot) for d in whole.days()]
    return StatsCalendar(
        year=year,
        nights=sum(d.kind == DayKind.OUT for d in days),
        missed=sum(d.kind == DayKind.MISSED for d in days),
        waiting=facts.waiting(whole.days()),
        days=days,
    )


def _day(facts: Facts, date: str, hours: dict[str, float], shot: Collection[str]) -> StatsDay:
    """One night's square: out, or why not."""
    sky = facts.weather.get(date)
    seen = None if sky is None else sky.transparency
    if date in hours:
        step = sum(hours[date] >= h * SECONDS_PER_HOUR for h in CALENDAR_STEPS_H)
        return StatsDay(date, DayKind.OUT, hours[date], step, seen)
    if date > facts.clock.today.isoformat():
        kind = DayKind.FUTURE
    elif date in shot:
        kind = DayKind.OTHER_SETUP
    elif date in facts.elsewhere:
        kind = DayKind.ELSEWHERE
    elif sky is not None and sky.good and date >= facts.site.opens:
        kind = DayKind.MISSED
    else:
        kind = DayKind.QUIET
    return StatsDay(date, kind, 0.0, None, seen)


@dataclass(frozen=True, slots=True)
class StatsBar:
    """Hours of a night, or of a month when every year shows."""

    at: str  # YYYY-MM-DD, or YYYY-MM for a month
    x: float  # 0-1 along the axis
    integration_s: float
    rigs: list[int | None]


@dataclass(frozen=True, slots=True)
class StatsNewRig:
    """The first night of a setup new to the site."""

    date: str
    x: float
    rig: int


@dataclass(frozen=True, slots=True)
class StatsRunning:
    """Hours added up along the year, in seconds after each night, and where they stop."""

    points: list[StatsSpot]
    total_s: float
    until_x: float


@dataclass(frozen=True, slots=True)
class StatsVolumes:
    """The hours along the period, each night and added up; the axes are in hours."""

    monthly: bool
    bars: list[StatsBar]
    axis: StatsAxis | None
    new_rigs: list[StatsNewRig]
    running: StatsRunning
    running_before: StatsRunning | None
    before_same_day_s: float | None  # the compared year up to where this one is
    running_axis: StatsAxis | None


def volumes(facts: Facts, year: int | None, other: int | None, rig: int | None) -> StatsVolumes:
    """The compared year runs whole, its hours at the same day are said beside."""
    days = period(facts, year)
    shots = [s for s in facts.of_rig(rig) if s.date in days]
    bars = _bars(shots, days, monthly=year is None)
    running = _running(shots, days)
    before = reached = None
    if other is not None and (same := compared(facts, year, other)) is not None:
        whole = period(facts, other)
        theirs = [s for s in facts.of_rig(rig) if s.date in whole]
        before = _running(theirs, whole)
        reached = _seconds(s for s in theirs if s.date in same)
    tops = [running.total_s, before.total_s if before else 0.0]
    return StatsVolumes(
        monthly=year is None,
        bars=bars,
        axis=axis_of([b.integration_s / SECONDS_PER_HOUR for b in bars], zero=True),
        new_rigs=_new_rigs(facts, days, rig),
        running=running,
        running_before=before,
        before_same_day_s=reached,
        running_axis=axis_of([t / SECONDS_PER_HOUR for t in tops], zero=True),
    )


def _bars(shots: Sequence[Shot], days: Period, *, monthly: bool) -> list[StatsBar]:
    """One bar per night, or per month: on its 15th, or on tonight before then."""
    hours: dict[str, float] = defaultdict(float)
    used: dict[str, dict[int | None, None]] = defaultdict(dict)
    for s in shots:
        at = s.date[:7] if monthly else s.date
        hours[at] += s.seconds
        used[at][s.rig] = None
    middle, end = "-15" if monthly else "", days.last.isoformat()
    return [
        StatsBar(at, days.x(min(at + middle, end)), h, list(used[at])) for at, h in hours.items()
    ]


def _running(shots: Iterable[Shot], days: Period) -> StatsRunning:
    """The hours after each night."""
    after: dict[float, float] = {}
    total = 0.0
    for s in shots:
        total += s.seconds
        after[days.x(s.date)] = total
    spots = [StatsSpot(x, v) for x, v in after.items()]
    return StatsRunning(spots, total, days.x(days.last.isoformat()))


def _new_rigs(facts: Facts, days: Period, rig: int | None) -> list[StatsNewRig]:
    """The first night of each setup but the site's first: a jump explained, not an improvement."""
    first: dict[int, str] = {}
    for s in facts.shots:
        if s.rig is not None:
            first.setdefault(s.rig, s.date)
    starts = min(first.values(), default=None)
    return [
        StatsNewRig(date, days.x(date), r)
        for r, date in first.items()
        if date != starts and date in days and rig in (None, r)
    ]


@dataclass(frozen=True, slots=True)
class StatsFilter:
    """A filter of the period; without a name, the frames naming none."""

    name: str | None
    passband: str | None
    integration_s: float
    frames: int
    nights: int


@dataclass(frozen=True, slots=True)
class StatsFilterPart:
    """A filter's piece of a bar: its place in the rows, its height 0-1 on the tallest bar."""

    row: int
    integration_s: float
    height: float


@dataclass(frozen=True, slots=True)
class StatsFilterBar:
    """A month 1-12, or a year when every year shows; the most used filter first."""

    at: int
    integration_s: float
    parts: list[StatsFilterPart]


@dataclass(frozen=True, slots=True)
class StatsFilters:
    """The hours per filter: the rows and the stacked bars."""

    rows: list[StatsFilter]
    bars: list[StatsFilterBar]


# Every filter's name and band.
_FILTERS = "SELECT id, name, passband FROM filters"


def filters(
    conn: sqlite3.Connection, facts: Facts, year: int | None, rig: int | None
) -> StatsFilters:
    """Most hours first, so the stack keeps its longest piece on the common base."""
    days = period(facts, year)
    shots = [s for s in facts.of_rig(rig) if s.date in days]
    known = {r[0]: (r[1], r[2]) for r in conn.execute(_FILTERS)}
    order = by_use(shots, lambda s: s.filter)
    rows = []
    for f in order:
        mine = [s for s in shots if s.filter == f]
        name, passband = (None, None) if f is None else known[f]
        frames, nights = sum(s.frames for s in mine), len({s.date for s in mine})
        seconds = _seconds(mine)
        rows.append(StatsFilter(name, passband, seconds, frames, nights))
    return StatsFilters(rows, _filter_bars(facts, shots, order, year))


def _filter_bars(
    facts: Facts, shots: Sequence[Shot], order: Sequence[int | None], year: int | None
) -> list[StatsFilterBar]:
    """Twelve months, or one bar per year; heights on the tallest."""
    places = facts.years if year is None else range(1, 13)
    piece = slice(0, 4) if year is None else slice(5, 7)
    hours: dict[tuple[int, int | None], float] = defaultdict(float)
    for s in shots:
        hours[int(s.date[piece]), s.filter] += s.seconds
    sums = {at: sum(hours.get((at, f), 0.0) for f in order) for at in places}
    top = max(sums.values(), default=0.0) or 1.0
    return [
        StatsFilterBar(
            at,
            sums[at],
            [
                StatsFilterPart(i, h, round(h / top, 4))
                for i, f in enumerate(order)
                if (h := hours.get((at, f), 0.0)) > 0
            ],
        )
        for at in places
    ]


@dataclass(frozen=True, slots=True)
class StatsRigUse:
    """A setup of the period: how much it was used and its median FWHM at the zenith."""

    rig: int | None
    integration_s: float
    frames: int
    objects: int
    nights: int
    fwhm: float | None  # arcsec; None: not measured
    fwhm_in_px: float | None


def setups(facts: Facts, year: int | None, rig: int | None) -> list[StatsRigUse]:
    """Most hours first; the FWHM is the median of the nights' medians, each night one vote."""
    days = period(facts, year)
    shots = [s for s in facts.of_rig(rig) if s.date in days]
    sizes = [m for m in facts.measures if m.key == RigMeasure.FWHM and m.date in days]
    rows = []
    for r in by_use(shots, lambda s: s.rig):
        mine, sized = [s for s in shots if s.rig == r], [m for m in sizes if m.rig == r]
        seconds = _seconds(mine)
        rows.append(
            StatsRigUse(
                rig=r,
                integration_s=seconds,
                frames=sum(s.frames for s in mine),
                objects=len({s.obj for s in mine if s.obj is not None}),
                nights=len({s.date for s in mine}),
                fwhm=median(m.median for m in sized),
                fwhm_in_px=in_pixels(facts, sized),
            )
        )
    return rows
