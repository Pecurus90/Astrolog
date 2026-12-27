"""The Minor Planet Center's latest circulars (MPEC), each with the object it is of: the page is
read whole, so who the user follows stays here."""

import html
import json
import logging
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta

from .. import net
from ..db.transaction import transaction
from ..orbits.fetch import Outcome
from . import checks
from .checks import Round
from .register import key_of

log = logging.getLogger(__name__)

AGENCY = "mpec"  # its row in `register_checks`
# The last hundred. [C the MPC's robots.txt bars the circulars to 2025, not this page]
RECENT_URL = "https://www.minorplanetcenter.net/mpec/RecentMPECs.html"
# How often it is read, after a success and after a failure.
EVERY, RETRY = timedelta(hours=6), timedelta(hours=1)  # [T] some five circulars a day
LEAST_ROWS = 100 // 5  # [T] a fifth of the page: fewer are not the list
# A circular of the page: its number, its day, and what it is of.
_ROW = re.compile(
    r"<i>MPEC</i>\s*(\d{4}-[A-Z]\d+)</a>\s*\((\d{4} \w+ \d+)\).*?<li>(.*?)</ul>", re.DOTALL
)
# What follows the designation: "C/2026 X5 (Wright)".
_NAMED = re.compile(r"\s*\([^)]*\)$")

# The user's own asteroids and comets.
_MINE = "SELECT 1 FROM register_objects WHERE kind IN ('asteroid', 'comet') LIMIT 1"
# Writes one circular, once; `fresh` 0: it was in the first page ever read.
_KEEP = """
INSERT INTO research_circulars (number, day, title, key, fresh) VALUES (?, ?, ?, ?, ?)
ON CONFLICT (number) DO NOTHING
"""
# Takes out those gone from the page.
_DROP = "DELETE FROM research_circulars WHERE number NOT IN (SELECT value FROM json_each(?))"

_fetch = net.fetch


@dataclass(frozen=True, slots=True)
class Circular:
    """One circular of the page."""

    number: str  # "2026-Y123"
    day: str  # the day it bears, year first
    title: str  # "2026 YO2", "C/2026 X5 (Wright)", "DAILY ORBIT UPDATE (...)"


def read(page: object) -> list[Circular]:
    """The circulars of the page. ValueError: not the list."""
    found = [
        Circular(
            number,
            datetime.strptime(day, "%Y %B %d").date().isoformat(),  # noqa: DTZ007 - a day
            " ".join(html.unescape(title).split()).removeprefix("COMET "),
        )
        for number, day, title in _ROW.findall(str(page))
    ]
    if len(found) < LEAST_ROWS:
        raise ValueError(f"solo {len(found)} circolari")
    return found


def step(conn: sqlite3.Connection, now: datetime) -> str | None:
    """The round, when it is due and the user has measured something that may have a circular;
    'ok', or why it stopped with the copy left as it was. None: not now."""
    if conn.execute(_MINE).fetchone() is None or not checks.due(conn, AGENCY, now, anybody=True):
        return None
    page, failure = net.ask_why(_fetch, RECENT_URL)
    status: str = Outcome.OK if failure is None else str(failure)
    if failure is None:
        try:
            found = read(page)
        except ValueError:
            log.warning("ricerca: la pagina delle MPEC non si legge, la copia resta")
            status = Outcome.BAD_ANSWER
        else:
            with transaction(conn):
                _write(conn, found)
    with transaction(conn):
        again = EVERY if status == Outcome.OK else RETRY
        checks.record(conn, AGENCY, now, Round(status, 0, again))
    return status


def _write(conn: sqlite3.Connection, found: list[Circular]) -> None:
    """The copy becomes the page. Caller's transaction."""
    fresh = conn.execute("SELECT 1 FROM research_circulars LIMIT 1").fetchone() is not None
    rows = [(c.number, c.day, c.title, key_of(_NAMED.sub("", c.title)), fresh) for c in found]
    conn.executemany(_KEEP, rows)
    conn.execute(_DROP, (json.dumps([c.number for c in found]),))
