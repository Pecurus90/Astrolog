"""The devices that entered with the password (ADR 0058): each its own key in a cookie, here only
its hash. A device taken off the list stops receiving the notifications too."""

import datetime as dt
import secrets
import sqlite3
from dataclasses import dataclass
from typing import Any

from ..clock import iso_z, kept, seconds_between
from ..notify import devices
from ..spine.nina_computers import hashed, is_new_call
from ..units import SECONDS_PER_HOUR

# How long a device that stays is known without being used: a month, where NIST SP 800-63B-4 2.1.3
# suggests thirty days in all.
STAYS_S = 30 * 24 * SECONDS_PER_HOUR  # [D ADR 0058]
# How long one that does not stay is known, in all. [C NIST SP 800-63B-4 2.2.3: 24 hours, AAL2's]
VISIT_S = 24 * SECONDS_PER_HOUR

# How much of a user agent is kept: browser and system are said well before.
_AGENT_KEPT = 300  # [T]

# A session by its key, or every one, with what tells if it is over.
_ROW = "SELECT id, agent, stays, entered_at, used_at FROM login_sessions"
# The devices' notifications go with them: the foreign key alone would only untie them.
_SILENCE = "DELETE FROM push_devices WHERE session_id IN (SELECT id FROM login_sessions WHERE {})"


@dataclass(frozen=True, slots=True)
class Entered:
    """A device recognised: `renewed`, its cookie is worth sending again."""

    id: int
    stays: bool
    renewed: bool


def _is_over(row: sqlite3.Row, now: dt.datetime) -> bool:
    """Whether it must type the password again."""
    if row["stays"]:
        return seconds_between(kept(row["used_at"]), now) >= STAYS_S
    return seconds_between(kept(row["entered_at"]), now) >= VISIT_S


def enter(
    conn: sqlite3.Connection, account_id: str, agent: str, stays: bool, now: dt.datetime
) -> str:
    """A device that gave the password; its key, told this once. Those over go away."""
    for row in conn.execute(_ROW).fetchall():
        if _is_over(row, now):  # its notifications stay: nobody took it off
            conn.execute("DELETE FROM login_sessions WHERE id = ?", (row["id"],))
    key, at = secrets.token_urlsafe(), iso_z(now)
    conn.execute(
        "INSERT INTO login_sessions (key_hash, account, agent, stays, entered_at,"
        " used_at) VALUES (?, ?, ?, ?, ?, ?)",
        (hashed(key), account_id, agent[:_AGENT_KEPT], int(stays), at, at),
    )
    return key


def of_key(conn: sqlite3.Connection, account_id: str, key: str, now: dt.datetime) -> Entered | None:
    """The device a key is of, its call dated to the minute; None: unknown, over, or another
    account's."""
    row = conn.execute(
        _ROW + " WHERE key_hash = ? AND account = ?", (hashed(key), account_id)
    ).fetchone()
    if row is None or _is_over(row, now):
        return None
    renewed = is_new_call(row["used_at"], iso_z(now))
    if renewed:
        try:
            conn.execute(
                "UPDATE login_sessions SET used_at = ? WHERE id = ?", (iso_z(now), row["id"])
            )
        except sqlite3.OperationalError:  # a scan holds the database: the date waits
            renewed = False
    return Entered(row["id"], bool(row["stays"]), renewed)


def every(conn: sqlite3.Connection, now: dt.datetime) -> list[dict[str, Any]]:
    """The devices still in, the last used first."""
    rows = conn.execute(_ROW + " ORDER BY used_at DESC, id DESC")
    return [_told(r) for r in rows if not _is_over(r, now)]


def _told(row: sqlite3.Row) -> dict[str, Any]:
    """A device for the list, with its browser's and its system's names."""
    browser, system = devices.named(row["agent"])
    told = {c: row[c] for c in ("id", "entered_at", "used_at")}
    return {**told, "browser": browser, "system": system}


def remove(conn: sqlite3.Connection, session_id: int) -> bool:
    """Out, and its notifications with it; False: no such device."""
    conn.execute(_SILENCE.format("id = ?"), (session_id,))
    return conn.execute("DELETE FROM login_sessions WHERE id = ?", (session_id,)).rowcount > 0


def remove_others(conn: sqlite3.Connection, kept_id: int | None) -> None:
    """Everybody out but one; None: everybody."""
    conn.execute(_SILENCE.format("id IS NOT ?"), (kept_id,))
    conn.execute("DELETE FROM login_sessions WHERE id IS NOT ?", (kept_id,))


def rekey(conn: sqlite3.Connection, session_id: int, account_id: str) -> str:
    """The device that changed the password stays in, with another key [C OWASP Session
    Management: renewed after a change of privilege]."""
    key = secrets.token_urlsafe()
    conn.execute(
        "UPDATE login_sessions SET key_hash = ?, account = ? WHERE id = ?",
        (hashed(key), account_id, session_id),
    )
    return key


def follow(conn: sqlite3.Connection, account_id: str | None) -> None:
    """At start: the devices of an account that is no more are out."""
    conn.execute(_SILENCE.format("account IS NOT ?"), (account_id,))
    conn.execute("DELETE FROM login_sessions WHERE account IS NOT ?", (account_id,))
