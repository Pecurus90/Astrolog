"""The user's jobs on Behind's thread, one at a time; state volatile by choice (a stop resumes from
what the DB lacks). The board's states are also the per-stage states: one vocabulary."""

import logging
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import Any

from ..clock import now_iso
from ..events import Factory

log = logging.getLogger(__name__)

# module level: mutmut changes the case of text in functions, and nobody reads these on screen

ON_FINISH_FALLEN = "lavoro: on_finish dello stadio %s fallito"  # Log: a stage's on_finish raised.
RUN_FALLEN = "lavoro: errore di sistema, corsa interrotta"  # Log: a run stopped on an error.
_BUSY = "un lavoro di sottofondo e' gia' in corso"  # Refusal: another job is running.
_CLOSING = "l'app si sta chiudendo"  # Refusal: the job thread is closed, app shutting down.
_RESET_BUSY = "reset con un lavoro in corso"  # Error: board reset while a job runs.

# hands a job to the thread that runs it; False: that thread is closed
type Launch = Callable[[Callable[[], None]], bool]


class State(StrEnum):
    """The state of a board job or one of its stages, from idle to completed, stopped or error."""

    IDLE = "idle"
    RUNNING = "running"
    STOPPED = "stopped"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    ERROR = "error"
    NOT_RUN = "not_run"


# Stage states after which a stage runs no more in this pipeline run.
TERMINAL_STATES = frozenset(
    {State.COMPLETED, State.COMPLETED_WITH_ERRORS, State.ERROR, State.STOPPED}
)

# The position keys of an event; everything else is the tally, carried without knowing its names.
STRUCTURAL_KEYS = frozenset(
    {
        "current",
        "total",
        "done",
        "file",
        "status",
        "reason",
        "errors_detail",
        "skipped_by_reason",
        "unreadable_dirs",
        "hidden_dirs",
        "run_id",
        "folder_id",
    }
)


class Stage:
    """`factory` gives a fresh generator per run, yielding progress and ending with `{done: True}`;
    `on_finish` runs exactly once, even if the stage never starts: a lock must not be orphaned."""

    __slots__ = ("name", "factory", "on_finish", "_finished")

    def __init__(
        self,
        name: str,
        factory: Factory,
        on_finish: Callable[[], object] | None = None,
    ) -> None:
        """Keeps the stage's name, generator factory and finish callback; not finished yet."""
        self.name = name
        self.factory = factory
        self.on_finish = on_finish
        self._finished = False

    def finish(self) -> None:
        """Idempotent."""
        if self._finished:
            return
        self._finished = True
        if self.on_finish is None:
            return
        try:
            self.on_finish()
        except Exception:
            log.exception(ON_FINISH_FALLEN, self.name)


def tally_of(event: Mapping[str, Any]) -> dict[str, Any]:
    """The counters of a progress event: every key but the position ones."""
    return {k: v for k, v in event.items() if k not in STRUCTURAL_KEYS}


@dataclass(frozen=True, slots=True)
class StageRecord:
    """Replaced whole under the lock, never changed in place: a reader outside it holds a copy."""

    name: str
    state: State = State.NOT_RUN
    current: int | None = None
    total: int | None = None
    tally: Mapping[str, Any] = field(default_factory=dict)
    last_event: Mapping[str, Any] | None = None
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class Snapshot:
    """The board at one instant, for the scan page: job state, running stage, times, records,
    error."""

    state: State
    stage: str | None
    started_at: str | None
    ended_at: str | None
    stages: tuple[StageRecord, ...]
    error: str | None = None


class WorkerBusyError(RuntimeError):
    """A job is already running: the caller is told, rather than queued invisibly."""


def _own_thread(job: Callable[[], None]) -> bool:
    """A board alone (tools, its own tests): the job on a thread of its own."""
    threading.Thread(target=job, name="astrolog-board", daemon=True).start()
    return True


class Board:
    """`launch` puts a job on the thread that runs it: Behind's in the app (`Behind.submit`)."""

    def __init__(self, launch: Launch = _own_thread) -> None:
        """Starts idle, with no stages, error, stop request or times."""
        self._launch = launch
        self._lock = threading.Lock()
        self._idle = threading.Event()  # set while no job is taken
        self._idle.set()
        self._state = State.IDLE
        self._stage: str | None = None
        self._stages: list[StageRecord] = []
        self._error: str | None = None
        self._stop_flag = False
        self._started_at: str | None = None
        self._ended_at: str | None = None

    def start(self, stages: Sequence[Stage]) -> Snapshot:
        """Raises `WorkerBusyError` while a job is taken, or when its thread is closed."""
        with self._lock:
            if not self._idle.is_set():
                raise WorkerBusyError(_BUSY)
            previous = (self._state, self._stage, self._stages, self._error, self._stop_flag,
                        self._started_at)  # fmt: skip
            self._state = State.RUNNING
            self._stage = None
            self._stages = [StageRecord(s.name) for s in stages]
            self._error = None
            self._stop_flag = False
            self._started_at = now_iso()
            self._idle.clear()
            snapshot = self._snapshot_locked()
        if self._launch(lambda: self._run(list(stages))):
            return snapshot
        with self._lock:  # closed: nothing ran, the board says what it said before
            (self._state, self._stage, self._stages, self._error, self._stop_flag,
             self._started_at) = previous  # fmt: skip
            self._idle.set()
        for stage in stages:
            stage.finish()
        raise WorkerBusyError(_CLOSING)

    def stop(self) -> Snapshot:
        """Picked up at the next boundary between items."""
        with self._lock:
            self._stop_flag = True
            return self._snapshot_locked()

    def reset(self) -> Snapshot:
        """Clears the board back to idle and returns the clean snapshot; raises while a job runs."""
        with self._lock:
            if not self._idle.is_set():
                raise RuntimeError(_RESET_BUSY)
            self.__init__(self._launch)
            return self._snapshot_locked()

    def snapshot(self) -> Snapshot:
        """The board's state now: job state, running stage, times, stage records and error."""
        with self._lock:
            return self._snapshot_locked()

    def is_running(self) -> bool:
        """Taken and not ended: also while it waits for its thread."""
        return not self._idle.is_set()

    def stage_record(self, name: str) -> StageRecord | None:
        """The record of this stage in the current job (NOT_RUN if not started yet); None when
        the board has no stage of that name."""
        with self._lock:
            return self._record(name)

    def join(self, timeout: float | None = None) -> None:
        """Waits for the job taken, not for the thread that runs it."""
        self._idle.wait(timeout)

    def _snapshot_locked(self) -> Snapshot:
        """The board's state as a snapshot; the caller holds the lock."""
        return Snapshot(
            state=self._state,
            stage=self._stage,
            started_at=self._started_at,
            ended_at=self._ended_at,
            stages=tuple(self._stages),
            error=self._error,
        )

    def _record(self, name: str) -> StageRecord | None:
        """The record of the stage with this name, or None; the caller holds the lock."""
        for r in self._stages:
            if r.name == name:
                return r
        return None

    def _update(self, name: str, **changes: Any) -> None:
        """Under the lock, held by the caller."""
        for i, r in enumerate(self._stages):
            if r.name == name:
                self._stages[i] = replace(r, **changes)
                return

    def _set_stage_state(self, name: str, state: State) -> None:
        """Sets one stage's state under the lock."""
        with self._lock:
            self._update(name, state=state)

    def _stop_requested(self) -> bool:
        """Whether a stop was asked for the running job."""
        with self._lock:
            return self._stop_flag

    def stop_requested(self) -> bool:
        """For a stage's `on_finish`: a run the user stopped starts nothing after it."""
        return self._stop_requested()

    def _apply_progress(self, name: str, event: Mapping[str, Any]) -> None:
        """Writes a stage's progress event on its record: current, total and tally."""
        with self._lock:
            self._update(
                name,
                current=event.get("current"),
                total=event.get("total"),
                tally=tally_of(event),
                last_event=event,
            )

    def _finish_stage(self, name: str, event: Mapping[str, Any]) -> None:
        """Closes a stage's record from its last event: error if aborted, else completed, with
        errors flagged."""
        # A stage that stopped itself is not "completed": current is set to total, so the
        # receipt would read done with nothing processed.
        if event.get("status") == "aborted":
            state = State.ERROR
        else:
            # The state only flags that errors exist: the page polls it often and pages the
            # unread files from the written receipt (`api/scan.py`).
            state = State.COMPLETED_WITH_ERRORS if event.get("errors_detail") else State.COMPLETED
        with self._lock:
            self._update(
                name,
                tally=tally_of(event),
                total=event.get("total"),
                current=event.get("total"),
                reason=event.get("reason"),
                state=state,
            )

    def _run_stage(self, stage: Stage) -> bool:
        """False when stopped. The generator is closed, then released, and only then is the
        terminal state published."""
        gen = stage.factory()
        done_event, stopped = None, False
        try:
            self._set_stage_state(stage.name, State.RUNNING)
            if self._stop_requested():
                stopped = True
            else:
                for event in gen:
                    if event.get("done"):
                        done_event = event
                        break
                    self._apply_progress(stage.name, event)
                    if self._stop_requested():
                        stopped = True
                        break
        finally:
            gen.close()
            stage.finish()
        if stopped:
            self._set_stage_state(stage.name, State.STOPPED)
            return False
        if done_event is not None:
            self._finish_stage(stage.name, done_event)
        else:
            self._set_stage_state(stage.name, State.COMPLETED)
        return True

    def _run(self, stages: list[Stage]) -> None:
        """Runs the stages in order until a stop, then sets the final state; a fall ends in error.
        Every stage's finish runs anyway."""
        try:
            for stage in stages:
                if self._stop_requested():
                    self._finish(State.STOPPED)
                    return
                with self._lock:
                    self._stage = stage.name
                if not self._run_stage(stage):
                    self._finish(State.STOPPED)
                    return
            self._finish_from_stages()
        except Exception as err:
            log.exception(RUN_FALLEN)
            with self._lock:
                rec = self._record(self._stage) if self._stage else None
                if rec is not None and rec.state == State.RUNNING:
                    self._update(rec.name, state=State.ERROR)
            self._finish(State.ERROR, error=str(err))
        finally:
            for stage in stages:
                stage.finish()
            self._idle.set()  # after `on_finish`: who joins finds its kick and its receipts done

    def _finish(self, state: State, error: str | None = None) -> None:
        """Ends the job in the given state, stamping the end time and keeping the error if any."""
        with self._lock:
            self._state = state
            self._stage = None
            self._ended_at = now_iso()
            if error is not None:
                self._error = error

    def _finish_from_stages(self) -> None:
        """Ends the job as completed, or completed with errors when any stage had errors."""
        with self._lock:
            worst = State.COMPLETED
            for rec in self._stages:
                if rec.state == State.COMPLETED_WITH_ERRORS:
                    worst = State.COMPLETED_WITH_ERRORS
            self._state = worst
            self._stage = None
            self._ended_at = now_iso()
