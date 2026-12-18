"""Each project's group, kind, window and next night (planner.md, "La pagina Progetti"), written
once a day or at a gesture after its good months (`project_seasons`); Progetti reads them."""

import datetime as dt
import json
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from ..clock import night_date
from ..db import config
from ..site_of import home_site
from ..vocab.filters import MoonBand, Shooting
from . import project_frames, project_seasons, project_tonight
from .project_sky import Ask, Nights, ask_of

# Raised when a group or a night is computed another way: every row is rewritten.
VERSION = 3  # [T] a counter, not a rule
# How many nights ahead the next good night is searched.
# [P docs/domini/planner.md, "La pagina Progetti": the next night, within a year]
HORIZON_NIGHTS = 366

# Columns of a project's look ahead: when it stalled, its next good night, its window.
COLUMNS = (
    "project_id", "basis", "grp", "back_month", "stalled_since", "stalled_first",
    "stalled_last", "stalled_for_months", "next_night", "next_visible_s", "shooting",
    "window_until",
)  # fmt: skip


class Group(StrEnum):
    """Where a project stands looking ahead: running, waiting, stalled or finished."""

    RUNNING = "running"
    WAITING = "waiting"
    STALLED = "stalled"
    FINISHED = "finished"


@dataclass(frozen=True, slots=True)
class Standing:
    """A project's standing ahead: its group, the month it comes back, and since when it stalled."""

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
    running or finished (planner.md, "Nessun sito")."""
    if finished:
        return Standing(Group.FINISHED)
    if good is None or all(good) or good[today.month - 1]:
        return Standing(Group.RUNNING)
    passed = _last_passed(_runs(good), today)
    if passed is not None and since < passed[0]:
        first, last = (d.isoformat()[:7] for d in passed)
        return Standing(
            Group.STALLED,
            stalled_since=since,
            stalled_months=(first, last),
            stalled_for_months=whole_months(since, today),
        )
    return Standing(Group.WAITING, back_month=back_month(good, today.month))


def back_month(good: Sequence[bool], month: int) -> int | None:
    """Out of season: the first month of the next good run, "in attesa, da". In season or never
    good: None."""
    if good[month - 1]:
        return None
    ahead = [r[0] for r in _runs(good)]
    return min(ahead, key=lambda m: (m - month) % 12, default=None)


def shooting_of(bands: frozenset[MoonBand] | None) -> Shooting | None:
    """The kind of shooting its goal filters ask: "banda larga", "stretta", or both."""
    if not bands:
        return None
    broad = MoonBand.BROAD in bands
    if broad and len(bands) > 1:
        return Shooting.MIXED
    return Shooting.BROADBAND if broad else Shooting.NARROWBAND


def best_run(good: Sequence[bool]) -> tuple[int, int] | None:
    """Best period (the Piano panel's good months, Planner v139): first and last month of the
    longest run, the earlier on a tie. Every month or none: None, the words say it."""
    runs = _runs(good)
    if not runs:
        return None
    run = max(runs, key=len)
    return run[0], run[-1]


def window_until(good: Sequence[bool] | None, month: int) -> int | None:
    """The last good month of the season this month is in: "finestra fino a". Never good, always
    good, or out of season: no end to tell."""
    if good is None:
        return None
    for run in _runs(good):
        if month in run:
            return run[-1]
    return None


def _next_night(nights: Nights, ask: Ask, tonight: dt.date, need_s: int) -> tuple[str, int]:
    """First night from tonight, within the horizon, visible at least `need_s` seconds: (date,
    seconds), or ("", 0)."""
    for k in range(HORIZON_NIGHTS):
        day = (tonight + dt.timedelta(days=k)).isoformat()
        seconds = nights.seen(ask, day).visible_s
        if seconds >= need_s:
            return day, seconds
    return "", 0


def _months(conn: sqlite3.Connection) -> dict[int, list[bool]]:
    """Each project's written good-month flags, January first."""
    out: dict[int, list[bool]] = {}
    for r in conn.execute("SELECT project_id, month, good FROM project_seasons ORDER BY 1, 2"):
        out.setdefault(r[0], []).append(bool(r[2]))
    return out


def _since(row: sqlite3.Row, last: str | None, tz: str | None) -> dt.date:
    """A project's last counted night, or its creation night if later."""
    created = night_date(row["created_at"], tz) or row["created_at"][:10]
    return dt.date.fromisoformat(max(created, last or ""))


def _row(
    standing: Standing, basis: str, pid: int, night: tuple[str, int] | None, kind: tuple
) -> tuple[object, ...]:
    """One `project_ahead` row in `COLUMNS` order from a project's standing, night and kind."""
    stalled = standing.stalled_months or (None, None)
    since = standing.stalled_since.isoformat() if standing.stalled_since else None
    day, seconds = night if night and night[0] else (None, None)
    return (
        pid, basis, standing.group.value, standing.back_month, since, *stalled,
        standing.stalled_for_months, day, seconds, *kind,
    )  # fmt: skip


def follow(conn: sqlite3.Connection, today: dt.date) -> int:
    """The good months first, then the rows whose inputs moved, then tonight; how many were
    written."""
    project_seasons.refresh(conn, today)
    return refresh(conn, today) + project_tonight.refresh(conn, today)


def refresh(conn: sqlite3.Connection, today: dt.date) -> int:
    """Rewrite group, next night, shooting and window of projects whose inputs moved; how many."""
    site = home_site(conn)
    prefs = config.read(conn)
    tz = site.timezone if site else None
    months = _months(conn)
    centres = project_seasons.centres(conn)
    bands = project_seasons.goal_bands(conn)
    last = dict(conn.execute(project_frames.LAST_NIGHTS).fetchall())
    written = dict(conn.execute("SELECT project_id, basis FROM project_ahead").fetchall())
    keys = config.ahead_values(prefs)
    place = None if site is None else site.place()
    nights = Nights(site, prefs) if site and site.timezone else None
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
        night, running = None, standing.group == Group.RUNNING
        if running and nights and target:
            ask = ask_of(target, bands.get(pid), prefs)
            night = _next_night(nights, ask, today, prefs.planner_min_min * 60)
        until = window_until(months.get(pid), today.month) if running else None
        kind = (shooting_of(bands.get(pid)), until)
        rows.append(_row(standing, basis, pid, night, kind))
    _upsert(conn, rows)  # a deleted project takes its row with it (ON DELETE CASCADE)
    return len(rows)


def _upsert(conn: sqlite3.Connection, rows: list[tuple[object, ...]]) -> None:
    """Insert or replace these rows of `project_ahead`."""
    marks = ", ".join("?" * len(COLUMNS))  # segnaposto-ok: the columns, not the rows
    conn.executemany(
        f"INSERT OR REPLACE INTO project_ahead({', '.join(COLUMNS)}) VALUES({marks})",
        rows,
    )
