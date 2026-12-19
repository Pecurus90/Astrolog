"""The only progress channel, the same for every device. The scan's remainder cannot be derived
from the database: its denominator is the folders on disk."""

import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any, cast

from fastapi import APIRouter, Depends, HTTPException, Request
from starlette.datastructures import State

from ..clock import parse_iso, relative_day
from ..db.row import Row
from ..pipeline import scan_history
from ..pipeline.board import TERMINAL_STATES, Snapshot, WorkerBusyError
from ..pipeline.board import State as WorkerState
from ..pipeline.receipts import last_gesture, run_outcomes
from ..site_of import home_timezone
from ..spine.chain import ORDER, queue
from ..spine.stages import StageName, count_pending, pending_by_stage
from . import work
from .deps import get_db
from .models import (
    LastScanOut,
    PipelineAction,
    PipelineStatus,
    ScanEvent,
    ScanProgress,
    ScanTallyOut,
    StageRecord,
    StageState,
    WorkerOut,
    WorkerSnapshot,
)
from .scan import active_folder_ids, start_scan_all

router = APIRouter(prefix="/api/v1", tags=["pipeline"])


def _pct(current: int | None, total: int | None) -> int | None:
    """Progress as a whole percent of the total; None when either is unknown or the total is 0."""
    return round(100 * current / total) if current is not None and total else None


def _shown(snapshot: Snapshot) -> WorkerSnapshot:
    """The worker's snapshot for the API, each stage with its percent done."""
    out = WorkerSnapshot.model_validate(asdict(snapshot))
    for s in out.stages:
        s.pct = _pct(s.current, s.total)
    return out


def _last_scan(conn: sqlite3.Connection, zone: str | None) -> LastScanOut | None:
    """The last closed scan gesture: when it ended (and which day), its counts in all and folder
    by folder."""
    row = last_gesture(conn)
    if row is None:
        return None
    total, folders = scan_history.receipt(conn, row["g"])
    return LastScanOut(
        ended_at=row["ended_at"],
        ended_day=relative_day(row["ended_at"], zone),
        **asdict(total),
        folders=[
            ScanTallyOut(
                path=f.path,
                retired=f.retired,
                new=f.tally.new,
                duplicates=f.tally.duplicates,
                missing=f.tally.missing,
                skipped=f.tally.skipped,
                not_read=f.tally.not_read,
            )
            for f in folders
        ],
    )


def action_for(snapshot: Snapshot) -> PipelineAction:
    """`resume` after a Stop, because the work is still there."""
    if snapshot.state == WorkerState.RUNNING:
        return "stop"
    if snapshot.state == WorkerState.STOPPED:
        return "resume"
    return "start"


# Worst first: several folders read together end like their worst one, and a lost folder is not
# covered by one read well after it.
_SEVERITY = (
    WorkerState.ERROR,
    WorkerState.STOPPED,
    WorkerState.COMPLETED_WITH_ERRORS,
    WorkerState.COMPLETED,
)
_STATE_OF = {  # a scan receipt's status as the worker state shown
    "ok": WorkerState.COMPLETED,
    "stopped": WorkerState.STOPPED,
    "aborted": WorkerState.ERROR,
    "error": WorkerState.ERROR,
}


def _state_of(rows: Iterable[Row]) -> WorkerState:
    """The state of a finished scan gesture: the worst among its folders' receipts."""

    def of_row(row: Row) -> WorkerState:
        if row["status"] == "ok" and row["errors"]:
            return WorkerState.COMPLETED_WITH_ERRORS
        return _STATE_OF.get(row["status"], WorkerState.COMPLETED)

    states = {of_row(r) for r in rows}
    return next(s for s in _SEVERITY if s in states)


# The pace of the first files is not the real one yet. [P docs/domini/navigazione.md]
ETA_AFTER_S = 60


def remaining_s(current: int, total: int, elapsed_s: float) -> int | None:
    """What is left at the pace so far: the files still to read divided by the files read per
    second. `None` in the first minute, before any file, and once all are read."""
    if current <= 0 or current >= total or elapsed_s < ETA_AFTER_S:
        return None
    return round(elapsed_s * (total - current) / current)


# A folder of the gesture never read to the end outside it: a reading stopped or broken does not
# count as one, so Stop then Resume is still the first reading of what was not read.
_NEVER_READ = (
    "SELECT 1 FROM pipeline_scans AS cur WHERE cur.gesture = :g"
    " AND NOT EXISTS (SELECT 1 FROM pipeline_scans AS prev WHERE prev.root_id = cur.root_id"
    " AND prev.status = 'ok' AND prev.gesture IS NOT :g) LIMIT 1"
)
_FOLDER_PATH = "SELECT path FROM pipeline_roots WHERE id = ?"  # a folder's root path by id
# module level: mutmut upper-cases a row key in a function, and `sqlite3.Row` ignores case

# Receipt row key of its outcome (`status`): ok, stopped, aborted or error; NULL while open.
_STATUS = "status"
# Receipt row key of when it ended (`ended_at`); NULL while the folder is still being read.
_ENDED_AT = "ended_at"


def is_first_scan(conn: sqlite3.Connection, gesture: int | None) -> bool:
    """The gesture reads at least one folder for the first time: its counts are still growing. A
    folder added to a read archive is a first reading too, of that folder."""
    return conn.execute(_NEVER_READ, {"g": gesture}).fetchone() is not None


def _remaining(last: Mapping[str, Any] | None) -> int | None:
    """The estimate of the folder being read, from when its reading began: the receipts of a
    gesture all open together, so theirs would count the folders read before."""
    started = parse_iso(last.get("since")) if last is not None else None
    if last is None or started is None:
        return None
    elapsed = (datetime.now(UTC) - started).total_seconds()
    return remaining_s(last["current"], last["total"], elapsed)


def scan_progress(state: State, conn: sqlite3.Connection) -> ScanProgress | None:
    """The outcome is read from the receipts, not the worker: the worker forgets it as soon as it
    does something else."""
    if state.last_scan is None:
        return None
    folder_id, run_id = state.last_scan
    rec = state.board.stage_record(StageName.SCAN)
    # receipts of folders never started are discarded at the end of the run
    rows = run_outcomes(conn, state.gesture)
    closed = bool(rows) and all(r[_ENDED_AT] is not None for r in rows)
    # the last receipt closes before the stage ends (the detach is still running)
    finished = closed and (rec is None or rec.state in TERMINAL_STATES)
    last = rec.last_event if rec is not None else None
    stage_state = (
        _state_of(rows) if finished else (rec.state if rec is not None else WorkerState.NOT_RUN)
    )
    return ScanProgress(
        # `StageState` repeats the worker `State` as a `Literal` on purpose (`models_tonight`).
        state=cast(StageState, stage_state),
        folder_id=folder_id,
        run_id=run_id,
        last_event=ScanEvent(**last) if last else None,
        remaining_s=None if finished else _remaining(last),
        first=is_first_scan(conn, state.gesture),
        folder_path=_folder_path(conn, last["folder_id"] if last else folder_id),
    )


def _folder_path(conn: sqlite3.Connection, folder_id: int) -> str | None:
    """A folder's root path by id; None when no such folder is registered."""
    row = conn.execute(_FOLDER_PATH, (folder_id,)).fetchone()
    return None if row is None else row[0]


@router.get("/pipeline/status", response_model=PipelineStatus)
def status(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> PipelineStatus:
    """The worker snapshot, the progress of the last scan started (`null` until one has started),
    how many frames each stage still lacks, and what the button does (`action`).

    Once the scan has finished, however it finished (a Stop included), `state` combines the
    receipts of every folder of the gesture (worst first); while it runs, it is the worker's.
    `folder_id` and `run_id` are the last started folder's (`run_id`: the receipt opened by the
    gesture). If it stopped or fell before the first folder, no receipt is left: the state is the
    worker's (`not_run` when the worker has no record of the scan). The receipts themselves are
    in `GET /scans`."""
    state = request.app.state
    snapshot = state.board.snapshot()
    zone = home_timezone(conn)
    worker = _shown(snapshot)
    worker.ended_day = relative_day(worker.ended_at, zone)
    action = action_for(snapshot)
    if snapshot.state != WorkerState.RUNNING and (sky := _solving(conn, state)) is not None:
        worker, action = sky, "stop"
    return PipelineStatus(
        last_scan=_last_scan(conn, zone),
        worker=worker,
        scan=scan_progress(state, conn),
        # the stages that run, the sky's behind among them; one without work would stay "to do"
        pending=pending_by_stage(
            conn, [StageName.SOLVE, *(s for s in ORDER if s != StageName.SCAN)]
        ),
        action=action,
    )


# Frames the current solving round has already tried.
_SOLVED_IN_ROUND = "SELECT COUNT(*) FROM pipeline_solutions WHERE tried_at = ?"


def _solving(conn: sqlite3.Connection, state: State) -> WorkerSnapshot | None:
    """The pipeline behind solving, as the worker would show a stage (the phase stays
    on screen): frames tried in its round on those still to try. None: not solving."""
    since = state.behind.solving_since()
    if since is None:
        return None
    done = conn.execute(_SOLVED_IN_ROUND, (since,)).fetchone()[0]
    left = count_pending(conn, StageName.SOLVE)
    if not left:
        return None  # the round measures now: nothing of the sky left to show
    total = done + left
    return WorkerSnapshot(
        state="running", stage=StageName.SOLVE, started_at=since, ended_at=None,
        stages=[StageRecord(name=StageName.SOLVE, state="running", current=done, total=total,
                            tally={}, pct=_pct(done, total))],
    )  # fmt: skip


def _reading_cut_short(conn: sqlite3.Connection, state: State) -> bool:
    """True when, with the worker stopped, the last read did not end (a receipt `stopped` or open,
    or none). Asked of the receipts: after another stopped job the worker no longer knows."""
    if state.last_scan is None or state.board.snapshot().state != WorkerState.STOPPED:
        return False
    rows = run_outcomes(conn, state.gesture)
    return not rows or any(r[_STATUS] == "stopped" or r[_ENDED_AT] is None for r in rows)


@router.post("/pipeline/stop", response_model=WorkerOut)
def stop(request: Request) -> WorkerOut:
    """Asks for the Stop and returns the worker snapshot. Cooperative: the worker stops within the
    item in progress, with the transaction closed. Always 200, even with nothing running. The new
    pipeline behind the scenes stops too: its ASTAP killed."""
    snapshot = request.app.state.board.stop()  # first: a scan ending now kicks nothing after
    request.app.state.behind.stop()
    return WorkerOut(worker=_shown(snapshot))


@router.post("/pipeline/run", response_model=WorkerOut)
def run(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> WorkerOut:
    """Starts the waiting work: the normalisation of frames left behind, the sky of frames still
    to solve, the object of those without one, and the nights of those waiting for a session.
    Returns the worker snapshot.

    It is the page's "Start"/"Resume" button: without this route the work requeued by an answer
    in To confirm would wait for the next scan, and frames waiting for ASTAP would never start:
    their folders go to the pipeline behind, which solves them and then runs what follows.

    **If the last read did not reach the end, Resume reads the folders again.** Stages are asked
    for by remainder here, and `scan` is not a frame stage: a file never read leaves nothing in the
    queue, so otherwise Resume would bring the worker to `completed` without reading anything.

    With nothing to do it starts nothing and returns the snapshot as it is, even mid-run, so the
    NAS cadence does not skip a round.

    409 `worker_busy` if there is work to start while a job is already running. When Resume
    reads the folders again it answers with the `skipped` ones, like `POST /scan`, and with its
    409s: `no_folders` if no active folder is left, `no_readable_folders` (or `worker_busy` when
    some are already being read) with the `skipped` folders when none can be started."""
    state = request.app.state
    if _reading_cut_short(conn, state):
        started = start_scan_all(state, conn)
        return WorkerOut(worker=_shown(state.board.snapshot()), skipped=started.skipped)
    if count_pending(conn, StageName.SOLVE):  # the sky is behind's: its round, its thread
        state.behind.kick(active_folder_ids(conn))
    # Only what has a remainder: the order and who pulls whom is `queue`'s.
    steps = queue(
        state.db_path,
        [s for s in ORDER if s != StageName.SCAN and count_pending(conn, s)],
    )
    if not steps:
        return WorkerOut(worker=_shown(state.board.snapshot()))
    try:
        snapshot = work.start(state, steps)
    except WorkerBusyError as err:
        raise HTTPException(status_code=409, detail={"code": "worker_busy"}) from err
    return WorkerOut(worker=_shown(snapshot))
