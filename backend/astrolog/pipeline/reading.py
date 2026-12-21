"""User's scan is the new pipeline's, on Behind's thread (step 40.4): followed per file, closed
with the receipt (`pipeline_scans`, `pipeline/receipts`)."""

import json
import queue
import sqlite3
import threading
from collections import Counter
from collections.abc import Callable, Generator
from pathlib import Path, PurePosixPath
from typing import Any

from ..clock import now_iso
from ..db.connect import connect
from ..events import Event, receipt
from ..frame_type import FrameType
from .changes import open_receipt
from .receipts import (
    COUNTS,
    FileError,
    ScanReason,
    ScanStatus,
    SkipReason,
    blank_judgement,
    finish_run,
    gesture_of,
    shown,
)
from .scan import MIN_AGE_S, ScanResult, Watch, scan_root
from .scanner import Skip

# (root, watch, the gesture's placeholder): the scan replaces the placeholder with its own row
type Runner = Callable[[int, Watch, int], ScanResult]

# Read and not a frame: the receipt's reason for each.
_SKIP_OF = {
    Skip.REWRITTEN: SkipReason.REWRITTEN,
    Skip.NOT_SUPPORTED: SkipReason.NOT_SUPPORTED,
    Skip.INCOMPLETE: SkipReason.STILL_WRITING,
}
# Read and failed: the receipt's error for each.
_ERROR_OF = {
    Skip.UNREADABLE: FileError.FILE_UNREADABLE,
    Skip.BROKEN: FileError.HEADER_UNREADABLE,
    Skip.FAULT: FileError.INTERNAL_ERROR,
}
# Sentinel the scan thread queues last: no more events.
_DONE = object()

# SQL out of the functions: mutmut upper-cases a literal in a function, an equivalent mutant

# A folder's present files left out of reading, with why, by path.
_LEFT_OUT = (
    "SELECT rel_path, skip_reason FROM pipeline_files WHERE root_id = ? AND state = 'present'"
    " AND skip_reason IS NOT NULL ORDER BY rel_path"
)
# a frame of the pipeline, not of the archive; a typeless one without its row: the folder
# said calibration, as frame_row._kept_out and docs/domini/spina-scan.md tell
_CALIBRATION = (
    "SELECT pf.rel_path FROM pipeline_files AS pf JOIN pipeline_cards AS c ON c.file_id = pf.id"  # noqa: S608 - our constant
    " WHERE pf.root_id = ? AND pf.state = 'present' AND pf.frame_id IS NOT NULL"
    f" AND (c.frame_type NOT IN ('{FrameType.LIGHT}', '{FrameType.UNKNOWN}')"
    f" OR (c.frame_type = '{FrameType.UNKNOWN}'"
    " AND pf.frame_id NOT IN (SELECT id FROM frames)))"
)
# read now, a present file of its frame first: this scan, lower id (two copies born now: one
# duplicate), or earlier and frame not born now (copy of one held out: new only)
_DUPLICATES = (
    "SELECT COUNT(*) FROM pipeline_files AS pf WHERE pf.root_id = ? AND pf.state = 'present'"
    " AND pf.arrived_scan_id = ? AND pf.frame_id IN (SELECT id FROM frames)"
    " AND EXISTS (SELECT 1 FROM pipeline_files AS o WHERE o.frame_id = pf.frame_id"
    "   AND o.state = 'present' AND ((o.arrived_scan_id = pf.arrived_scan_id AND o.id < pf.id)"
    "   OR (o.arrived_scan_id < pf.arrived_scan_id"
    "   AND pf.frame_id NOT IN (SELECT value FROM json_each(?)))))"
    " AND pf.rel_path NOT IN (SELECT value FROM json_each(?))"  # back at its path: unchanged
)


def scan_events(
    conn: sqlite3.Connection, folder_id: int, run_id: int, runner: Runner
) -> Generator[Event]:
    """One event per file read, then the receipt. The scan runs where `runner` puts it; a close
    of this generator (the worker's Stop) stops it between two batches."""
    since = now_iso()
    gesture = gesture_of(conn, run_id)  # now: the scan replaces the placeholder
    events: queue.Queue[Any] = queue.Queue()
    stop = threading.Event()
    turn = threading.Semaphore(0)  # one file, then the worker's turn: a Stop lands before the next

    def progress(read: int, total: int, rel: str, seen: ScanResult) -> None:
        changes = seen.changes
        counts = dict.fromkeys(COUNTS, 0) | {
            "found": total + len(changes.unchanged) + len(changes.online_only),
            "new": len(seen.born),
            "unchanged": len(changes.unchanged) + len(_same(seen)),
            "online_only": len(changes.online_only),
        }
        events.put({"current": read, "total": total, "file": shown(PurePosixPath(rel).name),
                    **counts})  # fmt: skip
        if not stop.is_set():  # closed: nobody takes the turn back
            turn.acquire()

    def work() -> None:
        try:
            events.put(runner(folder_id, Watch(stop, progress, min_age_s=MIN_AGE_S), run_id))
        except BaseException as err:  # noqa: BLE001 - raised again in the worker's thread
            events.put(err)
        finally:
            events.put(_DONE)

    thread = threading.Thread(target=work, name="astrolog-scan-door", daemon=True)
    thread.start()
    outcome: ScanResult | BaseException | None = None
    try:
        while (item := events.get()) is not _DONE:
            if isinstance(item, dict):
                yield {**item, "run_id": run_id, "folder_id": folder_id, "since": since}
                turn.release()
            else:
                outcome = item
    finally:
        stop.set()
        turn.release()
        if outcome is None:  # closed while reading: its batches saved stay, said stopped
            _close_closed(conn, folder_id, (run_id, gesture), events)
        thread.join()
    if isinstance(outcome, BaseException):
        _close_failed(conn, (run_id, gesture), outcome)
        raise outcome
    assert outcome is not None
    yield close(conn, folder_id, run_id, outcome)


def direct(db_path: str | Path) -> Runner:
    """A runner on its own connection, in the caller's thread: tests and tools, no Behind."""

    def run(root_id: int, watch: Watch, run_id: int) -> ScanResult:
        conn = connect(db_path)  # opened in the scan's own thread, used there only
        try:
            return scan_root(conn, root_id, now_iso(), watch=watch, receipt=run_id)
        finally:
            conn.close()

    return run


def scan_once(
    conn: sqlite3.Connection, folder_id: int, run_id: int | None = None, min_age_s: float = 0
) -> Event:
    """Same scan, here and now, without events: tests and tools."""
    run_id = run_id if run_id is not None else open_receipt(conn, folder_id, now_iso())
    watch = Watch(min_age_s=min_age_s)
    result = scan_root(conn, folder_id, now_iso(), watch=watch, receipt=run_id)
    return close(conn, folder_id, run_id, result)


def close(conn: sqlite3.Connection, folder_id: int, run_id: int, result: ScanResult) -> Event:
    """The receipt: the event the worker stops on. `run_id`: the folder's placeholder; the event
    names the row that replaced it."""
    changes = result.changes
    status, reason = ScanStatus.OK, None
    if not changes.reachable or result.root_lost:
        status, reason = ScanStatus.ABORTED, ScanReason.ROOT_UNREACHABLE
    elif not result.finished:
        status, reason = ScanStatus.STOPPED, ScanReason.STOP_REQUESTED
    counts, skipped, errors, kept = _counts(conn, result)
    tallies = {**counts, "born": counts["new"], "unchanged": kept[0], "same": kept[1]}
    gesture = gesture_of(conn, changes.scan_id)
    closed = finish_run(conn, run_id, gesture, status, reason, tallies, skipped, errors, now_iso())
    left_out: dict[str, list[Any]] = {
        "unreadable_dirs": [shown(d) for d in changes.unreachable],
        "hidden_dirs": [shown(d) for d in changes.hidden],
        "skipped_by_reason": [{"reason": r, "count": n} for r, n in skipped.items()],
    }
    return receipt(
        status, reason, counts, errors, run_id=closed or run_id, folder_id=folder_id, **left_out
    )


# (placeholder, gesture): a close without the scan's row
type _Open = tuple[int, int]


def _close_closed(
    conn: sqlite3.Connection, folder_id: int, opened: _Open, events: queue.Queue[Any]
) -> None:
    """Closes a scan whose events stopped being read: its result's receipt once it ends, else
    the run said stopped."""
    outcome: Any = None
    while (item := events.get()) is not _DONE:
        outcome = item if not isinstance(item, dict) else outcome
    if isinstance(outcome, ScanResult):
        close(conn, folder_id, opened[0], outcome)
    else:
        _close_stopped(conn, opened)


def _close_stopped(conn: sqlite3.Connection, opened: _Open) -> None:
    """Drops the open transaction and closes the run as stopped on request, with no counts."""
    conn.rollback()
    _close_empty(conn, opened, ScanStatus.STOPPED, ScanReason.STOP_REQUESTED)


def _close_failed(conn: sqlite3.Connection, opened: _Open, err: BaseException) -> None:
    """A database that does not answer is not an unreadable file."""
    conn.rollback()
    why = ScanReason.DATABASE_ERROR if isinstance(err, sqlite3.Error) else ScanReason.INTERNAL_ERROR
    _close_empty(conn, opened, ScanStatus.ERROR, why)


def _close_empty(
    conn: sqlite3.Connection, opened: _Open, status: ScanStatus, reason: ScanReason
) -> None:
    """Closes the run with this status and reason and no counts; its judgement left blank."""
    closed = finish_run(conn, *opened, status, reason, {}, {}, [], now_iso())
    if closed is not None:
        blank_judgement(conn, closed)


def _counts(
    conn: sqlite3.Connection, result: ScanResult
) -> tuple[dict[str, int], dict[str, int], list[dict[str, str]], tuple[int, int]]:
    """The old receipt's counts from the new scan (step 40.4: each its definition in the plan),
    and the files already in the archive, unchanged and read again, none left out or unread."""
    changes = result.changes
    # what is left out is the folder's state, read now or before: a broken file is not read again,
    # and the receipt says it at every scan, as the old one did
    left = [(rel, Skip(why)) for rel, why in conn.execute(_LEFT_OUT, (changes.root_id,))]
    reasons: Counter[str] = Counter(_SKIP_OF[why] for _, why in left if why in _SKIP_OF)
    reasons[SkipReason.STILL_WRITING] += len(result.still_writing)
    calibration = {rel for (rel,) in conn.execute(_CALIBRATION, (changes.root_id,))}
    reasons[SkipReason.CALIBRATION] = len(calibration)
    out = calibration | {rel for rel, _ in left}
    born = json.dumps(sorted(result.born))
    same = _same(result)
    kept = (
        sum(rel not in out for rel in changes.unchanged),
        sum(rel not in out for rel in same),
    )
    duplicates = conn.execute(
        _DUPLICATES, (changes.root_id, changes.scan_id, born, json.dumps(same))
    ).fetchone()[0]
    errors = [
        {"file": shown(rel), "reason": _ERROR_OF[why]} for rel, why in left if why in _ERROR_OF
    ]
    errors += [
        {"file": shown(rel), "reason": _unlooked(rel)}
        for rel in changes.unlooked
    ]  # fmt: skip
    counts = {
        "found": len(changes.new) + len(changes.changed) + len(changes.reread)
        + len(changes.unchanged) + len(changes.unlooked) + len(changes.online_only),
        "new": len(result.born),
        "unchanged": sum(kept),
        "duplicates": duplicates,
        "missing": len(changes.gone),
        "skipped": sum(reasons.values()),
        "errors": len(errors),
        "online_only": len(changes.online_only),
    }  # fmt: skip
    skipped = {r: n for r, n in sorted(reasons.items()) if n}
    return counts, skipped, errors, kept


def _same(result: ScanResult) -> list[str]:
    """Read again at a path that held its frame: unchanged, unless the frame entered now."""
    return [rel for rel, shot in result.same if shot not in result.born]


def _unlooked(rel: str) -> FileError:
    """Receipt error of a file the walk could not look at: name not UTF-8, else unreadable."""
    return FileError.NAME_NOT_UTF8 if shown(rel) != rel else FileError.FILE_UNREADABLE
