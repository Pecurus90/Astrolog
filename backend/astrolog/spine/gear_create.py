"""The birth of a piece or a filter, found in the files or written by the user: the same row, since
a piece is its name within its kind. Only the caller knows who made a piece: it passes `detected`.
"""

import sqlite3
from collections.abc import Mapping, Sequence
from typing import Any

from ..db.inserted import inserted_id
from ..vocab.filters import Passband
from ..vocab.instruments import InstrumentKind
from . import declarations, gear


def instrument(
    conn: sqlite3.Connection, kind: InstrumentKind, name: str, now: str, *, detected: bool
) -> int:
    """Name only: `camera_specs` writes a camera's pixel and colour at the end of the pass, the
    rest is filled by whoever declares."""
    return inserted_id(
        conn.execute(
            "INSERT INTO instruments(kind, name, detected, created_at) VALUES(?, ?, ?, ?)",
            (kind, name, int(detected), now),
        )
    )


def filter_id_by_name(conn: sqlite3.Connection, name: str) -> int | None:
    """A filter's id by its exact name; None if no filter is called so."""
    row = conn.execute("SELECT id FROM filters WHERE name = ?", (name,)).fetchone()
    return None if row is None else row["id"]


def create_filter(  # noqa: PLR0913
    conn: sqlite3.Connection,
    name: str,
    passband: str,
    now: str,
    is_none: bool = False,
    standard: str | None = None,
) -> int:
    """`is_none` for the "no filter" row, one in the archive; `standard` the form it means."""
    return inserted_id(
        conn.execute(
            "INSERT INTO filters(name, passband, is_none, standard, created_at)"
            " VALUES(?, ?, ?, ?, ?)",
            (name, passband, int(is_none), standard, now),
        )
    )


SpellingTakenError = declarations.SpellingTakenError  # the route maps it from here


def filter_declared(
    conn: sqlite3.Connection,
    name: str,
    bands: Sequence[Mapping[str, Any]],
    now: str,
    card: Mapping[str, Any] | None = None,
) -> int:
    """Named as a standard form (`Blue`, `Ha`), it is that row: mono frames writing it come here.
    A taken name is refused. `card`: brand, model and sheet (`gear.FILTER_FIELDS`)."""
    taken = declarations.alias_target(conn, "filter", declarations.answer_key("filter", name))
    if taken is not None and taken != name:
        raise SpellingTakenError(f"{name} e' una grafia di {taken}")
    declarations.refuse_filter_key_taken(conn, name)
    standard = declarations.standard_of(name)
    if standard == declarations.StandardFilter.NONE:
        standard = None  # "no filter" is asked by signature, never a filter you own
    if standard is not None:
        row = conn.execute("SELECT name FROM filters WHERE standard = ?", (standard,)).fetchone()
        if row is not None:
            raise SpellingTakenError(f"{name} e' il tuo {row['name']}")
    filter_id = create_filter(conn, name, Passband.UNKNOWN, now, standard=standard)
    written = {k: v for k, v in (card or {}).items() if v is not None and v != ""}
    gear.declare_filter(conn, filter_id, written, bands=bands, now=now)
    declarations.filters_changed(conn, now)  # its name is a spelling now
    return filter_id
