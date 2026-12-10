"""A frame's folder: the one holding the file, not the registered root, from its first present
file in a live folder. Root and subfolder travel in the row: re-splitting a key goes wrong."""

import sqlite3
from collections.abc import Callable
from typing import Any

from ..db.row import Row

# Sub-select: the frame's first file still on disk in a folder not retired.
_FIRST_FILE = """
  SELECT p2.id FROM pipeline_files p2 JOIN pipeline_roots d2 ON d2.id = p2.root_id
  WHERE p2.frame_id = f.id AND p2.state = 'present' AND d2.retired_at IS NULL
  ORDER BY p2.id LIMIT 1
"""

# `rtrim` strips from the right every character that is NOT a slash, i.e. the file name, leaving
# `night/M51/`; a file in the root has no slash and leaves it empty.
_SUB = "rtrim(p.rel_path, replace(p.rel_path, '/', ''))"
COLUMNS = f"d.path AS root, {_SUB} AS sub"  # SELECT list: the frame's root and subfolder.
# Joins frame `f` to its first present file `p` and that file's folder `d`.
JOIN = f"JOIN pipeline_files p ON p.id = ({_FIRST_FILE}) JOIN pipeline_roots d ON d.id = p.root_id"

# `folder_key` in SQL, for comparing inside a query; the two must say the same thing.
_ROOT_KEY = r"rtrim(replace(d.path, '\', '/'), '/')"  # Root path, forward slashes, none trailing.
_INSIDE = f"trim({_SUB}, '/')"  # The subfolder without its edge slashes.
# SQL: the frame's folder key, root then subfolder.
KEY = f"{_ROOT_KEY} || CASE WHEN {_INSIDE} = '' THEN '' ELSE '/' || {_INSIDE} END"
# For a query that already has `frames f`.
KEY_OF_FRAME = (
    f"SELECT {KEY} FROM pipeline_files p"  # noqa: S608 - constants
    f" JOIN pipeline_roots d ON d.id = p.root_id WHERE p.id = ({_FIRST_FILE})"
)

# Searched from the folder, by index on its files: starting from the frames would rebuild the
# folder of every frame in the archive at each answer.
_IN_FOLDER = (
    "SELECT f.id, f.image_type FROM pipeline_roots d"  # noqa: S608 - constants of this file
    " CROSS JOIN pipeline_files p ON p.root_id = d.id"
    " CROSS JOIN frames f ON f.id = p.frame_id"
    f" WHERE d.path = ? AND p.rel_path >= ? AND p.rel_path < ? AND {_SUB} = ?"
    f" AND p.id = ({_FIRST_FILE})"
)
# `night/` runs to `night0`, `0` being the character right after the slash. Under the root, an
# empty BLOB, which SQLite sorts after every text.
_AFTER_EVERY_PATH = b""


def folder_key(root_path: str, sub: str = "") -> str:
    """Also what is shown. Always forward slashes: Windows accepts them, and the system separator
    would make two machines disagree."""
    root = root_path.replace("\\", "/").rstrip("/")
    inside = sub.strip("/")
    return f"{root}/{inside}" if inside else root


def key_of_path(root_path: str, rel_path: str) -> str:
    """Without the DB, for the scan that decides before writing the frame."""
    forward = rel_path.replace("\\", "/")
    return folder_key(root_path, forward.rsplit("/", 1)[0] if "/" in forward else "")


def frames_in(conn: sqlite3.Connection, row: Row) -> list[sqlite3.Row]:
    """Copies included, with the file type: the answerer picks which to requeue."""
    sub = row["sub"]
    end = sub[:-1] + "0" if sub else _AFTER_EVERY_PATH
    return conn.execute(_IN_FOLDER, (row["root"], sub, end, sub)).fetchall()


def group_of(groups: dict[str, dict[str, Any]], row: Row, **fields: Any) -> dict[str, Any]:
    """Created with `fields` the first time."""
    key = folder_key(row["root"], row["sub"])
    return groups.setdefault(key, {"key": key, "root": row["root"], "sub": row["sub"], **fields})


def counted(
    conn: sqlite3.Connection,
    query: str,
    *,
    skip: Callable[[sqlite3.Row], bool] | None = None,
) -> list[dict[str, Any]]:
    """Largest first. A folder left at zero asks nothing: only copies are there, and a question on
    zero frames makes no sense."""
    groups: dict[str, dict[str, Any]] = {}
    for row in conn.execute(query):
        if skip and skip(row):
            continue
        group_of(groups, row, frames=0)["frames"] += row["n"] or 0
    return sorted(
        (g for g in groups.values() if g["frames"]), key=lambda g: (-g["frames"], g["key"])
    )
