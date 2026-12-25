"""The lists the Ricerca keeps whole, most in `periodic_stars`: downloaded when the user asks, then
read again by themselves. A failed round leaves the copy as it was."""

import json
import logging
import sqlite3
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timedelta
from typing import Any

from .. import net
from ..clock import iso_z
from ..db.transaction import transaction

# One set of outcomes for the lists from the network.
from ..orbits.fetch import RETRY_DAYS, Outcome

log = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True, kw_only=True)
class Star:
    """A row of `periodic_stars`: an event that comes back, and what its kind says of it."""

    kind: str  # the block's: "minimo", "transito", "variabile"
    name: str  # "RZ Cas", "bet Per", "HAT-P-32b"
    t0_jd: float  # HJD of a minimum or of a maximum, BJD_TDB of a transit
    t0_err_d: float | None  # None: the list does not say
    period_d: float
    period_err_d: float | None
    ra_deg: float
    dec_deg: float
    mag_max: float
    mag_min: float
    duration_d: float | None  # None: in contact, it varies all the time
    type: str | None = None
    last_year: int | None = None
    priority: str | None = None
    recent: int | None = None
    oc_min: float | None = None
    aperture_in: float | None = None


@dataclass(frozen=True, slots=True)
class Listed:
    """A list: its key, the kind of its stars, who it comes from, how often it is read again, what
    reads and what writes it, and its rows counted; the last two, of `periodic_stars`."""

    key: str
    kind: str
    credit: str
    every_days: int
    read: Callable[[sqlite3.Connection], Sequence[Any]]
    write: Callable[[sqlite3.Connection, Sequence[Any]], None] | None = None
    count: str | None = None


class StoppedError(Exception):
    """A request failed: the round ends there, with its reason."""


# Columns after `id`.
_FIELDS = tuple(f.name for f in fields(Star))
# Writes one star; its id stays, a saved plan names it.
_UPSERT = (
    f"INSERT INTO periodic_stars ({', '.join(_FIELDS)})"  # noqa: S608 - constant columns
    f" VALUES ({', '.join(f':{f}' for f in _FIELDS)}) ON CONFLICT (kind, name) DO UPDATE SET "
    + ", ".join(f"{f} = excluded.{f}" for f in _FIELDS if f not in ("kind", "name"))
)
# Takes out the stars the list no longer holds: their old hour would be planned for ever.
_DROP = "DELETE FROM periodic_stars WHERE kind = ? AND name NOT IN (SELECT value FROM json_each(?))"
# Writes the outcome of a list's last round, its rows and when the next is due.
_RECORD = """
INSERT INTO research_lists (key, attempted_at, status, succeeded_at, rows, next_at)
VALUES (:key, :at, :status, :ok_at, :rows, :next)
ON CONFLICT (key) DO UPDATE SET attempted_at = excluded.attempted_at, status = excluded.status,
  succeeded_at = COALESCE(excluded.succeeded_at, research_lists.succeeded_at),
  rows = excluded.rows, next_at = excluded.next_at
"""
_COUNT = "SELECT COUNT(*) FROM periodic_stars WHERE kind = ?"  # stars in the copy
_DUE = "SELECT 1 FROM research_lists WHERE key = ? AND next_at <= ?"  # whether the round is due
# How the last round went.
_STATE = (
    "SELECT status, attempted_at, succeeded_at, next_at, rows FROM research_lists WHERE key = ?"
)


def ask(fetch: Callable[[str], object], url: str) -> object:
    """A service's answer; `StoppedError` with the reason when there is none."""
    answer, failure = net.ask_why(fetch, url)
    if failure is not None:
        raise StoppedError(failure)
    return answer


def refresh(conn: sqlite3.Connection, what: Listed, now: datetime) -> str:
    """One round, written and recorded: 'ok', or why it failed with the copy left as it was."""
    status: str = Outcome.OK
    try:
        found = what.read(conn)
    except StoppedError as e:
        status = str(e)
    except ValueError:
        log.warning("ricerca: un elenco non si legge, la copia resta", exc_info=True)
        status = Outcome.BAD_ANSWER
    else:
        with transaction(conn):
            (what.write or _write_stars)(conn, found)
    ok = status == Outcome.OK
    with transaction(conn):
        conn.execute(
            _RECORD,
            {
                "key": what.key,
                "at": iso_z(now),
                "status": status,
                "ok_at": iso_z(now) if ok else None,
                "rows": _rows(conn, what),
                "next": iso_z(now + timedelta(days=what.every_days if ok else RETRY_DAYS)),
            },
        )
    return status


def _write_stars(conn: sqlite3.Connection, found: Sequence[Star]) -> None:
    """The stars of one kind become the list."""
    conn.executemany(_UPSERT, [asdict(s) for s in found])
    conn.execute(_DROP, (found[0].kind, json.dumps([s.name for s in found])))


def _rows(conn: sqlite3.Connection, what: Listed) -> int:
    """How many the copy holds."""
    if what.count is not None:
        return conn.execute(what.count).fetchone()[0]
    return conn.execute(_COUNT, (what.kind,)).fetchone()[0]


def step(conn: sqlite3.Connection, what: Listed, now: datetime) -> str | None:
    """The round, only when due and once the user has asked for the list; None: not now."""
    if conn.execute(_DUE, (what.key, iso_z(now))).fetchone() is None:
        return None
    return refresh(conn, what, now)


def state(conn: sqlite3.Connection, what: Listed) -> dict:
    """How the last round went and when the next is; every field null when never asked."""
    row = conn.execute(_STATE, (what.key,)).fetchone()
    never = dict.fromkeys(("status", "attempted_at", "succeeded_at", "next_at")) | {"rows": 0}
    return dict(row) if row else never
