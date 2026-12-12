"""Shots of a root solved by ASTAP: one solution per shot, from one present file and its card.
Calibrations never launched: no stars, the run only fails."""

import json
import platform
import shutil
import sqlite3
import tempfile
import threading
import time
from collections import Counter
from collections.abc import Iterator
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass, field, replace
from enum import StrEnum
from pathlib import Path

from .. import astap, units
from ..db.transaction import transaction
from ..frame_type import FrameType
from . import capacity, timeouts
from .footprint import footprint
from .scan import busy
from .shots import first_per_shot, is_fz
from .walk import long_path

# The whole pass would fail the same way: stop at the first.
STOPS = (astap.Reason.ASTAP_MISSING, astap.Reason.NO_STAR_DATABASE)
# The outcome a shot's solve writes, per reason the solver failed.
OUTCOMES = {
    astap.Reason.NO_STARS: "no_stars",
    astap.Reason.NO_SOLUTION: "no_solution",
    astap.Reason.TIMEOUT: "timeout",
    astap.Reason.INTERNAL_ERROR: "crashed",  # no .ini, or half written
    astap.Reason.UNREADABLE: "unreadable",
    astap.Reason.FZ_UNSUPPORTED: "fz_unsupported",
}
SETTLED = ("solved", "no_solution", "no_stars")  # final outcomes: the shot is not tried again
# tried at next pass once more, then wait for another ASTAP or catalogue [P ADR 0036, D5]
WAITING = ("timeout", "crashed", "unreadable")
PASSES = 2  # Tries a timed-out or crashed file gets before it waits. [P ADR 0036, D5]
# solved scale against the card's, either way round [C ASTAP manual, "preferably 5% accuracy"]
SCALE_TOLERANCE = 0.05
CD_COLUMNS = ("cd1_1", "cd1_2", "cd2_1", "cd2_2")  # WCS CD matrix of a solution, deg per px.

PENDING = (  # plain file before its fpack copy: ASTAP before astap.FZ_SINCE reads no .fz
    "SELECT f.id AS file_id, f.frame_id, f.rel_path, c.frame_type, c.width, c.height,"  # noqa: S608 - ours
    " c.pixel_um, c.focal_mm, c.pointing_ra_deg, c.pointing_dec_deg, c.object_name, c.camera,"
    " c.bin_x, c.bin_y, c.optics,"
    " h.header ->> '$.ROWORDER' AS row_order"
    " FROM pipeline_files AS f JOIN pipeline_cards AS c ON c.file_id = f.id"
    " JOIN pipeline_headers AS h ON h.file_id = f.id"
    " JOIN pipeline_frames AS fr ON fr.id = f.frame_id"
    " WHERE f.root_id = :root AND f.state = 'present' AND f.skip_reason IS NULL"
    # typeless too: a light written wrong finds its sky, a calibration fails fast
    f" AND c.frame_type IN ('{FrameType.LIGHT}', '{FrameType.UNKNOWN}')"
    # settled: the shot is done; waiting: only the file tried waits, its copies go
    " AND NOT EXISTS (SELECT 1 FROM pipeline_solutions AS s WHERE s.frame_id = f.frame_id AND ("
    "   s.outcome IN ('solved', 'no_solution', 'no_stars')"
    "   OR (s.file_id = f.id AND s.astap_version IS coalesce(:version, s.astap_version) AND ("
    "     s.outcome = 'fz_unsupported' OR (s.outcome IN ('timeout', 'crashed', 'unreadable')"
    "       AND s.attempts >= :passes AND s.installed IS :installed)))))"
    # shots with their own hint and field first: solved, they lend them to their sisters; per
    # shot, not per file, or a hinted .fz copy would pass its plain one; then the card's file
    " ORDER BY min(c.pointing_ra_deg IS NULL OR c.focal_mm IS NULL OR c.pixel_um IS NULL)"
    " OVER (PARTITION BY f.frame_id), f.frame_id, lower(f.rel_path) LIKE '%.fz',"
    " f.id IS NOT fr.card_file_id, f.rel_path"
)

# Measured centre of a solved shot of the same OBJECT, never of a session (spina-solve.md); a frame
# answered calibration lends nothing (the archive's `frame_sky`).
SISTER_POINTING = (
    "SELECT s.ra_deg, s.dec_deg FROM pipeline_solutions AS s"
    " JOIN pipeline_cards AS c ON c.file_id = s.file_id"
    " WHERE s.outcome = 'solved' AND c.object_name = :object_name"
    " AND NOT EXISTS (SELECT 1 FROM frames AS a WHERE a.id = s.frame_id AND a.asks_type = 1)"
    " ORDER BY s.frame_id LIMIT 1"
)
# Measured scale of a solved shot of the same setup: same camera, binning and optics.
SISTER_SCALE = (
    "SELECT s.scale_arcsec_px FROM pipeline_solutions AS s"
    " JOIN pipeline_cards AS c ON c.file_id = s.file_id"
    " WHERE s.outcome = 'solved' AND c.camera = :camera AND c.bin_x IS :bin_x"
    " AND c.bin_y IS :bin_y AND c.optics IS :optics ORDER BY s.frame_id LIMIT 1"
)

# Writes a shot's solve attempt and its WCS, counting attempts; a settled row stays
UPSERT = (
    "INSERT INTO pipeline_solutions (frame_id, outcome, step, file_id, astap_version, catalogue,"
    " installed, duration_s, launch_s, machine, hint_from, field_from, ra_deg, dec_deg,"
    " scale_arcsec_px, expected_scale_arcsec_px, scale_disagrees, measured_focal_mm,"
    " astap_warning, rotation_deg, mirrored, skew_deg, width_deg, height_deg, corners,"
    " cd1_1, cd1_2, cd2_1, cd2_2, crpix1, crpix2, tried_at)"
    " VALUES (:frame_id, :outcome, :step, :file_id, :astap_version, :catalogue, :installed,"
    " :duration_s, :launch_s, :machine, :hint_from, :field_from, :ra_deg, :dec_deg,"
    " :scale_arcsec_px, :expected_scale_arcsec_px, :scale_disagrees, :measured_focal_mm,"
    " :astap_warning, :rotation_deg, :mirrored, :skew_deg,"
    " :width_deg, :height_deg, :corners, :cd1_1, :cd1_2, :cd2_1, :cd2_2, :crpix1, :crpix2,"
    " :tried_at)"
    " ON CONFLICT (frame_id) DO UPDATE SET attempts = attempts + 1, outcome = excluded.outcome,"
    " step = excluded.step, file_id = excluded.file_id, astap_version = excluded.astap_version,"
    " catalogue = excluded.catalogue, installed = excluded.installed,"
    " duration_s = excluded.duration_s, launch_s = excluded.launch_s,"
    " machine = excluded.machine, hint_from = excluded.hint_from,"
    " field_from = excluded.field_from, ra_deg = excluded.ra_deg, dec_deg = excluded.dec_deg,"
    " scale_arcsec_px = excluded.scale_arcsec_px,"
    " expected_scale_arcsec_px = excluded.expected_scale_arcsec_px,"
    " scale_disagrees = excluded.scale_disagrees, measured_focal_mm = excluded.measured_focal_mm,"
    " astap_warning = excluded.astap_warning, rotation_deg = excluded.rotation_deg,"
    " mirrored = excluded.mirrored, skew_deg = excluded.skew_deg, width_deg = excluded.width_deg,"
    " height_deg = excluded.height_deg, corners = excluded.corners, cd1_1 = excluded.cd1_1,"
    " cd1_2 = excluded.cd1_2, cd2_1 = excluded.cd2_1, cd2_2 = excluded.cd2_2,"
    " crpix1 = excluded.crpix1, crpix2 = excluded.crpix2, tried_at = excluded.tried_at"
    # settled by another pass meanwhile: stays
    " WHERE pipeline_solutions.outcome NOT IN ('solved', 'no_solution', 'no_stars')"
)


class Step(StrEnum):
    """Ladder climbed only on no solution. Blind last: N.I.N.A. failover (ImageSolver.cs), same
    parameters without pointing. z1 and fov0: measured."""

    FIRST = "first"
    FULL_RES = "full_res"  # -z 1: OSC frame failing at z0 solved
    ANY_FIELD = "any_field"  # -fov 0: header field x2 or x0.5 solved
    BLIND = "blind"  # pointing 60 degrees off solved only so


def _ladder(
    pointing: tuple[float, float] | None, field_deg: float | None, typeless: bool
) -> list[tuple[Step, astap.Search]]:
    """Same launch twice never: unknown field, `any_field` repeats `first`, skipped."""
    tries = [
        (Step.FIRST, astap.Search(field_deg, pointing)),
        (Step.FULL_RES, astap.Search(field_deg, pointing, downsample=1)),
        (Step.ANY_FIELD, astap.Search(None, pointing)),
    ]
    if pointing is not None:  # blind, with field; the free-field blind already ran as any_field
        tries.append((Step.BLIND, astap.Search(field_deg)))
    if typeless:  # one try (D6): mostly calibrations
        tries = tries[:1]
    seen: set[astap.Search] = set()
    ladder = []
    for step, search in tries:
        if search not in seen:
            seen.add(search)
            ladder.append((step, search))
    return ladder


@dataclass
class SolveResult:
    """What the solve stage did: frames solved, failures and waits by outcome, what stopped it."""

    solved: int = 0
    failed: Counter[str] = field(default_factory=Counter)  # settled outcome -> shots
    untried: Counter[str] = field(default_factory=Counter)  # waiting outcome -> shots
    stopped: astap.Reason | None = None


@dataclass(frozen=True)
class _Pass:
    """What this pass knows of ASTAP: same for every shot."""

    now: str
    release: tuple[int, int, int] | None
    installed: str  # catalogue codes, comma separated
    machine: str | None
    limits: dict[timeouts.Mode, float]  # time per launch by mode, learnt here (ADR 0039)

    @property
    def version(self) -> str | None:
        """ASTAP's release as dotted text with two-digit parts; None when unknown."""
        return None if self.release is None else "{}.{:02d}.{:02d}".format(*self.release)


@dataclass(frozen=True)
class _Hint:
    """Where the search starts, and where each half came from (ADR 0026): `card` or `sister`."""

    pointing: tuple[float, float] | None = None
    field_deg: float | None = None
    hint_from: str | None = None
    field_from: str | None = None


@dataclass(frozen=True)
class _Tried:
    """One solve attempt for a frame: ASTAP's answer, the step tried, durations and the hint."""

    found: astap.Solution
    step: Step | None  # None: never launched
    duration_s: float = 0.0
    hint: _Hint = _Hint()
    launch_s: float | None = None  # the last launch; None: never launched


def _hint(conn: sqlite3.Connection, card: sqlite3.Row) -> _Hint:
    """The card's own first; what it lacks, from a shot solved earlier in this pass or before."""
    pointing, hint_from = None, None
    if card["pointing_ra_deg"] is not None:  # both or neither (schema)
        pointing, hint_from = (card["pointing_ra_deg"], card["pointing_dec_deg"]), "card"
    elif card["object_name"] is not None:
        sister = conn.execute(SISTER_POINTING, {"object_name": card["object_name"]}).fetchone()
        if sister is not None:
            pointing, hint_from = (sister["ra_deg"], sister["dec_deg"]), "sister"
    scale = units.scale_arcsec_px(card["pixel_um"], card["focal_mm"])  # pixel_um has binning
    field_deg = units.field_deg(card["height"], scale)
    field_from = None if field_deg is None else "card"
    if field_deg is None and card["camera"] is not None:
        setup = {key: card[key] for key in ("camera", "bin_x", "bin_y", "optics")}
        sister = conn.execute(SISTER_SCALE, setup).fetchone()
        if sister is not None:
            field_deg = units.field_deg(card["height"], sister["scale_arcsec_px"])
            field_from = None if field_deg is None else "sister"
    return _Hint(pointing, field_deg, hint_from, field_from)


def solve_root(  # noqa: PLR0913
    conn: sqlite3.Connection,
    root_id: int,
    now: str,
    solver: astap.Solver,
    work: Path,
    *,
    workers: int | None = None,
    stop: threading.Event | None = None,
) -> SolveResult:
    """Shots without a settled row, or waiting ones whose turn came; no catalogue folder: ASTAP
    looks in its own. One pass per root (`scan.busy`), launches side by side (capacity.py)."""
    with busy(root_id):
        return _solve_root(conn, (root_id, now, work), solver, (workers, stop))


def _solve_root(
    conn: sqlite3.Connection,
    asked_for: tuple[int, str, Path],
    solver: astap.Solver,
    pace: tuple[int | None, threading.Event | None],
) -> SolveResult:
    """`solve_root` under the root's lock: the pass's ASTAP, catalogue, time limits and shots to
    solve, then launched side by side; stops early without ASTAP or a usable work folder."""
    root_id, now, work = asked_for
    result = SolveResult()
    if not solver.exe:
        result.stopped = astap.Reason.ASTAP_MISSING
        return result
    root = conn.execute("SELECT path FROM pipeline_roots WHERE id = ?", (root_id,)).fetchone()
    work.mkdir(parents=True, exist_ok=True)
    named = astap.code_page_path(str(work))  # every `-o` lives here
    if named is None:
        result.stopped = astap.Reason.PATH_UNSUPPORTED
        return result
    launcher = astap.Launcher() if solver.run is None else None  # its children die at a stop
    if launcher is not None:
        solver = replace(solver, run=launcher)
    machine = platform.node() or None  # '' when unknown: nothing learnt, nothing written
    limits = timeouts.limits(conn, machine, solver.timeout_s)
    this = _Pass(now, astap.version(solver), ",".join(_installed(solver)), machine, limits)
    asked = {"root": root_id, "passes": PASSES, "version": this.version,
             "installed": this.installed}  # fmt: skip
    rows = first_per_shot(conn.execute(PENDING, asked).fetchall())
    workers, stop = pace
    flock = _Flock(conn, (Path(root["path"]), Path(named)), solver, this)
    flock.fly(rows, workers or capacity.capacity(), stop or threading.Event(), launcher)
    return flock.result


def _borrows(card: sqlite3.Row) -> bool:
    """Lacks pointing or field, and a sister could lend it (same OBJECT, same camera)."""
    no_pointing = card["pointing_ra_deg"] is None and card["object_name"] is not None
    no_field = None in (card["focal_mm"], card["pixel_um"]) and card["camera"] is not None
    return no_pointing or no_field


@dataclass
class _Flock:
    """Launches side by side; the caller's thread alone reads hints and writes (one writer)."""

    conn: sqlite3.Connection
    where: tuple[Path, Path]  # the root, the launch folder
    solver: astap.Solver
    this: _Pass
    result: SolveResult = field(default_factory=SolveResult)
    landed: int = 0
    held: sqlite3.Row | None = None  # waits for the launches in flight: it needs a sister

    def fly(
        self,
        rows: list[sqlite3.Row],
        workers: int,
        stop: threading.Event,
        launcher: astap.Launcher | None,
    ) -> None:
        """Solves the rows on parallel workers, landing each as it ends; a stop kills ASTAP."""
        queue = iter(rows)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            flying: dict[Future[_Tried], sqlite3.Row] = {}
            try:
                self._fill(pool, flying, queue, workers, stop)
                while flying:
                    landed, _ = wait(flying, timeout=0.2, return_when=FIRST_COMPLETED)
                    if stop.is_set() and launcher is not None:
                        launcher.kill()
                    for future in landed:
                        row = flying.pop(future)
                        if not stop.is_set():  # a killed launch is no outcome
                            self._land(row, future.result())
                    self._fill(pool, flying, queue, workers, stop)
            except BaseException:
                if launcher is not None:  # the pool waits for its launches: none left alive
                    launcher.kill()
                raise

    def _fill(
        self,
        pool: ThreadPoolExecutor,
        flying: dict[Future[_Tried], sqlite3.Row],
        queue: Iterator[sqlite3.Row],
        workers: int,
        stop: threading.Event,
    ) -> None:
        """Launches queued rows until every worker is busy, the first alone; a row needing a sister
        waits."""
        while not stop.is_set() and self.result.stopped is None:
            # the first alone: a missing catalogue fails every launch, it stops the pass at one
            if len(flying) >= (workers if self.landed else 1):
                return
            row = self.held or next(queue, None)
            self.held = None
            if row is None:
                return
            if flying and _borrows(row):  # its sisters land first, then it reads them
                self.held = row
                return
            hint = _hint(self.conn, row)  # read now: a sister solved a moment ago counts
            root, named = self.where
            shot = (row, hint)
            path = Path(root, row["rel_path"])
            flying[pool.submit(_try, path, shot, self.solver, (named, self.this))] = row

    def _land(self, row: sqlite3.Row, tried: _Tried) -> None:
        """Writes one finished solve and counts it; a stopping reason stops the pass instead."""
        self.landed += 1
        if tried.found.reason in STOPS:
            self.result.stopped = tried.found.reason
            return
        outcome = _write(self.conn, row, tried, self.this)
        if outcome is None:
            return
        if outcome == "solved":
            self.result.solved += 1
        elif outcome in SETTLED:
            self.result.failed[outcome] += 1
        else:
            self.result.untried[outcome] += 1


def _installed(solver: astap.Solver) -> tuple[str, ...]:
    """Where ASTAP reads its catalogue: folder said, else beside it (Windows; Mac not)."""
    folder = astap.catalogue_folder(solver)
    return () if folder is None else astap.catalogues_in(folder)


def _try(
    path: Path, shot: tuple[sqlite3.Row, _Hint], solver: astap.Solver, where: tuple[Path, _Pass]
) -> _Tried:
    """One shot's solve up the ladder from its hint, with time taken; a .fz the ASTAP cannot
    read is not launched."""
    work, this = where
    card, hint = shot
    # unread version: try
    if is_fz(path.name) and this.release is not None and this.release < astap.FZ_SINCE:
        return _Tried(astap.Solution(ok=False, reason=astap.Reason.FZ_UNSUPPORTED), None)
    start = time.monotonic()
    ladder = _ladder(hint.pointing, hint.field_deg, typeless=card["frame_type"] == "unknown")
    found, step, launch_s = _climb(path, ladder, solver, (work, this.limits))
    return _Tried(found, step, time.monotonic() - start, hint, launch_s)


def _climb(
    path: Path,
    ladder: list[tuple[Step, astap.Search]],
    solver: astap.Solver,
    where: tuple[Path, dict[timeouts.Mode, float]],
) -> tuple[astap.Solution, Step | None, float | None]:
    """Up the ladder while no solution; other ends stop it. Timeout after no solution: no
    solution. Fresh base per launch: crash writes no .ini, old one read as solved."""
    work, limits = where
    with tempfile.TemporaryDirectory(dir=work) as fresh:
        given = _readable_name(long_path(path), Path(fresh))
        if given is None:
            return astap.Solution(ok=False, reason=astap.Reason.UNREADABLE), None, None
        ended = (astap.Solution(ok=False, reason=astap.Reason.NO_SOLUTION), Step.FIRST, None)
        for number, (step, search) in enumerate(ladder):
            mode = timeouts.Mode.BLIND if search.pointing is None else timeouts.Mode.HINTED
            timed = replace(solver, timeout_s=limits[mode])
            start = time.perf_counter()  # monotonic ticks 15 ms on Windows
            found = _launch(given, Path(fresh) / f"solve{number}", timed, search)
            # cut, not measured: as a failed blind it would cap the limit at itself (ADR 0039)
            cut = found.reason == astap.Reason.TIMEOUT
            took = None if cut else time.perf_counter() - start
            if number and cut:  # ASTAP already said no
                return ended[0], step, took
            ended = (found, step, took)
            if found.reason != astap.Reason.NO_SOLUTION:
                break
        return ended


def _launch(given: str, base: Path, solver: astap.Solver, search: astap.Search) -> astap.Solution:
    """Base without a dot: ASTAP cuts the name at it. No .ini or half written: crash."""
    found = astap.solve(given, base, solver, search)
    written = astap.read_ini(base.with_suffix(".ini"))
    # read as no solution; timeout keeps its own reason
    if found.reason == astap.Reason.NO_SOLUTION and (not written or astap.half_written(written)):
        return astap.Solution(ok=False, reason=astap.Reason.INTERNAL_ERROR)
    return found


def _readable_name(path: str, fresh: Path) -> str | None:
    """Name ASTAP can read: as is, 8.3, else copy in launch folder (N.I.N.A. solves a copy too).
    Never a hard link: shares read-only flag, cleanup clears it on user's file."""
    fz = is_fz(path)
    named = astap.code_page_path(path)
    # 8.3 of a .fz ends .FZ; ASTAP wants .fits.fz (hnsky.org)
    if named is not None and not (fz and named != path):
        return named
    stand_in = fresh / ("frame.fits.fz" if fz else f"frame{Path(path).suffix}")
    try:
        shutil.copyfile(path, stand_in)
    except OSError:
        return None
    return str(stand_in)


def _write(conn: sqlite3.Connection, row: sqlite3.Row, tried: _Tried, this: _Pass) -> str | None:
    """Outcome written; None: another pass settled it meanwhile."""
    found = tried.found
    outcome = "solved" if found.ok else OUTCOMES[found.reason]  # type: ignore[index]
    values = {
        "frame_id": row["frame_id"], "outcome": outcome, "step": tried.step,
        "file_id": row["file_id"], "astap_version": this.version, "catalogue": found.catalogue,
        "installed": this.installed, "duration_s": tried.duration_s, "launch_s": tried.launch_s,
        "machine": None if tried.launch_s is None else this.machine, "ra_deg": found.ra_deg,
        "dec_deg": found.dec_deg, "scale_arcsec_px": found.scale_arcsec_px,
        "rotation_deg": found.rotation_deg, "tried_at": this.now, "astap_warning": found.warning,
        "hint_from": tried.hint.hint_from, "field_from": tried.hint.field_from,
    } | _measured(found, row)  # fmt: skip
    values |= _scale_check(values["scale_arcsec_px"], row)  # type: ignore[arg-type]
    with transaction(conn):
        written = conn.execute(UPSERT, values).rowcount
    return outcome if written else None


def _scale_check(solved: float | None, row: sqlite3.Row) -> dict[str, object]:
    """The card's pixel and focal against the sky: far off is said, the solution stays (D8)."""
    expected = units.scale_arcsec_px(row["pixel_um"], row["focal_mm"])
    # ADR 0016: the card's pixel has the binning, as the solved scale does
    measured = units.focal_from_scale(row["pixel_um"], solved)
    focal: dict[str, object] = {"measured_focal_mm": measured}
    if solved is None or expected is None:
        return {"expected_scale_arcsec_px": None, "scale_disagrees": None} | focal
    low, high = sorted((solved, expected))
    return {
        "expected_scale_arcsec_px": expected,
        "scale_disagrees": int(high > low * (1 + SCALE_TOLERANCE)),
    } | focal


def forget(conn: sqlite3.Connection, frame_id: int) -> bool:
    """On request (header fixed, new catalogue): the shot is solved again at the next pass.
    False: nothing to forget. Its measures on the sky go too: they wait for the new one."""
    with transaction(conn):
        conn.execute("DELETE FROM pipeline_sky WHERE frame_id = ?", (frame_id,))
        gone = conn.execute("DELETE FROM pipeline_solutions WHERE frame_id = ?", (frame_id,))
    return gone.rowcount > 0


def _measured(found: astap.Solution, row: sqlite3.Row) -> dict[str, object]:
    """Footprint of a solution: the sky's rectangle, written once, never redone by a reader."""
    keys = ("mirrored", "skew_deg", "width_deg", "height_deg", "corners", *CD_COLUMNS,
            "crpix1", "crpix2")  # fmt: skip
    if not (found.ok and found.cd and found.crpix):
        return {key: None for key in keys}
    cd: dict[str, object] = dict(zip(CD_COLUMNS, found.cd, strict=True))
    cd |= {"crpix1": found.crpix[0], "crpix2": found.crpix[1]}
    sky = footprint(
        found.cd,
        found.crpix,
        (found.ra_deg, found.dec_deg),  # type: ignore[arg-type]
        (row["width"], row["height"]),
        # read as ASTAP reads it (for Bayer): pos('BOT', roworder), case counts
        bottom_up="BOT" in str(row["row_order"] or ""),
    )
    return {
        "scale_arcsec_px": sky.scale_arcsec_px,
        "mirrored": int(sky.mirrored),
        "skew_deg": sky.skew_deg,
        "width_deg": sky.width_deg,
        "height_deg": sky.height_deg,
        "corners": None if sky.corners is None else json.dumps(sky.corners),
    } | cd
