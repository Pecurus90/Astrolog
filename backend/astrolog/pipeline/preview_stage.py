"""Frame previews written (ADR 0051): by measure, by this stage for frames left without one, and
the "same for all" picture on the curve rewrite chose. One frame at a time; never in a read."""

import json
import logging
import sqlite3
import threading
from dataclasses import dataclass
from pathlib import Path

from .. import frame_previews
from ..db.transaction import transaction
from ..frame_previews import View
from .debayer import pattern_of
from .pixels import Pixels, Unmeasurable, read_pixels
from .preview import Curve, curves_of, planes_of, thumbnail, tile_sheet

log = logging.getLogger(__name__)

WRITTEN = "written"  # preview outcome: the frame's pictures are on disk

# Card and header columns a preview needs: fingerprint, Bayer matrix and offsets, row order
_CARDS = (
    "fr.fingerprint, c.bayer, h.header ->> '$.BAYERPAT' AS BAYERPAT,"
    " h.header ->> '$.XBAYROFF' AS XBAYROFF, h.header ->> '$.YBAYROFF' AS YBAYROFF,"
    " h.header ->> '$.ROWORDER' AS ROWORDER"
)
# Measured frames of a root without a preview of this version (an unreadable one is tried
# again): the file measure read, where it is now (Sposta rewrites rel_path in place).
_PENDING = (
    f"SELECT f.id AS file_id, m.frame_id, f.rel_path, {_CARDS}"  # noqa: S608 - ours
    " FROM pipeline_measures AS m JOIN pipeline_frames AS fr ON fr.id = m.frame_id"
    " JOIN pipeline_files AS f ON f.id = m.file_id"
    " JOIN pipeline_cards AS c ON c.file_id = f.id JOIN pipeline_headers AS h ON h.file_id = f.id"
    " WHERE f.root_id = :root AND f.state = 'present' AND NOT EXISTS (SELECT 1"
    "   FROM pipeline_previews AS p WHERE p.frame_id = m.frame_id AND p.version = :version"
    "   AND p.outcome <> 'unreadable')"
    " ORDER BY m.frame_id"
)
# Frames whose "same" picture is not on the curve rewrite wants, files present, roots in use.
_SAME = (
    f"SELECT p.frame_id, p.curve AS own, r.curve AS wanted, f.rel_path, ro.path AS root, {_CARDS}"  # noqa: S608
    " FROM selection_references AS r"
    " JOIN pipeline_previews AS p ON p.frame_id = r.frame_id AND p.version = :version"
    "   AND p.outcome = 'written'"
    " JOIN pipeline_frames AS fr ON fr.id = r.frame_id JOIN pipeline_files AS f ON f.id = p.file_id"
    " JOIN pipeline_roots AS ro ON ro.id = f.root_id AND ro.retired_at IS NULL"
    " JOIN pipeline_cards AS c ON c.file_id = f.id JOIN pipeline_headers AS h ON h.file_id = f.id"
    " WHERE f.state = 'present' AND p.same_curve IS NOT r.curve ORDER BY p.frame_id"
)
# The root's written rows: a picture gone from the folder (emptied, deleted) is made again.
_WRITTEN = (
    "SELECT p.frame_id, p.same_curve, fr.fingerprint FROM pipeline_previews AS p"
    " JOIN pipeline_frames AS fr ON fr.id = p.frame_id JOIN pipeline_files AS f ON f.id = p.file_id"
    " WHERE f.root_id = :root AND p.version = :version AND p.outcome = 'written'"
)
# Writes a frame's preview row, replacing the earlier one and clearing its "same" curve
_UPSERT = (
    "INSERT INTO pipeline_previews (frame_id, file_id, version, outcome, curve, same_curve,"
    " written_at) VALUES (:frame_id, :file_id, :version, :outcome, :curve, NULL, :written_at)"
    " ON CONFLICT (frame_id) DO UPDATE SET file_id = excluded.file_id,"
    " version = excluded.version, outcome = excluded.outcome, curve = excluded.curve,"
    " same_curve = NULL, written_at = excluded.written_at"
)


@dataclass(frozen=True)
class Made:
    """What the preview stage did for one frame: its outcome and the stretch curve as JSON."""

    outcome: str
    curve: str | None  # JSON [[shadows, midtone], ...]


def encoded(curves: tuple[Curve, ...]) -> str:
    """Stretch curves as JSON [[shadows, midtone], ...], one pair per plane."""
    return json.dumps([[c.shadows, c.midtone] for c in curves])


def decoded(text: str) -> tuple[Curve, ...]:
    """Stretch curves back from their JSON [[shadows, midtone], ...]."""
    return tuple(Curve(float(s), float(m)) for s, m in json.loads(text))


def top_down(row: sqlite3.Row) -> bool:
    """Whether the header's ROWORDER says TOP-DOWN: first stored row drawn on top."""
    return str(row["ROWORDER"] or "").strip().upper() == "TOP-DOWN"


def make(folder: Path, fingerprint: str, read: Pixels | Unmeasurable, pattern: str | None,
         first_row_on_top: bool) -> Made | None:  # fmt: skip
    """The frame's own picture and sheet from its pixels; None when not written now (no room,
    a file held): the stage tries again."""
    if isinstance(read, Unmeasurable):
        return Made(read.why.value, None)
    planes = planes_of(read.data, pattern)
    curves = curves_of(planes, read.top)
    for view, draw in ((View.OWN, thumbnail), (View.TILES, tile_sheet)):
        picture = draw(planes, curves, read.top, first_row_on_top)
        if not frame_previews.write(folder, fingerprint, view, picture):
            return None
    return Made(WRITTEN, encoded(curves))


def made_from(folder: Path, row: sqlite3.Row, read: Pixels | Unmeasurable) -> Made | None:
    """`make` for a measure row: a colour matrix not R G B has no picture."""
    pattern = pattern_of(dict(row))
    if pattern is None and row["bayer"]:
        return Made(frame_previews.COLOURS, None)
    return make(folder, row["fingerprint"], read, pattern, top_down(row))


def write_row(conn: sqlite3.Connection, frame_id: int, file_id: int, made: Made, now: str) -> None:
    """Records a frame's preview outcome and curve for this preview version."""
    conn.execute(_UPSERT, {"frame_id": frame_id, "file_id": file_id,
                           "version": frame_previews.VERSION, "outcome": made.outcome,
                           "curve": made.curve, "written_at": now})  # fmt: skip


def preview_root(conn: sqlite3.Connection, root_id: int, now: str, *,
                 stop: threading.Event | None = None) -> int:  # fmt: skip
    """Previews of the root's measured frames still without one; returns how many written."""
    folder = frame_previews.folder_here(conn)
    if folder is None:
        return 0
    root = Path(conn.execute("SELECT path FROM pipeline_roots WHERE id = ?", (root_id,))
                .fetchone()["path"])  # fmt: skip
    asked = {"root": root_id, "version": frame_previews.VERSION}
    older = conn.execute("SELECT 1 FROM pipeline_previews WHERE version <> :version LIMIT 1",
                         asked).fetchone()  # fmt: skip
    _forget_lost(conn, folder, asked)
    done = 0
    for row in conn.execute(_PENDING, asked).fetchall():
        if stop is not None and stop.is_set():
            break
        made = made_safely(folder, row, root / row["rel_path"])
        if made is None:
            continue
        with transaction(conn):  # never open while a FITS is read
            write_row(conn, row["frame_id"], row["file_id"], made, now)
        done += made.outcome == WRITTEN
    if older is not None:  # a new VERSION: the old files go
        frame_previews.sweep(conn, folder)
    return done


def _forget_lost(conn: sqlite3.Connection, folder: Path, asked: dict[str, int]) -> None:
    """Rows whose files are no longer in the folder: own or tiles lost, the row goes and
    `_PENDING` takes the frame; same lost, `refresh_same` writes it again."""
    lost: list[int] = []
    same: list[int] = []
    for row in conn.execute(_WRITTEN, asked).fetchall():
        on_disk = {v: frame_previews.path_of(folder, row["fingerprint"], v).is_file() for v in View}
        if not (on_disk[View.OWN] and on_disk[View.TILES]):
            lost.append(row["frame_id"])
        elif row["same_curve"] is not None and not on_disk[View.SAME]:
            same.append(row["frame_id"])
    if not lost and not same:
        return
    with transaction(conn):
        conn.executemany("DELETE FROM pipeline_previews WHERE frame_id = ?", [(i,) for i in lost])
        conn.executemany("UPDATE pipeline_previews SET same_curve = NULL WHERE frame_id = ?",
                         [(i,) for i in same])  # fmt: skip


def made_safely(folder: Path, row: sqlite3.Row, path: Path,
                read: Pixels | Unmeasurable | None = None) -> Made | None:  # fmt: skip
    """`made_from` on pixels already read, or read here; a failure leaves no row: tried again."""
    try:
        return made_from(folder, row, read_pixels(path) if read is None else read)
    except (OSError, ValueError, MemoryError):  # behind the scenes, as a folder
        log.warning("anteprima del frame non scritta: %s", path, exc_info=True)
        return None


def refresh_same(conn: sqlite3.Connection, *, stop: threading.Event | None = None) -> int:
    """The "same for all" pictures not on the curve rewrite chose; returns how many written."""
    folder = frame_previews.folder_here(conn)
    if folder is None:
        return 0
    done = 0
    for row in conn.execute(_SAME, {"version": frame_previews.VERSION}).fetchall():
        if stop is not None and stop.is_set():
            break
        if not _same_written(folder, row):
            continue
        with transaction(conn):
            conn.execute("UPDATE pipeline_previews SET same_curve = ? WHERE frame_id = ?",
                         (row["wanted"], row["frame_id"]))  # fmt: skip
        done += 1
    return done


def _same_written(folder: Path, row: sqlite3.Row) -> bool:
    """Writes the frame's "same for all" picture on its group's wanted curve; whether it did.
    The reference copies its own picture; others are read and stretched again."""
    fingerprint = row["fingerprint"]
    if row["wanted"] == row["own"]:  # the reference itself: its own picture, nothing read
        own = frame_previews.read(folder, fingerprint, View.OWN)
        return own is not None and frame_previews.write(folder, fingerprint, View.SAME, own)
    path = Path(row["root"]) / row["rel_path"]
    try:
        read = read_pixels(path)
        if not isinstance(read, Pixels):
            return False
        planes = planes_of(read.data, pattern_of(dict(row)))
        curves = decoded(row["wanted"])
        if len(curves) != len(planes):
            return False
        picture = thumbnail(planes, curves, read.top, top_down(row))
    except (OSError, ValueError, MemoryError):  # behind the scenes: tried again next round
        log.warning("anteprima uguale per tutti non scritta: %s", path, exc_info=True)
        return False
    return frame_previews.write(folder, fingerprint, View.SAME, picture)
