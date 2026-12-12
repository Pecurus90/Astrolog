"""One frame on every core (plan 26.57, ADR 0042): stages side by side on threads, row strips of a
local filter on threads, per-star work in processes on shared pixels. Same numbers as one core."""

import atexit
import logging
import math
import multiprocessing
import os
import sys
import threading
from collections import deque
from collections.abc import Callable, Generator, Iterable, Sequence
from concurrent.futures import Executor, Future, ProcessPoolExecutor, ThreadPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from functools import partial
from multiprocessing import shared_memory
from multiprocessing.process import BaseProcess
from typing import Any

import numba  # pyright: ignore[reportMissingTypeStubs] -- no stubs
import numpy as np

from .capacity import physical_cores

# numpy and ndimage free the GIL on whole frames: 2.1-3.6x on 4 threads (sonde 26.57, gil57).
CORES = physical_cores() or 1
MIN_STRIP_ROWS = 256  # [T] thinner strips spend more on margins and threads than they save
MIN_PARALLEL_VALUES = 1_000_000  # [T] fewer: one partition is quicker than the threads
STARS_A_CORE = 500  # [T] per-star windows: fewer a thread cost more in threads than they save
MEDIAN_SAMPLE = 100_000  # [T] values sorted to bracket the middle
MEDIAN_SAMPLE_SIGMAS = 6.0  # [T] the bracket misses once in ~1e9 frames, then np.median
# Linux shared-memory mount: its free space caps the arrays shared with worker processes.
SHM_DIR = "/dev/shm"  # noqa: S108 -- only its free space read. [D POSIX shm_open on Linux: a tmpfs mounted here]
log = logging.getLogger(__name__)
_lock = threading.Lock()
_writing = threading.Lock()
_pool: list[Executor] = []
_END = object()  # sentinel: the items to work ahead are over


def side_by_side(*calls: Callable[[], Any]) -> list[Any]:
    """Each call on its own thread, results in order; an exception raises here."""
    if len(calls) < 2:
        return [call() for call in calls]
    with ThreadPoolExecutor(len(calls)) as threads:
        return [f.result() for f in [threads.submit(call) for call in calls]]


def started(call: Callable[[], Any]) -> Callable[[], Any]:
    """`call` begun now on its own thread; the function returned waits for its result, and
    raises its exception."""
    done: Future[Any] = Future()

    def run() -> None:
        try:
            done.set_result(call())
        except BaseException as error:  # noqa: BLE001 -- handed to whoever waits
            done.set_exception(error)

    threading.Thread(target=run, daemon=True).start()
    return done.result


def each(fn: Callable[[Any], Any], items: Sequence[Any]) -> list[Any]:
    """`fn` on every item, CORES threads at most, results in order."""
    if len(items) < 2:
        return [fn(item) for item in items]
    with ThreadPoolExecutor(min(CORES, len(items))) as threads:
        return list(threads.map(fn, items))


def ahead(
    fn: Callable[[Any], Any], items: Iterable[Any], width: int, stop: threading.Event | None
) -> Generator[tuple[Any, Any]]:
    """(item, fn(item)) in the items' order, `width` worked at once on threads; a stop starts
    none more, those begun still come."""
    queue = iter(items)
    with ThreadPoolExecutor(max(1, width)) as threads:
        flying: deque[tuple[Any, Future[Any]]] = deque()
        while True:
            while len(flying) < max(1, width) and not (stop is not None and stop.is_set()):
                item = next(queue, _END)
                if item is _END:
                    break
                flying.append((item, threads.submit(fn, item)))
            if not flying:
                return
            item, done = flying.popleft()
            yield item, done.result()


def by_strips(fn: Callable[[np.ndarray], np.ndarray], image: np.ndarray, margin: int) -> np.ndarray:
    """`fn` on row strips, each with `margin` rows more a side, cut back and joined. Exact for a
    filter reaching under `margin` rows that keeps the shape."""
    rows = image.shape[0]
    count = max(1, min(CORES, rows // max(MIN_STRIP_ROWS, 2 * margin)))
    if count == 1:
        return fn(image)
    edges = np.linspace(0, rows, count + 1).astype(int)

    def strip(k: int) -> np.ndarray:
        lo, hi = int(edges[k]), int(edges[k + 1])
        top = max(0, lo - margin)
        return fn(image[top : min(rows, hi + margin)])[lo - top : hi - top]

    return np.concatenate(side_by_side(*(lambda k=k: strip(k) for k in range(count))))


def compiled(fn: Callable[..., Any]) -> Callable[..., Any]:
    """`fn` compiled to machine code, serial and off the GIL: our threads spread it (in_parts,
    by_strips), no numba threading layer (Mac has no OpenMP). Cached on disk after the first."""
    return numba.njit(cache=True, nogil=True, error_model="numpy")(fn)  # x / 0: inf, as numpy


def inlined(fn: Callable[..., Any]) -> Callable[..., Any]:
    """A helper of compiled code, copied into each caller: a call per pixel costs its body."""
    return numba.njit(cache=True, nogil=True, error_model="numpy", inline="always")(fn)


@inlined
def minimum(a: float, b: float) -> float:
    """np.minimum of two values: a NaN either side wins."""
    return a if a < b or a != a else b


@inlined
def maximum(a: float, b: float) -> float:
    """np.maximum of two values."""
    return a if a > b or a != a else b


@inlined
def median_in_place(values: np.ndarray) -> float:
    """np.median of a float32 array, reordered in place: the middle pair added and halved in
    float32, as np.mean of two; empty or a NaN, NaN."""
    n = len(values)
    if n == 0 or np.isnan(values).any():
        return np.nan
    _select(values, n // 2)
    if n % 2:
        return values[n // 2]
    return (values[: n // 2].max() + values[n // 2]) * np.float32(0.5)


@inlined
def _select(a: np.ndarray, k: int) -> None:
    """Quickselect (Hoare 1961): a[k] the k-th smallest, none above it before, none under after."""
    low, high = 0, len(a) - 1
    while low < high:
        pivot = a[(low + high) // 2]
        i, j = low, high
        while i <= j:
            while a[i] < pivot:
                i += 1
            while a[j] > pivot:
                j -= 1
            if i <= j:
                a[i], a[j] = a[j], a[i]
                i += 1
                j -= 1
        if k <= j:
            high = j
        elif k >= i:
            low = i
        else:
            return


def in_parts(
    fn: Callable[[int, int], Any], size: int, least: int = MIN_PARALLEL_VALUES
) -> list[Any]:
    """`fn(start, stop)` on CORES slices of range(size), `least` long at least, side by side,
    results in order."""
    count = max(1, min(CORES, size // least))
    edges = np.linspace(0, size, count + 1).astype(int)
    return side_by_side(*(partial(fn, int(edges[k]), int(edges[k + 1])) for k in range(count)))


def median(values: np.ndarray) -> float:
    """float(np.median(values)), the same value: a sample brackets the middle, the cores count
    under it and gather between, a small partition ends it; NaN or a miss, np.median's own."""
    flat = values.ravel()
    if flat.size < MIN_PARALLEL_VALUES:
        return float(np.median(flat))
    low, high = middle(flat)
    return low if flat.size % 2 else float(np.mean(np.array([low, high], dtype=flat.dtype)))


def middle(values: np.ndarray) -> tuple[float, float]:
    """The two values at the middle ranks (n - 1) // 2 and n // 2, the same for odd n; NaN,
    np.median's."""
    flat = values.ravel()
    n = flat.size
    if n < MIN_PARALLEL_VALUES:
        return _middle_sorted(flat)
    sample = np.sort(flat[:: max(1, n // MEDIAN_SAMPLE)])
    ranks = ((n - 1) // 2, n // 2)
    spread = MEDIAN_SAMPLE_SIGMAS * np.sqrt(sample.size) / 2 + 1  # binomial sd at the middle
    at = [ranks[0] / n * sample.size - spread, ranks[1] / n * sample.size + spread]
    lo, hi = (sample[int(np.clip(a, 0, sample.size - 1))] for a in at)
    parts = np.array_split(flat, CORES)
    tallies = side_by_side(*(lambda p=p: _bracketed(p, lo, hi) for p in parts))
    under = sum(t[0] for t in tallies)
    inside = np.concatenate([t[1] for t in tallies])
    over = sum(t[2] for t in tallies)
    first, last = ranks[0] - under, ranks[1] - under
    if under + inside.size + over != n or first < 0 or last >= inside.size:
        return _middle_sorted(flat)
    pair = np.partition(inside, (first, last))
    return float(pair[first]), float(pair[last])


def _middle_sorted(flat: np.ndarray) -> tuple[float, float]:
    """One partition, as np.median: a NaN sorts last and makes both NaN."""
    n = flat.size
    if n == 0:
        return math.nan, math.nan
    ranks = ((n - 1) // 2, n // 2)
    part = np.partition(flat, (*ranks, n - 1))
    if part.dtype.kind in "fc" and np.isnan(part[-1]):
        return math.nan, math.nan
    return float(part[ranks[0]]), float(part[ranks[1]])


def _bracketed(part: np.ndarray, lo: float, hi: float) -> tuple[int, np.ndarray, int]:
    """Count of values under lo, the values within [lo, hi], count over hi."""
    return (
        int(np.count_nonzero(part < lo)),
        part[(part >= lo) & (part <= hi)],
        int(np.count_nonzero(part > hi)),
    )


def processes() -> Executor:
    """The processes per-star work goes to, one per physical core, started once (spawn: the
    same on Windows, Mac and Linux)."""
    with _lock:
        if not _pool:
            context = multiprocessing.get_context("spawn")
            pool = ProcessPoolExecutor(CORES, mp_context=context, initializer=_die_with_parent)
            _pool.append(pool)
            atexit.register(_pool[0].shutdown, cancel_futures=True)
        return _pool[0]


def shared_work(image: np.ndarray, work: Callable[[Executor, Any], Any], what: str) -> Any | None:
    """`work(pool, ref)`, `ref` naming `image` in shared memory for the processes; None, logged as
    `what`, when the memory does not fit or a worker died (then a fresh pool next frame)."""
    pool = processes()
    try:
        with Shared(np.ascontiguousarray(image)) as shared:
            return work(pool, shared.ref)
    except BrokenProcessPool:
        log.warning("%s on one core: a worker process died, a new pool next frame", what)
        forget(pool)
    except OSError as error:  # Docker: shm_size in the compose file
        log.warning("%s on one core: %s", what, error)
    return None


def in_process(fn: Callable[[np.ndarray], Any], image: np.ndarray) -> Any:
    """`fn(image)` in one of the processes, off this one's GIL; here when they cannot."""
    done = shared_work(image, lambda pool, ref: (pool.submit(attached, ref, fn).result(),),
                       "a plane's work")  # fmt: skip
    return fn(image) if done is None else done[0]


def forget(broken: Executor) -> None:
    """Drop `broken`, a worker of it dead: the next processes() starts a new one. A newer pool,
    started meanwhile by another plane, stays."""
    with _lock:
        if _pool and _pool[0] is broken:
            _pool.clear()
    broken.shutdown(wait=False, cancel_futures=True)


def _die_with_parent() -> None:
    """In a worker: a watcher thread ends it when the app dies, even killed (no atexit then)."""
    parent = multiprocessing.parent_process()
    if parent is not None:
        threading.Thread(target=_exit_after, args=(parent,), daemon=True).start()


def _exit_after(parent: BaseProcess) -> None:
    """Waits for the parent process to end, then ends this worker at once."""
    parent.join()
    os._exit(1)


class Shared:
    """An array in shared memory, for processes to read without a copy; closed on exit. OSError
    when it does not fit: a full tmpfs kills the writer with SIGBUS, no exception."""

    def __init__(self, image: np.ndarray) -> None:
        """Copies the image into new shared memory; keeps its name, shape and dtype as `ref`.
        OSError when the room left is too small."""
        with _writing:  # colour's three planes at once: each check sees the others' pages
            room = _shared_room()
            if room is not None and room < image.nbytes:
                raise OSError(f"shared memory: {room} bytes free, {image.nbytes} needed")
            self._memory = shared_memory.SharedMemory(create=True, size=max(1, image.nbytes))
            np.ndarray(image.shape, image.dtype, self._memory.buf)[...] = image
        self.ref = (self._memory.name, image.shape, image.dtype.str)

    def __enter__(self) -> "Shared":
        """Returns this Shared itself, so the with block can pass its `ref` to the workers."""
        return self

    def __exit__(self, *_: object) -> None:
        """Closes and frees the shared memory block."""
        self._memory.close()
        self._memory.unlink()


def _shared_room() -> int | None:
    """Bytes free in /dev/shm (Linux; Docker's is 64 MB); None elsewhere, the pagefile backs it."""
    if sys.platform != "linux" or not os.path.isdir(SHM_DIR):
        return None
    disk = os.statvfs(SHM_DIR)
    return disk.f_bavail * disk.f_frsize


def attached(ref: tuple[str, Sequence[int], str], fn: Callable[[np.ndarray], Any]) -> Any:
    """`fn` on the shared array `ref` names, in a worker; detached after."""
    name, shape, dtype = ref
    memory = shared_memory.SharedMemory(name=name)
    try:
        return fn(np.ndarray(tuple(shape), np.dtype(dtype), memory.buf))
    finally:
        memory.close()
