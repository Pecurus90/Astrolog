"""What was already told, and what waits to leave (notifiche.md par. 2): an alert goes out once an
episode, and one that comes late is written down without a sound."""

import datetime as dt
import hashlib
import json
import logging
import sqlite3
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass
from typing import NamedTuple

from ..clock import iso_z, kept, seconds_between
from . import devices, push
from .push import Message, Outcome

log = logging.getLogger(__name__)

# How long to wait after a try that did not reach the service; each one after doubles it.
_AGAIN_S = 30  # [T]
# The longest wait between two tries.
_AGAIN_MOST_S = 15 * 60  # [T]

# The longest title and text: with what goes around them they stay well under a push's 4096 bytes.
TITLE_MOST, BODY_MOST = 120, 400  # [C RFC 8030 7.2: 4096 bytes a service must take]
# How many characters of a text's print.
_PRINT = 16  # [T]

# An episode told, or written down unheard.
_WRITE = (
    "INSERT INTO notices_said (alert, subject, kind, episode, told, said_at)"
    " VALUES (?, ?, ?, ?, ?, ?)"
)
# Whether an episode is already written.
_KNOWN = "SELECT 1 FROM notices_said WHERE alert = ? AND subject = ? AND kind = ? AND episode = ?"
# The last episode of a kind that went out.
_LAST = (
    "SELECT episode, said_at FROM notices_said WHERE alert = ? AND subject = ? AND kind = ?"
    " AND told = 1 ORDER BY said_at DESC LIMIT 1"
)
# The last episode of a kind, told or not.
_WRITTEN = (
    "SELECT episode, told FROM notices_said WHERE alert = ? AND subject = ? AND kind = ?"
    " ORDER BY said_at DESC LIMIT 1"
)
# A message for one device.
_QUEUE = (
    "INSERT INTO push_queue (device_id, message_json, expires_at, next_at, tries)"
    " VALUES (?, ?, ?, ?, 0)"
)
# The messages whose try is due, oldest first.
_DUE = (
    "SELECT id, device_id, message_json, expires_at, tries FROM push_queue"
    " WHERE next_at <= ? ORDER BY id"
)


@dataclass(frozen=True, slots=True, kw_only=True)
class Notice:
    """An alert that may go out: told once an `episode` of its `kind` for its `subject`."""

    alert: str  # its switch
    subject: str
    kind: str
    episode: str
    at: dt.datetime  # when it happened, not when it was seen
    message: Message
    rest_s: int = 0  # not again sooner than this after the last of its kind
    quiet: bool = False  # written down unheard: another alert tells it
    # only after one of this kind went out, whose episode begins with `episode` and becomes its own
    after: str | None = None


def new(conn: sqlite3.Connection, found: Iterable[Notice]) -> list[tuple[Notice, str]]:
    """The ones not written yet, each with its episode; two of the same episode are one."""
    out: dict[tuple[str, ...], tuple[Notice, str]] = {}
    for n in found:
        episode = n.episode if n.after is None else _followed(conn, n)
        if episode is None:
            continue
        key = (n.alert, n.subject, n.kind, episode)
        if conn.execute(_KNOWN, key).fetchone() is None:
            out.setdefault(key, (n, episode))
    return list(out.values())


class Told(NamedTuple):
    """An episode of the register; `told` 0: written down unheard."""

    episode: str
    told: int


def last(conn: sqlite3.Connection, alert: str, subject: str, kind: str) -> Told | None:
    """The last episode written of a kind, told or not."""
    row = conn.execute(_WRITTEN, (alert, subject, kind)).fetchone()
    return None if row is None else Told(row["episode"], row["told"])


def last_at(conn: sqlite3.Connection, alert: str) -> str | None:
    """When an alert was last written, whatever it said."""
    said = "SELECT MAX(said_at) FROM notices_said WHERE alert = ?"
    return conn.execute(said, (alert,)).fetchone()[0]


def print_of(text: str) -> str:
    """A text's print, short and always the same: it tells two episodes apart on a device."""
    return hashlib.sha256(text.encode()).hexdigest()[:_PRINT]


def _followed(conn: sqlite3.Connection, n: Notice) -> str | None:
    """The episode this one closes; None: nothing was told that it could close."""
    before = conn.execute(_LAST, (n.alert, n.subject, n.after)).fetchone()
    return before["episode"] if before and before["episode"].startswith(n.episode) else None


def tell(
    conn: sqlite3.Connection,
    fresh: Iterable[tuple[Notice, str]],
    now: dt.datetime,
    is_on: Callable[[str], bool],
) -> int:
    """Caller's transaction. Writes them down and queues those still news for every device; returns
    how many. With its switch off one stays silent, or turning it on would tell the past."""
    receivers, told = devices.every(conn), 0
    for n, episode in fresh:
        # a clock ahead of ours says it is still to come: it is news from now
        left_s = n.message.lasts_s - max(0.0, seconds_between(n.at, now))
        loud = is_on(n.alert) and not n.quiet and left_s > 0 and not _resting(conn, n, now)
        conn.execute(_WRITE, (n.alert, n.subject, n.kind, episode, loud, iso_z(now)))
        if loud:
            told += 1
            ends = iso_z(now + dt.timedelta(seconds=left_s))
            row = (json.dumps(asdict(n.message)), ends, iso_z(now))
            conn.executemany(_QUEUE, [(d.id, *row) for d in receivers])
    return told


def _resting(conn: sqlite3.Connection, n: Notice, now: dt.datetime) -> bool:
    """One of its kind went out a moment ago."""
    last = conn.execute(_LAST, (n.alert, n.subject, n.kind)).fetchone()
    return last is not None and seconds_between(kept(last["said_at"]), now) < n.rest_s


def deliver(conn: sqlite3.Connection, now: dt.datetime) -> None:
    """Every message whose try is due. One the service did not take waits, longer each time, until
    it is no longer news."""
    due = conn.execute(_DUE, (iso_z(now),)).fetchall()
    if not due:
        return
    key = devices.private_key(conn)
    known = {d.id: d for d in devices.every(conn)}
    for row in due:
        left_s = int(seconds_between(now, kept(row["expires_at"])))
        device = known.get(row["device_id"])
        if left_s <= 0 or device is None:
            conn.execute("DELETE FROM push_queue WHERE id = ?", (row["id"],))
            continue
        message = Message(**{**json.loads(row["message_json"]), "lasts_s": left_s})
        outcome = push.send(device, key, message)
        if outcome == Outcome.UNREACHABLE:
            wait = min(_AGAIN_S * 2 ** row["tries"], _AGAIN_MOST_S)
            conn.execute(
                "UPDATE push_queue SET tries = tries + 1, next_at = ? WHERE id = ?",
                (iso_z(now + dt.timedelta(seconds=wait)), row["id"]),
            )
            continue
        conn.execute("DELETE FROM push_queue WHERE id = ?", (row["id"],))
        if outcome == Outcome.GONE:
            devices.remove(conn, device.id)
            del known[device.id]
