"""Before writing, a busy board is refused so the archive is not left half done; after writing it
is not an error: the frames are queued in the database for the running job or the next Start."""

import logging
from collections.abc import Collection, Iterable

from fastapi import HTTPException
from starlette.datastructures import State

from ..events import Factory
from ..pipeline.board import Snapshot, Stage, WorkerBusyError
from ..spine.chain import queue
from ..spine.stages import StageName

log = logging.getLogger(__name__)


def busy(state: State) -> None:
    """Called before opening the transaction: the user's job, not the folders' round."""
    if state.board.is_running():
        raise HTTPException(status_code=409, detail={"code": "worker_busy"})


def start(state: State, steps: Iterable[tuple[StageName, Factory]]) -> Snapshot:
    """Raises `WorkerBusyError` while a job runs."""
    return state.board.start([Stage(n, f) for n, f in steps])


def after(state: State, stages: Iterable[StageName]) -> bool:
    """True if the run started."""
    try:
        start(state, queue(state.db_path, stages))
    except WorkerBusyError:
        log.info("un lavoro e' in corso: il lavoro resta in coda")
        return False
    return True


def soon(state: State, stages: Collection[StageName]) -> None:
    """Now, or right after the job that runs, which may have read its queue already; never once
    the app closes."""
    if not after(state, stages):
        state.behind.submit(lambda: soon(state, stages))
