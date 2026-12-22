"""The filters of a setup place by place (attrezzatura.md, "I filtri del setup"): read, written
whole, and what a deleted filter leaves. Who decides them is `rig_wheel`."""

import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from .declarations import answer_key


@dataclass(frozen=True, slots=True)
class Place:
    """One place of the wheel; without a wheel, one filter of the setup."""

    position: int  # from 0, as N.I.N.A. numbers them
    nina_name: str | None  # None: written by hand
    nina_was: str | None  # the name before, until the filter is confirmed again
    filter_key: str | None  # None: empty; to confirm, not known
    confirmed: bool


_COLUMNS = "position, nina_name, nina_was, filter_key, confirmed"  # `Place`, in its order
COLUMNS = ("rig_key", *_COLUMNS.split(", "))  # the table's columns, for the backup
# A setup's places in order.
_READ = f"SELECT {_COLUMNS} FROM rig_filters WHERE rig_key = ? ORDER BY position"  # noqa: S608
_CLEAR = "DELETE FROM rig_filters WHERE rig_key = ?"  # a setup's places
# One place of a setup.
_ADD = f"INSERT INTO rig_filters (rig_key, {_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?)"  # noqa: S608
# Every setup's places that hold a filter.
_HELD = "SELECT rig_key, filter_key FROM rig_filters WHERE filter_key IS NOT NULL ORDER BY position"
# A deleted filter leaves the hand-written places, and N.I.N.A.'s go back to be confirmed.
_DROP = "DELETE FROM rig_filters WHERE filter_key = ? AND nina_name IS NULL"
# N.I.N.A.'s places of a filter, unknown again.
_REOPEN = "UPDATE rig_filters SET filter_key = NULL, confirmed = 0 WHERE filter_key = ?"
_NAMES = "SELECT id, name, is_none FROM filters"  # every filter, "no filter" too


def read(conn: sqlite3.Connection, rig_key: str) -> list[Place]:
    """The setup's places, in the wheel's order."""
    rows = conn.execute(_READ, (rig_key,))
    return [Place(n, name, was, key, bool(sure)) for n, name, was, key, sure in rows]


def write(conn: sqlite3.Connection, rig_key: str, places: Sequence[Place]) -> None:
    """The whole list replaces the one there is."""
    conn.execute(_CLEAR, (rig_key,))
    conn.executemany(
        _ADD,
        [
            (rig_key, p.position, p.nina_name, p.nina_was, p.filter_key, int(p.confirmed))
            for p in places
        ],
    )


def by_hand(places: Sequence[Place]) -> list[Place]:
    """The places without N.I.N.A.'s names: those holding a filter, as written by the user."""
    return [Place(p.position, None, None, p.filter_key, True) for p in places if p.filter_key]


def carry(conn: sqlite3.Connection, old_key: str, new_key: str) -> None:
    """The setup's places copied to its new key; its own, if any, stay whole."""
    if not read(conn, new_key):
        write(conn, new_key, read(conn, old_key))


def forget_filter(conn: sqlite3.Connection, name: str) -> None:
    """A filter deleted from Gear leaves every setup."""
    key = answer_key("filter", name)
    conn.execute(_DROP, (key,))
    conn.execute(_REOPEN, (key,))


def owned(conn: sqlite3.Connection) -> dict[str, tuple[int, str]]:
    """Filter key -> id and name of the filter you own."""
    rows = conn.execute(_NAMES)
    return {answer_key("filter", name): (k, name) for k, name, none in rows if not none}


def of_place(mine: Mapping[str, tuple[int, str]], p: Place | None) -> tuple[int | None, str | None]:
    """Id and name of the filter a place holds, `mine` from `owned`; none, both None."""
    found = None if p is None or p.filter_key is None else mine.get(p.filter_key)
    return (None, None) if found is None else found


def held(conn: sqlite3.Connection) -> dict[str, list[int]]:
    """Rig key -> the ids of the filters its places hold, each once, in the wheel's order."""
    ids = owned(conn)
    out: dict[str, list[int]] = {}
    for rig_key, key in conn.execute(_HELD):
        mine = out.setdefault(rig_key, [])
        if key in ids and ids[key][0] not in mine:
            mine.append(ids[key][0])
    return out
