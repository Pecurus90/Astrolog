"""Statistics, the frames' quality night by night (docs/domini/statistiche.md): a point per night
and setup with its quartiles, one year over another or one setup over another; the site's sky."""

import datetime as dt
import sqlite3
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Literal

from ..measure_list import RigMeasure
from ..units import median, median_of
from .stats_facts import (
    MIN_QUARTILES,
    SKY_PARTS,
    Facts,
    Measure,
    Period,
    StatsAxis,
    axis_of,
    by_use,
    in_pixels,
    period,
)

# The measures of the chart, as the page asks them
type QualityMeasure = Literal["fwhm", "hfd", "eccentricity"]
# Each one's rows.
KEYS: dict[str, RigMeasure] = {
    "fwhm": RigMeasure.FWHM,
    "hfd": RigMeasure.HFD,
    "eccentricity": RigMeasure.ECCENTRICITY,
}
# Nights on each side in a setup's line: the median of seven [D tavola v139, Statistiche:396]
_SIDE_NIGHTS = 3
# Longest hole a line crosses, nearly a month [D tavola v139, Statistiche:395]
_HOLE_DAYS = 26


@dataclass(frozen=True, slots=True)
class StatsPoint:
    """A night of a setup; without quartiles under four frames."""

    date: str
    x: float
    rig: int | None
    second: bool  # of the compared year or of the second setup: drawn hollow
    median: float
    px: float | None
    q1: float | None
    q3: float | None
    frames: int


@dataclass(frozen=True, slots=True)
class StatsLine:
    """A stretch of a setup's moving median over seven nights, `(x, value)`."""

    rig: int | None
    second: bool
    points: list[tuple[float, float]]


@dataclass(frozen=True, slots=True)
class StatsLegend:
    """A setup of the chart with the median of its nights, and the compared year's."""

    rig: int | None
    median: float | None
    px: float | None
    before: float | None
    before_px: float | None


@dataclass(frozen=True, slots=True)
class StatsQuality:
    """One measure of the frames, night by night."""

    points: list[StatsPoint]
    lines: list[StatsLine]
    legend: list[StatsLegend]
    axis: StatsAxis | None
    no_airmass: int  # frames measured but without airmass: left out
    rigs: list[int]  # the setups of the period, most hours first
    pair: tuple[int, int] | None  # the two compared; None: years, or one setup only


@dataclass(frozen=True, slots=True)
class Asked:
    """What the chart is asked: the measure, the years or the two setups."""

    key: RigMeasure
    year: int | None
    other: int | None
    rig: int | None
    by_setup: bool = False
    first: int | None = None
    second: int | None = None


type _Drawn = tuple[bool, Period, list[Measure]]  # hollow or not, its axis, its nights


def quality(facts: Facts, asked: Asked) -> StatsQuality:
    """Two years overlap on the day of the year, never on the date (contract, "L'unita'")."""
    days = period(facts, asked.year)
    used = [r for r in by_use((s for s in facts.shots if s.date in days), lambda s: s.rig) if r]
    pair = _pair(used, asked) if asked.by_setup else None
    drawn = _by_pair(facts, asked, days, pair) if pair else _by_year(facts, asked, days)
    points = [
        _point(facts, m, axis, second=second)
        for second, axis, measures in drawn
        for m in measures
        if m.median is not None
    ]
    ends = [v for p in points for v in (p.median, p.q1, p.q3) if v is not None]
    sides = [measures for _, _, measures in drawn]
    if pair:  # two setups of one period: neither is the other's year before
        sides = [[m for ms in sides for m in ms]]
    return StatsQuality(
        points=points,
        lines=_lines(points),
        legend=_legend(facts, asked.key, sides),
        axis=axis_of(ends),
        no_airmass=sum(m.no_airmass for _, _, measures in drawn for m in measures),
        rigs=used,
        pair=pair,
    )


def _pair(used: Sequence[int], asked: Asked) -> tuple[int, int] | None:
    """The two setups chosen, or the two most used; never twice the same."""
    if len(used) < 2:
        return None
    first = next((r for r in used if r == asked.first), used[0])
    rest = [r for r in used if r != first]
    return first, next((r for r in rest if r == asked.second), rest[0])


def _by_pair(facts: Facts, asked: Asked, days: Period, pair: tuple[int, int]) -> list[_Drawn]:
    """The same period, one setup over the other."""
    mine = [m for m in facts.measures if m.key == asked.key and m.date in days]
    return [(i == 1, days, [m for m in mine if m.rig == r]) for i, r in enumerate(pair)]


def _by_year(facts: Facts, asked: Asked, days: Period) -> list[_Drawn]:
    """The year, and the whole compared one behind it."""
    mine = [m for m in facts.measures if m.key == asked.key and asked.rig in (None, m.rig)]
    drawn: list[_Drawn] = [(False, days, [m for m in mine if m.date in days])]
    if asked.year is not None and asked.other is not None:
        behind = period(facts, asked.other)
        drawn.append((True, behind, [m for m in mine if m.date in behind]))
    return drawn


def _point(facts: Facts, m: Measure, days: Period, *, second: bool) -> StatsPoint:
    """A night's measure placed on the axis."""
    banded = m.measured >= MIN_QUARTILES
    return StatsPoint(
        date=m.date, x=days.x(m.date), rig=m.rig, second=second, median=m.median or 0.0,
        px=in_pixels(facts, [m]) if m.key != RigMeasure.ECCENTRICITY else None,
        q1=m.q1 if banded else None, q3=m.q3 if banded else None, frames=m.measured,
    )  # fmt: skip


def _lines(points: Iterable[StatsPoint]) -> list[StatsLine]:
    """Each setup's moving median; a hole stays a hole: no line over nights nobody measured."""
    groups: dict[tuple[bool, int | None], list[StatsPoint]] = defaultdict(list)
    for p in points:
        groups[p.second, p.rig].append(p)
    return [
        StatsLine(rig, second, _moving(stretch))
        for (second, rig), mine in groups.items()
        for stretch in _stretches(mine)
        if len(stretch) > 1
    ]


def _moving(stretch: Sequence[StatsPoint]) -> list[tuple[float, float]]:
    """At each night, the median of the nights around it."""
    return [
        (
            p.x,
            median_of(q.median for q in stretch[max(0, i - _SIDE_NIGHTS) : i + _SIDE_NIGHTS + 1]),
        )
        for i, p in enumerate(stretch)
    ]


def _stretches(points: Sequence[StatsPoint]) -> list[list[StatsPoint]]:
    """Consecutive nights without a hole between them."""
    out: list[list[StatsPoint]] = [[]]
    for p in points:
        if out[-1]:
            apart = dt.date.fromisoformat(p.date) - dt.date.fromisoformat(out[-1][-1].date)
            if apart.days > _HOLE_DAYS:
                out.append([])
        out[-1].append(p)
    return out


def _legend(facts: Facts, key: RigMeasure, drawn: Sequence[Sequence[Measure]]) -> list[StatsLegend]:
    """A row per setup drawn, in the page's order of colours."""
    rows = []
    for r in facts.rigs:
        mine = [[m for m in ms if m.rig == r.id and m.median is not None] for ms in drawn]
        if not any(mine):
            continue
        medians = [median(m.median for m in ms) for ms in mine]
        pixels = [None if key == RigMeasure.ECCENTRICITY else in_pixels(facts, ms) for ms in mine]
        before, before_px = (medians[1], pixels[1]) if len(mine) > 1 else (None, None)
        rows.append(StatsLegend(r.id, medians[0], pixels[0], before, before_px))
    return rows


@dataclass(frozen=True, slots=True)
class StatsSkyMonth:
    """The site's sky in a month, mag/arcsec2: Moon below -5 degrees, and over the horizon."""

    month: int
    dark: float | None
    moon: float | None
    nights: int


@dataclass(frozen=True, slots=True)
class StatsSkyHour:
    """The mean moonless sky at an hour of the clock, mag/arcsec2."""

    hour: int
    dark: float
    nights: int


@dataclass(frozen=True, slots=True)
class StatsSky:
    """The site's sky from the frames, whatever the setup: the sky is the place's."""

    dark: float | None  # the median of the moonless nights
    months: list[StatsSkyMonth]
    months_axis: StatsAxis | None
    hours: list[StatsSkyHour]  # in the order of the night
    hours_axis: StatsAxis | None


# The moonless sky hour by hour, of a site's nights between two dates.
_HOURS = """
SELECT h.hour, AVG(h.sqm), COUNT(*) FROM night_sky_hours h JOIN nights n ON n.id = h.night_id
WHERE n.site_id = ? AND n.night_date BETWEEN ? AND ? GROUP BY h.hour
"""


def sky(conn: sqlite3.Connection, facts: Facts, year: int | None) -> StatsSky:
    """Medians of the nights per month; the hours from noon, as the night runs."""
    days = period(facts, year)
    mine = [m for m in facts.measures if m.date in days and m.median is not None]
    dark = [m for m in mine if m.key == RigMeasure.SQM_DARK]
    lit = [m for m in mine if m.key == RigMeasure.SQM_MOON]
    months = [_sky_month(dark, lit, i) for i in range(1, 13)]
    span = (facts.site.id, days.first.isoformat(), days.last.isoformat())
    hours = [StatsSkyHour(*r) for r in conn.execute(_HOURS, span)]
    seen = [v for m in months for v in (m.dark, m.moon) if v is not None]
    return StatsSky(
        dark=median(m.median for m in dark),
        months=months,
        months_axis=axis_of(seen, SKY_PARTS),
        hours=sorted(hours, key=lambda h: (h.hour < 12, h.hour)),
        hours_axis=axis_of([h.dark for h in hours], SKY_PARTS),
    )


def _sky_month(dark: Iterable[Measure], lit: Iterable[Measure], month: int) -> StatsSkyMonth:
    """The medians of a month's nights."""
    ours, moonlit = ([m for m in ms if int(m.date[5:7]) == month] for ms in (dark, lit))
    return StatsSkyMonth(
        month=month,
        dark=median(m.median for m in ours),
        moon=median(m.median for m in moonlit),
        nights=len({m.date for m in (*ours, *moonlit)}),
    )
