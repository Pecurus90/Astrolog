"""A site's horizon: the N.I.N.A. file, the table of points and the margin (planner.md,
"L'orizzonte del sito"). Who changes one writes the window they make; the projects follow."""

import codecs
import json
import sqlite3
from collections.abc import Sequence

from ..clock import now_iso
from ..ephemeris import edges
from ..ephemeris.edges import Edge, EdgePoint
from ..ephemeris.horizon import HorizonError, Point, parse_hrz
from ..site_of import home_tonight
from . import project_ahead

# [T] a horizon is a few hundred short lines: N.I.N.A.'s own example is five
MAX_BYTES = 256 * 1024
# Widest margin a site may ask, degrees: past it no sky is left between the edges.
MARGIN_MAX_DEG = 45  # [T]

# Byte order marks a horizon file may start with, and the codec each means.
_BOMS = (
    (codecs.BOM_UTF8, "utf-8-sig"),
    (codecs.BOM_UTF16_LE, "utf-16"),
    (codecs.BOM_UTF16_BE, "utf-16"),
)
# A plain Excel CSV on a western Windows: only its heading has letters past ASCII.
# [C Microsoft, "Save As CSV (Comma delimited)": the system's ANSI code page]
_SHEET_CODEC = "cp1252"

# What a site's window is made from.
_SOURCES = (
    "SELECT horizon_json ->> '$.points' AS file, horizon_points_json AS points,"
    " horizon_margin_deg AS margin FROM sites WHERE id = ?"
)
# Writes a site's window.
_WINDOW = "UPDATE sites SET horizon_window_json = ? WHERE id = ?"
# Writes the N.I.N.A. file's columns.
_FILE = (
    "UPDATE sites SET horizon_json = ?, horizon_file = ?, horizon_read = ?, horizon_at = ?"
    " WHERE id = ?"
)
# Writes the table's columns.
_TABLE = (
    "UPDATE sites SET horizon_points_json = ?, horizon_points_file = ?, horizon_points_at = ?"
    " WHERE id = ?"
)
# Writes the table's points, its name and day kept.
_POINTS = "UPDATE sites SET horizon_points_json = ? WHERE id = ?"
# Writes the margin.
_MARGIN = "UPDATE sites SET horizon_margin_deg = ? WHERE id = ?"


class NoSuchPointError(LookupError):
    """No point of that edge in that direction, or no table at all."""


class LastPointsError(ValueError):
    """An edge would be left with a single point: a line needs two."""


def _text(raw: bytes, fallback: str | None = None) -> str:
    """UTF-8, or UTF-16 with its mark as Windows Notepad saves it, else `fallback`."""
    codec = next((name for bom, name in _BOMS if raw.startswith(bom)), "utf-8")
    try:
        text = raw.decode(codec)
    except UnicodeDecodeError as err:
        if fallback is None:
            raise HorizonError from err
        text = raw.decode(fallback, errors="replace")
    if "\x00" in text:
        raise HorizonError
    return text


def points_of(written: str | None) -> tuple[EdgePoint, ...]:
    """A table's points from its column; none without a table."""
    return tuple(EdgePoint(az, alt, Edge(edge)) for az, alt, edge in json.loads(written or "[]"))


def _written(points: Sequence[EdgePoint]) -> str:
    """A table's points as its column holds them, by azimuth."""
    return json.dumps([[p.azimuth, p.altitude, p.edge] for p in sorted(points)])


def rebuild(conn: sqlite3.Connection, site_id: int) -> None:
    """The window from what the site holds now, for the counts and the page; none without edges."""
    row = conn.execute(_SOURCES, (site_id,)).fetchone()
    file: list[Point] | None = None if row["file"] is None else json.loads(row["file"])
    points = points_of(row["points"])
    drawn = None
    if file is not None or points:
        window = edges.window(file, points, row["margin"])
        shown = edges.profiles(file, points, row["margin"])
        drawn = json.dumps({
            "floor": window.floor, "ceiling": window.ceiling, "profiles": shown,
        })  # fmt: skip
    conn.execute(_WINDOW, (drawn, site_id))


def _follow(conn: sqlite3.Connection, site_id: int) -> None:
    """The window, then the projects' hours on it."""
    rebuild(conn, site_id)
    project_ahead.follow(conn, home_tonight(conn))


def put(conn: sqlite3.Connection, site_id: int, file_name: str, raw: bytes) -> None:
    """In the caller's transaction, on a site that exists. Raises `HorizonError` when the file
    holds fewer than two azimuth-altitude pairs."""
    read = parse_hrz(_text(raw))
    drawn = json.dumps({"points": read.points})
    conn.execute(_FILE, (drawn, file_name, read.read, now_iso(), site_id))
    _follow(conn, site_id)


def remove(conn: sqlite3.Connection, site_id: int) -> None:
    """In the caller's transaction."""
    conn.execute(_FILE, (None, None, None, None, site_id))
    _follow(conn, site_id)


def put_table(conn: sqlite3.Connection, site_id: int, file_name: str, raw: bytes) -> None:
    """In the caller's transaction, on a site that exists. Raises `HorizonError` when no edge has
    two points, or one has a single point."""
    points = edges.parse_table(_text(raw, _SHEET_CODEC))
    conn.execute(_TABLE, (_written(points), file_name, now_iso(), site_id))
    _follow(conn, site_id)


def remove_table(conn: sqlite3.Connection, site_id: int) -> None:
    """In the caller's transaction."""
    conn.execute(_TABLE, (None, None, None, site_id))
    _follow(conn, site_id)


def _table(conn: sqlite3.Connection, site_id: int) -> tuple[EdgePoint, ...]:
    """The points of a site that has a table; else `NoSuchPointError`."""
    found = points_of(conn.execute(_SOURCES, (site_id,)).fetchone()["points"])
    if not found:
        raise NoSuchPointError
    return found


def put_point(conn: sqlite3.Connection, site_id: int, point: EdgePoint) -> None:
    """A point back in the table, in place of the one of its edge in that direction.
    `LastPointsError` when it would be alone on its edge."""
    kept = [p for p in _table(conn, site_id) if (p.azimuth, p.edge) != (point.azimuth, point.edge)]
    if not edges.whole([*kept, point]):
        raise LastPointsError
    conn.execute(_POINTS, (_written([*kept, point]), site_id))
    _follow(conn, site_id)


def remove_point(conn: sqlite3.Connection, site_id: int, azimuth: float, edge: Edge) -> None:
    """One wrong point out of the table. `LastPointsError` when its edge has two."""
    points = _table(conn, site_id)
    kept = [p for p in points if (p.azimuth, p.edge) != (azimuth, edge)]
    if len(kept) == len(points):
        raise NoSuchPointError
    if not edges.whole(kept):
        raise LastPointsError
    conn.execute(_POINTS, (_written(kept), site_id))
    _follow(conn, site_id)


def set_margin(conn: sqlite3.Connection, site_id: int, margin_deg: float) -> None:
    """In the caller's transaction."""
    conn.execute(_MARGIN, (margin_deg, site_id))
    _follow(conn, site_id)
