"""The report of a period (ricerca-registro.md, "Il report"): what was measured between two nights,
station by station, how good its places are and what the agencies did with it."""

import sqlite3
from calendar import monthrange
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from ..site_of import home_tonight
from . import by_measure, objects, overview, residuals
from .by_measure import Asked
from .published import State
from .register import Kind
from .residuals import Residual, ResidualsSummary

# A row of the register with the night it belongs to.
type _Measured = tuple[str, sqlite3.Row]


class PeriodName(StrEnum):
    """The periods a report is asked of without writing the dates."""

    LAST_MONTH = "last_month"
    THREE_MONTHS = "three_months"
    THIS_YEAR = "this_year"
    LAST_YEAR = "last_year"


@dataclass(frozen=True, slots=True)
class Period:
    """From a night to another, both counted."""

    name: PeriodName
    first: str
    last: str


@dataclass(frozen=True, slots=True)
class ReportCounts:
    """What was measured, and what became of it."""

    nights: int
    objects: int
    measures: int
    confirmed: int
    provisional: int
    rejected: int


@dataclass(frozen=True, slots=True)
class StationReport:
    """What was measured from a station."""

    code: str
    site: str | None  # the user's site with that code
    counts: ReportCounts
    quality: ResidualsSummary | None  # of its places; None: too few residuals


@dataclass(frozen=True, slots=True)
class ObjectReport:
    """What was measured of an object."""

    name: str
    kind: Kind
    nights: int
    measures: int
    state: State


@dataclass(frozen=True, slots=True)
class PeriodReport:
    """The report between two nights."""

    first: str
    last: str
    total: ReportCounts
    stations: Sequence[StationReport]  # the most measures first
    objects: Sequence[ObjectReport]  # the last measured first
    circulars: Sequence[str]  # those of a single object with these measures


def _counts(rows: Sequence[_Measured]) -> ReportCounts:
    """Some measures counted."""
    states = Counter(r["state"] for _, r in rows)
    return ReportCounts(
        len({n for n, _ in rows}), len({r["object_id"] for _, r in rows}), len(rows),
        states[State.CONFIRMED], states[State.PROVISIONAL], states[State.REJECTED],
    )  # fmt: skip


def report(
    conn: sqlite3.Connection, first: date, last: date, station: str | None = None
) -> PeriodReport:
    """What was measured from a night to another, from a station or from all. What the user took out
    of the counts is not in it."""
    begin, end = first.isoformat(), last.isoformat()
    rows: list[_Measured] = [
        (night, r)
        for night, r in overview.counted(conn, objects.listed(conn), station)
        if night is not None and begin <= night <= end
    ]
    ids = {r["id"] for _, r in rows}
    places: dict[str, list[Residual]] = defaultdict(list)
    for r, x in by_measure.judged(by_measure.places(conn, Asked(), True)):
        if r["id"] in ids:
            places[r["station"]].append(x)
    by_station: dict[str, list[_Measured]] = defaultdict(list)
    by_object: dict[int, list[_Measured]] = defaultdict(list)
    for night, r in reversed(rows):
        by_station[r["station"]].append((night, r))
        by_object[r["object_id"]].append((night, r))
    sites = {s["code"]: s["site"] for s in objects.stations(conn)}
    return PeriodReport(
        begin, end, _counts(rows),
        [
            StationReport(code, sites.get(code), _counts(its), residuals.summary(places[code]))
            for code, its in sorted(by_station.items(), key=lambda s: (-len(s[1]), s[0]))
        ],
        [_object(its) for its in by_object.values()],
        sorted({r["published_in"] for _, r in rows if overview.is_circular(r)}),
    )  # fmt: skip


def _object(rows: Sequence[_Measured]) -> ObjectReport:
    """What was measured of an object."""
    counts, (_, r) = _counts(rows), rows[0]
    state = objects.state_of({m["state"] for _, m in rows})
    return ObjectReport(r["name"], Kind(r["kind"]), counts.nights, counts.measures, state)


def periods(conn: sqlite3.Connection) -> list[Period]:
    """The periods as they are tonight at home."""
    today = home_tonight(conn)
    month = today.replace(day=1)
    before = month - timedelta(days=1)
    year = date(today.year, 1, 1)
    spans = {
        PeriodName.LAST_MONTH: (before.replace(day=1), before),
        PeriodName.THREE_MONTHS: (_months_before(today, 3) + timedelta(days=1), today),
        PeriodName.THIS_YEAR: (year, today),
        PeriodName.LAST_YEAR: (date(today.year - 1, 1, 1), year - timedelta(days=1)),
    }
    return [Period(n, a.isoformat(), b.isoformat()) for n, (a, b) in spans.items()]


def _months_before(day: date, months: int) -> date:
    """The same day so many months before, or the last of that month when it is shorter."""
    year, month = divmod(day.year * 12 + day.month - 1 - months, 12)  # [U twelve months a year]
    return date(year, month + 1, min(day.day, monthrange(year, month + 1)[1]))
