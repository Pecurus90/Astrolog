"""The user's place among the stations (ricerca-registro.md, "Il tuo posto"): how many circulars of
the Minor Planet Center name each, year by year, as MPEC Watch counts them."""

import html
import logging
import re
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import partial

from .. import net
from ..clock import iso_z, parse_iso
from ..db.transaction import transaction
from ..orbits.fetch import Outcome
from . import by_measure, checks
from .checks import Round

log = logging.getLogger(__name__)

AGENCY = "mpecwatch"  # its row in `register_checks`
# A year's page, a row for every station the Center knows.
_PAGE = "https://sbnmpc.astro.umd.edu/mpecwatch/obs-{}.html"  # [C MPEC Watch, Observatory Browser]
# The first year it counts.
FIRST_YEAR = 1993  # [C MPEC Watch: its first page]
# The counts are made again at midnight in New York.
AGAIN = timedelta(days=1)  # [C MPEC Watch: "updated at midnight US Eastern Time"]
MORE = timedelta(hours=1)  # [T] another year: two pages of three megabytes are not asked together
BACK_OFF = timedelta(hours=6)  # [T] after a refusal
# A year's page is read once more after its end, when the last circulars are counted.
SETTLED = timedelta(days=7)  # [T] the page is a day behind at most
LEAST_ROWS = 1000  # [T] fewer than that are not the list: the Center knows 2745 stations
# How many of the first are shown, and how many before and after each of the user's.
FIRST_SHOWN, AROUND = 2, 1  # [P ricerca-registro.md, the board's]
# The first columns: another table, or these in another order, is not the list.
_COLUMNS = ("code", "obs", "city", "county", "state", "country", "nmpec")
# The name of a column.
_FIELD = re.compile(r'<th data-field="(\w+)"')
# A row of the page.
_ROW = re.compile(r"<tr>(.*?)</tr>", re.DOTALL)
# A cell of a row.
_CELL = re.compile(r"<td>(.*?)</td>", re.DOTALL)
# What a cell carries beside its text.
_TAG = re.compile(r"<[^>]*>")
# When the counts were made.
_UPDATED = re.compile(r"Last update: UTC (\d{4}-\d\d-\d\d) (\d\d:\d\d:\d\d)")
# Three megabytes from a slow server.
_fetch = partial(net.fetch, timeout_s=60)  # [T] four times what it took, 14 s

# When each year was asked, and read.
_ASKED = "SELECT year, tried_at, read_at FROM mpec_years"
# Writes when a year was counted and read.
_YEAR = """
INSERT INTO mpec_years (year, updated_at, read_at, tried_at) VALUES (:year, :updated, :now, :now)
ON CONFLICT (year) DO UPDATE SET updated_at = excluded.updated_at, read_at = excluded.read_at,
  tried_at = excluded.tried_at
"""
# Writes when a year was asked in vain.
_TRIED = """
INSERT INTO mpec_years (year, tried_at) VALUES (:year, :now)
ON CONFLICT (year) DO UPDATE SET tried_at = excluded.tried_at
"""
# Empties a year.
_CLEAR = "DELETE FROM mpec_stations WHERE year = ?"
# Writes a station of a year.
_STATION = "INSERT INTO mpec_stations (year, code, name, country, mpecs) VALUES (?, ?, ?, ?, ?)"
# The user's stations of a year, the most named first: what is known of each.
_MINE = """
SELECT code, name, country, mpecs FROM mpec_stations
WHERE year = :year AND (code = :station
  OR (:station IS NULL AND code IN (SELECT mpc_code FROM sites)))
ORDER BY mpecs DESC, code
"""
# Those named at least once, the most named first.
_NAMED = """
SELECT code, name, country, mpecs FROM mpec_stations
WHERE year = ? AND mpecs > 0 ORDER BY mpecs DESC, code
"""


@dataclass(frozen=True, slots=True)
class Counted:
    """A station in a year."""

    code: str
    name: str
    country: str | None
    mpecs: int


@dataclass(frozen=True, slots=True)
class RankedStation:
    """A row of the table."""

    place: int | None  # None: no circular names it
    code: str
    name: str
    mpecs: int
    mine: bool
    after_gap: bool  # others stand between it and the row above


@dataclass(frozen=True, slots=True)
class Standing:
    """Where the user's stations stand in a year."""

    year: int
    updated_at: str | None  # None: that year is not read yet
    country: Sequence[RankedStation]  # none: no country is said of them
    world: Sequence[RankedStation]


def read(page: object) -> tuple[str, list[Counted]]:
    """When the counts of a page were made, and its stations. ValueError: not the list."""
    if not isinstance(page, str) or tuple(_FIELD.findall(page))[: len(_COLUMNS)] != _COLUMNS:
        raise ValueError
    made = _UPDATED.search(page)
    if made is None:
        raise ValueError
    out = []
    for row in _ROW.findall(page):
        cells = [html.unescape(_TAG.sub("", c)).strip() for c in _CELL.findall(row)]
        if cells:
            code, name, _, _, _, country, mpecs, *_ = cells
            out.append(Counted(code, name, country or None, int(mpecs)))
    if len(out) < LEAST_ROWS:
        raise ValueError
    return f"{made[1]}T{made[2]}Z", out


def _wanted(conn: sqlite3.Connection, now: datetime) -> list[int]:
    """The years to ask, those never asked first, then the longest ago: one that does not read
    leaves its turn to the others. A past one is read until it is settled."""
    years = {now.year} | {y for y in by_measure.years(conn) if FIRST_YEAR <= y < now.year}
    had = {r["year"]: r for r in conn.execute(_ASKED)}
    never, again = [], []
    for year in sorted(years, reverse=True):
        if year not in had:
            never.append(year)
            continue
        tried, last = parse_iso(had[year]["tried_at"]), parse_iso(had[year]["read_at"])
        assert tried is not None  # this module writes it
        settled = datetime(year + 1, 1, 1, tzinfo=now.tzinfo) + SETTLED
        wait = AGAIN if tried == last else BACK_OFF
        if now - tried >= wait and (last is None or last < settled):
            again.append((tried, year))
    return never + [year for _, year in sorted(again)]


def refresh(conn: sqlite3.Connection, now: datetime) -> str | None:
    """One page: 'ok', or why it stopped with the copy left as it was. None: nothing to ask."""
    year = next(iter(_wanted(conn, now)), None)
    if year is None:
        return None
    page, failure = net.ask_why(_fetch, _PAGE.format(year))
    status: str = Outcome.OK if failure is None else str(failure)
    if failure is None:
        try:
            counted = read(page)
        except ValueError:
            log.warning("ricerca: la pagina di MPEC Watch non si legge, la copia resta")
            status = Outcome.BAD_ANSWER
        else:
            with transaction(conn):
                _keep(conn, year, *counted, now)
    ok = status == Outcome.OK
    with transaction(conn):
        if not ok:
            conn.execute(_TRIED, {"year": year, "now": iso_z(now)})
        checks.record(conn, AGENCY, now, Round(status, 0, MORE if ok else BACK_OFF))
    return status


def _keep(
    conn: sqlite3.Connection, year: int, updated: str, stations: Sequence[Counted], now: datetime
) -> None:
    """The stations of a page become the year's. Caller's transaction."""
    conn.execute(_YEAR, {"year": year, "updated": updated, "now": iso_z(now)})
    conn.execute(_CLEAR, (year,))
    conn.executemany(_STATION, [(year, s.code, s.name, s.country, s.mpecs) for s in stations])


def step(conn: sqlite3.Connection, now: datetime) -> str | None:
    """The round when it is due and a station is the user's; None: not now."""
    return refresh(conn, now) if checks.due(conn, AGENCY, now) else None


def _shown(rows: Sequence[Counted], mine: Sequence[Counted]) -> list[RankedStation]:
    """The first, and each of the user's with who is next to it; those nobody named at the end."""
    codes = {m.code for m in mine}
    counts = [r.mpecs for r in rows]
    at = [k for k, r in enumerate(rows) if r.code in codes]
    kept = {k for i in at for k in range(i - AROUND, i + AROUND + 1)} | set(range(-1, FIRST_SHOWN))
    out = [
        RankedStation(
            counts.index(r.mpecs) + 1,  # equal counts, the same place
            r.code, r.name, r.mpecs, r.code in codes,
            k - 1 not in kept,
        )
        for k, r in enumerate(rows)
        if k in kept
    ]  # fmt: skip
    gap = len(rows) - 1 not in kept
    unnamed = [m for m in mine if m.mpecs == 0]
    return out + [
        RankedStation(None, m.code, m.name, 0, True, gap and m is unnamed[0]) for m in unnamed
    ]


def standing(conn: sqlite3.Connection, year: int, station: str | None = None) -> Standing:
    """Where a station, or all the user's, stand in a year. The country is that of the most
    named."""
    made = conn.execute("SELECT updated_at FROM mpec_years WHERE year = ?", (year,)).fetchone()
    mine = [Counted(**r) for r in conn.execute(_MINE, {"year": year, "station": station})]
    if made is None or not mine:
        return Standing(year, made and made["updated_at"], [], [])
    home = next((m.country for m in mine if m.country is not None), None)
    world = [Counted(**r) for r in conn.execute(_NAMED, (year,))]
    near = [r for r in world if home is not None and r.country == home]
    there = [m for m in mine if home is not None and m.country == home]
    return Standing(year, made["updated_at"], _shown(near, there), _shown(world, mine))
