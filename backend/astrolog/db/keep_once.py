"""What the N.I.N.A. plugin sends, kept as it arrived, once: it tries again until it hears a 2xx."""

import sqlite3
from dataclasses import astuple, fields
from typing import Any


def keep_once(conn: sqlite3.Connection, table: str, row: Any) -> bool:
    """Writes `row`, a dataclass named as the columns; `False` when its id was already there.
    `table` is the code's own word, never a sender's."""
    names = ", ".join(f'"{f.name}"' for f in fields(row))  # quoted: `offset` is a word of SQL
    marks = ", ".join("?" * len(fields(row)))  # segnaposto-ok: the columns
    add = f"INSERT OR IGNORE INTO {table} ({names}) VALUES ({marks})"  # noqa: S608
    return conn.execute(add, astuple(row)).rowcount == 1
