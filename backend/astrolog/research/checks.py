"""How the last question to each agency about the register went, and when the next is."""

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta

from ..clock import iso_z

# How a round went, one row an agency.
_RECORD = """
INSERT INTO register_checks (agency, attempted_at, status, succeeded_at, changed, next_at)
VALUES (:agency, :at, :status, :ok_at, :changed, :next)
ON CONFLICT (agency) DO UPDATE SET attempted_at = excluded.attempted_at, status = excluded.status,
  succeeded_at = COALESCE(excluded.succeeded_at, register_checks.succeeded_at),
  changed = excluded.changed, next_at = excluded.next_at
"""
# The same, read.
_READ = (
    "SELECT attempted_at, status, succeeded_at, changed, next_at FROM register_checks"
    " WHERE agency = ?"
)
# Whether a station is the user's.
_MINE = "SELECT 1 FROM sites WHERE mpc_code IS NOT NULL LIMIT 1"


@dataclass(frozen=True, slots=True)
class Round:
    """A round just done."""

    status: str  # 'ok', or why it stopped
    changed: int  # measures it said something new of
    again: timedelta  # when to ask next


def record(conn: sqlite3.Connection, agency: str, now: datetime, done: Round) -> None:
    """Writes how a round went. Caller's transaction."""
    row = {
        "agency": agency,
        "at": iso_z(now),
        "status": done.status,
        "ok_at": iso_z(now) if done.status == "ok" else None,
        "changed": done.changed,
        "next": iso_z(now + done.again),
    }
    conn.execute(_RECORD, row)


def due(conn: sqlite3.Connection, agency: str, now: datetime, *, anybody: bool = False) -> bool:
    """Whether it is time to ask, and a station is the user's; `anybody`: even if none is."""
    if not anybody and conn.execute(_MINE).fetchone() is None:
        return False
    last = conn.execute(_READ, (agency,)).fetchone()
    return last is None or last["next_at"] <= iso_z(now)


def state(conn: sqlite3.Connection, agency: str) -> dict:
    """How the last round went and when the next is; every field null when never asked."""
    row = conn.execute(_READ, (agency,)).fetchone()
    never = dict.fromkeys(("attempted_at", "status", "succeeded_at", "next_at")) | {"changed": 0}
    return dict(row) if row else never
