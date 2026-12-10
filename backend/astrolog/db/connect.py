"""Autocommit (`isolation_level=None`) with explicit BEGIN/COMMIT, so the PRAGMAs stay outside any
transaction. The database never goes on a network share: WAL over SMB can corrupt it."""

import sqlite3
from pathlib import Path

from ..units import focal_from_scale

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema.sql"  # the database's only schema


def schema_sql() -> str:
    """Text of schema.sql, the script that creates every table, view, trigger and index."""
    return SCHEMA_PATH.read_text(encoding="utf-8")


def create_database(path: str | Path) -> None:
    """Raises if the file exists and is not empty: recreating is an explicit act
    (`tools/reset_db.py`), never a side effect."""
    p = Path(path)
    if p.exists() and p.stat().st_size > 0:
        raise FileExistsError(f"il database esiste gia': {p}")
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p))
    try:
        # One commit, not one fsync per statement (268 ms to 26 ms); WAL first: refused in a
        # transaction, the script's own PRAGMA then finds it set.
        conn.execute("PRAGMA journal_mode = WAL")
        conn.executescript("BEGIN;\n" + schema_sql() + "\nCOMMIT;")
    finally:
        conn.close()


def connect(path: str | Path, *, check_same_thread: bool = True) -> sqlite3.Connection:
    """`check_same_thread=False` is for a connection used, one at a time, from a thread other than
    the one that opened it: the worker and each API request."""
    conn = sqlite3.connect(str(path), check_same_thread=check_same_thread)
    conn.row_factory = sqlite3.Row
    conn.isolation_level = None
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    # The app keeps one connection open, so the WAL is never deleted:
    # truncate it whenever a checkpoint rewinds it.
    conn.execute("PRAGMA journal_size_limit = 0")
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute("PRAGMA busy_timeout = 5000")
    # ADR 0016's focal in SQL, the formula still in `units` (normalize reads it per frame)
    conn.create_function("focal_from_scale", 2, focal_from_scale, deterministic=True)
    return conn


class StaleSchemaError(RuntimeError):
    """The database was made by another schema.sql: no migrations, it is made again (ADR 0040)."""


def _shape(conn: sqlite3.Connection) -> set[tuple[object, ...]]:
    """Tables with their columns, plus the names of views, triggers and indexes."""
    shape: set[tuple[object, ...]] = set()
    rows = conn.execute(
        "SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite\\_%' ESCAPE '\\'"
    )
    for kind, name in rows.fetchall():
        shape.add((kind, name))
        if kind == "table":
            info = conn.execute(f'PRAGMA table_info("{name}")').fetchall()
            shape.update((name, c[1], c[2], c[3], c[5]) for c in info)
    return shape


def _set_aside(p: Path) -> None:
    """Renames the database with its `-wal` and `-shm`, first free number: never deleted."""
    n = 1
    while p.with_name(f"{p.name}.schema-vecchio-{n}").exists():
        n += 1
    aside = p.with_name(f"{p.name}.schema-vecchio-{n}")
    for suffix in ("-wal", "-shm"):
        side = p.with_name(p.name + suffix)
        if side.exists():
            side.replace(aside.with_name(aside.name + suffix))
    p.replace(aside)


def ensure_database(path: str | Path, *, set_aside: bool = False) -> Path:
    """Creates it if missing; one not of schema.sql (later `no such column`) is refused, or with
    `set_aside` (a NAS: no terminal for tools/reset_db.py, #97) renamed and made again."""
    p = Path(path)
    if not p.exists() or p.stat().st_size == 0:
        create_database(p)
        return p
    fresh = sqlite3.connect(":memory:")
    old = sqlite3.connect(str(p))
    try:
        fresh.executescript(schema_sql())
        stale = _shape(fresh) != _shape(old)
    finally:
        fresh.close()
        old.close()
    if stale and set_aside:
        _set_aside(p)
        create_database(p)
    elif stale:
        raise StaleSchemaError(
            f"il database {p} viene da uno schema diverso: ricrealo con tools/reset_db.py"
        )
    return p
