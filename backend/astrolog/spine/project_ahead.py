"""Each project's group and next night (planner.md, "La pagina Progetti"), written once a day or
at a gesture after its good months (`project_seasons`); Progetti reads them."""

import datetime as dt
import json
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from ..clock import midnight_of, night_date, night_window
from ..db import config
from ..ephemeris import moon, sun
from ..ephemeris.target import Night, Target, target_night
from ..site_of import Site, home_site
from ..vocab.filters import MoonBand
from . import project_frames, project_seasons

# Raised when a group or a night is computed another way: every row is rewritten.
VERSION = 2  # [T] a counter, not a rule
# [P docs/domini/planner.md, "La pagina Progetti": the next night, within a year]
HORIZON_NIGHTS = 366

COLUMNS = (
    "project_id", "basis", "grp", "back_month", "stalled_since", "stalled_first",
    "stalled_last", "stalled_for_months", "next_night", "next_visible_s",
)  # fmt: skip


class Group(StrEnum):
    RUNNING = "running"
    WAITING = "waiting"
    STALLED = "stalled"
    FINISHED = "finished"


@dataclass(frozen=True, slots=True)
class Standing:
    group: Group
    back_month: int | None = None
    stalled_since: dt.date | None = None
    stalled_months: tuple[str, str] | None = None  # first and last month of the empty run, YYYY-MM
    stalled_for_months: int | None = None  # "fermo da": whole months from `stalled_since` to today


def whole_months(since: dt.date, today: dt.date) -> int:
    """Calendar months: 2 March to 1 April is none, to 2 April one."""
    months = (today.year - since.year) * 12 + today.month - since.month
    return max(months - (today.day < since.day), 0)


def _runs(good: Sequence[bool]) -> list[list[int]]:
    """Cyclic runs of good months, 1-12: December and January touch."""
    runs = []
    for start in range(12):
        if not good[start] or good[start - 1]:
            continue
        run, i = [], start
        while good[i] and len(run) < 12:
            run.append(i + 1)
            i = (i + 1) % 12
        runs.append(run)
    return runs


def _last_passed(runs: list[list[int]], today: dt.date) -> tuple[dt.date, dt.date] | None:
    """The run that ended last before this month: its first and last month."""
    best: tuple[dt.date, dt.date] | None = None
    for run in runs:
        first, last = run[0], run[-1]
        end_year = today.year if last < today.month else today.year - 1
        start_year = end_year if first <= last else end_year - 1
        end = dt.date(end_year, last, 1)
        if best is None or end > best[1]:
            best = (dt.date(start_year, first, 1), end)
    return best


def group_of(
    good: Sequence[bool] | None, today: dt.date, since: dt.date, *, finished: bool
) -> Standing:
    """`since`: the last counted night, or the creation. Without months (no home site) only
    running or finished (planner.md, "Sito mancante")."""
    if finished:
        return Standing(Group.FINISHED)
    if good is None or all(good) or good[today.month - 1]:
        return Standing(Group.RUNNING)
    runs = _runs(good)
    passed = _last_passed(runs, today)
    if passed is not None and since < passed[0]:
        first, last = (d.isoformat()[:7] for d in passed)
        return Standing(
            Group.STALLED,
            stalled_since=since,
            stalled_months=(first, last),
            stalled_for_months=whole_months(since, today),
        )
    ahead = [r[0] for r in runs]
    back = min(ahead, key=lambda m: (m - today.month) % 12, default=None)
    return Standing(Group.WAITING, back_month=back)


@dataclass(frozen=True, slots=True)
class _Ask:
    """What one project's next night depends on."""

    target: Target
    sky: sun.Sky
    avoid: tuple[tuple[int, int], ...]  # (distance, half days) of each band of its filters

    def apart_deg(self, age: float) -> float:
        """The most lenient band that night: one of its filters can shoot."""
        return min(moon.avoidance_deg(d, w, age) for d, w in self.avoid)


class _Nights:
    """One site's nights, shared by every project of the round: the Sun and the Moon are the
    expensive part."""

    def __init__(self, site: Site, prefs: config.Preferences) -> None:
        self.site = site
        self.floor = config.moon_rule(prefs).floor_deg
        self.min_alt = prefs.planner_alt_deg
        self.cache: dict[str, tuple[Night, list[sun.SkyBand], moon.MoonNight, float]] = {}

    def of(self, day: str) -> tuple[Night, list[sun.SkyBand], moon.MoonNight, float]:
        if day not in self.cache:
            s = self.site
            start, hours = night_window(day, s.timezone)
            bands = sun.night_bands(start, s.latitude, s.longitude, hours=hours)
            track = moon.night_track(start, s.latitude, s.longitude, hours=hours)
            midnight = midnight_of(day, s.timezone) or start
            age = moon.ages_days([midnight])[0]
            self.cache[day] = (Night(start, hours, s.latitude, s.longitude), bands, track, age)
        return self.cache[day]

    def visible_s(self, ask: _Ask, day: str) -> int:
        """Far enough from the Moon at midnight, the whole allowed sky; nearer, only where the
        Moon is under the rule's floor (ADR 0034)."""
        night, bands, track, age = self.of(day)
        sky = sun.sky_spans(bands, ask.sky)
        site = (self.site.latitude, self.site.longitude)
        midnight = midnight_of(day, self.site.timezone) or night.start
        apart = moon.separations_deg([midnight], ask.target.ra_deg, ask.target.dec_deg, site)[0]
        if apart < ask.apart_deg(age):
            sky = moon.dark_spans(track, sky, self.floor).moonless
        seen = target_night(ask.target, night, sky=sky, min_altitude_deg=self.min_alt, horizon=None)
        return seen.visible_s


def _next_night(nights: _Nights, ask: _Ask, tonight: dt.date, need_s: int) -> tuple[str, int]:
    for k in range(HORIZON_NIGHTS):
        day = (tonight + dt.timedelta(days=k)).isoformat()
        seconds = nights.visible_s(ask, day)
        if seconds >= need_s:
            return day, seconds
    return "", 0


def _ask(target: Target, bands: frozenset[MoonBand] | None, prefs: config.Preferences) -> _Ask:
    avoid = tuple(config.moon_avoidance(prefs, b) for b in sorted(bands or {MoonBand.BROAD}))
    return _Ask(target, project_seasons.darkest(bands, prefs), avoid)


def _months(conn: sqlite3.Connection) -> dict[int, list[bool]]:
    out: dict[int, list[bool]] = {}
    for r in conn.execute("SELECT project_id, month, good FROM project_seasons ORDER BY 1, 2"):
        out.setdefault(r[0], []).append(bool(r[2]))
    return out


def _since(row: sqlite3.Row, last: str | None, tz: str | None) -> dt.date:
    created = night_date(row["created_at"], tz) or row["created_at"][:10]
    return dt.date.fromisoformat(max(created, last or ""))


def _row(
    standing: Standing, basis: str, pid: int, night: tuple[str, int] | None
) -> tuple[object, ...]:
    stalled = standing.stalled_months or (None, None)
    since = standing.stalled_since.isoformat() if standing.stalled_since else None
    day, seconds = night if night and night[0] else (None, None)
    return (
        pid, basis, standing.group.value, standing.back_month, since, *stalled,
        standing.stalled_for_months, day, seconds,
    )  # fmt: skip


def follow(conn: sqlite3.Connection, today: dt.date) -> int:
    """The good months first, then the rows whose inputs moved; how many were written."""
    project_seasons.refresh(conn, today)
    return refresh(conn, today)


def refresh(conn: sqlite3.Connection, today: dt.date) -> int:
    site = home_site(conn)
    prefs = config.read(conn)
    tz = site.timezone if site else None
    months = _months(conn)
    centres = project_seasons.centres(conn)
    bands = project_seasons.goal_bands(conn)
    last = dict(conn.execute(project_frames.LAST_NIGHTS).fetchall())
    written = dict(conn.execute("SELECT project_id, basis FROM project_ahead").fetchall())
    keys = [getattr(prefs, k) for k in sorted(config.AHEAD_KEYS)]
    place = None if site is None else (site.latitude, site.longitude, site.timezone)
    nights = _Nights(site, prefs) if site and site.timezone else None
    rows = []
    for r in conn.execute("SELECT id, created_at, finished_at FROM projects"):
        pid, target = r["id"], centres.get(r["id"])
        since = _since(r, last.get(pid), tz)
        standing = group_of(months.get(pid), today, since, finished=r["finished_at"] is not None)
        basis = json.dumps([
            VERSION, today.isoformat(), place, keys, months.get(pid), since.isoformat(),
            standing.group.value, None if target is None else (target.ra_deg, target.dec_deg),
            sorted(bands.get(pid, ())),
        ])  # fmt: skip
        if written.get(pid) == basis:
            continue
        night = None
        if standing.group == Group.RUNNING and nights and target:
            ask = _ask(target, bands.get(pid), prefs)
            night = _next_night(nights, ask, today, prefs.planner_min_min * 60)
        rows.append(_row(standing, basis, pid, night))
    _upsert(conn, rows)  # a deleted project takes its row with it (ON DELETE CASCADE)
    return len(rows)


def _upsert(conn: sqlite3.Connection, rows: list[tuple[object, ...]]) -> None:
    marks = ", ".join("?" * len(COLUMNS))  # segnaposto-ok: the columns, not the rows
    conn.executemany(
        f"INSERT OR REPLACE INTO project_ahead({', '.join(COLUMNS)}) VALUES({marks})",
        rows,
    )
