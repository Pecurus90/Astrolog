"""The drawn pages of a period's report (ricerca-registro.md, "Il report"): when it was worked, the
objects worth a page of their own, how sure the places are, where the stations stand."""

import sqlite3
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum
from typing import Any

from ..clock import parse_iso
from ..units import quantile
from . import by_measure, elements, objects, overview, ranking, residuals, statistics
from .by_measure import TargetDot
from .elements import OrbitSaid
from .objects import LightCurve, Seen
from .published import State
from .ranking import Standing
from .register import Kind
from .report_issue import STARS_MOST
from .residuals import Residual, ResidualsSummary
from .statistics import Dependence, Factor, KindCount

# A row of the register with the night it belongs to.
type Measured = tuple[str, sqlite3.Row]

# How many objects have a page of their own when the user picks none.
STARS_PROPOSED = 4  # [P ricerca-registro.md, "Il report"]
# How many years of calendar are drawn: more would be a page of dots.
CALENDARS_MOST = 3  # [T]
# How many months are drawn a bar each; a longer period, a bar a year.
MONTHS_MOST = 24  # [T] a bar of six millimetres on paper
# Up to how many nights are drawn a bar each, with no calendar: it would be all but empty.
NIGHTS_MOST = 62  # [T] two months
LEVELS = 4  # [T] the shades of a worked night an eye tells apart on paper
# Days in a week.
_DAYS = 7  # [U]


class StarReason(StrEnum):
    """StarReason an object has a page of its own."""

    CHOSEN = "chosen"
    PRIORITY = "priority"
    CIRCULAR = "circular"
    MEASURES = "measures"


@dataclass(frozen=True, slots=True)
class WorkBar:
    """The measures of a night, of a month when `day` is null, of a year when `month` is too; and of
    the same a year before."""

    year: int
    month: int | None
    day: int | None
    count: int
    before: int
    share: float  # of the highest bar
    share_before: float
    top: float  # the higher of the two: its number stands over it
    x: float  # where it begins and how wide its place is, as parts of the drawing's width
    width: float


@dataclass(frozen=True, slots=True)
class CalendarNight:
    """A night on the calendar of its year: a column a week, a row a day from Monday."""

    night: str
    column: int
    row: int
    count: int
    level: int  # 0: not worked; 4: among the busiest quarter


@dataclass(frozen=True, slots=True)
class CalendarYear:
    """The nights of a year that are in the period."""

    year: int
    nights: Sequence[CalendarNight]


@dataclass(frozen=True, slots=True)
class Activity:
    """When it was worked."""

    bars: Sequence[WorkBar]
    calendars: Sequence[CalendarYear]  # the last years of the period
    kinds: Sequence[KindCount]


@dataclass(frozen=True, slots=True)
class StarPage:
    """An object worth a page of its own."""

    id: int
    name: str
    kind: Kind
    why: StarReason
    nights: int
    measures: int
    first: str  # its nights in the period
    last: str
    confirmed: int  # its measures by state
    provisional: int
    rejected: int
    circulars: Sequence[str]
    quality: ResidualsSummary | None
    orbit: OrbitSaid | None  # where it was at its last measure
    curves: Sequence[LightCurve]  # the most measured band first


@dataclass(frozen=True, slots=True)
class Precision:
    """How sure the places of the period are."""

    dots: Sequence[TargetDot]
    shown_arcsec: float
    summary: ResidualsSummary | None  # None: too few residuals
    bands: Sequence[Dependence]  # by magnitude and altitude, where they can be told


@dataclass(frozen=True, slots=True)
class ReportPages:
    """What a report draws."""

    activity: Activity
    stars: Sequence[StarPage]
    precision: Precision
    standing: Standing  # of the year the period ends in


# A bar's place in time: a night, a month or a year.
type _Slot = tuple[int, int | None, int | None]


def _short(first: date, last: date) -> bool:
    """Whether a period is drawn night by night."""
    return (last - first).days < NIGHTS_MOST


def _slot(night: str, first: date, last: date) -> _Slot:
    """The bar a night goes in."""
    year, month, day = (int(n) for n in night.split("-"))
    if _short(first, last):
        return year, month, day
    long = (last.year - first.year) * 12 + last.month - first.month >= MONTHS_MOST  # [U]
    return year, None if long else month, None


def _year_after(night: str) -> str:
    """The same night a year later; the 29 February is the 28."""
    after = f"{int(night[:4]) + 1:04}{night[4:]}"
    return after.replace("-02-29", "-02-28")


def _bars(all_rows: Iterable[Measured], first: date, last: date) -> list[WorkBar]:
    """The period in bars, each beside the same nights a year before."""
    begin, end = first.isoformat(), last.isoformat()
    inside: Counter[_Slot] = Counter()
    before: Counter[_Slot] = Counter()
    for night, _ in all_rows:
        for at, count in ((night, inside), (_year_after(night), before)):
            if begin <= at <= end:
                count[_slot(at, first, last)] += 1
    days = ((first + timedelta(days=k)).isoformat() for k in range((last - first).days + 1))
    keys = list(dict.fromkeys(_slot(d, first, last) for d in days))
    highest = max(max(inside[k], before[k]) for k in keys)
    out = []
    for at, k in enumerate(keys):
        now, then = (statistics.part(n, highest) for n in (inside[k], before[k]))
        wide = 1 / len(keys)
        out.append(WorkBar(*k, inside[k], before[k], now, then, max(now, then), at * wide, wide))
    return out


def _calendars(rows: Sequence[Measured], first: date, last: date) -> list[CalendarYear]:
    """The nights of the last years of a period, darker the more was measured: by quarters of the
    nights worked, or one night of a long series would pale all the others."""
    if _short(first, last):
        return []
    worked = Counter(night for night, _ in rows)
    counts = sorted(worked.values())
    edges = [quantile(counts, k / LEVELS) for k in range(1, LEVELS)] if counts else []
    out = []
    for year in range(max(first.year, last.year - CALENDARS_MOST + 1), last.year + 1):
        start, stop = max(first, date(year, 1, 1)), min(last, date(year, 12, 31))
        shift = date(year, 1, 1).weekday()
        nights = []
        for k in range((stop - start).days + 1):
            night = start + timedelta(days=k)
            column, row = divmod(night.timetuple().tm_yday - 1 + shift, _DAYS)
            count = worked[night.isoformat()]
            level = 1 + sum(count > e for e in edges) if count else 0
            nights.append(CalendarNight(night.isoformat(), column, row, count, level))
        out.append(CalendarYear(year, nights))
    return out


def _kinds(rows: Sequence[Measured]) -> list[KindCount]:
    """The measures of the period by kind, the most measured first."""
    measured = Counter(r["kind"] for _, r in rows).most_common()
    return [
        KindCount(
            Kind(kind), len({r["object_id"] for _, r in rows if r["kind"] == kind}), n,
            n / measured[0][1],
        )
        for kind, n in measured
    ]  # fmt: skip


def _proposed(
    seen: Mapping[int, Seen], by_object: Mapping[int, Sequence[Measured]], chosen: Sequence[str]
) -> list[tuple[int, StarReason]]:
    """The objects with a page: the user's, else those with priority, then those in a circular, then
    the most measured."""
    named = {seen[i].name: i for i in by_object}
    mine = [named[n] for n in dict.fromkeys(chosen) if n in named][:STARS_MOST]
    if mine:
        return [(i, StarReason.CHOSEN) for i in mine]

    def why(i: int) -> StarReason:
        if seen[i].words.priority:
            return StarReason.PRIORITY
        published = any(overview.is_circular(r) for _, r in by_object[i])
        return StarReason.CIRCULAR if published else StarReason.MEASURES

    order = list(StarReason)
    ranked = sorted(by_object, key=lambda i: (order.index(why(i)), -len(by_object[i]), i))
    return [(i, why(i)) for i in ranked[:STARS_PROPOSED]]


def _star(
    conn: sqlite3.Connection,
    object_id: int,
    why: StarReason,
    rows: Sequence[Measured],
    places: Sequence[Residual],
) -> StarPage:
    """An object's page: its orbit when it was last measured, or its light."""
    _, r = rows[-1]
    nights = sorted({night for night, _ in rows})
    ids = {m["id"] for _, m in rows}
    states = Counter(m["state"] for _, m in rows)
    light = objects.curves(m for m in objects.measures(conn, object_id, True) if m["id"] in ids)
    at = parse_iso(r["at_utc"])
    assert at is not None  # the register writes it
    return StarPage(
        object_id, r["name"], Kind(r["kind"]), why, len(nights), len(rows), nights[0], nights[-1],
        states[State.CONFIRMED], states[State.PROVISIONAL], states[State.REJECTED],
        sorted({m["published_in"] for _, m in rows if overview.is_circular(m)}),
        residuals.summary(places), elements.of(conn, object_id, at).orbit,
        sorted(light, key=lambda c: -len(c.points)),
    )  # fmt: skip


def _precision(good: Sequence[tuple[dict[str, Any], Residual]]) -> Precision:
    """The places of the period around their orbits, and what they depend on."""
    told = statistics.quality(good)
    return Precision(
        by_measure.target(good), by_measure.SHOWN, residuals.summary([x for _, x in good]),
        [d for d in told if d.factor in (Factor.MAGNITUDE, Factor.ALTITUDE)],
    )  # fmt: skip


def pages(  # noqa: PLR0913
    conn: sqlite3.Connection,
    all_rows: Sequence[Measured],
    good: Sequence[tuple[dict[str, Any], Residual]],
    first: date,
    last: date,
    station: str | None,
    chosen: Sequence[str],
) -> ReportPages:
    """What a report draws, from every measure counted and the places judged in the period."""
    begin, end = first.isoformat(), last.isoformat()
    rows = [(night, r) for night, r in all_rows if begin <= night <= end]
    by_object: dict[int, list[Measured]] = {}
    for m in rows:
        by_object.setdefault(m[1]["object_id"], []).append(m)
    seen = {o.id: o for o in objects.listed(conn)}
    stars = [
        _star(conn, i, why, by_object[i], [x for r, x in good if r["object_id"] == i])
        for i, why in _proposed(seen, by_object, chosen)
    ]
    return ReportPages(
        Activity(_bars(all_rows, first, last), _calendars(rows, first, last), _kinds(rows)),
        stars, _precision(good), ranking.standing(conn, last.year, station),
    )  # fmt: skip
