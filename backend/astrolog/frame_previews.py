"""Where a frame's preview files live (ADR 0051): beside the database, by fingerprint and
version; the pipeline writes them, the API serves them. Never beside the FITS."""

import contextlib
import re
import shutil
import sqlite3
from enum import StrEnum
from pathlib import Path

# Raised when the pictures change (curve, side, format): every frame gets them again, its
# measure untouched.
VERSION = 1
FREE_BYTES = 2**30  # [T] under 1 GiB free on the volume nothing is written: the DB comes first
COLOURS = "colours"  # preview outcome: a matrix not R G B (CYGM), no superpixel for it


class View(StrEnum):
    """Which preview of a frame to draw: its own stretch, the group's shared one, or the tiles."""

    OWN = "own"  # the frame's own curve
    SAME = "same"  # the group's reference curve (ADR 0051)
    TILES = "tiles"  # corners, edges and centre, own curve


def folder_of(db_path: str | Path) -> Path:
    """One folder per database: two databases side by side never share it."""
    db = Path(db_path)
    return db.with_name(f"{db.stem}-anteprime-frame")


def folder_here(conn: sqlite3.Connection) -> Path | None:
    """The connection's own folder; an in-memory database has none."""
    main = [r[2] for r in conn.execute("PRAGMA database_list") if r[1] == "main"]
    return folder_of(main[0]) if main and main[0] else None


def is_fingerprint(value: object) -> bool:
    """Only a sha256 in hex names a file: no '../' reaches the folder's path."""
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def path_of(folder: Path, fingerprint: str, view: View) -> Path:
    """File of one preview view of a frame; ValueError for a value that is no fingerprint."""
    if not is_fingerprint(fingerprint):
        raise ValueError("not a fingerprint")
    return folder / fingerprint[:2] / f"{fingerprint}-v{VERSION}-{view.value}.webp"


def room(folder: Path) -> bool:
    """Enough free space on the folder's volume to write a preview."""
    probe = folder if folder.exists() else folder.parent
    return shutil.disk_usage(probe).free >= FREE_BYTES


def write(folder: Path, fingerprint: str, view: View, picture: bytes) -> bool:
    """Written whole or not at all; False when the volume is short or the file is held (a
    reader on Windows): the next round writes it."""
    target = path_of(folder, fingerprint, view)
    if not room(folder):
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp")
    try:
        tmp.write_bytes(picture)
        tmp.replace(target)
    except OSError as err:
        with contextlib.suppress(OSError):
            tmp.unlink()
        if not isinstance(err, PermissionError):
            raise
        return False
    return True


# A frame deleted keeps its rows, its files only 'gone': its pictures go with them. One whose files
# went by themselves keeps them while its hours count: no other picture is left.
_KEPT = (
    "SELECT fr.fingerprint FROM pipeline_previews AS p JOIN pipeline_frames AS fr"
    " ON fr.id = p.frame_id JOIN frames AS s ON s.id = p.frame_id"
    " WHERE p.version = ? AND p.outcome = 'written' AND (s.set_aside IS NOT 'deleted'"
    " OR EXISTS (SELECT 1 FROM pipeline_files AS f"
    " WHERE f.frame_id = p.frame_id AND f.state = 'present'))"
)


def sweep(conn: sqlite3.Connection, folder: Path) -> int:
    """Files no row keeps (a frame deleted, an older VERSION, a .tmp left) gone; only after a
    deletion or a new version, never each round. Returns how many."""
    if not folder.is_dir():
        return 0
    kept = {r[0] for r in conn.execute(_KEPT, (VERSION,))}
    names = {f"v{VERSION}-{view.value}.webp" for view in View}
    gone = 0
    for path in folder.glob("*/*"):
        fingerprint, _, rest = path.name.partition("-")
        if (fingerprint in kept and rest in names) or not path.is_file():
            continue
        with contextlib.suppress(OSError):  # held by a reader on Windows: next time
            path.unlink()
            gone += 1
    return gone


def read(folder: Path, fingerprint: str, view: View) -> bytes | None:
    """Bytes of one preview view of a frame; None when not written."""
    path = path_of(folder, fingerprint, view)
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None
