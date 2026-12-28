"""Statistics, months by years (docs/domini/statistiche.md): one measure in every month of every
year, the months' means and the four meteorological seasons. An empty cell says why."""

import calendar
import datetime as dt
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum

from ..measure_list import RigMeasure
from ..units import SECONDS_PER_HOUR, median
from .stats_facts import Facts, Measure, Period, StatsAxis, axis_of, in_pixels


class SeasonMeasure(StrEnum):
    """What the grid shows, one at a time."""

    NIGHTS = "nights"
    TRANSPARENCY = "transparency"
    SEEING = "seeing"
    FWHM = "fwhm"
    HFD = "hfd"
    ECCENTRICITY = "eccentricity"
    SQM = "sqm"
    HOURS = "hours"


class Empty(StrEnum):
    """Why a cell has no value."""

    FUTURE = "future"
    BEFORE = "before"  # before the site's first night
    WAITING = "waiting"  # the weather of its nights is still coming
    NOT_ARCHIVED = "not_archived"  # no seeing was kept then
    NOT_OUT = "not_out"
    NOT_MEASURED = "not_measured"
    NO_DATA = "no_data"


# The frames' measures and the row they come from
_OF_FRAMES = {
    SeasonMeasure.FWHM: RigMeasure.FWHM,
    SeasonMeasure.HFD: RigMeasure.HFD,
    SeasonMeasure.ECCENTRICITY: RigMeasure.ECCENTRICITY,
    SeasonMeasure.SQM: RigMeasure.SQM_DARK,
}
_IN_PX = (SeasonMeasure.FWHM, SeasonMeasure.HFD)  # sizes, that pixels say too
# Counted, not averaged: a month cut short would lower their mean
_COUNTS = (SeasonMeasure.NIGHTS, SeasonMeasure.HOURS)
# The smaller the better: the darkest step goes to the lowest value
_LOWER_IS_BETTER = frozenset(
    {SeasonMeasure.SEEING, SeasonMeasure.FWHM, SeasonMeasure.HFD, SeasonMeasure.ECCENTRICITY}
)
STEPS = 5  # shades of the grid [D tavola v139, Statistiche:480]
# "Meteorological seasons": three whole months, winter from December
# [C NOAA NCEI, meteorological versus astronomical seasons]
SEASONS = ((12, 1, 2), (3, 4, 5), (6, 7, 8), (9, 10, 11))


@dataclass(frozen=True, slots=True)
class StatsCell:
    """A value with what is behind it, or why there is none."""

    value: float | None  # `nights`: nights out; `hours`: seconds
    good: float | None  # only for `nights`: the good ones; None: not known
    px: float | None
    nights: int  # behind the value
    years: int | None  # averaged, where it is a mean
    step: int | None  # 0 the worst of the grid, 4 the best
    empty: Empty | None


def _why(empty: Empty) -> StatsCell:
    """A cell without a value, with its reason."""
    return StatsCell(None, None, None, 0, None, None, empty)


def _of(value: float | None, nights: int) -> StatsCell:
    """A cell with its value and the nights behind it."""
    return StatsCell(value, None, None, nights, None, None, None)


@dataclass(frozen=True, slots=True)
class StatsYear:
    """The twelve months of a year."""

    year: int
    months: list[StatsCell]


@dataclass(frozen=True, slots=True)
class StatsSeasons:
    """Months by years, their means and the four seasons, winter first."""

    measure: SeasonMeasure
    years: list[StatsYear]
    means: list[StatsCell]
    seasons: list[StatsCell]
    axis: StatsAxis | None  # of the lines; `hours` in hours
    seeing_since: str | None  # the first night whose seeing was kept


@dataclass(frozen=True, slots=True)
class _Grid:
    """What every cell of a request shares."""

    facts: Facts
    measure: SeasonMeasure
    out: dict[str, float]  # nights out -> seconds
    measures: list[Measure]


def seasons(facts: Facts, measure: SeasonMeasure, rig: int | None) -> StatsSeasons:
    """The steps go from the worst month to the best of the grid."""
    out: dict[str, float] = {}
    for s in facts.of_rig(rig):
        out[s.date] = out.get(s.date, 0.0) + s.seconds
    key = _OF_FRAMES.get(measure)
    mine = [m for m in facts.measures if m.key == key and rig in (None, m.rig)]
    grid = _Grid(facts, measure, out, mine)
    rows = {y: [_cell(grid, [_month(y, m)]) for m in range(1, 13)] for y in facts.years}
    known = [c.value for row in rows.values() for c in row if c.value is not None]
    shade = _shade(known, lower=measure in _LOWER_IS_BETTER)
    means = [_month_mean(grid, i, [row[i - 1] for row in rows.values()]) for i in range(1, 13)]
    unit = SECONDS_PER_HOUR if measure == SeasonMeasure.HOURS else 1
    shown = [*known, *(c.value for c in means if c.value is not None)]
    return StatsSeasons(
        measure=measure,
        years=[StatsYear(y, [shade(c) for c in row]) for y, row in rows.items()],
        means=[shade(c) for c in means],
        seasons=[_season(grid, months) for months in SEASONS],
        axis=axis_of([v / unit for v in shown], zero=measure in _COUNTS),
        seeing_since=min(facts.seeing, default=None),
    )


def _month(year: int, month: int) -> Period:
    """A calendar month."""
    last = calendar.monthrange(year, month)[1]
    return Period(dt.date(year, month, 1), dt.date(year, month, last), year)


def _whole(grid: _Grid, days: Period) -> bool:
    """The month is over, and the site was already in use."""
    return grid.facts.site.opens <= days.last.isoformat() and days.last < grid.facts.clock.today


def _shade(known: Sequence[float], *, lower: bool) -> Callable[[StatsCell], StatsCell]:
    """Gives a cell its step, 0 the worst to 4 the best; one value alone takes the middle."""

    def shade(c: StatsCell) -> StatsCell:
        if c.value is None:
            return c
        low, high = min(known), max(known)
        if math.isclose(low, high):
            return replace(c, step=STEPS // 2)
        part = min(1.0, max(0.0, (c.value - low) / (high - low)))
        return replace(c, step=min(STEPS - 1, int((1 - part if lower else part) * STEPS)))

    return shade


def _lived(facts: Facts, periods: Sequence[Period]) -> list[str]:
    """The dates from the site's first night to tonight."""
    first, last = facts.site.opens, facts.clock.today.isoformat()
    return [d for p in periods for d in p.days() if first <= d <= last]


def _asked(facts: Facts, days: Sequence[str]) -> bool:
    """Every date is of a year with nights: `weather.history.fill` asks no other's weather."""
    return {int(d[:4]) for d in days} <= set(facts.years)


def _cell(grid: _Grid, periods: Sequence[Period]) -> StatsCell:
    """One month's cell, or a season's over its years."""
    facts, today = grid.facts, grid.facts.clock.today
    days = _lived(facts, periods)
    if not days:
        future = all(p.first > today for p in periods)
        return _why(Empty.FUTURE if future else Empty.BEFORE)
    if grid.measure == SeasonMeasure.TRANSPARENCY:
        return _of_transparency(facts, days)
    if grid.measure == SeasonMeasure.SEEING:
        return _of_seeing(facts, days)
    out = [d for d in days if d in grid.out]
    if grid.measure == SeasonMeasure.NIGHTS:
        known = [facts.weather[d] for d in days if d in facts.weather]
        whole = known and _asked(facts, days) and not facts.waiting(days)
        good = sum(w.good for w in known) if whole else None
        return replace(_of(len(out), len(out)), good=good)
    if not out:
        return _why(Empty.NOT_OUT)
    if grid.measure == SeasonMeasure.HOURS:
        return _of(sum(grid.out[d] for d in out), len(out))
    return _of_frames(grid, set(days))


def _of_transparency(facts: Facts, days: Sequence[str]) -> StatsCell:
    """The median Transparency of every night, shot or not: it is the site's sky."""
    known = [facts.weather[d].transparency for d in days if d in facts.weather]
    seen = [v for v in known if v is not None]
    if seen:
        return _of(median(seen), len(seen))
    return _why(Empty.WAITING if facts.waiting(days) else Empty.NO_DATA)


def _of_seeing(facts: Facts, days: Sequence[str]) -> StatsCell:
    """The median of the kept seeing; none from before the app kept it, or simply not there."""
    kept = [facts.seeing[d] for d in days if d in facts.seeing]
    if kept:
        return _of(median(kept), len(kept))
    since = min(facts.seeing, default=None)
    early = since is None or days[-1] < since
    return _why(Empty.NOT_ARCHIVED if early else Empty.NO_DATA)


def _of_frames(grid: _Grid, days: set[str]) -> StatsCell:
    """The median of the nights' medians, each night and setup one vote."""
    mine = [m for m in grid.measures if m.date in days and m.median is not None]
    if not mine:
        measured = any(m.date in days for m in grid.facts.measures)
        return _why(Empty.NO_DATA if measured else Empty.NOT_MEASURED)
    px = in_pixels(grid.facts, mine) if grid.measure in _IN_PX else None
    nights = len({m.date for m in mine})
    return replace(_of(median(m.median for m in mine), nights), px=px)


def _averaged(cells: Sequence[StatsCell]) -> StatsCell:
    """The arithmetic mean of cells of the same length; nothing out of nothing."""
    if not cells:
        return _why(Empty.NO_DATA)
    goods = [c.good for c in cells if c.good is not None]
    return replace(
        _of(sum(c.value or 0.0 for c in cells) / len(cells), sum(c.nights for c in cells)),
        good=sum(goods) / len(goods) if len(goods) == len(cells) else None,
        years=len(cells),
    )


def _month_mean(grid: _Grid, month: int, cells: Sequence[StatsCell]) -> StatsCell:
    """The mean of a month over the years; counts leave out the month under way, if others exist."""
    pairs = list(zip(grid.facts.years, cells, strict=True))
    if grid.measure in _COUNTS:
        lived = [
            (y, c) for y, c in pairs if c.empty not in (Empty.FUTURE, Empty.BEFORE)
        ]  # a month without nights out is a zero, not a hole
        pairs = [(y, c) for y, c in lived if _whole(grid, _month(y, month))] or lived
        return _averaged([c for _, c in pairs])
    return _averaged([c for _, c in pairs if c.value is not None])


def _season(grid: _Grid, months: Sequence[int]) -> StatsCell:
    """A season over the years: counts per year, on whole seasons if there are any; measures all
    together. Winter carries the December before."""
    years = grid.facts.years
    every = [
        [_month(y - 1 if m == 12 else y, m) for m in months] for y in range(years[0], years[-1] + 2)
    ]
    lived = [
        p
        for p in every
        if _cell(grid, p).empty not in (Empty.FUTURE, Empty.BEFORE)
        and any(m.first.year in years for m in p)
    ]
    if grid.measure not in _COUNTS:
        return _cell(grid, [m for p in lived for m in p]) if lived else _why(Empty.NO_DATA)
    whole = [p for p in lived if all(_whole(grid, m) for m in p)] or lived
    if grid.measure == SeasonMeasure.NIGHTS:  # a winter half in a year never asked stays out
        whole = [p for p in whole if _asked(grid.facts, _lived(grid.facts, p))] or whole
    return _averaged([_cell(grid, p) for p in whole])
