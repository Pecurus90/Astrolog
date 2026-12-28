"""Trova by name in the Planner: the whole catalogue and the added objects, the Criteri ignored
(planner.md, "Trova"). Rules from old catalogs/lookup.py, ranks from the tavola's type-ahead."""

import json
import math
import sqlite3
from dataclasses import dataclass
from enum import StrEnum

from ..catalog import designation
from ..catalog.fuzzy import loose, within_one_edit
from ..vocab.bodies import added_slug
from .archive import like_escaped
from .online_names import key_of

# Least characters of a query before common names are searched.
# [D tavola v84 cupola.js:86-98: common names from three characters]
NAME_FROM = 3
# Least characters of a query or word before one-letter misspellings are matched.
# [D old catalogs/lookup.py:363: one letter off from four characters]
MISSPELT_FROM = 4


class Match(StrEnum):
    """How the name was found, strongest first: the order of the list."""

    DESIGNATION = "designation"
    NAME = "name"
    NAME_START = "name_start"
    DESIGNATION_START = "designation_start"
    WORD_START = "word_start"
    INSIDE = "inside"
    MISSPELT = "misspelt"


# Each match kind's strength, 0 the strongest.
_RANK = {m: i for i, m in enumerate(Match)}
# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# Catalogue designations with one of the listed keys.
_BY_KEY = (
    "SELECT slug, catalog, designation FROM catalog_names WHERE key IN"
    " (SELECT value FROM json_each(?))"
)
# The added object with this key.
_ADDED_BY_KEY = "SELECT key, name FROM added_objects WHERE key = ?"
# Catalogue designations whose key starts with the query's, the exact one excluded.
_BY_KEY_START = (
    "SELECT slug, catalog, designation FROM catalog_names WHERE key LIKE ? ESCAPE '\\' AND key <> ?"
)
# Catalogue entries that have a common name.
_COMMON = "SELECT slug, name, common_name FROM catalog_entries WHERE common_name IS NOT NULL"
# Every added object's key, name and Sesame name.
_ADDED_NAMES = "SELECT key, name, oname FROM added_objects"


@dataclass(frozen=True, slots=True)
class NameHit:
    """One object a name search found: key, names, type, position, how it matched, archive,
    magnitude."""

    key: str  # catalogue slug, or `added:` + key
    name: str  # the designation written when one was found, else the main one
    primary: str | None  # the main designation; None for an added object
    common_name: str | None
    type_code: str | None
    constellation: str | None
    ra_deg: float
    dec_deg: float
    match: Match
    in_archive: bool
    magnitude: float | None
    candidate: bool = False  # a discovery no spectrum confirms


@dataclass(frozen=True, slots=True)
class Found:
    """A planner name search's answer: the total matches and the rows shown."""

    total: int
    rows: list[NameHit]


def _raw_key(q: str) -> str | None:
    """A code the parser does not read is still in the table as `CODE|NUMBER` (catalog/load.py)."""
    parts = q.split(None, 1)
    return f"{parts[0]}|{parts[1]}".upper() if len(parts) == 2 else None


def _designations(conn: sqlite3.Connection, q: str) -> dict[str, tuple[Match, str]]:
    """Catalogue designations, a short form's every meaning (`Abell 31` is two objects), and an
    added object by its key (`online_names.key_of`)."""
    keys = [k for k in (designation.key(q), _raw_key(q), *designation.other_keys(q)) if k]
    out: dict[str, tuple[Match, str]] = {}
    for row in conn.execute(_BY_KEY, (json.dumps(keys),)):
        out.setdefault(row[0], (Match.DESIGNATION, f"{row[1]} {row[2]}"))
    for key, name in conn.execute(_ADDED_BY_KEY, (key_of(q),)):
        out[added_slug(key)] = (Match.DESIGNATION, name)
    parsed = designation.key(q)
    if parsed:
        for row in conn.execute(_BY_KEY_START, (like_escaped(parsed) + "%", parsed)):
            out.setdefault(row[0], (Match.DESIGNATION_START, f"{row[1]} {row[2]}"))
    return out


def _by_text(text: str, q: str) -> Match | None:
    """How a name's text holds the query: whole, at its start, at a word's start, inside, or not."""
    if text == q:
        return Match.NAME
    if text.startswith(q):
        return Match.NAME_START
    if any(w.startswith(q) for w in text.replace("-", " ").split()):
        return Match.WORD_START
    return Match.INSIDE if q in text else None


def _misspelt(text: str, q: str) -> bool:
    """Whether the query is one edit from the name or from one of its long enough words."""
    words = [w for w in text.replace("-", " ").split() if len(w) >= MISSPELT_FROM]
    return within_one_edit(text, q) or any(within_one_edit(w, q) for w in words)


def _names(conn: sqlite3.Connection) -> list[tuple[str, str, str]]:
    """Every name to read as text: (key, name shown, loose text)."""
    rows = conn.execute(_COMMON).fetchall()
    out = [(r[0], r[1], loose(r[2])) for r in rows]
    for key, name, oname in conn.execute(_ADDED_NAMES):
        out += [(added_slug(key), name, loose(name)), (added_slug(key), name, loose(oname))]
    return out


def _texts(conn: sqlite3.Connection, q: str, *, misspelt: bool) -> dict[str, tuple[Match, str]]:
    """Objects whose common or added name holds the query, best match each; misspelt only if
    nothing else matched and allowed."""
    folded = loose(q)
    if len(folded) < NAME_FROM:
        return {}
    names = _names(conn)
    out: dict[str, tuple[Match, str]] = {}
    for key, shown, text in names:
        found = _by_text(text, folded)
        if found and (key not in out or _RANK[found] < _RANK[out[key][0]]):
            out[key] = (found, shown)
    if out or not misspelt or len(folded) < MISSPELT_FROM:
        return out
    return {key: (Match.MISSPELT, shown) for key, shown, text in names if _misspelt(text, folded)}


# The catalogue entries among a JSON list of slugs.
_ENTRIES = (
    "SELECT slug, name, common_name, type_code, constellation, ra_deg, dec_deg, magnitude,"
    " candidate FROM catalog_entries WHERE slug IN (SELECT value FROM json_each(?))"
)
# The added objects among a JSON list of prefixed keys, in the same columns.
_ADDED = (
    "SELECT :added || key, NULL, NULL, type_code, NULL, ra_deg, dec_deg, NULL, 0 FROM added_objects"
    " WHERE :added || key IN (SELECT value FROM json_each(:keys))"
)


def _hits(conn: sqlite3.Connection, found: dict[str, tuple[Match, str]]) -> list[NameHit]:
    """The found objects as result rows, with catalogue data and whether the Archive holds them."""
    keys = json.dumps(sorted(found))
    rows = conn.execute(_ENTRIES, (keys,)).fetchall()
    rows += conn.execute(_ADDED, {"added": added_slug(""), "keys": keys}).fetchall()
    shot = {
        r[0]
        for r in conn.execute(
            "SELECT DISTINCT catalog_slug FROM archive_rows WHERE catalog_slug IN"
            " (SELECT value FROM json_each(?))",
            (keys,),
        )
    }
    return [
        NameHit(
            key=r[0],
            name=found[r[0]][1],
            primary=r[1],
            common_name=r[2],
            type_code=r[3],
            constellation=r[4],
            ra_deg=r[5],
            dec_deg=r[6],
            match=found[r[0]][0],
            in_archive=r[0] in shot,
            magnitude=r[7],
            candidate=bool(r[8]),
        )
        for r in rows
    ]


def _order(hit: NameHit) -> tuple[object, ...]:
    """Strongest match; then the archive, the shorter designation while typing, the known
    objects (a common name or Messier), the brighter (tavola cupola.js:74)."""
    known = hit.common_name is not None or (hit.primary or "").startswith("M ")
    return (
        _RANK[hit.match],
        not hit.in_archive,
        len(hit.name) if hit.match == Match.DESIGNATION_START else 0,
        not known,
        math.inf if hit.magnitude is None else hit.magnitude,
        designation.sort_key(hit.name),
    )


def find(conn: sqlite3.Connection, q: str, *, limit: int) -> Found:
    """`total` counts every hit, the rows are the first `limit`."""
    q = " ".join(q.split())
    if not q:
        return Found(0, [])
    designated = _designations(conn, q)
    found = _texts(conn, q, misspelt=not designated)
    for key, value in designated.items():
        if key not in found or _RANK[value[0]] < _RANK[found[key][0]]:
            found[key] = value
    hits = sorted(_hits(conn, found), key=_order)
    return Found(len(hits), hits[:limit])
