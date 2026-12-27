"""The wrong tries in a row (ADR 0058), counted for each name typed, true or not: a wait says
nothing about who has an account, and who does not know the name keeps nobody out."""

import datetime as dt
import sqlite3

from ..clock import iso_z, kept, seconds_between
from ..spine.nina_computers import hashed
from ..units import SECONDS_PER_HOUR
from .account import folded

# Wrong tries before the first wait.
FREE = 5  # [D ADR 0058]
# The first wait, doubled at each wrong try up to an hour.
_FIRST_WAIT_S = 30  # [C NIST SP 800-63B-4 3.2.2: "e.g., 30 seconds up to an hour"]
# Wrong tries in a row after which only a new password opens again.
CLOSED_AT = 100  # [C NIST SP 800-63B-4 3.2.2: no more than 100, then the password is disabled]
# How many counts are kept: who types names at random must not fill the disk.
_KEPT = 1000  # [T] some hundred kilobytes
# The counts of the account and of every other name together: beside the name's own, never let go.
_ACCOUNT, _OTHERS = "account", "others"
# The oldest names beyond those kept, the account's like any other: one spared would tell it.
_PRUNE = (
    "DELETE FROM login_tries WHERE length(who) = 64 AND who NOT IN (SELECT who FROM login_tries"
    " WHERE length(who) = 64 ORDER BY last_at DESC, who = ? DESC LIMIT ?)"
)
# One more wrong try in a count.
_ADD = (
    "INSERT INTO login_tries (who, failed, last_at) VALUES (?, 1, ?)"
    " ON CONFLICT (who) DO UPDATE SET failed = failed + 1, last_at = excluded.last_at"
)


class ClosedError(Exception):
    """Too many wrong tries in a row: only a new password opens again."""


def of_user(user: str) -> str:
    """The count of a name typed, however it is written."""
    return hashed(folded(user))


def of_session(session_id: int) -> str:
    """The count of a device already in, asked for the password again: apart, or whoever is out
    could stop it too."""
    return f"session {session_id}"


def _after(failed: int) -> int:
    """Seconds to wait after that many wrong tries in a row."""
    if failed < FREE:
        return 0
    return min(_FIRST_WAIT_S * 2 ** (failed - FREE), SECONDS_PER_HOUR)


def wait_s(conn: sqlite3.Connection, key: str, now: dt.datetime) -> int:
    """Seconds still to wait before a try is looked at, 0 when it may. ClosedError at the limit."""
    row = conn.execute("SELECT failed, last_at FROM login_tries WHERE who = ?", (key,)).fetchone()
    if row is None:
        return 0
    if row["failed"] >= CLOSED_AT:
        raise ClosedError
    passed = seconds_between(kept(row["last_at"]), now)
    if passed < 0:  # a clock set back: nobody waits for it to catch up
        return 0
    return max(0, round(_after(row["failed"]) - passed))


def wrong(conn: sqlite3.Connection, key: str, now: dt.datetime) -> None:
    """One more wrong try of a device already in."""
    conn.execute(_ADD, (key, iso_z(now)))


def wrong_name(conn: sqlite3.Connection, key: str, now: dt.datetime, *, is_account: bool) -> None:
    """One more wrong try with a name typed: the same writes whether it is the account's or not."""
    wrong(conn, key, now)
    wrong(conn, _ACCOUNT if is_account else _OTHERS, now)
    conn.execute(_PRUNE, (key, _KEPT))


def right(conn: sqlite3.Connection, key: str) -> None:
    """The password was right: the wrong ones before it are forgotten [C NIST 3.2.2]."""
    conn.execute("DELETE FROM login_tries WHERE who = ?", (key,))


def right_name(conn: sqlite3.Connection, key: str) -> None:
    """The same for the account's name."""
    right(conn, key)
    right(conn, _ACCOUNT)


def is_closed(conn: sqlite3.Connection) -> bool:
    """Whether the account lets no new device in, its name's own count kept or let go."""
    row = conn.execute("SELECT failed FROM login_tries WHERE who = ?", (_ACCOUNT,)).fetchone()
    return row is not None and row[0] >= CLOSED_AT


def forget(conn: sqlite3.Connection) -> None:
    """A new password, or none: every count starts again."""
    conn.execute("DELETE FROM login_tries")
