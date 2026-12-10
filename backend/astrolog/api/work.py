"""Before writing, a busy board is refused so the archive is not left half done; after writing it
is not an error: the frames are queued in the database for the running job or the next Start."""

import logging
from collections.abc import Callable, Iterable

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
    """Raises `WorkerBusyError` while a job runs. Its end redoes the "same for all" pictures: a
    group stage moves references, and no round may come (ADR 0051)."""
    steps = list(steps)
    last = len(steps) - 1
    return state.board.start(
        [
            Stage(n, f, on_finish=_same_pictures(state) if i == last else None)
            for i, (n, f) in enumerate(steps)
        ]
    )


def _same_pictures(state: State) -> Callable[[], object]:
    """End-of-job hook: the pipeline behind redraws the "same for all" previews, unless stopped."""

    def at_end() -> object:
        return None if state.board.stop_requested() else state.behind.refresh_previews()

    return at_end


def after(state: State, stages: Iterable[StageName]) -> bool:
    """True if the run started."""
    try:
        start(state, queue(state.db_path, stages))
    except WorkerBusyError:
        log.info("un lavoro e' in corso: il lavoro resta in coda")
        return False
    return True
