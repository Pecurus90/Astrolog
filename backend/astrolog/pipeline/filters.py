"""Written filter name to filter, exact (ADR 0031): standard list, your filters by name, answers.
The app's one filter vocabulary. Unmatched name asked once; answer holds for every scan after."""

import sqlite3
from enum import StrEnum

from .site_sky import rebuild


class StandardFilter(StrEnum):
    """The standard filter a frame's filter name maps to: LRGB, narrowband, duoband, UV/IR or
    none."""

    L = "l"
    R = "r"
    G = "g"
    B = "b"
    HA = "ha"
    OIII = "oiii"
    SII = "sii"
    HB = "hb"
    HA_OIII = "ha_oiii"
    SII_OIII = "sii_oiii"
    UVIR = "uvir"  # luminance on mono, colour with UV/IR on colour camera: read later by camera
    NONE = "none"


# Written forms, normalized (filter_key). ASCII only: FITS header has no Greek alpha, beta.
# Duals: no common form, reached by answer only. Others asked (O3, S2, Hb, Lum: no source).
FORMS = {
    "l": StandardFilter.L,  # LRGB: Chroma LRGB sets, Astronomik L-RGB
    "r": StandardFilter.R,
    "g": StandardFilter.G,
    "b": StandardFilter.B,
    "luminance": StandardFilter.L,  # LRGB spelled out; Astronomik L-2 "Luminanz"
    "red": StandardFilter.R,
    "green": StandardFilter.G,
    "blue": StandardFilter.B,
    "ha": StandardFilter.HA,  # Chroma, Baader product names
    "h-alpha": StandardFilter.HA,
    "oiii": StandardFilter.OIII,
    "o iii": StandardFilter.OIII,  # Chroma
    "sii": StandardFilter.SII,
    "s ii": StandardFilter.SII,  # Chroma
    "h-beta": StandardFilter.HB,  # Chroma
    "h": StandardFilter.HA,  # H, O, S: map decision 10, every camera
    "o": StandardFilter.OIII,
    "s": StandardFilter.SII,
    "uv/ir-cut": StandardFilter.UVIR,  # Baader UV/IR-Cut
    "uv/ir cut": StandardFilter.UVIR,  # Optolong UV/IR Cut (optolong.com product page)
    "none": StandardFilter.NONE,  # chosen by the owner with the list
    "no filter": StandardFilter.NONE,
}

# Your filters a name means: band known, not "no filter". Standard rows too, by the name shown.
_NAMED = "SELECT name FROM filters WHERE is_none = 0 AND passband <> 'UNKNOWN'"
# An answer naming a filter gone (or not yet renamed to): the name is a question again.
_ANSWER = (
    "SELECT a.standard, f.name AS target_key FROM header_aliases AS a"
    " LEFT JOIN filters AS f ON f.name = a.target_key"
    " WHERE a.kind = 'filter' AND a.header_value = ?"
)


def filter_key(written: str) -> str:
    """No case, no blanks at ends, inner blanks one: 'Ha  7nm' is 'ha 7nm'."""
    return " ".join(written.casefold().split())


def standard_of(written: str | None) -> StandardFilter | None:
    """The standard form a written name is, or None."""
    return FORMS.get(filter_key(written)) if written else None


def meaning(conn: sqlite3.Connection, key: str) -> tuple[str | None, str | None]:
    """Standard form, or your filter's name, that a key (`filter_key`) means; both None: to ask."""
    standard = FORMS.get(key)
    if standard is not None:
        return standard, None
    name = _filter_named(conn, key)
    if name is not None:
        return None, name
    row = conn.execute(_ANSWER, (key,)).fetchone()
    return (None, None) if row is None else (row["standard"], row["target_key"])


def resolve(conn: sqlite3.Connection, written: str) -> None:
    """Writes what written name is: standard, then your filter's name, then answer; none: to ask.
    Name of your filter means that filter, whatever answer came first."""
    key = filter_key(written)
    standard, name = meaning(conn, key)
    conn.execute(
        "INSERT OR REPLACE INTO pipeline_filter_spellings (written, key, standard, filter_name)"
        " VALUES (?, ?, ?, ?)",
        (written, key, standard, name),
    )


def refresh(conn: sqlite3.Connection, now: str) -> None:
    """Every written name again, after a filter or an answer changed: few names, one per wheel
    slot, never per frame. An L answered later: its shots now count for the site's sky."""
    for row in conn.execute("SELECT written FROM pipeline_filter_spellings").fetchall():
        resolve(conn, row["written"])
    rebuild(conn, now)


def _filter_named(conn: sqlite3.Connection, key: str) -> str | None:
    """Filter whose name has this key. Key from name every time: rename never stale."""
    for row in conn.execute(_NAMED):
        if filter_key(row["name"]) == key:
            return str(row["name"])
    return None
