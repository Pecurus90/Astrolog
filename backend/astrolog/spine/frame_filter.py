"""A frame's filter row from its written name as the scan resolved it (`pipeline/filters.resolve`,
the one vocabulary, ADR 0031): standard row, your filter, or a row whose band is a question."""

import logging
import sqlite3
from typing import NamedTuple

from ..vocab.filters import SCREW_ON, Passband
from . import declarations
from .gear_create import create_filter, filter_id_by_name
from .stages import StageName, invalidate

log = logging.getLogger(__name__)

# The row a standard form means, as it is born: the names the app showed before the one list.
# `osc` is the colour matrix: no form writes it, a colour frame lands there.
STANDARD_ROWS: dict[str, tuple[str, Passband]] = {
    "l": ("Lum", Passband.L), "r": ("R", Passband.R), "g": ("G", Passband.G),
    "b": ("B", Passband.B), "ha": ("Hα", Passband.HA),  # glifo-ok: name shown before
    "oiii": ("OIII", Passband.OIII),
    "sii": ("SII", Passband.SII), "hb": ("Hβ", Passband.HB),  # glifo-ok: name shown before
    "ha_oiii": ("Dual-NB", Passband.DUO_HAOIII), "sii_oiii": ("SII/OIII", Passband.DUO_SIIOIII),
    "uvir": ("IR-Cut", Passband.OSC_UVIR), "osc": ("OSC", Passband.OSC),
}  # fmt: skip
OSC = "osc"
_BROAD = ("l", "r", "g", "b", "uvir")
# Words the app itself knows as a broad band: the list's forms and the rows' names. On colour they
# stay OSC even when a rename made them a rule (spina-normalize.md: colour camera).
BROAD_WORDS = frozenset(
    {k for k, v in declarations.FORMS.items() if v in _BROAD}
    | {declarations.answer_key("filter", STANDARD_ROWS[s][0]) for s in _BROAD}
)
NONE = "none"

# What the scan wrote of the name, and whether an answer said it: an answer stays yours on colour.
_SPELLING = (
    "SELECT p.standard, p.filter_name, EXISTS (SELECT 1 FROM header_aliases AS a"
    " WHERE a.kind = 'filter' AND a.header_value = p.key) AS answered"
    " FROM pipeline_filter_spellings AS p WHERE p.written = ?"
)


class Spelled(NamedTuple):
    standard: str | None
    name: str | None
    answered: bool


def spelled(conn: sqlite3.Connection, raw: str | None) -> Spelled:
    row = conn.execute(_SPELLING, (raw,)).fetchone() if raw else None
    if row is None:
        return Spelled(None, None, False)
    return Spelled(row["standard"], row["filter_name"], bool(row["answered"]))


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
    if said.name is not None and not said.answered:
        row = conn.execute("SELECT id, passband FROM filters WHERE name = ?", (said.name,))
        mine = row.fetchone()
        if mine is not None and mine["passband"] in SCREW_ON:
            return mine["id"], True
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
    if said.standard is not None and said.standard != NONE:
        return standard_row(conn, said.standard, now, counts)
    if said.name is None:
        return None, False
    # the spelling's name is a key of `filters`: renamed it follows, deleted it is NULL
    row = conn.execute("SELECT id, passband FROM filters WHERE name = ?", (said.name,)).fetchone()
    return row["id"], row["passband"] != Passband.UNKNOWN


def standard_row(
    conn: sqlite3.Connection, standard: str, now: str, counts: dict[str, int]
) -> tuple[int | None, bool]:
    """Found by `standard`, not by name: renamed, it is still the one. Born when first used; a
    row already called so, with no standard and no other band, is the same filter."""
    row = conn.execute("SELECT id FROM filters WHERE standard = ?", (standard,)).fetchone()
    if row is not None:
        return row["id"], True
    name, passband = STANDARD_ROWS[standard]
    taken = conn.execute(
        "SELECT id, passband, standard, is_none FROM filters WHERE name = ?", (name,)
    ).fetchone()
    if taken is None:
        filter_id = create_filter(conn, name, passband, now, standard=standard)
        counts["filters"] += 1
    elif (
        taken["standard"] is None
        and not taken["is_none"]
        and taken["passband"] in (passband, Passband.UNKNOWN)
    ):
        filter_id = taken["id"]
        conn.execute(
            "UPDATE filters SET standard = ?, passband = ? WHERE id = ?",
            (standard, passband, filter_id),
        )
        # its frames were a question under that name: they read the known band again
        frames = [
            r[0] for r in conn.execute("SELECT id FROM frames WHERE filter_id = ?", (filter_id,))
        ]
        invalidate(conn, frames, StageName.NORMALIZE, now=now)
    else:
        log.warning("normalize: nome della lista preso", extra={"filter": name})
        return None, False
    declarations.filters_changed(conn, now)  # its name is a spelling now
    return filter_id, True
