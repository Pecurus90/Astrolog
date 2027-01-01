"""The pipeline's own thread, apart from the pipeline: the app starts without the measuring stack
(scipy, numba), loaded by the thread on its first round."""

import logging
import sqlite3
import threading
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

from .. import frame_previews
from ..clock import now_iso
from ..db.connect import connect
from ..db.transaction import transaction
from . import night_measures
from .scan import ScanResult, Watch, scan_root

log = logging.getLogger(__name__)

type Exe = Callable[[sqlite3.Connection], str | None]
type Follow = Callable[[sqlite3.Connection], object]
# the stages the round's skies send back, on this thread under its stop (ADR 0030)
type After = Callable[[sqlite3.Connection, threading.Event], object]


type Job = Callable[[], None]

# module level: mutmut changes the case of text in functions, and a log line is read by nobody

JOB_FALLEN = "pipeline: un lavoro chiesto e' caduto"  # Log line: a queued job raised.
AFTER_FALLEN = "pipeline nuova: stadi dopo il cielo non rifatti"  # Log: post-sky stages raised.


class Behind:
    """The only thread that works: the user's jobs first (a reading, the stages after an answer),
    then the folders' round; kicked folders wait their turn, a stop kills ASTAP, a kick goes on."""

    # `follow`: what the app derives from sites, given by the app, run after the sites' sky
    def __init__(
        self,
        db_path: str | Path,
        work: Path,
        exe: Exe,
        follow: Follow | None = None,
        after: After | None = None,
    ) -> None:
        """Keeps the database, work folder and ASTAP; starts with no thread, no queued roots, no
        jobs."""
        self._db_path, self._work, self._exe, self._follow = db_path, work, exe, follow
        self._after = after
        self._round: str | None = None  # the instant of the round solving now, its `tried_at`
        self._lock = threading.Lock()
        self._pending: list[int] = []  # root ids
        self._sky = False  # the site's sky asked again
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._jobs: list[Job] = []
        self._closed = False
        self._scanning: set[int] = set()  # roots a user's scan reads now

    def submit(self, job: Job) -> bool:
        """A user's job, on this thread before the queue: the round in course yields (its ASTAP
        killed, its roots back in the queue). False once closed: the job never runs."""
        with self._lock:
            if self._closed:
                return False
            self._jobs.append(job)
            if not self._stop.is_set():  # the round yields on its own event; a Stop after holds
                self._stop.set()
                self._stop = threading.Event()
            self._start()
        return True

    def close(self) -> None:
        """The app closes: no job is taken any more, the round stops. A job taken still runs, and
        a board stopped first ends it at once with its `on_finish`."""
        with self._lock:
            self._closed = True
            self._stop.set()

    def scan_now(self, root_id: int, watch: Watch, receipt: int | None = None) -> ScanResult:
        """The user's scan in the caller's thread, the reading door's while a job of this thread
        waits on it: no round runs meanwhile."""
        with self._lock:
            self._scanning.add(root_id)
        conn = connect(self._db_path, check_same_thread=False)
        try:
            return scan_root(conn, root_id, now_iso(), watch=watch, receipt=receipt)
        finally:
            conn.close()
            with self._lock:
                self._scanning.discard(root_id)

    def scanning(self, root_id: int) -> bool:
        """A user's scan holds the root: a second one is refused. Solving does not count."""
        with self._lock:
            return root_id in self._scanning

    def kick(self, root_ids: Iterable[int]) -> None:
        """Queues root folders for a round and starts the thread; a stopped round makes way for
        them."""
        with self._lock:
            if self._closed:
                return
            self._pending += [r for r in root_ids if r not in self._pending]
            if self._stop.is_set():  # a new go: the round being stopped ends, then the queue runs
                self._stop = threading.Event()
            self._start()

    def refresh_sky(self) -> None:
        """Sites, an answer on coordinates or a backup changed where frames go: the sites' sky is
        written again here, the door the app already has (ADR 0030). Not a scan: a stop holds."""
        with self._lock:
            self._sky = True
            self._start()

    def refresh_previews(self) -> bool:
        """A gesture moved a group's reference (Elimina, an answer): the "same for all" pictures
        written again as a job (ADR 0051). False once closed. A Stop before does not hold it."""
        with self._lock:
            if self._stop.is_set() and not self._closed:  # as `kick`: a new gesture, a new event
                self._stop = threading.Event()
        return self.submit(self._same_job)

    def _same_job(self) -> None:
        """Draws the "same for all" previews again and deletes the files of frames gone."""
        with self._lock:
            stop = self._stop  # the app's close stops it
        conn = connect(self._db_path, check_same_thread=False)
        try:
            _same_for_all(conn, stop)
            _swept(conn)
        finally:
            conn.close()

    def _start(self) -> None:
        """Under the lock."""
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._loop, name="astrolog-pipeline", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Does not wait: a request asks it, the app's close then joins."""
        with self._lock:
            self._stop.set()

    def join(self, timeout: float | None = None) -> None:
        """Waits for the working thread to end, if one runs, up to the timeout."""
        with self._lock:
            thread = self._thread
        if thread is not None:
            thread.join(timeout)

    def _loop(self) -> None:
        """The thread's body: queued jobs first, then the kicked roots, then a sky asked again.
        Ends, clearing the thread, when nothing is left."""
        try:
            while True:
                with self._lock:  # stopped or empty, gone in one step: a kick never finds it dying
                    jobs, self._jobs = self._jobs, []
                    stop = self._stop
                    roots = [] if stop.is_set() or jobs else self._pending
                    self._pending = self._pending if stop.is_set() or jobs else []
                    sky, self._sky = (False, self._sky) if jobs else (self._sky, False)
                    if not jobs and not roots and not sky:
                        self._thread = None
                        return
                if jobs:
                    self._serve(jobs)
                    continue
                try:  # a round that falls goes alone: a user's job waiting is served next
                    if roots:
                        self._run(roots, stop)  # the sky at its end
                    else:
                        self._rebuild_sky()
                except Exception:
                    log.exception("pipeline: il giro e' caduto")
        finally:
            with self._lock:
                if self._thread is threading.current_thread():
                    self._thread = None

    def _serve(self, jobs: list[Job]) -> None:
        """A job ends its own run (`Board._run`): one fallen does not hold the next."""
        for job in jobs:
            try:
                job()
            except Exception:
                log.exception(JOB_FALLEN)

    def _run(self, roots: list[int], stop: threading.Event) -> None:
        """One round over the kicked roots: measures them, then the stages after the sky.
        Roots a user's job interrupted go back to the queue."""
        from . import run  # the measuring stack: here, not at the app's start

        done = 0
        conn = connect(self._db_path, check_same_thread=False)
        now = now_iso()
        try:
            with self._lock:
                self._round = now
            for event in run.run_roots(conn, roots, now, self._exe(conn), (self._work, stop)):
                done = event.get("current", done)
            known = run.without_brightness(conn)
            self._followed(conn)  # a sky asked with the folders was taken by this round
            self._after_the_sky(conn, stop)
            self._queue_brightness(run.without_brightness(conn), known)
            _end_of_round(conn, now)
            _same_for_all(conn, stop)
        finally:
            with self._lock:
                self._round = None
            conn.close()
            with self._lock:  # yielded to a user's job: what it did not reach waits its turn
                if self._jobs:
                    left = [r for r in roots[max(0, done - 1) :] if r not in self._pending]
                    self._pending = left + self._pending

    def _rebuild_sky(self) -> None:
        """Measures the sites' sky again on its own connection, then what follows the sites."""
        from . import run  # the measuring stack: here, not at the app's start

        conn = connect(self._db_path, check_same_thread=False)
        try:
            now = now_iso()
            run.sky_of_sites(conn, now)
            if self._followed(conn):  # skies written again for another place: what reads them too
                night_measures.rebuild(conn)
                _end_of_round(conn, now)
                self._queue_brightness(run.without_brightness(conn))
        finally:
            conn.close()

    def _queue_brightness(self, waiting: Sequence[int], known: Sequence[int] = ()) -> None:
        """Folders whose frames got another place: their brightness waits a round. A stop holds;
        those `known` from before would only come back."""
        with self._lock:
            self._pending += [r for r in waiting if r not in (*known, *self._pending)]

    def solving_since(self) -> str | None:
        """The round's instant while one runs: its solutions carry it as `tried_at`."""
        with self._lock:
            return self._round

    def _after_the_sky(self, conn: sqlite3.Connection, stop: threading.Event) -> None:
        """Runs the stages given to follow the sky, then rebuilds the night measures; a fall is
        logged."""
        if self._after is None or stop.is_set():
            return
        try:
            self._after(conn, stop)
            night_measures.rebuild(conn)  # its rig fields may give frames to a project
        except Exception:  # behind the scenes, as the sites' sky
            log.warning(AFTER_FALLEN, exc_info=True)

    def _followed(self, conn: sqlite3.Connection) -> bool:
        """Rewrites what the app derives from the sites, in one transaction; a fall is logged.
        Whether some frame's sky changed with it."""
        if self._follow is None:
            return False
        try:
            with transaction(conn):
                return bool(self._follow(conn))
        except Exception:  # behind the scenes, as the sites' sky
            log.warning("pipeline nuova: cio' che segue i siti non riscritto", exc_info=True)
            return False


# module level: mutmut changes the case of text in functions, and a log line is read by nobody

_BIASES_FALLEN = "bias delle grafie nuove non dati"  # Log: SQM biases not inherited.
_SUGGESTIONS_FALLEN = "regole fra frame non riscritte"  # Log: frame suggestions not rebuilt.
_JUDGMENTS_FALLEN = "giudizi di gruppo non riscritti"  # Log: group judgments not rebuilt.
_GUSTS_FALLEN = "raffiche dei setup non riscritte"  # Log: setup wind gusts not rebuilt.
_GUIDE_FALLEN = "guida dei setup non riscritta"  # Log: setup guiding limits not rebuilt.
_SELECTION_FALLEN = "selezione dei frame non riscritta"  # Log: frame selection not rewritten.


# Log text when the group-wide preview curves fail to refresh.
_SAME_FALLEN = "anteprime uguali per tutti non riscritte"


def _same_for_all(conn: sqlite3.Connection, stop: threading.Event) -> None:
    """After rewrite chose each group's reference (ADR 0051): the pictures on its curve."""
    from .preview_stage import refresh_same  # not at app start

    try:
        refresh_same(conn, stop=stop)
    except Exception:  # behind the scenes, as the sites' sky
        log.warning("pipeline nuova: %s", _SAME_FALLEN, exc_info=True)


def _swept(conn: sqlite3.Connection) -> None:
    """After a gesture that deletes (Elimina): the files of the frames gone (ADR 0051)."""
    folder = frame_previews.folder_here(conn)
    if folder is None:
        return
    try:
        frame_previews.sweep(conn, folder)
    except OSError:  # behind the scenes, as the "same" pictures
        log.warning("pipeline nuova: anteprime dei frame eliminati non tolte", exc_info=True)


def _end_of_round(conn: sqlite3.Connection, now: str) -> None:
    """On the setups and cameras the stages after the sky just wrote; each apart, one fallen does
    not stop the others."""
    from ..selection import rewrite as selection_rewrite
    from ..spine import guide_limit
    from . import (  # not at app start
        frame_judgments,
        frame_suggestions,
        setup_gusts,
        sqm_measure,
    )

    works: tuple[tuple[Callable[[], object], str], ...] = (
        (lambda: sqm_measure.inherit_biases(conn, now), _BIASES_FALLEN),
        (lambda: frame_suggestions.rebuild(conn), _SUGGESTIONS_FALLEN),
        (lambda: frame_judgments.rebuild(conn), _JUDGMENTS_FALLEN),
        (lambda: selection_rewrite.rewrite(conn), _SELECTION_FALLEN),
        (lambda: setup_gusts.rebuild(conn), _GUSTS_FALLEN),
        (lambda: guide_limit.rebuild(conn), _GUIDE_FALLEN),
    )
    for work, fallen in works:
        try:
            work()
        except Exception:  # behind the scenes, as the sites' sky
            log.warning("pipeline nuova: %s", fallen, exc_info=True)
