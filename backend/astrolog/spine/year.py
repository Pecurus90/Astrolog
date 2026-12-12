"""The year so far, for the Dashboard (board v79): nights, hours, a bar per month beside the year
before and the share of each filter, with its piece of the ring."""

import calendar
import datetime as dt
import sqlite3
from dataclasses import dataclass
from enum import StrEnum

from ..vocab.filters import Passband
from . import counts, filters_used
from .night_criteria import NO_FILTER

# Same frames as the Nights page: inside a night, copies left out. Two sites on one date make one
# night, so the year counts dates, not night rows.
_PER_DATE = f"""
SELECT n.night_date AS night_date, {counts.AGGREGATE}, {counts.UNTIMED}
FROM frames f JOIN nights n ON {counts.of(counts.Subject.NIGHT)}
WHERE {counts.COUNTED} AND n.night_date BETWEEN ? AND ?
GROUP BY n.night_date
"""  # noqa: S608 - our columns

# The year's time per filter, the frames naming none in their own row (`filter_id` NULL).
_PER_FILTER = f"""
SELECT x.name AS name, x.passband AS passband, {counts.AGGREGATE}, {counts.UNTIMED}
FROM frames f JOIN nights n ON {counts.of(counts.Subject.NIGHT)}
LEFT JOIN filters x ON x.id = f.filter_id
WHERE {counts.COUNTED} AND n.night_date BETWEEN ? AND ?
GROUP BY f.filter_id
ORDER BY integration_s DESC, {filters_used.order_by("x")}
"""  # noqa: S608 - our columns


@dataclass(frozen=True, slots=True)
class Month:
    """One month of the year: frames, integration and untimed frames, last year's, bar heights.
    Also whether it is the current month or still to come."""

    month: int
    frames: int
    integration_s: int
    untimed: int
    previous_s: int
    bar: float
    previous_bar: float
    current: bool
    future: bool


@dataclass(frozen=True, slots=True)
class FilterShare:
    """One filter's share of the year: frames, integration, untimed frames, percent and ring arc."""

    name: str
    passband: str
    frames: int
    integration_s: int
    untimed: int
    share_pct: int
    ring_from: float
    ring_to: float


class RowKind(StrEnum):
    """What a row of the year's filter list stands for: a filter, the others summed, or no
    filter."""

    FILTER = "filter"
    OTHERS = "others"
    NO_FILTER = "no_filter"


@dataclass(frozen=True, slots=True)
class FilterRow:
    """One row of the year's filter list: kind, name, passbands, integration, share and how many
    filters it holds."""

    kind: RowKind
    name: str
    passbands: list[str]
    integration_s: int
    share_pct: int
    count: int


# At most six rows: past five named, the first four and "altri N" (Dashboard stati H2).
_NAMED_ROWS = 5  # [D tavola v81, Dashboard:558]


@dataclass(frozen=True, slots=True)
class Year:
    """A year of the archive: nights, frames, integration, monthly bars, comparison with the last,
    and the filters' shares."""

    year: int
    previous_year: int
    until: str
    nights: int
    frames: int
    integration_s: int
    untimed: int
    per_night_s: int | None
    per_month: float
    months: list[Month]
    previous_same_period_s: int
    previous_known: bool
    vs_previous_s: int
    filters: list[FilterShare]
    rows: list[FilterRow]


def _row(f: FilterShare) -> FilterRow:
    """One filter's share as a row of the list beside the ring."""
    kind = RowKind.NO_FILTER if f.name == NO_FILTER else RowKind.FILTER
    return FilterRow(kind, f.name, [f.passband], f.integration_s, f.share_pct, 1)


def _rows(shares: list[FilterShare]) -> list[FilterRow]:
    """The list beside the ring: past five named filters the rest in one row, its hours and
    share summed; the frames naming none stay last."""
    named = [f for f in shares if f.name != NO_FILTER]
    rest = [_row(f) for f in shares if f.name == NO_FILTER]
    if len(named) <= _NAMED_ROWS:
        return [_row(f) for f in named] + rest
    others = named[_NAMED_ROWS - 1 :]
    summed = FilterRow(
        RowKind.OTHERS,
        "",
        [f.passband for f in others],
        sum(f.integration_s for f in others),
        sum(f.share_pct for f in others),
        len(others),
    )
    return [_row(f) for f in named[: _NAMED_ROWS - 1]] + [summed] + rest


def _per_date(conn: sqlite3.Connection, first: dt.date, last: dt.date) -> dict[str, sqlite3.Row]:
    """Frames, integration seconds and untimed frames per night date, both dates included."""
    rows = conn.execute(_PER_DATE, (first.isoformat(), last.isoformat()))
    return {r["night_date"]: r for r in rows}


def _by_month(shot: dict[str, sqlite3.Row], column: str = "integration_s") -> list[int]:
    """One column per night date summed into twelve months, January first, rounded."""
    sums = [0.0] * 12
    for date, r in shot.items():
        sums[int(date[5:7]) - 1] += r[column]
    return [round(s) for s in sums]


def _same_day_before(today: dt.date) -> dt.date:
    """The same day a year before; February 29 falls on the 28th."""
    day = min(today.day, calendar.monthrange(today.year - 1, today.month)[1])
    return dt.date(today.year - 1, today.month, day)


def _months(shot: dict[str, sqlite3.Row], then: list[int], today: dt.date) -> list[Month]:
    """The bars on the fullest month of both years: the comparison reads at a glance."""
    now = _by_month(shot)
    frames, untimed = _by_month(shot, "frames"), _by_month(shot, "untimed")
    top = max([*now, *then, 1])
    return [
        Month(
            month=i + 1,
            frames=frames[i],
            integration_s=now[i],
            untimed=untimed[i],
            previous_s=then[i],
            bar=round(now[i] / top, 3),
            previous_bar=round(then[i] / top, 3),
            current=i + 1 == today.month,
            future=i + 1 > today.month,
        )
        for i in range(12)
    ]


def _filters(conn: sqlite3.Connection, today: dt.date) -> list[FilterShare]:
    """Each filter's time and share, the most shot first, no filter last (as the night's
    measures). On exact seconds: rounded one by one, two of 300.6 s make 602 of 601."""
    rows = conn.execute(_PER_FILTER, (dt.date(today.year, 1, 1).isoformat(), today.isoformat()))
    named: list[tuple[str, str, sqlite3.Row]] = []
    none: sqlite3.Row | None = None
    for r in rows:
        if r["name"] is None:
            none = r
        elif r["integration_s"] > 0:
            named.append((r["name"], r["passband"], r))
    if none is not None and none["integration_s"] > 0:
        named.append((NO_FILTER, Passband.UNKNOWN.value, none))
    total = sum(r["integration_s"] for _, _, r in named)
    pcts = _shares([r["integration_s"] for _, _, r in named], total)
    shares, done = [], 0.0
    last = len(named) - 1
    for i, ((name, band, r), pct) in enumerate(zip(named, pcts, strict=True)):
        seconds = r["integration_s"]
        start = done * 100 / total
        done += seconds
        end = 100.0 if i == last else done * 100 / total
        shares.append(
            FilterShare(
                name, band, r["frames"], round(seconds), r["untimed"], pct,
                round(start, 3), round(end, 3),
            )
        )  # fmt: skip
    return shares


def _shares(parts: list[float], total: float) -> list[int]:
    """Whole percents that add up to 100: the leftover points go to the largest remainders
    (Hamilton's method), so the list and the ring never say 99 or 101."""
    if not total:
        return [0] * len(parts)
    exact = [p * 100 / total for p in parts]
    whole = [int(e) for e in exact]
    by_remainder = sorted(range(len(parts)), key=lambda i: exact[i] - whole[i], reverse=True)
    for i in by_remainder[: 100 - sum(whole)]:
        whole[i] += 1
    return whole


def of(conn: sqlite3.Connection, today: dt.date) -> Year:
    """From January 1 to `today`, the night date of now at home. A night with frames but no timed
    frame is a night all the same."""
    shot = _per_date(conn, dt.date(today.year, 1, 1), today)
    total = round(sum(r["integration_s"] for r in shot.values()))
    previous = today.year - 1
    before = _per_date(conn, dt.date(previous, 1, 1), dt.date(previous, 12, 31))
    period_before = round(
        sum(
            r["integration_s"]
            for d, r in before.items()
            if d <= _same_day_before(today).isoformat()
        )
    )
    # At least a whole month: one night on the first of January is one a month, not thirty-one.
    months = max(1.0, today.month - 1 + today.day / calendar.monthrange(today.year, today.month)[1])
    shares = _filters(conn, today)
    return Year(
        year=today.year,
        previous_year=previous,
        until=today.isoformat(),
        nights=len(shot),
        frames=sum(r["frames"] for r in shot.values()),
        integration_s=total,
        untimed=sum(r["untimed"] for r in shot.values()),
        per_night_s=round(total / len(shot)) if shot else None,
        per_month=round(len(shot) / months, 1),
        months=_months(shot, _by_month(before), today),
        previous_same_period_s=period_before,
        previous_known=bool(before),
        vs_previous_s=total - period_before,
        filters=shares,
        rows=_rows(shares),
    )
