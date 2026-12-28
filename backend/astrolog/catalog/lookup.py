"""The cone search goes through the unit vector: a circle on the sky becomes an indexed box on
x, y, z, then the dot product decides, with no right ascension wrap at 0/360 to remember."""

import json
import math
import sqlite3
from collections.abc import Collection
from dataclasses import dataclass, fields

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
    return _by_key(conn, designation.key(raw))


def other_readings(conn: sqlite3.Connection, raw: str | None) -> list[NamedEntry]:
    """The entries a short form may ALSO name (`designation.other_keys`): the sky chooses."""
    found = (_by_key(conn, key) for key in designation.other_keys(raw))
    return [e for e in found if e]


def readings(conn: sqlite3.Connection, raw: str | None) -> list[NamedEntry]:
    """Every entry a name may mean, the plain reading first."""
    plain = by_designation(conn, raw)
    others = other_readings(conn, raw)
    return [plain, *others] if plain else others


# The entry with one designation key. Module level: mutmut upper-cases SQL in functions.
_WITH_KEY = (
    f"SELECT {_columns('e.')}, n.is_primary FROM catalog_entries e"  # noqa: S608 - constant columns
    " JOIN catalog_names n ON n.slug = e.slug WHERE n.key = ?"
)


def _by_key(conn: sqlite3.Connection, key: str | None) -> NamedEntry | None:
    """The entry with this designation key; None if absent."""
    row = conn.execute(_WITH_KEY, (key,)).fetchone()
    return NamedEntry(**dict(row)) if row else None


def by_slug(conn: sqlite3.Connection, slug: str) -> CatalogEntry | None:
    """The catalogue entry with this slug; None if absent."""
    row = conn.execute(
        f"SELECT {_columns()} FROM catalog_entries WHERE slug = ?",  # noqa: S608 - constant columns
        (slug,),
    ).fetchone()
    return CatalogEntry(**dict(row)) if row else None


# The box a cone narrows to, on the indexed unit vector; its values are `Cone.box`.
IN_BOX = "x BETWEEN ? AND ? AND y BETWEEN ? AND ? AND z BETWEEN ? AND ?"


@dataclass(frozen=True, slots=True)
class Cone:
    """A circle on the sky: its centre's unit vector, and the angle of its edge."""

    centre: tuple[float, float, float]
    radius_deg: float

    @classmethod
    def around(cls, ra_deg: float, dec_deg: float, radius_deg: float) -> "Cone":
        """Beyond half the sky the cone is the whole sky."""
        return cls(unit_vector(ra_deg, dec_deg), min(max(radius_deg, 0.0), 180.0))

    def box(self) -> tuple[float, ...]:
        """The values of `IN_BOX`: the chord subtending the angle, each side of the centre."""
        chord = 2 * math.sin(math.radians(self.radius_deg) / 2)
        return tuple(c + side for c in self.centre for side in (-chord, chord))

    def separation_deg(self, at: tuple[float, float, float]) -> float | None:
        """Degrees from the centre; None in the box's corners, outside the circle."""
        cos_sep = sum(a * b for a, b in zip(at, self.centre, strict=True))
        if cos_sep < math.cos(math.radians(self.radius_deg)):
            return None
        return units.separation_deg_from_cosine(cos_sep)


def in_cone(
    conn: sqlite3.Connection, ra_deg: float, dec_deg: float, radius_deg: float
) -> list[NearEntry]:
    """Nearest first, each with its `sep_deg`: choosing the subject needs the offset, not only the
    list."""
    circle = Cone.around(ra_deg, dec_deg, radius_deg)
    out = []
    for row in conn.execute(
        f"SELECT {_columns()}, x, y, z FROM catalog_entries WHERE {IN_BOX}",  # noqa: S608 - constant columns
        circle.box(),
    ):
        entry = dict(row)
        sep = circle.separation_deg((entry.pop("x"), entry.pop("y"), entry.pop("z")))
        if sep is not None:
            out.append(NearEntry(**entry, sep_deg=sep))
    return sorted(out, key=lambda e: e.sep_deg)
