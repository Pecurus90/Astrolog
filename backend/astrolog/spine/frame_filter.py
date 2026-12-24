"""A frame's filter row from its written name as the scan resolved it (`pipeline/filters.resolve`,
the one vocabulary, ADR 0031): standard row, your filter, or a row whose band is a question."""

import logging
import sqlite3
from collections.abc import Mapping, Sequence
from typing import NamedTuple

from ..vocab.filters import SCREW_ON, Passband
from . import declarations, gear
from .gear_create import create_filter, filter_id_by_name
from .stages import StageName, invalidate

log = logging.getLogger(__name__)

# Standard form of the colour matrix as filter: no header writes it, so not a `StandardFilter`.
OSC = "osc"
# The standard forms a header can write, as the spine reads them.
_S = declarations.StandardFilter
# The row a standard form means, as it is born: the names the app showed before the one list.
STANDARD_ROWS: dict[str, tuple[str, Passband]] = {
    _S.L: ("Lum", Passband.L), _S.R: ("R", Passband.R), _S.G: ("G", Passband.G),
    _S.B: ("B", Passband.B), _S.HA: ("Hα", Passband.HA),  # glifo-ok: name shown before
    _S.OIII: ("OIII", Passband.OIII),
    _S.SII: ("SII", Passband.SII), _S.HB: ("Hβ", Passband.HB),  # glifo-ok: name shown before
    _S.HA_OIII: ("Dual-NB", Passband.DUO_HAOIII), _S.SII_OIII: ("SII/OIII", Passband.DUO_SIIOIII),
    _S.UVIR: ("IR-Cut", Passband.OSC_UVIR), OSC: ("OSC", Passband.OSC),
}  # fmt: skip
# Standard forms of the broad bands, which become OSC on a colour camera.
_BROAD = tuple(s for s, (_, p) in STANDARD_ROWS.items() if s != OSC and p not in SCREW_ON)
# Words the app itself knows as a broad band: the list's forms and the rows' names. On colour they
# stay OSC even when a rename made them a rule (spina-normalize.md: colour camera).
BROAD_WORDS = frozenset(
    {k for k, v in declarations.FORMS.items() if v in _BROAD}
    | {declarations.answer_key("filter", STANDARD_ROWS[s][0]) for s in _BROAD}
)
# Standard form meaning "no filter".
NONE = _S.NONE
OPEN = "open"  # a position without glass, as wheels are often written
# Wheel positions a colour matrix sees all its light through: luminance, UV/IR cut, an empty
# slot. Not a bare digit: a frame's "1" says nothing, and a position "1" may hold anything.
WHOLE_LIGHT = frozenset(
    {k for k, v in declarations.FORMS.items() if v in (_S.L, _S.UVIR, NONE)}
    | {declarations.answer_key("filter", STANDARD_ROWS[s][0]) for s in (_S.L, _S.UVIR)}
    | {OPEN}
)
_WHOLE_BANDS = (Passband.L, Passband.OSC_UVIR)  # The same, for a filter of yours.

# What the scan wrote of the name, and whether an answer said it: an answer stays yours on colour.
_SPELLING = (
    "SELECT p.standard, p.filter_name, EXISTS (SELECT 1 FROM header_aliases AS a"
    " WHERE a.kind = 'filter' AND a.header_value = p.key) AS answered"
    " FROM pipeline_filter_spellings AS p WHERE p.written = ?"
)
# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

_BY_NAME = "SELECT id, passband FROM filters WHERE name = ?"  # A filter and its band, by name.
_BY_STANDARD = "SELECT id FROM filters WHERE standard = ?"  # The filter holding a standard.
_NAME_OF_STANDARD = "SELECT name FROM filters WHERE standard = ?"  # Its name.
# A filter already named so, with its band, standard and "no filter" mark.
_TAKEN = "SELECT id, passband, standard, is_none FROM filters WHERE name = ?"
_ADOPT = "UPDATE filters SET standard = ?, passband = ? WHERE id = ?"  # Gives a filter a standard.


class Spelled(NamedTuple):
    """What the scan wrote of a filter name: standard form, name, and whether an answer said it."""

    standard: str | None
    name: str | None
    answered: bool


def spelled(conn: sqlite3.Connection, raw: str | None) -> Spelled:
    """What the scan wrote of a filter name: standard form, name, whether an answer said it."""
    row = conn.execute(_SPELLING, (raw,)).fetchone()
    if row is None:  # None or empty is never written (`values.as_name`): no row
        return Spelled(None, None, False)
    standard, name, answered = row
    return Spelled(standard, name, bool(answered))


def is_broad_word(raw: str | None) -> bool:
    """On a matrix this is OSC, asked or not: no order of scans makes it a question."""
    return declarations.answer_key("filter", raw) in BROAD_WORDS


def on_colour(
    conn: sqlite3.Connection, raw: str | None, said: Spelled, now: str, counts: dict[str, int]
) -> tuple[int | None, bool]:
    """The matrix is the filter: a broad band becomes OSC, a screw-on one stays itself, an answer
    on a word the app does not know stays yours (spina-normalize.md: colour camera)."""
    if is_broad_word(raw):
        return standard_row(conn, OSC, now, counts)
    if said.answered or (said.standard in STANDARD_ROWS and STANDARD_ROWS[said.standard][1]
                         in SCREW_ON):  # fmt: skip
        found = _said(conn, said, now, counts)
        if found[0] is not None:
            return found
    if not said.answered:  # no name: no row, NULL matches nothing
        mine = conn.execute(_BY_NAME, (said.name,)).fetchone()
        if mine is not None and mine[1] in SCREW_ON:  # id, passband
            return mine[0], True
    return standard_row(conn, OSC, now, counts)


def by_name(
    conn: sqlite3.Connection, raw: str, said: Spelled, now: str, counts: dict[str, int]
) -> tuple[int | None, bool]:
    """Standard row, your filter, else a row with the band unknown: the question. `raw` says
    something (`unfiltered.says_no_filter`)."""
    found = _said(conn, said, now, counts)
    if found[0] is not None:
        return found
    named = raw[0].upper() + raw[1:]
    filter_id = filter_id_by_name(conn, named)
    if filter_id is None:
        filter_id = create_filter(conn, named, Passband.UNKNOWN, now)
        counts["filters"] += 1
    return filter_id, False


def _said(
    conn: sqlite3.Connection, said: Spelled, now: str, counts: dict[str, int]
) -> tuple[int | None, bool]:
    """Filter row of the spelling's standard or name, and whether its band is known."""
    if said.standard is not None and said.standard != NONE:
        return standard_row(conn, said.standard, now, counts)
    if said.name is None:
        return None, False
    # the spelling's name is a key of `filters`: renamed it follows, deleted it is NULL
    filter_id, band = conn.execute(_BY_NAME, (said.name,)).fetchone()
    return filter_id, band != Passband.UNKNOWN


def wheel_names(
    conn: sqlite3.Connection,
    positions: Sequence[str],
    colour: bool,
    given: Mapping[str, str | None] | None = None,
) -> dict[str, str]:
    """Filter key -> its wheel position: the filter `given` to a name (None: empty), else what a
    frame's name would mean. The first wins, but the matrix prefers a position with its name."""
    given = given or {}
    names: dict[str, str] = {}
    own: dict[str, str] = {}  # a filter with its band still to ask: the name alone
    for written in positions:
        key = declarations.filter_key(written)
        glass = given.get(written)
        if written not in given or declarations.answer_key("filter", glass) == key:
            own.setdefault(key, written)
        served = _served(conn, glass, colour) if written in given else _meant(conn, key, colour)
        for name in served:
            names.setdefault(declarations.filter_key(name), written)
    matrix = matrix_name(conn)
    if matrix is not None and declarations.filter_key(matrix) in own:
        names[declarations.filter_key(matrix)] = own[declarations.filter_key(matrix)]
    return own | names


def _served(conn: sqlite3.Connection, name: str | None, colour: bool) -> list[str]:
    """The filters a place serves by the glass it holds (None: no glass): on a colour camera the
    matrix through all the light, never through R, G or B; else the glass itself."""
    if not colour:
        return [] if name is None else [name]
    band = None if name is None else conn.execute(_BY_NAME, (name,)).fetchone()[1]
    if name is not None and band not in _WHOLE_BANDS:
        return [name] if band in SCREW_ON or band in (Passband.OSC, Passband.UNKNOWN) else []
    matrix = matrix_name(conn)
    cut = [name] if name is not None and band == Passband.OSC_UVIR else []
    return cut if matrix is None else [matrix, *cut]


def _meant(conn: sqlite3.Connection, key: str, colour: bool) -> list[str]:
    """The filters a wheel position serves. On a colour camera R, G or B serves none: a past
    frame reads as OSC (`on_colour`), a new one would lose two thirds of the matrix."""
    standard, name = declarations.meaning(conn, key)
    said = name if standard is None else name_of(conn, standard)
    served = [] if said is None else [said]
    if not colour:
        return served
    band = None if said is None else conn.execute(_BY_NAME, (said,)).fetchone()[1]
    whole = key in WHOLE_LIGHT or (
        said is not None and declarations.filter_key(said) == key and band in _WHOLE_BANDS
    )
    if not whole:
        return [] if key in BROAD_WORDS else served
    matrix = matrix_name(conn)
    return ([] if matrix is None else [matrix]) + (served if band == Passband.OSC_UVIR else [])


def name_of(conn: sqlite3.Connection, standard: str) -> str | None:
    """The filter a standard form means, or the row `standard_row` would adopt; none: not born."""
    row = conn.execute(_NAME_OF_STANDARD, (standard,)).fetchone()
    if row is not None:
        return row[0]
    if standard not in STANDARD_ROWS:
        return None
    name, passband = STANDARD_ROWS[standard]
    taken = conn.execute(_TAKEN, (name,)).fetchone()
    return name if taken is not None and _adoptable(taken, passband) else None


def matrix_name(conn: sqlite3.Connection) -> str | None:
    """The colour matrix's filter, or the name its first frame will give it; None: another
    filter has that name."""
    name = STANDARD_ROWS[OSC][0]
    free = conn.execute(_BY_NAME, (name,)).fetchone() is None
    return name_of(conn, OSC) or (name if free else None)


def _adoptable(taken: sqlite3.Row, passband: Passband) -> bool:
    """A row of `_TAKEN` with no standard and no other band: the same filter."""
    return taken[2] is None and not taken[3] and taken[1] in (passband, Passband.UNKNOWN)


def standard_row(
    conn: sqlite3.Connection, standard: str, now: str, counts: dict[str, int]
) -> tuple[int | None, bool]:
    """Found by `standard`, not by name: renamed, it is still the one. Born when first used; a
    row already called so, with no standard and no other band, is the same filter."""
    row = conn.execute(_BY_STANDARD, (standard,)).fetchone()
    if row is not None:
        return row[0], True
    name, passband = STANDARD_ROWS[standard]
    taken = conn.execute(_TAKEN, (name,)).fetchone()
    if taken is None:
        filter_id = create_filter(conn, name, passband, now, standard=standard)
        counts["filters"] += 1
    elif _adoptable(taken, passband):
        filter_id = taken[0]  # id, passband, standard, is_none
        conn.execute(_ADOPT, (standard, passband, filter_id))
        # its frames were a question under that name: they read the known band again
        frames = [r[0] for r in conn.execute(gear.FILTER_FRAMES, (filter_id,))]
        invalidate(conn, frames, StageName.NORMALIZE, now=now)
    else:
        log.warning("normalize: nome della lista preso", extra={"filter": name})
        return None, False
    declarations.filters_changed(conn, now)  # its name is a spelling now
    return filter_id, True
