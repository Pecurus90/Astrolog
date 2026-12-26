"""The register by numbers (ricerca-registro.md, "Statistiche"): measures by month and by kind, and
what the residuals depend on. What the user took out of the counts is in none of it."""

import math
import sqlite3
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date
from enum import StrEnum
from typing import Any

from ..site_of import home_tonight
from . import by_measure, objects, residuals
from .by_measure import Asked
from .register import AT_STATION, Kind
from .residuals import Residual

# How many bands a factor is split into at most, and how many measures one wants.
BANDS_MOST, BAND_FEWEST = 4, 8  # [T] the root mean square of eight is sure to a quarter
# How many nights are told apart, the last ones.
NIGHTS_MOST = 6  # [T] a card without scrolling
# How sure a difference between two bands must be to be told.
SIGMAS = 2  # [C 95 in a hundred, of a normal scatter]

# The measures of two years, by month.
_BY_MONTH = f"""
SELECT m.object_id, o.kind, CAST(substr(m.at_utc, 1, 4) AS INTEGER) AS year,
  CAST(substr(m.at_utc, 6, 2) AS INTEGER) AS month, COUNT(*) AS measures,
  SUM(substr(m.at_utc, 6, 5) <= :day) AS by_now
FROM register_measures m JOIN register_objects o ON o.id = m.object_id
WHERE {AT_STATION} GROUP BY 1, 2, 3, 4
"""  # noqa: S608 - constant text


class When(StrEnum):
    """Where a month is from today."""

    PAST = "past"
    CURRENT = "current"
    FUTURE = "future"


class Factor(StrEnum):
    """What a residual may depend on."""

    MAGNITUDE = "magnitude"
    ALTITUDE = "altitude"
    SPEED = "speed"
    NIGHT = "night"


@dataclass(frozen=True, slots=True)
class MonthCount:
    """The measures of a month and of the same a year before, each also as a part of the fullest."""

    count: int
    before: int
    share: float
    share_before: float
    when: When


@dataclass(frozen=True, slots=True)
class KindCount:
    """How many objects of a kind."""

    kind: Kind
    objects: int
    measures: int
    share: float  # of the most measured kind


@dataclass(frozen=True, slots=True)
class Band:
    """The residuals of the measures alike in something."""

    low: float | None  # from; None: a night
    high: float | None
    night: str | None
    count: int
    rms: float  # arcseconds
    share: float = 1  # of the widest band


@dataclass(frozen=True, slots=True)
class Dependence:
    """How the residuals go with a factor."""

    factor: Factor
    bands: Sequence[Band]
    best: int | None  # which band, when it is surely better than the worst; None: no difference
    worst: int | None


@dataclass(frozen=True, slots=True)
class RegisterStatistics:
    """The register of a year by numbers."""

    years: Sequence[int]
    year: int | None  # None: nothing measured
    months: Sequence[MonthCount]
    measures: int  # of the year
    measures_before: int
    measures_same_period: int  # of the year before, up to today's day if the year is going
    change: int  # how many more than those
    kinds: Sequence[KindCount]  # the most measured first
    quality: Sequence[Dependence]  # of that year; none: too few residuals


# What each factor is of a place with its residual; None: not known. [U 60 minutes an hour]
_VALUE: Mapping[Factor, Callable[[Mapping[str, Any], Residual], float | None]] = {
    Factor.MAGNITUDE: lambda r, _: r["mag"],
    Factor.ALTITUDE: lambda r, _: r["altitude_deg"],
    Factor.SPEED: lambda _, x: x.speed * 60,  # arcseconds a minute
}


def _when(month: tuple[int, int], today: date) -> When:
    """Where a month is from today."""
    now = (today.year, today.month)
    return When.PAST if month < now else When.CURRENT if month == now else When.FUTURE


def _part(some: float, most: float) -> float:
    """What part of the most some is; nothing of nothing."""
    return some / most if most else 0


def _month_counts(months: Counter[tuple[int, int]], year: int, today: date) -> list[MonthCount]:
    """The months of a year beside those of the one before."""
    pairs = [(months[year, m], months[year - 1, m]) for m in range(1, 13)]
    fullest = max(max(p) for p in pairs)
    return [
        MonthCount(n, was, _part(n, fullest), _part(was, fullest), _when((year, m), today))
        for m, (n, was) in enumerate(pairs, 1)
    ]


def _split(pairs: Sequence[tuple[float, Residual]]) -> list[Band]:
    """The residuals in bands of as many measures each, by the user's own values: a scale set for
    one telescope would leave another's all in one band."""
    pairs = sorted(pairs, key=lambda p: p[0])
    fill = len(pairs) / max(1, min(BANDS_MOST, len(pairs) // BAND_FEWEST))
    groups: list[list[tuple[float, Residual]]] = [[]]
    for k, (v, x) in enumerate(pairs):
        its = groups[-1]
        # equal values stay together, and what is left must fill a band too
        if len(its) >= fill and v > its[-1][0] and len(pairs) - k >= BAND_FEWEST:
            groups.append([])
        groups[-1].append((v, x))
    return _shared(
        Band(its[0][0], its[-1][0], None, len(its), residuals.rms([x for _, x in its]))
        for its in groups
        if its
    )


def _shared(bands: Iterable[Band]) -> list[Band]:
    """The bands, each with its part of the widest."""
    bands = list(bands)
    widest = max([0, *(b.rms for b in bands)])
    return [replace(b, share=_part(b.rms, widest)) for b in bands]


def _by_night(rows: Sequence[tuple[Mapping[str, Any], Residual]]) -> list[Band]:
    """The residuals of the last nights with enough of them, the first first."""
    groups: dict[str, list[Residual]] = defaultdict(list)
    for r, x in rows:
        if r["night"] is not None:
            groups[r["night"]].append(x)
    full = [(n, its) for n, its in sorted(groups.items()) if len(its) >= residuals.FEWEST]
    return _shared(
        Band(None, None, n, len(its), residuals.rms(its)) for n, its in full[-NIGHTS_MOST:]
    )


def _dependence(factor: Factor, bands: Sequence[Band]) -> Dependence | None:
    """Whether the best band is surely better than the worst; None: nothing to compare."""
    if len(bands) < 2:  # [U] two are the fewest to compare
        return None
    order = sorted(range(len(bands)), key=lambda k: bands[k].rms)
    best, worst = bands[order[0]], bands[order[-1]]
    # one sigma of a root mean square of n is it over the root of twice n
    unsure = math.hypot(*(b.rms / math.sqrt(2 * b.count) for b in (best, worst)))
    if worst.rms - best.rms <= SIGMAS * unsure:
        return Dependence(factor, bands, None, None)
    return Dependence(factor, bands, order[0], order[-1])


def _quality(rows: Sequence[tuple[Mapping[str, Any], Residual]]) -> list[Dependence]:
    """What the residuals depend on, of what can be told."""
    out = [_dependence(Factor.NIGHT, _by_night(rows))]
    for factor, value in _VALUE.items():
        pairs = [(v, x) for r, x in rows if (v := value(r, x)) is not None]
        out.append(_dependence(factor, _split(pairs)))
    order = list(Factor)
    return sorted((d for d in out if d is not None), key=lambda d: order.index(d.factor))


def statistics(
    conn: sqlite3.Connection, station: str | None = None, year: int | None = None
) -> RegisterStatistics:
    """The numbers of a year, the last measured if none is asked, from a station or from all."""
    today = home_tonight(conn)
    out = {o.id for o in objects.listed(conn) if o.words.uncounted}
    rows = [
        r
        for r in conn.execute(_BY_MONTH, {"station": station, "day": f"{today:%m-%d}"})
        if r["object_id"] not in out
    ]
    years = sorted({r["year"] for r in rows}, reverse=True)
    year = year if year is not None else next(iter(years), None)
    months: Counter[tuple[int, int]] = Counter()
    measured: Counter[str] = Counter()
    seen: dict[str, set[int]] = defaultdict(set)
    for r in rows:
        months[r["year"], r["month"]] += r["measures"]
        if r["year"] == year:
            measured[r["kind"]] += r["measures"]
            seen[r["kind"]].add(r["object_id"])
    counts = _month_counts(months, year or today.year, today)
    ranked = measured.most_common()
    made = sum(m.count for m in counts)
    # a year still going is beside the same part of the one before
    going = year == today.year
    then = sum(r["by_now" if going else "measures"] for r in rows if r["year"] + 1 == year)
    where, home = objects.zones(conn)
    good = [
        (r | {"night": objects.night(r, where, home)}, x)
        for r, x in by_measure.judged(by_measure.places(conn, Asked(station, None, year), True))
        if r["object_id"] not in out
    ]
    return RegisterStatistics(
        years, year,
        counts, made, sum(m.before for m in counts), then, made - then,
        [KindCount(Kind(kind), len(seen[kind]), n, n / ranked[0][1]) for kind, n in ranked],
        _quality(good),
    )  # fmt: skip


def qualities(
    conn: sqlite3.Connection, station: str | None = None, object_id: int | None = None
) -> dict[int, residuals.ResidualsSummary]:
    """How good the places of each object are, of those with enough to tell."""
    groups: dict[int, list[Residual]] = defaultdict(list)
    for r, x in by_measure.judged(by_measure.places(conn, Asked(station, object_id), True)):
        groups[r["object_id"]].append(x)
    said = {i: residuals.summary(its) for i, its in groups.items()}
    return {i: s for i, s in said.items() if s is not None}
