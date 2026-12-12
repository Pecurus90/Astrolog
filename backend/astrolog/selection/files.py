"""Sposta in "scartate", Riporta indietro, Elimina dal disco (selezione.md, "I file"). Each file
moved keeps its `pipeline_files` row, the path rewritten: the next scan finds it unchanged."""

import os
import sqlite3
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path, PurePosixPath

from ..db.transaction import transaction
from . import aside, rewrite, trash
from .disk import DiskError, Failure, failure_of, move, prune

FOLDER = "scartate"  # <radice>/scartate/<same path>: WBPP's "+ Directory" goes down into it


class Refusal(StrEnum):
    """Why a file gesture refuses a frame: not a light of the selection, or not in the discard
    folder."""

    NOT_IN_SELECTION = "not_in_selection"  # Sposta: not a light of the selection, or set aside
    NOT_MOVED = "not_moved"  # Riporta, Elimina: not in "scartate"


type Reason = Failure | Refusal  # why a frame did not go: the disk's, or the gesture's


@dataclass
class Outcome:
    """`done`: frames all of whose files went; `failed`: the first reason of each other one."""

    done: list[int] = field(default_factory=list)
    failed: dict[int, Reason] = field(default_factory=dict)
    size: int = 0  # bytes of the files that went
    folders: set[tuple[int, str]] = field(default_factory=set)  # root, folder they left
    to_trash: int = 0  # Elimina: frames in the trash
    forever: int = 0  # Elimina: frames gone for good (a file where there is no trash)


@dataclass(frozen=True)
class _File:
    """A frame's file on the disk: its root, relative path, size and where it was before a move."""

    id: int
    root_id: int
    root: Path
    rel_path: str
    size: int
    was: str | None  # where Riporta takes it back; None: not moved by the app

    @property
    def path(self) -> Path:
        """The file's full path: root and relative path joined."""
        return self.root / self.rel_path


# A frame's present files: root, path, size, and where Riporta takes each back if moved.
_FILES = """
SELECT pf.id, pf.root_id, r.path AS root, pf.rel_path, pf.size,
       m.was_rel_path AS was
FROM pipeline_files AS pf JOIN pipeline_roots AS r ON r.id = pf.root_id
LEFT JOIN selection_moves AS m ON m.file_id = pf.id
WHERE pf.state = 'present' AND pf.frame_id = ?
ORDER BY pf.id
"""


# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

_SET_ASIDE = "SELECT set_aside FROM frames WHERE id = ?"  # A frame's set-aside state.
# Whether a frame is in the applied selection, not only in a draft.
_IN_SELECTION = "SELECT 1 FROM selection_frames WHERE frame_id = ? AND draft = 0"
_MOVED = "UPDATE pipeline_files SET rel_path = ? WHERE id = ?"  # A file's new path in its root.
_MOVE_KEPT = "INSERT INTO selection_moves VALUES (?, ?, ?)"  # Records a move to "scartate".
_MOVE_DROPPED = "DELETE FROM selection_moves WHERE file_id = ?"  # Forgets a move undone.
# Records a frame deleted from disk, at the latest scan, to the trash or for good.
_DELETED = (
    "INSERT OR REPLACE INTO selection_deletions VALUES"
    " (?, (SELECT MAX(id) FROM pipeline_scans), ?, ?)"
)


def _files(conn: sqlite3.Connection, frame_id: int) -> list[_File]:
    """A frame's files present on the disk, with their root and where they were before a move."""
    return [
        _File(file_id, root_id, Path(root), rel_path, size, was)
        for file_id, root_id, root, rel_path, size, was in conn.execute(_FILES, (frame_id,))
    ]


def _set_aside(conn: sqlite3.Connection, frame_id: int) -> str | None:
    """Whether a frame is set aside (`moved`, `deleted`); None if not, or no such frame."""
    row = conn.execute(_SET_ASIDE, (frame_id,)).fetchone()
    return None if row is None else row[0]


def _in_selection(conn: sqlite3.Connection, frame_id: int) -> bool:
    """Whether the frame is in the applied selection (not only in a draft)."""
    return conn.execute(_IN_SELECTION, (frame_id,)).fetchone() is not None


def _detached(f: _File) -> bool:
    """Whether the file's root folder is missing: its disk is unplugged or unreachable."""
    return not f.root.is_dir()


def move_out(conn: sqlite3.Connection, frame_ids: Iterable[int], now: str) -> Outcome:
    """Every present file of each frame to `<root>/scartate/<same path>`, on its own root."""
    out = Outcome()
    for frame_id in dict.fromkeys(frame_ids):
        if _set_aside(conn, frame_id) is not None or not _in_selection(conn, frame_id):
            out.failed[frame_id] = Refusal.NOT_IN_SELECTION
            continue
        _frame(out, frame_id, [f for f in _files(conn, frame_id) if f.was is None],
               lambda f: _move_one_out(conn, f, now))  # fmt: skip
    _rewrite(conn)
    return out


def _move_one_out(conn: sqlite3.Connection, f: _File, now: str) -> None:
    """Moves one file into "scartate" on its root; its row takes the new path, the move is kept."""
    target = f"{FOLDER}/{f.rel_path}"
    move(f.path, f.root / target)
    with transaction(conn):
        conn.execute(_MOVED, (target, f.id))
        conn.execute(_MOVE_KEPT, (f.id, f.rel_path, now))


def bring_back(conn: sqlite3.Connection, frame_ids: Iterable[int]) -> Outcome:
    """Riporta indietro: the path backwards; a vanished folder is made again."""
    out = Outcome()
    for frame_id in dict.fromkeys(frame_ids):
        moved = [f for f in _files(conn, frame_id) if f.was is not None]
        if not moved:
            out.failed[frame_id] = Refusal.NOT_MOVED
            continue
        _frame(out, frame_id, moved, lambda f: _bring_one_back(conn, f))
    _rewrite(conn)
    return out


def _bring_one_back(conn: sqlite3.Connection, f: _File) -> None:
    """Moves one file back where it was; its move row goes, empty "scartate" folders are pruned."""
    assert f.was is not None
    move(f.path, f.root / f.was)
    with transaction(conn):
        conn.execute(_MOVED, (f.was, f.id))
        conn.execute(_MOVE_DROPPED, (f.id,))
    prune(f.path.parent, f.root / FOLDER)


def _frame(out: Outcome, frame_id: int, files: list[_File], one: Callable[[_File], None]) -> bool:
    """Each file in turn; the first failure stops the frame, the files gone stay gone."""
    for f in files:
        try:
            if _detached(f):
                raise DiskError(Failure.DETACHED)
            one(f)
        except DiskError as err:
            out.failed[frame_id] = err.failure
            return False
        out.size += f.size
        out.folders.add((f.root_id, str(PurePosixPath(f.was or f.rel_path).parent)))
    out.done.append(frame_id)
    return True


def _rewrite(conn: sqlite3.Connection) -> None:
    """After a gesture on the files: set-aside marks and selection groups written again."""
    rewrite.rewrite(conn)  # marks set_aside first, then the groups


@dataclass(frozen=True)
class Plan:
    """What Elimina would delete: the confirmation's frames, bytes, folders, trash per root."""

    frames: list[int]
    size: int
    folders: list[tuple[int, str, int, int]]  # root, folder in "scartate", frames, bytes
    trash: dict[int, bool]  # root id: the computer's trash is there
    forever: int  # frames with a file on a root without the trash: gone for good


class TrashChangedError(Exception):
    """The trash of a root is not the one the user confirmed: nothing was deleted."""

    def __init__(self, plan: Plan) -> None:
        """Keeps the deletion plan just recomputed, each root's trash as it is now, to ask again."""
        super().__init__("trash_changed")
        self.plan = plan


def deletion_plan(conn: sqlite3.Connection, frame_ids: Iterable[int]) -> Plan:
    """Only frames in "scartate"; the others are not in it. Asks each root's disk."""
    frames: list[int] = []
    size = 0
    folders: dict[tuple[int, str], list[int]] = {}  # frames, bytes
    total: dict[int, int] = {}
    roots: dict[int, Path] = {}
    on: dict[int, set[int]] = {}  # frame: its roots
    for frame_id in dict.fromkeys(frame_ids):
        if _set_aside(conn, frame_id) != aside.SetAside.MOVED:
            continue
        frames.append(frame_id)
        seen: set[tuple[int, str]] = set()
        for f in _files(conn, frame_id):
            size += f.size
            total[f.root_id] = total.get(f.root_id, 0) + f.size
            roots[f.root_id] = f.root
            on.setdefault(frame_id, set()).add(f.root_id)
            key = (f.root_id, str(PurePosixPath(f.rel_path).parent))
            folders.setdefault(key, [0, 0])[1] += f.size
            seen.add(key)
        for key in seen:
            folders[key][0] += 1
    has = {root: trash.has_trash(str(path), total[root]) for root, path in roots.items()}
    forever = sum(1 for rs in on.values() if not all(has[r] for r in rs))
    return Plan(
        frames, size, [(root, folder, n, b) for (root, folder), (n, b) in sorted(folders.items())],
        has, forever,
    )  # fmt: skip


def delete(
    conn: sqlite3.Connection, frame_ids: Iterable[int], confirmed: Mapping[int, bool], now: str
) -> Outcome:
    """Raises TrashChangedError when a root's trash is not the confirmed one: ask again."""
    plan = deletion_plan(conn, frame_ids)
    if any(confirmed.get(root) is not has for root, has in plan.trash.items()):
        raise TrashChangedError(plan)
    out = Outcome()
    for frame_id in dict.fromkeys(frame_ids):
        if frame_id not in plan.frames:
            out.failed[frame_id] = Refusal.NOT_MOVED
            continue
        files = _files(conn, frame_id)
        if _frame(out, frame_id, files, lambda f: _delete_one(conn, f, plan.trash[f.root_id])):
            in_trash = all(plan.trash[f.root_id] for f in files)
            out.to_trash += in_trash
            out.forever += not in_trash
            with transaction(conn):
                conn.execute(_DELETED, (frame_id, int(in_trash), now))
    _rewrite(conn)
    return out


def _delete_one(conn: sqlite3.Connection, f: _File, to_trash: bool) -> None:
    """The row is gone at once: Riprova skips it, and one put back from the bin is new to a scan."""
    if not f.path.is_file():
        raise DiskError(Failure.MISSING)
    try:
        trash.send(f.path) if to_trash else os.remove(f.path)
    except OSError as err:
        raise DiskError(failure_of(err)) from err
    with transaction(conn):
        conn.execute(_GONE, (f.id,))
    prune(f.path.parent, f.root / FOLDER)


# A deleted file's row marked gone, as of the last scan.
_GONE = (
    "UPDATE pipeline_files SET state = 'gone',"
    " gone_scan_id = (SELECT MAX(id) FROM pipeline_scans) WHERE id = ?"
)
