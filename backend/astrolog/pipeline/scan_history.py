"""The scans as the user made them: one gesture is one scan, however many folders it read.
Its receipts are the rows of `pipeline_scans` sharing `gesture` (Behind's own rounds: NULL)."""

import json
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass, field, fields
from enum import StrEnum

from .receipts import MOVED_INSIDE, SELECT_RUN, ScanStatus, SkipReason, shown


class Outcome(StrEnum):
    """How a scan gesture ended: completed, stopped by the user, blocked, or still running."""

    COMPLETED = "completed"
    STOPPED = "stopped"  # by the user
    BLOCKED = "blocked"  # by a fault, or left open by a process that died
    RUNNING = "running"


class LeftOut(StrEnum):
    """Why files found did not become frames, in the order the page lists them."""

    UNCHANGED = "unchanged"
    DUPLICATES = "duplicates"
    CALIBRATION = SkipReason.CALIBRATION.value
    REWRITTEN = SkipReason.REWRITTEN.value
    NOT_SUPPORTED = SkipReason.NOT_SUPPORTED.value
    STILL_WRITING = SkipReason.STILL_WRITING.value
    ONLINE_ONLY = "online_only"


class DirLeftOut(StrEnum):
    """Folders the page names; links are not among them, the walk follows them."""

    UNREADABLE = "unreadable"
    HIDDEN = "hidden"


# The list of `pipeline_scans.left_out` each one comes from (`pipeline/changes._left_out`).
_DIR_LISTS = (("unreachable", DirLeftOut.UNREADABLE), ("hidden", DirLeftOut.HIDDEN))


# The reason a gesture closed without a receipt saying why: the process died while it read.
LEFT_OPEN = "left_open"
# Files unread shown with the scan; the rest on request, they can be thousands. [T]
UNREAD_SHOWN = 5


@dataclass
class Gesture:
    """One scan gesture of the history: times, outcome, reason, folders, new frames, files left
    out."""

    id: int
    started_at: str
    ended_at: str | None
    outcome: Outcome
    reason: str | None
    reason_folder: str | None
    folders: list[str]
    new: int
    gone: int  # files no longer in their folder, moves inside it aside
    left_out: list[tuple[LeftOut, int]]
    dirs_left_out: list[tuple[str, DirLeftOut]]
    unread: int
    unread_files: list[dict[str, str]] = field(default_factory=list)
    unread_kept: bool = True
    run_ids: list[int] = field(default_factory=list)


@dataclass(frozen=True)
class _Receipt:
    """The columns of `SELECT_RUN` this module reads, by name once: mutmut upper-cases a key
    written in a function, and `sqlite3.Row` ignores case."""

    id: int
    gesture: int
    status: str
    reason: str | None
    folder_path: str
    folder_retired: int
    scanned_at: str
    ended_at: str | None
    found: int
    gone: int
    moved: int
    born: int
    unchanged: int
    same: int
    duplicates: int
    online_only: int
    errors: int
    errors_detail: str | None
    skipped_by_reason: str
    left_out: str | None

    @classmethod
    def of(cls, row: sqlite3.Row) -> "_Receipt":
        """Reads one scan receipt row into a receipt, field by field."""
        return cls(**{f.name: row[f.name] for f in fields(cls)})

    @property
    def unread(self) -> list[dict[str, str]]:
        """The files the scan could not read, from the receipt's JSON detail."""
        return json.loads(self.errors_detail or _NO_FILE)

    @property
    def missing(self) -> int:
        """Files no longer in the folder, moves inside it aside."""
        return self.gone - self.moved

    @property
    def unread_lost(self) -> bool:
        """Files unread whose list only the folder's last scan keeps."""
        return bool(self.errors) and self.errors_detail is None


# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# One page of scan gestures, newest first.
_GESTURES = """
SELECT gesture AS g FROM pipeline_scans WHERE gesture IS NOT NULL GROUP BY g ORDER BY g DESC
LIMIT ? OFFSET ?
"""
_COUNT = "SELECT COUNT(DISTINCT gesture) FROM pipeline_scans"  # how many scan gestures exist
_OF_GESTURE = SELECT_RUN + " WHERE r.gesture = ? ORDER BY r.id"  # a gesture's receipts, by id
# a gesture's receipts without the unread-file list: the status asks it at every beat
_TALLIED = (
    "SELECT r.id, r.gesture, r.status, r.reason, f.path AS folder_path,"  # noqa: S608 - our constant
    " f.retired_at IS NOT NULL AS folder_retired, r.scanned_at, r.ended_at, r.found, r.gone,"
    f" {MOVED_INSIDE},"
    " r.born, r.unchanged, r.same, r.duplicates, r.online_only, r.errors,"
    " NULL AS errors_detail, r.skipped_by_reason, r.left_out"
    " FROM pipeline_scans r JOIN pipeline_roots f ON f.id = r.root_id"
    " WHERE r.gesture = ? ORDER BY r.id"
)
_NO_FILE = "[]"  # empty unread-file list, as JSON
_NO_DIR = "{}"  # empty left-out folder lists, as JSON
_BROKEN = (ScanStatus.ABORTED, ScanStatus.ERROR)  # receipt statuses that block a gesture


def count(conn: sqlite3.Connection) -> int:
    """How many scan gestures the history holds."""
    return conn.execute(_COUNT).fetchone()[0]


def page(conn: sqlite3.Connection, limit: int, offset: int, live: int | None) -> list[Gesture]:
    """Newest first. `live`: the gesture the worker is still reading, so an open receipt of it
    is running and any other open one was left by a process that died."""
    ids = [r[0] for r in conn.execute(_GESTURES, (limit, offset))]
    return [g for g in (one(conn, i, live) for i in ids) if g is not None]


def one(conn: sqlite3.Connection, gesture_id: int, live: int | None) -> Gesture | None:
    """One scan gesture from its receipts; None when it has none."""
    rows = [_Receipt.of(r) for r in conn.execute(_OF_GESTURE, (gesture_id,))]
    return _gesture(gesture_id, rows, live) if rows else None


def unread_files(conn: sqlite3.Connection, gesture_id: int) -> list[dict[str, str]] | None:
    """Every unread file of the gesture, folder by folder; None when a receipt with unread files
    no longer keeps their list (only the last scan of each folder does)."""
    rows = [_Receipt.of(r) for r in conn.execute(_OF_GESTURE, (gesture_id,))]
    if any(r.unread_lost for r in rows):
        return None
    return [f for r in rows for f in r.unread]


def _outcome(rows: Sequence[_Receipt], live: int | None) -> tuple[Outcome, _Receipt | None]:
    """Worst first, as `pipeline._state_of`: a lost folder is not covered by one read well."""
    for r in rows:
        if r.status in _BROKEN:
            return Outcome.BLOCKED, r
    open_rows = [r for r in rows if r.ended_at is None]
    if any(r.gesture == live for r in open_rows):
        return Outcome.RUNNING, None
    if open_rows:
        return Outcome.BLOCKED, open_rows[0]
    if any(r.status == ScanStatus.STOPPED for r in rows):
        return Outcome.STOPPED, None
    return Outcome.COMPLETED, None


@dataclass
class Tally:
    """A scan's counts as the receipt says them: files found, frames new, files already in the
    archive, duplicates, gone from the disk, skipped for a reason, not read."""

    found: int = 0
    new: int = 0
    unchanged: int = 0
    duplicates: int = 0
    missing: int = 0
    skipped: int = 0
    not_read: int = 0

    def add(self, r: _Receipt) -> None:
        """Adds one receipt; what stayed out comes from `_left_out`, as Impostazioni > Scansioni
        says it: skipped is every reason but unchanged and duplicates."""
        out = dict(_left_out([r]))
        self.found += r.found
        self.new += r.born
        self.unchanged += out.pop(LeftOut.UNCHANGED, 0)
        self.duplicates += out.pop(LeftOut.DUPLICATES, 0)
        self.missing += r.missing
        self.skipped += sum(out.values())
        self.not_read += r.errors


@dataclass
class FolderTally:
    """One folder of a scan's receipt: its path, whether it is retired now, its counts."""

    path: str
    retired: bool
    tally: Tally


def receipt(conn: sqlite3.Connection, gesture_id: int) -> tuple[Tally, list[FolderTally]]:
    """A gesture's counts in all and folder by folder, in the order it read them; a folder read
    twice in it (Stop, then Resume) is one line."""
    total = Tally()
    folders: dict[str, FolderTally] = {}
    for r in (_Receipt.of(row) for row in conn.execute(_TALLIED, (gesture_id,))):
        total.add(r)
        line = folders.setdefault(
            r.folder_path, FolderTally(r.folder_path, bool(r.folder_retired), Tally())
        )
        line.tally.add(r)
    return total, list(folders.values())


def _left_out(rows: Sequence[_Receipt]) -> list[tuple[LeftOut, int]]:
    """Files found that became no frame, summed per reason over the receipts; zeros dropped."""
    total: dict[LeftOut, int] = dict.fromkeys(LeftOut, 0)
    for r in rows:
        total[LeftOut.UNCHANGED] += r.unchanged + r.same
        total[LeftOut.DUPLICATES] += r.duplicates
        total[LeftOut.ONLINE_ONLY] += r.online_only
        for reason, n in json.loads(r.skipped_by_reason).items():
            total[LeftOut(reason)] += n
    return [(k, n) for k, n in total.items() if n]


def _dirs(rows: Sequence[_Receipt]) -> list[tuple[str, DirLeftOut]]:
    """The first paths of each list (ADR 0038); a name that is not UTF-8 shown with `?`."""
    lists = [json.loads(r.left_out or _NO_DIR) for r in rows]
    return [(shown(p), why) for key, why in _DIR_LISTS for out in lists for p in out.get(key, [])]


def _gesture(gesture_id: int, rows: Sequence[_Receipt], live: int | None) -> Gesture:
    """A gesture summed over its receipts: times, outcome and cause, folders, counts, unread."""
    outcome, cause = _outcome(rows, live)
    ends = [r.ended_at for r in rows]
    files = [f for r in rows for f in r.unread]
    return Gesture(
        id=gesture_id,
        started_at=min(r.scanned_at for r in rows),
        ended_at=None if None in ends else max(e for e in ends if e is not None),
        outcome=outcome,
        reason=None if cause is None else (cause.reason or LEFT_OPEN),
        reason_folder=None if cause is None else cause.folder_path,
        folders=list(dict.fromkeys(r.folder_path for r in rows)),
        new=sum(r.born for r in rows),
        gone=sum(r.missing for r in rows),
        left_out=_left_out(rows),
        dirs_left_out=_dirs(rows),
        unread=sum(r.errors for r in rows),
        unread_files=files[:UNREAD_SHOWN],
        unread_kept=not any(r.unread_lost for r in rows),
        run_ids=[r.id for r in rows],
    )
