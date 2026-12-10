"""The low object per frame, star or extended by the catalog family (ADR 0039). Rewritten whole
after identify's and Behind's rounds; read later by selection (40.1) and the pages."""

import sqlite3

from ..catalog.family import TYPE_FAMILY, Family
from ..db.replace_table import replace_rows
from ..db.transaction import transaction
from .frame_rules import low_object

# originals only, as the rules between frames: a copy is the same sky
_FRAMES = """
SELECT f.id, s.altitude_deg, e.type_code
FROM frames AS f
JOIN pipeline_sky AS s ON s.frame_id = f.id
JOIN objects AS o ON o.id = f.object_id
JOIN catalog_entries AS e ON e.slug = o.catalog_slug
WHERE f.image_type = 'light' AND f.copy_of IS NULL AND s.altitude_deg IS NOT NULL
"""
# Catalog families judged as extended objects for the low-altitude rule
_EXTENDED = frozenset((Family.GALAXY, Family.NEBULA, Family.CLUSTER))

# module level: mutmut upper-cases SQL names in functions, and SQLite ignores case

_TABLE = "pipeline_low_objects"  # Name of the per-frame low-object table.
_COLUMNS = ("frame_id", "low", "star")  # Columns: frame id, low (0/1), star-like (0/1).


def rebuild(conn: sqlite3.Connection) -> None:
    """A kind the catalog does not say (OTHER, UNKNOWN) gets no row: no threshold is made up."""
    with transaction(conn):
        rows = []
        for frame_id, altitude, code in conn.execute(_FRAMES).fetchall():
            family = TYPE_FAMILY.get(code, Family.OTHER)
            if family != Family.STAR and family not in _EXTENDED:
                continue
            star = family == Family.STAR
            rows.append((frame_id, int(bool(low_object(altitude, star=star))), int(star)))
        replace_rows(conn, _TABLE, _COLUMNS, rows)
