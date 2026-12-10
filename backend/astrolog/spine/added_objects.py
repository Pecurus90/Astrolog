"""Objects added from Sesame's answer (step 41.5, planner.md "Oggetti aggiunti"): found by name like
an entry, and by the sky only where their centre falls in the field (ADR 0026)."""

import sqlite3

from ..catalog import NamedEntry
from ..vocab.bodies import added_of_slug, added_slug
from .online_names import Lookup, key_of

# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# Writes an added object, replacing the one with its key.
_ADD = (
    "INSERT OR REPLACE INTO added_objects(key, name, oname, ra_deg, dec_deg, type_code, resolver,"
    " added_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
)
# An added object's name, place and type, by its key.
_BY_KEY = "SELECT name, ra_deg, dec_deg, type_code FROM added_objects WHERE key = ?"


class OnlineNotFoundError(ValueError):
    """Nothing to add: never asked, not found, or found as a catalog entry (answered by slug)."""


def add(conn: sqlite3.Connection, found: Lookup | None, now: str) -> str:
    """Its app key. Only an answer that found it (with its place: `online_lookups` CHECK), and
    landed on no catalog entry."""
    if found is None or not found.found or found.slug:
        raise OnlineNotFoundError(found.name if found else "")
    conn.execute(
        _ADD,
        (
            found.key,
            found.name,
            found.oname,
            found.ra_deg,
            found.dec_deg,
            found.type_code,
            found.resolver,
            now,
        ),
    )
    return added_slug(found.key)


def name_of(conn: sqlite3.Connection, slug: str | None) -> str | None:
    """Name of the added object behind an `added:` slug; None for other slugs or unknown keys."""
    key = added_of_slug(slug)
    row = conn.execute(_BY_KEY, (key,)).fetchone() if key else None
    return row[0] if row else None


def entry(conn: sqlite3.Connection, name: str) -> NamedEntry | None:
    """As a catalog entry by its designation: what the deciders read. No constellation, size or
    magnitude: Sesame does not give them."""
    key = key_of(name)
    row = conn.execute(_BY_KEY, (key,)).fetchone()
    if row is None:
        return None
    return NamedEntry(
        slug=added_slug(key),
        name=row[0],
        common_name=None,
        ra_deg=row[1],
        dec_deg=row[2],
        constellation="",
        type_code=row[3] or "UNKNOWN",
        kinds_json=None,
        size_major_arcmin=None,
        size_minor_arcmin=None,
        position_angle_deg=None,
        magnitude=None,
        magnitude_band=None,
        surface_brightness=None,
        distance_ly=None,
        opacity=None,
        is_primary=1,
    )
