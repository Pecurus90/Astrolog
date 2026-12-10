"""Candidates for asking cards, written by whoever changes their inputs: the sky's (doubtful
objects, frames put out), the file name's for an unnamed group (ADR 0026)."""

import sqlite3
from typing import Any

from ..db.replace_table import replace_rows
from . import body_names, identify, unnamed
from . import objects as obj
from .identify_decide import DOUBT

# Columns of `object_candidates`, in the order rows are built.
_COLUMNS = ("object_key", "rank", "slug", "name", "common_name", "in_frame", "source")
_SKY, _FILE_NAME = "sky", "file_name"  # Candidate sources: the solved sky, the file names.
# Every counted frame's file name, NULL included: one name for all or no proposal, since the
# answer covers the whole group. Wider than `by_group` (copies and set-aside out only): stricter.
_FILE_NAMES_OF_GROUP = (
    "SELECT DISTINCT file_object FROM frames"
    " WHERE unnamed_key = ? AND copy_of IS NULL AND set_aside IS NULL LIMIT 2"
)

# One measured sky per key: its frames look at the same patch.
_OUT_SKIES = """
SELECT f.found_key AS key, w.ra_deg, w.dec_deg, w.scale_arcsec_px, w.rotation_deg, w.width_deg,
  w.height_deg
FROM frames f JOIN frame_sky w ON w.frame_id = f.id
WHERE f.found_key IS NOT NULL AND f.object_id IS NULL
  AND f.id = (SELECT MIN(g.id) FROM frames g JOIN frame_sky v ON v.frame_id = g.id
              WHERE g.found_key = f.found_key AND g.object_id IS NULL)
"""


def write(conn: sqlite3.Connection) -> None:
    """Most likely first; all or nothing (`replace_rows`)."""
    skies: dict[str, dict[str, Any]] = {}
    for r in conn.execute(_OUT_SKIES).fetchall():
        skies[r["key"]] = {k: r[k] for k in r.keys() if k != "key"}  # noqa: SIM118 - a Row
    for row in obj.identities(conn):
        if row["identity_confidence"] == DOUBT and (sky := obj.a_frame_of(conn, row["id"])):
            skies[obj.stable_key(row)] = sky
    rows: list[tuple[Any, ...]] = []
    for key, sky in skies.items():
        # a doubted body or comet is the first answer, or "it is the Moon" could not be said
        own = body_names.builtin_name(conn, key)
        first = [(key, 0, key, own, None, 1, _SKY)] if own else []
        rows.extend(first)
        for rank, c in enumerate(identify.candidates(conn, sky), start=len(first)):
            rows.append((key, rank, c.slug, c.name, c.common_name, c.in_frame, _SKY))
    rows.extend(_file_name_proposals(conn))
    replace_rows(conn, "object_candidates", _COLUMNS, rows)


def _file_name_proposals(conn: sqlite3.Connection) -> list[tuple[Any, ...]]:
    """A catalog entry only, read like a header name (learned rules too): a free name is written
    by hand, it is no click."""
    rows: list[tuple[Any, ...]] = []
    for group in unnamed.by_group(conn):
        names = [r[0] for r in conn.execute(_FILE_NAMES_OF_GROUP, (group.key,))]
        if len(names) != 1 or names[0] is None:
            continue
        entry = identify.catalog_entry_of_name(conn, names[0])
        if entry is not None:
            key = unnamed.FRAMES_KEY + group.key
            rows.append((key, 0, entry.slug, entry.name, entry.common_name, None, _FILE_NAME))
    return rows
