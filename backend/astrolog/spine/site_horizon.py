"""A site's horizon file, imported or taken away (planner.md, "L'orizzonte del sito"): read once
here, written with the profile the page draws, and the projects' hours follow at once."""

import codecs
import json
import sqlite3

from ..clock import now_iso
from ..ephemeris.horizon import FULL_TURN, HorizonError, altitude_at, parse_hrz
from ..site_of import home_tonight
from . import project_ahead

# [T] a horizon is a few hundred short lines: N.I.N.A.'s own example is five
MAX_BYTES = 256 * 1024
# [T] the page draws and reads one direction per degree
PROFILE_STEP_DEG = 1
_ROUND = 2  # [T] hundredths of a degree: below what any horizon measure holds

# Byte order marks a horizon file may start with, and the codec each means.
_BOMS = (
    (codecs.BOM_UTF8, "utf-8-sig"),
    (codecs.BOM_UTF16_LE, "utf-16"),
    (codecs.BOM_UTF16_BE, "utf-16"),
)


def _text(raw: bytes) -> str:
    """UTF-8, or UTF-16 with its mark as Windows Notepad saves it."""
    codec = next((name for bom, name in _BOMS if raw.startswith(bom)), "utf-8")
    try:
        text = raw.decode(codec)
    except UnicodeDecodeError as err:
        raise HorizonError from err
    if "\x00" in text:
        raise HorizonError
    return text


def put(conn: sqlite3.Connection, site_id: int, file_name: str, raw: bytes) -> None:
    """In the caller's transaction, on a site that exists. Raises `HorizonError` when the file
    holds fewer than two azimuth-altitude pairs."""
    read = parse_hrz(_text(raw))
    profile = [
        round(altitude_at(read.points, az), _ROUND)
        for az in range(0, int(FULL_TURN), PROFILE_STEP_DEG)
    ]
    drawn = json.dumps({"points": read.points, "profile": profile})
    conn.execute(
        "UPDATE sites SET horizon_json = ?, horizon_file = ?, horizon_read = ?, horizon_at = ?"
        " WHERE id = ?",
        (drawn, file_name, read.read, now_iso(), site_id),
    )
    project_ahead.follow(conn, home_tonight(conn))


def remove(conn: sqlite3.Connection, site_id: int) -> None:
    """In the caller's transaction."""
    conn.execute(
        "UPDATE sites SET horizon_json = NULL, horizon_file = NULL, horizon_read = NULL,"
        " horizon_at = NULL WHERE id = ?",
        (site_id,),
    )
    project_ahead.follow(conn, home_tonight(conn))
