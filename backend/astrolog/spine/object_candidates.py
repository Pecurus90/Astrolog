"""Candidates for asking cards, written by whoever changes their inputs: the sky's (doubtful
objects, frames put out), the file name's for an unnamed group (ADR 0026)."""

import sqlite3
from typing import Any

from ..catalog import lookup
from ..db.replace_table import replace_rows
from ..vocab.object_label import clean_object_name, without_panel
from . import body_names, identify, unnamed
from . import objects as obj
from .identify_decide import DOUBT

# Columns of `object_candidates`, in the order rows are built.
_COLUMNS = ("object_key", "rank", "slug", "name", "common_name", "in_frame", "source")
# Candidate sources: the solved sky, the file names, a name of more than one object.
_SKY, _FILE_NAME, _NAME = "sky", "file_name", "name"
# Every counted frame's file name, NULL included: one name for all or no proposal, since the
# answer covers the whole group. Wider than `by_group` (copies and set-aside out only): stricter.
_FILE_NAMES_OF_GROUP = (
    "SELECT DISTINCT file_object FROM frames"
    " WHERE unnamed_key = ? AND copy_of IS NULL AND set_aside IS NULL"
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
        skies[r["key"]] = dict(r)
    no_sky = []
    for row in obj.identities(conn):
        if row["identity_confidence"] != DOUBT:
            continue
        if sky := obj.a_frame_of(conn, row["id"]):
            skies[obj.stable_key(row)] = sky
        elif obj.stable_key(row) not in skies:
            no_sky.append(obj.stable_key(row))
    rows: list[tuple[Any, ...]] = []
    for key, sky in skies.items():
        # a doubted body or comet is the first answer, or "it is the Moon" could not be said
        own = body_names.builtin_name(conn, key)
        first = [(key, 0, key, own, None, 1, _SKY)] if own else []
        rows.extend(first)
        found = identify.candidates(conn, sky)
        for rank, c in enumerate(found, start=len(first)):
            rows.append((key, rank, c.slug, c.name, c.common_name, c.in_frame, _SKY))
        if not first and not found:
            no_sky.append(key)  # an empty patch of sky says nothing of the name
    for key in no_sky:
        rows.extend(_meanings(conn, key, key))
    rows.extend(_file_name_proposals(conn))
    replace_rows(conn, "object_candidates", _COLUMNS, rows)


def _meanings(conn: sqlite3.Connection, key: str, name: str | None) -> list[tuple[Any, ...]]:
    """Every entry a short form may name (`Abell 31`: two), when no sky says which."""
    found = lookup.readings(conn, name) if lookup.other_readings(conn, name) else []
    return [(key, i, e.slug, e.name, e.common_name, None, _NAME) for i, e in enumerate(found)]


def _file_name_proposals(conn: sqlite3.Connection) -> list[tuple[Any, ...]]:
    """A catalog entry only, read like a header name (learned rules too): a free name is written
    by hand, it is no click."""
    rows: list[tuple[Any, ...]] = []
    for group in unnamed.by_group(conn):
        written = {r[0] for r in conn.execute(_FILE_NAMES_OF_GROUP, (group.key,))}
        key = unnamed.FRAMES_KEY + group.key
        # as written, then without the mosaic's panels: many panels, one target
        for names in (written, {n and without_panel(n) for n in written}):
            name = next(iter(names)) if len(names) == 1 else None
            if name is not None and (found := _proposals(conn, key, name)):
                rows.extend(found)
                break
    return rows


def _proposals(conn: sqlite3.Connection, key: str, name: str) -> list[tuple[Any, ...]]:
    """What one file name proposes to its group: its entry, or every entry it may mean."""
    entry = identify.catalog_entry_of_name(conn, name)
    if entry is not None:
        return [(key, 0, entry.slug, entry.name, entry.common_name, None, _FILE_NAME)]
    return _meanings(conn, key, clean_object_name(name))
