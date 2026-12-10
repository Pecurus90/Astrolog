"""Which stages run and in what order; stages do not know each other. A stage is `(name, factory)`:
the factory opens and closes its own connection."""

import sqlite3
import threading
from collections.abc import Callable, Generator, Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..db.connect import connect
from ..db.transaction import transaction
from ..events import Event, Factory, receipt
from ..pipeline.receipts import COUNTS, ScanStatus
from . import camera_sky, gear_usage, typeless_answer, typeless_folders
from .group import group_frames
from .identify import identify_frames
from .normalize import normalize_frames
from .stages import StageName, count_pending, downstream

# The pipeline stages in the order they run.
ORDER = (
    StageName.SCAN,
    StageName.NORMALIZE,
    StageName.IDENTIFY,
    StageName.GROUP,
)

type Work = Callable[[sqlite3.Connection], Iterable[Event]]
type OnFolder = Callable[[int, int], object]
# (conn, folder_id, run_id): the new pipeline's scan, given by the app (the spine cannot import it)
type ScanWork = Callable[[sqlite3.Connection, int, int], Generator[Event]]


@dataclass(frozen=True, slots=True)
class Reading:
    """The scan's work, and who hears when a folder's reading begins."""

    work: ScanWork
    on_folder: OnFolder | None = None


def _with_conn(db_path: str | Path, work: Work) -> Factory:
    """A stage factory running `work` on its own connection, closed at the end."""

    def factory() -> Generator[Event]:
        conn = connect(db_path, check_same_thread=False)
        try:
            yield from work(conn)
        finally:
            conn.close()

    return factory


def _detach_waiting(conn: sqlite3.Connection) -> None:
    """Here because the scan cannot reach the other stages' stores."""
    with transaction(conn):
        typeless_answer.detach_waiting(conn)


def _then_detach(conn: sqlite3.Connection, events: Iterable[Event]) -> Iterator[Event]:
    """The detach runs before `done` (`events.receipt`)."""
    for event in events:
        if event.get("done"):
            _detach_waiting(conn)
        yield event


def queue(
    db_path: str | Path,
    stages: Iterable[StageName],
    *,
    folder_id: int | None = None,
    run_id: int | None = None,
    scan: Reading | None = None,
) -> list[tuple[StageName, Factory]]:
    """The only door: callers say what they need, never the order. Who pulls whom is the graph's
    (`stages.downstream`), so an answer on a filter also requeues names and nights."""
    asked = set(stages)
    jobs: dict[StageName, Work] = {
        StageName.NORMALIZE: normalize_frames,
        StageName.IDENTIFY: identify_frames,
        StageName.GROUP: group_frames,
    }
    unknown = asked - set(jobs) - {StageName.SCAN}
    if unknown:  # a stage without work is the caller's mistake, not a shorter queue
        raise ValueError(f"stadi che non esistono: {sorted(map(str, unknown))}")
    if StageName.SCAN in asked:
        if folder_id is None or run_id is None or scan is None:
            # later it would break inside the generator, in the worker thread, silently
            raise ValueError("scan vuole folder_id, run_id e il lavoro della scansione")
        jobs[StageName.SCAN] = lambda c: _then_detach(
            c, _scan_one(c, (folder_id, run_id), scan.on_folder, scan.work)
        )
    # `measure` is in the graph but has no work yet
    wanted = asked | {d for s in asked for d in downstream(s) if d in jobs}
    return [(s, _with_conn(db_path, jobs[s])) for s in ORDER if s in wanted]


def _scan_one(
    conn: sqlite3.Connection,
    folder: tuple[int, int],
    on_folder: OnFolder | None,
    scan: ScanWork,
) -> Iterator[Event]:
    """One folder's scan events; `on_folder` called before the first, not at all without one."""
    # begun at the first event: before it the receipt is not closed, and the run end discards it
    folder_id, run_id = folder
    events = scan(conn, folder_id, run_id)
    try:
        first = next(events, None)
        if first is None:
            return
        if on_folder is not None:
            on_folder(folder_id, run_id)
        yield first
        yield from events
    finally:
        events.close()


def queue_folders(
    db_path: str | Path,
    folders: Sequence[tuple[int, int]],
    scan: ScanWork,
    *,
    on_folder: OnFolder | None = None,
) -> list[tuple[StageName, Factory]]:
    """One `scan` stage reading the `(folder_id, run_id)` pairs in turn, then the chain once: what
    follows works on the database, which knows nothing of folders. `on_folder` precedes each."""
    if not folders:
        raise ValueError("nessuna cartella da leggere")

    def all_folders(conn: sqlite3.Connection) -> Iterator[Event]:
        # one `done` only, after all folders
        counts: dict[str, int] = dict.fromkeys(COUNTS, 0)
        errors: list[dict[str, Any]] = []
        outcomes: list[tuple[Any, Any]] = []
        for folder_id, run_id in folders:
            for event in _scan_one(conn, (folder_id, run_id), on_folder, scan):
                if not event.get("done"):
                    yield event
                    continue
                # only the counts: `done` is an int too, and would sum to "done: 2"
                for key in COUNTS:
                    counts[key] += event.get(key, 0)
                errors.extend(event.get("errors_detail", []))
                outcomes.append((event.get("status"), event.get("reason")))
        # ok only if every folder was: a folder dying mid-run must not read as "done"
        failed = [e for e in outcomes if e[0] != ScanStatus.OK]
        status, reason = failed[0] if failed else (ScanStatus.OK, None)
        _detach_waiting(conn)
        yield receipt(status, reason, counts, errors)

    after = [s for s in ORDER if s != StageName.SCAN]
    return [(StageName.SCAN, _with_conn(db_path, all_folders)), *queue(db_path, after)]


# what a sky sends back (schema `asks_type_sky_*`), in the order the worker runs them
_AFTER_THE_SKY: tuple[tuple[StageName, Work], ...] = (
    (StageName.NORMALIZE, normalize_frames),
    (StageName.IDENTIFY, identify_frames),
    (StageName.GROUP, group_frames),
)


def after_the_sky(conn: sqlite3.Connection, stop: threading.Event) -> None:
    """After a round of the pipeline's solve, on its thread (ADR 0030): the stages its skies sent
    back, then what the sky derives (camera pixel, rig fields, typeless folders). A stop ends it."""
    for stage, work in _AFTER_THE_SKY:
        if not count_pending(conn, stage):
            continue
        for _ in work(conn):
            if stop.is_set():
                return
    with transaction(conn):
        camera_sky.write(conn)
        gear_usage.write(conn)
        typeless_folders.write(conn)  # the sky decides which typeless frames it cannot tell
