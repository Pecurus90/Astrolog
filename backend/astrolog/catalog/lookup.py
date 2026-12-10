"""The cone search goes through the unit vector: a circle on the sky becomes an indexed box on
x, y, z, then the dot product decides, with no right ascension wrap at 0/360 to remember."""

import json
import math
import sqlite3
from collections.abc import Collection
from dataclasses import fields

from .. import units
from . import CatalogEntry, NamedEntry, NearEntry, designation
from .load import unit_vector

_FIELDS = tuple(f.name for f in fields(CatalogEntry))  # columns read into a CatalogEntry


def _columns(prefix: str = "") -> str:
    """SELECT list of the entry columns, each with an optional table prefix."""
    return ", ".join(prefix + f for f in _FIELDS)


def names_by_slug(conn: sqlite3.Connection, slugs: Collection[str]) -> dict[str, str]:
    """The names of many entries in one query; a slug that is gone is missing."""
    if not slugs:
        return {}
    rows = conn.execute(
        "SELECT slug, name FROM catalog_entries WHERE slug IN (SELECT value FROM json_each(?))",
        (json.dumps(sorted(slugs)),),
    )
    return {r["slug"]: r["name"] for r in rows}


def by_designation(conn: sqlite3.Connection, raw: str | None) -> NamedEntry | None:
    """Also `is_primary`, whether the name searched is the entry's own: `NGC 224` and `M 31` are
    one object, and identify tells `exact_name` from `historic_name` by it."""
    key = designation.key(raw)
    if key is None:
        return None
    row = conn.execute(
        f"SELECT {_columns('e.')}, n.is_primary FROM catalog_entries e"  # noqa: S608 - constant columns
        " JOIN catalog_names n ON n.slug = e.slug WHERE n.key = ?",
        (key,),
    ).fetchone()
    return NamedEntry(**dict(row)) if row else None


def by_slug(conn: sqlite3.Connection, slug: str) -> CatalogEntry | None:
    """The catalogue entry with this slug; None if absent."""
    row = conn.execute(
        f"SELECT {_columns()} FROM catalog_entries WHERE slug = ?",  # noqa: S608 - constant columns
        (slug,),
    ).fetchone()
    return CatalogEntry(**dict(row)) if row else None


def in_cone(
    conn: sqlite3.Connection, ra_deg: float, dec_deg: float, radius_deg: float
) -> list[NearEntry]:
    """Nearest first, each with its `sep_deg`: choosing the subject needs the offset, not only the
    list."""
    radius_deg = min(max(radius_deg, 0.0), 180.0)  # beyond half the sky the cone is the whole sky
    cx, cy, cz = unit_vector(ra_deg, dec_deg)
    # The chord subtending the angle: the side of the box that narrows the search.
    chord = 2 * math.sin(math.radians(radius_deg) / 2)
    min_cos = math.cos(math.radians(radius_deg))

    out = []
    for row in conn.execute(
        f"SELECT {_columns()}, x, y, z FROM catalog_entries"  # noqa: S608 - constant columns
        " WHERE x BETWEEN ? AND ? AND y BETWEEN ? AND ? AND z BETWEEN ? AND ?",
        (cx - chord, cx + chord, cy - chord, cy + chord, cz - chord, cz + chord),
    ):
        entry = dict(row)
        cos_sep = entry.pop("x") * cx + entry.pop("y") * cy + entry.pop("z") * cz
        if cos_sep < min_cos:
            continue  # inside the box but outside the circle: the corners of the square
        out.append(NearEntry(**entry, sep_deg=units.separation_deg_from_cosine(cos_sep)))
    return sorted(out, key=lambda e: e.sep_deg)
