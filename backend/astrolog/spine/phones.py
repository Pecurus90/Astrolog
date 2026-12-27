"""The phones paired with a desktop AstroLog (ADR 0056): each its own key, whole only when made, and
the short code that proves who holds the phone also sees the computer's screen."""

import datetime as dt
import hmac
import secrets
import sqlite3
from dataclasses import dataclass
from typing import Any

from ..clock import now_iso, seconds_between
from .nina_computers import hashed, is_new_call

# Digits of the code typed on the phone.
_DIGITS = 6  # [C NIST SP 800-63B-4 3.1.3.2: a short secret has at least six decimal digits]
# How long the code is good.
CODE_LASTS_S = 10 * 60  # [C NIST SP 800-63B-4 3.1.3.2: at most ten minutes]
# Wrong tries a code bears: five in a million to guess it.
_TRIES = 5  # [T] NIST asks to limit them (3.2.2); a mistyped digit has room

# Every phone in order of arrival.
_ALL = "SELECT id, browser, system, added_at, heard_at FROM phones ORDER BY id"


@dataclass(slots=True)
class Pairing:
    """A code shown on the computer: good once, for a while, for few wrong tries."""

    code: str
    until: dt.datetime
    left: int = _TRIES

    def takes(self, typed: str, now: dt.datetime) -> bool:
        """Whether it is this one; each wrong try wears it."""
        if self.left <= 0 or seconds_between(now, self.until) <= 0:
            return False
        if hmac.compare_digest(typed.encode(), self.code.encode()):
            self.left = 0
            return True
        self.left -= 1
        return False


def new_pairing(now: dt.datetime) -> Pairing:
    """A code just drawn."""
    code = f"{secrets.randbelow(10**_DIGITS):0{_DIGITS}d}"
    return Pairing(code, now + dt.timedelta(seconds=CODE_LASTS_S))


def every(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Every phone, in order of arrival."""
    return [dict(r) for r in conn.execute(_ALL)]


def add(conn: sqlite3.Connection, browser: str | None, system: str | None) -> str:
    """A phone just paired; its key, told this once."""
    key = secrets.token_urlsafe()
    conn.execute(
        "INSERT INTO phones (browser, system, key_hash, added_at) VALUES (?, ?, ?, ?)",
        (browser, system, hashed(key), now_iso()),
    )
    return key


def remove(conn: sqlite3.Connection, phone_id: int) -> bool:
    """Its key is dead and its notifications stop with it; False: no such phone."""
    return conn.execute("DELETE FROM phones WHERE id = ?", (phone_id,)).rowcount > 0


def of_key(conn: sqlite3.Connection, key: str) -> int | None:
    """The phone a key is of, its call dated to the minute; None for a key of none."""
    row = conn.execute(
        "SELECT id, heard_at FROM phones WHERE key_hash = ?", (hashed(key),)
    ).fetchone()
    if row is None:
        return None
    now = now_iso()
    if is_new_call(row["heard_at"], now):
        try:
            conn.execute("UPDATE phones SET heard_at = ? WHERE id = ?", (now, row["id"]))
        except sqlite3.OperationalError:  # a scan holds the database: the date waits
            return row["id"]
    return row["id"]
