"""What the user adds to the report of one period (ricerca-registro.md, "Il report"): words to who
reads it, and the objects with a page of their own. Not in the template: that is given to others."""

import json
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Annotated, Any

from pydantic import Field

# How many objects may have a page of their own.
STARS_MOST = 6  # [P ricerca-registro.md, "Il report"]
# How long the words may be.
WORDS_MOST = 2000  # [T] half a page
# The longest name an object may have here.
NAME_MOST = 100  # [T] no designation is half as long
# The words of a period; every station together is ''.
_READ = (
    "SELECT words, stars FROM report_issues WHERE from_night = ? AND to_night = ? AND station = ?"
)
# Writes them whole.
_WRITE = """
INSERT OR REPLACE INTO report_issues (from_night, to_night, station, words, stars)
VALUES (?, ?, ?, ?, ?)
"""


@dataclass(frozen=True, slots=True)
class ReportIssue:
    """The user's part of a period's report."""

    words: Annotated[str, Field(max_length=WORDS_MOST)] = ""
    stars: Annotated[
        Sequence[str], Field(max_length=STARS_MOST)
    ] = ()  # by name; none: those proposed


def read(conn: sqlite3.Connection, first: date, last: date, station: str | None) -> ReportIssue:
    """What the user added to a period; nothing until they do."""
    key = (first.isoformat(), last.isoformat(), station or "")
    row = conn.execute(_READ, key).fetchone()
    if row is None:
        return ReportIssue()
    stars = json.loads(row["stars"])  # a backup may be someone else's: names, or nothing
    return ReportIssue(row["words"], _names(stars))


def _names(stars: object) -> list[str]:
    """The names a list holds, those that may be one."""
    if not isinstance(stars, list):
        return []
    good = [s for s in stars if isinstance(s, str) and s.isprintable() and len(s) <= NAME_MOST]
    return good[:STARS_MOST]


def write(
    conn: sqlite3.Connection, first: date, last: date, station: str | None, issue: ReportIssue
) -> None:
    """What the user adds, in place of what was there. Caller's transaction."""
    stars = json.dumps(list(issue.stars))
    conn.execute(_WRITE, (first.isoformat(), last.isoformat(), station or "", issue.words, stars))


def restore(conn: sqlite3.Connection, row: Mapping[str, Any]) -> None:
    """A period's words from a backup, that may be someone else's: one that is not as it should is
    left out, and does not stop the rest. Caller's transaction."""
    try:
        first, last = (date.fromisoformat(row[k]) for k in ("from_night", "to_night"))
        station, words = str(row["station"] or ""), str(row["words"])
        if len(words) <= WORDS_MOST:
            issue = ReportIssue(words, _names(json.loads(row["stars"])))
            write(conn, first, last, station, issue)
    except (KeyError, TypeError, ValueError, RecursionError):
        return
