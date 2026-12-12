"""A name the catalog lacks, asked online (step 41.5): each click asks Sesame, the answer stays
written. An answer landing on a catalog entry proposes that entry, never a second object."""

import sqlite3
from dataclasses import astuple, dataclass

from .. import net
from ..catalog import designation, lookup, sesame
from ..db.transaction import transaction
from ..units import ARCMIN_PER_DEG
from ..vocab.header_value import normalize_header_value

# An entry without a size still owns its point: two lists' positions of one object disagree by
# about that much (Sh2-129: 0.8' between Sesame and the catalog).
POINT_REACH_ARCMIN = 1.0  # [T]


@dataclass(frozen=True)
class Lookup:
    """One name asked online: the answer, its coordinates, type and resolver, the catalog entry it
    hits."""

    key: str
    name: str
    found: bool
    oname: str | None
    ra_deg: float | None
    dec_deg: float | None
    type_code: str | None
    resolver: sesame.Resolver | None
    slug: str | None  # the catalog entry it lands on: proposed instead of a new object
    asked_at: str


# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# Columns of a Sesame lookup row.
_COLUMNS = "key, name, found, oname, ra_deg, dec_deg, type_code, resolver, slug, asked_at"
# Writes one Sesame lookup, replacing the earlier one for its key.
_WRITE = (
    f"INSERT OR REPLACE INTO online_lookups({_COLUMNS})"  # noqa: S608 - constant columns
    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
)
# Every written Sesame lookup.
_READ = f"SELECT {_COLUMNS} FROM online_lookups"  # noqa: S608 - constant columns
# half the widest entry, in degrees: no entry holds a place farther from its centre
_WIDEST = "SELECT COALESCE(MAX(size_major_arcmin), 0) / 120.0 FROM catalog_entries"


def key_of(name: str) -> str:
    """The catalog's key for a designation, else the header's spelling made plain: one home for the
    cache, the added objects and the page."""
    return designation.key(name) or normalize_header_value(name)


def ask(
    conn: sqlite3.Connection, name: str, now: str, fetch: net.Fetch | None = None
) -> Lookup | net.Failure:
    """Every call goes out: the click is the request. A network fault writes nothing."""
    answer = sesame.resolve(name, fetch)
    if isinstance(answer, net.Failure):
        return answer
    if answer is None:
        out = Lookup(key_of(name), name, False, None, None, None, None, None, None, now)
    else:
        slug = _entry_of(conn, answer)
        out = Lookup(
            key_of(name),
            name,
            True,
            answer.oname,
            answer.ra_deg,
            answer.dec_deg,
            answer.type_code,
            answer.resolver,
            slug,
            now,
        )
    with transaction(conn):
        conn.execute(_WRITE, astuple(out))
    return out


def read(conn: sqlite3.Connection) -> dict[str, Lookup]:
    """Every written Sesame lookup, by its name key."""
    out = {}
    for key, name, found, oname, ra, dec, type_code, resolver, slug, at in conn.execute(_READ):
        out[key] = Lookup(
            key, name, bool(found), oname, ra, dec, type_code, _resolver(resolver), slug, at
        )
    return out


def _resolver(value: str | None) -> sesame.Resolver | None:
    """The Sesame resolver a lookup's stored text names, None if empty."""
    return sesame.Resolver(value) if value else None


def _entry_of(conn: sqlite3.Connection, found: sesame.Found) -> str | None:
    """By Sesame's own name first; else the nearest entry whose extent holds the place."""
    named = lookup.by_designation(conn, found.oname)
    if named is not None:
        return named.slug
    radius_deg = max(conn.execute(_WIDEST).fetchone()[0], POINT_REACH_ARCMIN / ARCMIN_PER_DEG)
    for near in lookup.in_cone(conn, found.ra_deg, found.dec_deg, radius_deg):
        size = near.size_major_arcmin
        reach = max(size / 2, POINT_REACH_ARCMIN) if size else POINT_REACH_ARCMIN
        if near.sep_deg * ARCMIN_PER_DEG <= reach:
            return near.slug
    return None
