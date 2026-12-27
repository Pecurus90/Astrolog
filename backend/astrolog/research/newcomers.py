"""Who is new in the agencies' lists, since when: read on each whole list as it comes, before any
cut to the brightest, for the notifications. The first list of a kind is nobody's news."""

import json
import sqlite3
from collections.abc import Iterable
from datetime import datetime, timedelta

from ..clock import iso_z

# How long one gone from its list is remembered: back within it, it is not new again.
_REMEMBERED = timedelta(days=60)  # [T]

# Writes the names of a list; one known keeps its first day.
_MEET = """
INSERT INTO research_newcomers (kind, name, since, seen_at)
SELECT :kind, value, :since, :now FROM json_each(:names) WHERE true
ON CONFLICT (kind, name) DO UPDATE SET seen_at = excluded.seen_at
"""
# Those of a kind that came after its first list, from an instant on.
_NEW = "SELECT name FROM research_newcomers WHERE kind = ? AND since >= ? ORDER BY name"


def meet(conn: sqlite3.Connection, kind: str, names: Iterable[str], now: datetime) -> None:
    """A whole list as just read. Caller's transaction."""
    known = conn.execute("SELECT 1 FROM research_newcomers WHERE kind = ? LIMIT 1", (kind,))
    row = {
        "kind": kind,
        "names": json.dumps(sorted(set(names))),
        "since": iso_z(now) if known.fetchone() else "",
        "now": iso_z(now),
    }
    conn.execute(_MEET, row)
    conn.execute(
        "DELETE FROM research_newcomers WHERE kind = ? AND seen_at < ?",
        (kind, iso_z(now - _REMEMBERED)),
    )


def forget(conn: sqlite3.Connection, kind: str) -> None:
    """The user no longer wants that list: the next one is a first again. Caller's transaction."""
    conn.execute("DELETE FROM research_newcomers WHERE kind = ?", (kind,))


def since(conn: sqlite3.Connection, kind: str, instant: str) -> list[str]:
    """The names of a kind that came from an instant on."""
    return [r[0] for r in conn.execute(_NEW, (kind, instant))]
