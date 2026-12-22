"""The computers with N.I.N.A. (ADR 0055): a key each, whole only when made; the database keeps
its hash and its last four characters."""

import hashlib
import logging
import secrets
import sqlite3
from typing import Any

from ..clock import now_iso, parse_iso, seconds_between

log = logging.getLogger(__name__)

# The bytes of a key. [C Python docs, secrets: 32 bytes are enough for the typical use]
_KEY_BYTES = 32
# How many characters of a key stay in sight.
_SHOWN = 4  # [D tavola SezioneServizi v99: a key is told by its last four characters]
# How often a computer's last call is written: the page says minutes.
_EVERY_S = 60.0  # [D ADR 0055]
# The living computer a key opens for.
_OF_KEY = "SELECT id, heard_at FROM nina_computers WHERE key_hash = ? AND off_at IS NULL"
# Every computer, in the order they were added, with the setup and site of its last plan.
_ALL = (
    "SELECT c.id, c.name, c.key_end, c.heard_at, c.off_at, c.rig_key, s.name AS site"
    " FROM nina_computers AS c LEFT JOIN sites AS s ON s.id = c.site_id ORDER BY c.id"
)


class NameTakenError(ValueError):
    """Another computer has that name."""


def _hash(key: str) -> str:
    """Plain SHA-256: the key is random, there is no word to guess."""
    return hashlib.sha256(key.encode()).hexdigest()


def every(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Every computer for Impostazioni > N.I.N.A."""
    return [dict(r) for r in conn.execute(_ALL)]


def add(conn: sqlite3.Connection, name: str) -> str:
    """A new computer; its key, told this once."""
    key = secrets.token_urlsafe(_KEY_BYTES)
    try:
        conn.execute(
            "INSERT INTO nina_computers (name, key_hash, key_end, created_at) VALUES (?, ?, ?, ?)",
            (name, _hash(key), key[-_SHOWN:], now_iso()),
        )
    except sqlite3.IntegrityError as e:
        raise NameTakenError(name) from e
    return key


def renew(conn: sqlite3.Connection, computer_id: int) -> tuple[str, str] | None:
    """The computer's name and its new key, the old one dead, the computer on; None: no such."""
    key = secrets.token_urlsafe(_KEY_BYTES)
    row = conn.execute(
        "UPDATE nina_computers SET key_hash = ?, key_end = ?, off_at = NULL WHERE id = ?"
        " RETURNING name",
        (_hash(key), key[-_SHOWN:], computer_id),
    ).fetchone()
    return None if row is None else (row[0], key)


def turn(conn: sqlite3.Connection, computer_id: int, on: bool) -> bool:
    """Its key on or off; False: no such computer."""
    done = conn.execute(
        "UPDATE nina_computers SET off_at = ? WHERE id = ?",
        (None if on else now_iso(), computer_id),
    )
    return done.rowcount > 0


def of_key(conn: sqlite3.Connection, key: str) -> int | None:
    """The computer a key opens for, its call dated; None for a wrong or turned off key."""
    row = conn.execute(_OF_KEY, (_hash(key),)).fetchone()
    if row is None:
        return None
    try:
        _date(conn, row["id"], row["heard_at"])
    except sqlite3.OperationalError:  # a scan holds the database: the date waits, the plan not
        log.info("computer %s: the call is not dated, the database is busy", row["id"])
    return row["id"]


def _date(conn: sqlite3.Connection, computer_id: int, heard_at: str | None) -> None:
    """Writes the call's instant, at most once a minute."""
    now = now_iso()
    before, after = parse_iso(heard_at), parse_iso(now)
    if before and after and 0 <= seconds_between(before, after) < _EVERY_S:
        return
    conn.execute("UPDATE nina_computers SET heard_at = ? WHERE id = ?", (now, computer_id))


def uses(conn: sqlite3.Connection, computer_id: int, rig_key: str, site_id: int) -> None:
    """The setup and site its last plan was for."""
    conn.execute(
        "UPDATE nina_computers SET rig_key = ?, site_id = ? WHERE id = ?",
        (rig_key, site_id, computer_id),
    )
