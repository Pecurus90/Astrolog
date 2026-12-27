"""What is wrong with AstroLog itself, since when: written by who finds out, told by the
notifications (notifiche.md par. 1). One that passes leaves no trace."""

import logging
import sqlite3
from dataclasses import dataclass
from enum import StrEnum

from ..clock import now_iso

log = logging.getLogger(__name__)


class What(StrEnum):
    """The troubles kept; a folder's and a key's also say whose."""

    BACKUP = "backup"  # the answers' file is not written
    DISK = "disk"  # the disk of AstroLog's data is almost full
    FOLDER = "folder"  # a folder of the archive does not answer
    KEY = "key"  # a service refuses the user's key


@dataclass(frozen=True, slots=True)
class Trouble:
    """One going on; `about`: the folder's path, the service's name, '' for the others."""

    what: What
    about: str
    since: str


# Every trouble going on.
_ALL = "SELECT what, about, since FROM troubles ORDER BY what, about"
# One of them.
_ONE = "SELECT 1 FROM troubles WHERE what = ? AND about = ?"
# One begins.
_BEGIN = "INSERT INTO troubles (what, about, since) VALUES (?, ?, ?)"
# One is over.
_END = "DELETE FROM troubles WHERE what = ? AND about = ?"


def every(conn: sqlite3.Connection) -> list[Trouble]:
    """The troubles going on."""
    return [Trouble(What(r["what"]), r["about"], r["since"]) for r in conn.execute(_ALL)]


def note(conn: sqlite3.Connection, what: What, about: str = "", *, wrong: bool) -> None:
    """How it is now: it goes on from the first time it was found, or it is over."""
    if wrong:
        _change(conn, _BEGIN, (what, about, now_iso()), known=False)
    else:
        over(conn, what, about)


def over(conn: sqlite3.Connection, what: What, about: str) -> None:
    """It passed, if it was there."""
    _change(conn, _END, (what, about), known=True)


def _change(conn: sqlite3.Connection, query: str, row: tuple[str, ...], *, known: bool) -> None:
    """Writes only when it changes something, and never stops who was at work: a database held by a
    scan, or full, is told by the log."""
    try:
        if (conn.execute(_ONE, row[:2]).fetchone() is not None) is known:
            conn.execute(query, row)
    except sqlite3.Error:
        log.warning("guasto non annotato", extra={"what": row[0]}, exc_info=True)
