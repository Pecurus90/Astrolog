"""The picture of each setup's last frame, as N.I.N.A. stretched it (notte-col-plugin.md par. 8):
one per setup, the new one over the old."""

import sqlite3
from dataclasses import dataclass
from typing import Final

from ..site_of import night_said
from . import live_status

# The largest picture taken.
MAX_BYTES: Final = 2 * 1024 * 1024  # [D ACCORDO, 26/12: under 2 MB, long side 1280 px]
# How every JPEG begins.
_JPEG = b"\xff\xd8\xff"  # [C ITU-T T.81 table B.1: SOI, then a marker]

# The picture's words; its frame may come later, or never. No night of its own.
_ABOUT = (
    "SELECT p.frame_id, a.night_date, a.filter_name,"
    " a.exposure_s, COALESCE(a.start_utc, p.put_at) AS at, p.put_at FROM live_pictures AS p"
    " LEFT JOIN announced_frames AS a ON a.id = p.frame_id WHERE p.setup_id = ?"
)


@dataclass(frozen=True, slots=True)
class Picture:
    """What a setup's picture shows."""

    frame_id: str
    night_date: str | None
    filter_name: str | None
    exposure_s: float | None
    at: str


def is_jpeg(raw: bytes) -> bool:
    """The bytes say so, not the sender."""
    return raw.startswith(_JPEG)


def put(conn: sqlite3.Connection, setup_id: int, frame_id: str, jpeg: bytes, now: str) -> bool:
    """Caller's transaction. The setup's picture from now on; `False`: no such setup."""
    if not live_status.is_setup(conn, setup_id):
        return False
    conn.execute(
        "INSERT OR REPLACE INTO live_pictures (setup_id, frame_id, jpeg, put_at)"
        " VALUES (?, ?, ?, ?)",
        (setup_id, frame_id, jpeg, now),
    )
    return True


def about(conn: sqlite3.Connection, setup_id: int) -> Picture | None:
    """The setup's picture in words."""
    row = conn.execute(_ABOUT, (setup_id,)).fetchone()
    if row is None:
        return None
    night = night_said(conn, row["night_date"], row["put_at"])
    return Picture(row["frame_id"], night, row["filter_name"], row["exposure_s"], row["at"])


def read(conn: sqlite3.Connection, setup_id: int) -> bytes | None:
    """The setup's picture itself."""
    row = conn.execute("SELECT jpeg FROM live_pictures WHERE setup_id = ?", (setup_id,)).fetchone()
    return None if row is None else row[0]
