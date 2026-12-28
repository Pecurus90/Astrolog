"""What Statistics compares (docs/domini/statistiche.md): a site's nights per setup, their measures,
the weather of every night. All written before by who writes; here they are only read."""

import datetime as dt
import math
import sqlite3
from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import dataclass

from ..db.night_weather import GIVEN_UP
from ..levels import Verdict
from ..units import median
from . import rigs

# Every site with nights: how many, the first, and whether it is home.
_SITES = """
SELECT s.id, s.name, s.is_default, COUNT(DISTINCT n.id) AS nights, MIN(n.night_date) AS opens
FROM sites s JOIN nights n ON n.site_id = s.id JOIN night_rig_shots r ON r.night_id = n.id
GROUP BY s.id ORDER BY s.is_default DESC, nights DESC, s.id
"""
# A site's hours per night, setup, object and filter, with the dark of the night.
_SHOTS = """
SELECT n.night_date, r.rig_id, r.object_id, r.filter_id, r.frames, r.integration_s, m.dark_s
FROM night_rig_shots r JOIN nights n ON n.id = r.night_id
LEFT JOIN night_moons m ON m.night_id = n.id
WHERE n.site_id = ? ORDER BY n.night_date, r.rig_id
"""
# A site's measures per night and setup.
_MEASURES = """
SELECT n.night_date, r.rig_id, r.key, r.measured, r.median, r.q1, r.q3, r.no_airmass
FROM night_rig_measures r JOIN nights n ON n.id = r.night_id WHERE n.site_id = ?
ORDER BY n.night_date, r.rig_id
"""
# The observed weather of every night of a site, shot or not.
_WEATHER = """
SELECT night_date, json_extract(summary_json, '$.transparency') AS transparency,
       json_extract(summary_json, '$.verdict') AS verdict
FROM weather_nights WHERE site_id = ? AND kind = ?
"""
# The mean seeing Meteoblue forecast for a night, kept once it is gone by.
_SEEING = """
SELECT night_date, json_extract(summary_json, '$.seeing_arcsec') FROM weather_nights
WHERE site_id = ? AND source = 'meteoblue' AND summary_json IS NOT NULL AND night_date < ?
"""
# Nights the archive refused for good: no longer waited for.
_REFUSED = f"SELECT n.night_date FROM weather_missing n WHERE n.site_id = ? AND {GIVEN_UP}"  # noqa: S608
# Dates shot from another site: that night you were out, elsewhere.
_ELSEWHERE = """
SELECT DISTINCT n.night_date FROM nights n JOIN night_rig_shots r ON r.night_id = n.id
WHERE n.site_id != ?
"""
# The measured scale of each setup, arcsec per pixel.
_SCALES = "SELECT subject_id, scale_arcsec_px FROM gear_usage WHERE subject = ?"

MIN_QUARTILES = 4  # fewer frames have no band [P ADR 0024]


@dataclass(frozen=True, slots=True)
class StatsSite:
    """A site with nights, one at a time on the page: the good nights are of one place."""

    id: int
    name: str
    home: bool
    nights: int
    opens: str  # its first night


@dataclass(frozen=True, slots=True)
class StatsRig:
    """A setup used at the site; without an id, the frames whose setup is not known."""

    id: int | None
    title: str | None  # as Gear titles it
    slot: int  # its colour and mark: 0 the one with most hours at the site
    scale: float | None  # measured, arcsec per pixel


@dataclass(frozen=True, slots=True)
class Shot:
    """One night's frames of a setup on an object with a filter."""

    date: str
    rig: int | None
    obj: int | None
    filter: int | None
    frames: int
    seconds: float
    dark_s: int | None


@dataclass(frozen=True, slots=True)
class Measure:
    """One measure of a night's setup; `no_airmass` frames measured but left out."""

    date: str
    rig: int | None
    key: str
    measured: int
    median: float | None
    q1: float | None
    q3: float | None
    no_airmass: int


@dataclass(frozen=True, slots=True)
class Weather:
    """The observed sky of a night: Transparency 0-100 and whether it was good. Without one (the
    Sun never set, or no cloud given) the night has arrived all the same, and is not good."""

    transparency: int | None
    good: bool


@dataclass(frozen=True, slots=True)
class Clock:
    """When the page is asked: tonight's date, and the last night the archive can already give."""

    today: dt.date
    settled: str


@dataclass(frozen=True, slots=True)
class Facts:
    """Everything of one site, by night date."""

    site: StatsSite
    clock: Clock
    shots: list[Shot]
    measures: list[Measure]
    weather: dict[str, Weather]
    refused: set[str]
    seeing: dict[str, float]
    elsewhere: set[str]
    rigs: list[StatsRig]

    @property
    def years(self) -> list[int]:
        """The years with nights, oldest first."""
        return sorted({int(s.date[:4]) for s in self.shots})

    def of_rig(self, rig: int | None) -> list[Shot]:
        """The shots of one setup, or of all without one."""
        return [s for s in self.shots if rig is None or s.rig == rig]

    def scale_of(self, rig: int | None) -> float | None:
        """A setup's measured scale, arcsec per pixel; None unknown."""
        return next((r.scale for r in self.rigs if r.id == rig), None)

    def waiting(self, days: Iterable[str]) -> int:
        """How many of these nights the archive has still to give: old enough, not refused, of a
        year with nights (`weather.history.fill` asks no other)."""
        asked = {str(y) for y in self.years}
        return sum(
            d not in self.weather and d not in self.refused
            for d in days
            if self.site.opens <= d <= self.clock.settled and d[:4] in asked
        )


def sites(conn: sqlite3.Connection) -> list[StatsSite]:
    """The sites with nights, home first, then the most used."""
    return [
        StatsSite(r["id"], r["name"], bool(r["is_default"]), r["nights"], r["opens"])
        for r in conn.execute(_SITES)
    ]


def of(conn: sqlite3.Connection, site: StatsSite, kind: str, clock: Clock) -> Facts:
    """`kind`: the observed rows of `weather_nights` (`weather.history.KIND`)."""
    shots = [Shot(*r) for r in conn.execute(_SHOTS, (site.id,))]
    return Facts(
        site=site,
        clock=clock,
        shots=shots,
        measures=[Measure(*r) for r in conn.execute(_MEASURES, (site.id,))],
        weather={
            r["night_date"]: Weather(r["transparency"], r["verdict"] == Verdict.GO)
            for r in conn.execute(_WEATHER, (site.id, kind))
        },
        refused={r[0] for r in conn.execute(_REFUSED, (site.id,))},
        seeing=dict(conn.execute(_SEEING, (site.id, clock.today.isoformat())).fetchall()),
        elsewhere={r[0] for r in conn.execute(_ELSEWHERE, (site.id,))},
        rigs=_rigs(conn, shots),
    )


def _rigs(conn: sqlite3.Connection, shots: Sequence[Shot]) -> list[StatsRig]:
    """The setups of the site with their titles and scales."""
    titles = rigs.titles(conn)
    scales = dict(conn.execute(_SCALES, ("rig",)).fetchall())
    return [
        StatsRig(r, None if r is None else titles.get(r), i, scales.get(r))
        for i, r in enumerate(by_use(shots, lambda s: s.rig))
    ]


def by_use(shots: Iterable[Shot], of_what: Callable[[Shot], int | None]) -> list[int | None]:
    """The setups or the filters of the shots, most hours first; the unknown one last."""
    hours: dict[int | None, float] = {}
    for s in shots:
        hours[of_what(s)] = hours.get(of_what(s), 0.0) + s.seconds
    return sorted(hours, key=lambda x: (x is None, -hours[x], x or 0))


@dataclass(frozen=True, slots=True)
class Period:
    """The days a page compares: a year, a year up to a day, or all of them."""

    first: dt.date
    last: dt.date
    year: int | None  # None: every year

    def __contains__(self, date: str) -> bool:
        """Whether a night date falls inside, both ends included."""
        return self.first.isoformat() <= date <= self.last.isoformat()

    def x(self, date: str) -> float:
        """Where a night falls, 0-1: a year on the day of the year, so that two years overlap."""
        day = dt.date.fromisoformat(date)
        if self.year is not None:
            return round((day.timetuple().tm_yday - 0.5) / _LEAP_DAYS, 5)
        return round((day - self.first).days / max(1, (self.last - self.first).days), 5)

    def days(self) -> list[str]:
        """Every date of the period, in order."""
        count = (self.last - self.first).days + 1
        return [(self.first + dt.timedelta(days=i)).isoformat() for i in range(count)]


# One place per day of a leap year, on every year's axis. [T]
_LEAP_DAYS = dt.date(2024, 12, 31).timetuple().tm_yday


def period(facts: Facts, year: int | None, until: dt.date | None = None) -> Period:
    """A year's days up to tonight, or to `until` in the compared one; every year without one."""
    today = facts.clock.today
    if year is None:
        return Period(dt.date(min(facts.years), 1, 1), today, None)
    last = until or (today if year == today.year else dt.date(year, 12, 31))
    return Period(dt.date(year, 1, 1), last, year)


@dataclass(frozen=True, slots=True)
class StatsAxis:
    """A chart's axis: its ends and the round values to write."""

    low: float
    high: float
    ticks: list[float]


@dataclass(frozen=True, slots=True)
class StatsSpot:
    """A point of a line: 0-1 along the period, and its value."""

    x: float
    value: float


# Round steps of an axis, times a power of ten [D tavola v139, Statistiche:281]
_STEPS = (1.0, 2.0, 2.5, 5.0, 10.0)
AMOUNT_PARTS = 4  # stretches of an axis, about [D tavola v139, Statistiche:343]
SKY_PARTS = 3  # the two small charts of the sky have fewer [D tavola v139, Statistiche:428]


def axis_of(
    values: Collection[float], parts: int = AMOUNT_PARTS, *, zero: bool = False
) -> StatsAxis | None:
    """The round values around the data, about `parts` stretches; from zero for amounts."""
    if not values:
        return None
    low, high = 0.0 if zero else min(values), max(values)
    if math.isclose(low, high):
        high = low + 1
    raw = (high - low) / parts
    power = 10 ** math.floor(math.log10(raw))
    step = next(s * power for s in _STEPS if s * power >= raw * (1 - 1e-9))
    first, last = math.floor(low / step + 1e-9), math.ceil(high / step - 1e-9)
    ticks = [round(i * step, 6) for i in range(first, last + 1)]
    return StatsAxis(ticks[0], ticks[-1], ticks)


def in_pixels(facts: Facts, measures: Iterable[Measure]) -> float | None:
    """The median in pixels, each night on its own setup's scale; None with no scale known."""
    return median(
        m.median / scale
        for m in measures
        if m.median is not None and (scale := facts.scale_of(m.rig))
    )
