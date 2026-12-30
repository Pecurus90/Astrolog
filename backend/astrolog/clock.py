"""Time in the database's form, in one place: two forms would be two orders. `DATE-OBS` is UTC
(FITS standard, <https://fits.gsfc.nasa.gov/year2000.html>, 4.4), never fixed by `DATE-LOC`."""

import zoneinfo
from collections.abc import Iterable
from datetime import UTC, date, datetime, time, timedelta
from typing import Literal

from .units import SECONDS_PER_HOUR, UNIX_JD


def iso_z(instant: datetime) -> str:
    """UTC, to the millisecond, with the Z."""
    return instant.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def now_iso() -> str:
    """The current instant in the database's form: UTC, milliseconds, Z."""
    return iso_z(datetime.now(UTC))


def seconds_between(start: datetime, end: datetime) -> float:
    """In UTC: two instants in one zone subtract by the wall clock, an hour off the night it
    changes."""
    return (end.astimezone(UTC) - start.astimezone(UTC)).total_seconds()


def spans_s(spans: Iterable[tuple[datetime, datetime]]) -> float:
    """How long stretches last together, each by `seconds_between`."""
    return sum(seconds_between(a, b) for a, b in spans)


def parse_iso(instant_iso: object) -> datetime | None:
    """An ISO instant as a datetime, a trailing Z read as UTC; empty or malformed: None."""
    if not instant_iso:
        return None
    try:
        return datetime.fromisoformat(str(instant_iso).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def kept(instant_iso: str) -> datetime:
    """An instant the database holds: written by `iso_z`, it always reads."""
    moment = parse_iso(instant_iso)
    assert moment is not None
    return moment


def instant(jd: float) -> datetime:
    """A Julian day as an instant, UTC; also before 1970, where Windows has no timestamps."""
    return datetime.fromtimestamp(0, UTC) + timedelta(jd - UNIX_JD)


def to_jd(at: datetime) -> float:
    """An aware instant as a Julian day, UTC."""
    return (at - datetime.fromtimestamp(0, UTC)) / timedelta(days=1) + UNIX_JD


def elapsed_s(started_iso: object, ended_iso: object) -> float | None:
    """Seconds: a test read lasts three seconds, and zero minutes would say nothing happened.
    `None` for a run still open or an end before the start: a negative is worse than a blank."""
    start, end = parse_iso(started_iso), parse_iso(ended_iso)
    if start is None or end is None:
        return None
    seconds = (end - start).total_seconds()
    return seconds if seconds >= 0 else None


# The frame's night in SQL, for a `GROUP BY`: the column `scan` writes with `night_date` in the
# site's zone.
NIGHT_SQL = "f.local_night"


def night_date(instant_iso: object, tz_name: str | None = None) -> str | None:
    """Noon to noon in the given zone, because the same instant falls on two nights in Rome and in
    Arizona. Without a zone it is read in UTC, the only zone the file knows."""
    moment = in_zone(instant_iso, tz_name)
    if moment is None:
        return None
    try:
        night = night_of(moment)
    except OverflowError:  # the noon before 1 January of year 1
        return None
    # the last day of the calendar has no next noon: its night has no window, no midnight
    return None if night == date.max.isoformat() else night


# A night is looked at from noon of its day, in the site's zone. [P docs/domini/effemeridi.md]
_START_HOUR = 12


def night_of(moment: datetime) -> str:
    """`night_date` of an instant already in the site's zone."""
    # Subtracting on an aware instant works on the wall clock, which is what is needed: local
    # noon, not UTC noon shifted.
    return (moment - timedelta(hours=_START_HOUR)).date().isoformat()


def night_span(moment: datetime) -> tuple[datetime, datetime]:
    """Noon to noon around an aware instant, in its own zone; end excluded."""
    day = (moment - timedelta(hours=_START_HOUR)).date()
    noon = time(_START_HOUR)
    return (
        datetime.combine(day, noon, tzinfo=moment.tzinfo),
        datetime.combine(day + timedelta(days=1), noon, tzinfo=moment.tzinfo),
    )


def local_iso(instant_iso: object, tz_name: str | None = None) -> str | None:
    """ISO with its offset, in UTC without a zone: the page only cuts it, the writer picks the
    zone."""
    moment = in_zone(instant_iso, tz_name or "UTC")
    return None if moment is None else moment.isoformat(timespec="seconds")


RelativeDay = Literal["today", "yesterday"]


def relative_day(
    instant_iso: object, tz_name: str | None, now: str | None = None
) -> RelativeDay | None:
    """The civil day of an instant by the site's clock, said as today or yesterday; None for older
    days or without a zone. Civil, not `night_date`: past midnight it is today."""
    if not tz_name:
        return None
    moment, current = in_zone(instant_iso, tz_name), in_zone(now or now_iso(), tz_name)
    if moment is None or current is None:
        return None
    gap = (current.date() - moment.date()).days
    return "today" if gap == 0 else "yesterday" if gap == 1 else None


def in_zone(instant_iso: object, tz_name: str | None) -> datetime | None:
    """Without an offset it is UTC, as the standard says of `DATE-OBS`."""
    moment = parse_iso(instant_iso)
    if moment is None:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    if not tz_name:
        return moment
    try:
        return moment.astimezone(zoneinfo.ZoneInfo(tz_name))
    # OverflowError: a written-wrong year 9999 pushed past the calendar by the zone
    except (zoneinfo.ZoneInfoNotFoundError, ValueError, OverflowError):
        return None


def midnight_of(night_date_str: str, tz_name: str | None) -> datetime | None:
    """Midnight the day after the night's name, since the Moon moves through it; `None` without
    a zone, because UTC would be another place's sky."""
    if not tz_name:
        return None
    try:
        day = _day_of(night_date_str)
        zone = zoneinfo.ZoneInfo(tz_name)
    except (TypeError, ValueError, zoneinfo.ZoneInfoNotFoundError):
        return None
    # Where the clock changes at midnight (Santiago, Havana) that local hour does not exist:
    # `zoneinfo` resolves it with the earlier offset, an instant of that night all the same.
    return datetime.combine(day + timedelta(days=1), time(0), tzinfo=zone)


def _day_of(night_date_str: str) -> date:
    """The calendar day of a `YYYY-MM-DD` night name."""
    # DTZ007: a date, not an instant.
    return datetime.strptime(night_date_str, "%Y-%m-%d").date()  # noqa: DTZ007


def night_window(night_date_str: str, tz_name: str | None) -> tuple[datetime, float]:
    """(start, true hours): a clock-change night lasts 23 or 25 (`seconds_between`)."""
    return _from_hour(night_date_str, tz_name, _START_HOUR)


def day_window(day: str, tz_name: str | None) -> tuple[datetime, float]:
    """A civil day, midnight to midnight, told as `night_window` tells a night: noon would cut
    the Sun's day in two."""
    return _from_hour(day, tz_name, 0)


def _from_hour(day_iso: str, tz_name: str | None, hour: int) -> tuple[datetime, float]:
    """From an hour of a day to the same hour of the next, in the zone: the start, true hours."""
    zone = zoneinfo.ZoneInfo(tz_name) if tz_name else UTC
    day = _day_of(day_iso)
    starts = datetime.combine(day, time(hour), tzinfo=zone)
    ends = datetime.combine(day + timedelta(days=1), time(hour), tzinfo=zone)
    return starts, seconds_between(starts, ends) / SECONDS_PER_HOUR
