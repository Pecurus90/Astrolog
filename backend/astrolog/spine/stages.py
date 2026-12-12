"""Each frame's status in each stage, and the graph of who depends on whom. Resuming means "what is
missing"; `running` never reaches the DB, so a dead process leaves no stuck rows."""

import sqlite3
from collections.abc import Collection, Iterable
from enum import StrEnum

from ..clock import now_iso
from . import declarations as decl
from . import frame_folder as folder


class StageName(StrEnum):
    """What the board runs. `scan` reads folders and has no row in `frame_stages`; `solve` is
    the pipeline's, behind (ADR 0030): its state is `pipeline_solutions`, never a stage row."""

    SCAN = "scan"
    SOLVE = "solve"
    NORMALIZE = "normalize"
    IDENTIFY = "identify"
    GROUP = "group"
    MEASURE = "measure"


# The stages with a row per frame, the words of the `frame_stages.stage` CHECK.
STAGES = (
    StageName.NORMALIZE,
    StageName.IDENTIFY,
    StageName.GROUP,
    StageName.MEASURE,
)


class StageStatus(StrEnum):
    """A frame stage's status: pending, done, failed or skipped."""

    PENDING = "pending"
    DONE = "done"
    FAILED = "failed"
    SKIPPED = "skipped"


# stage -> the stages it needs
DEPENDS: dict[StageName, tuple[StageName, ...]] = {
    StageName.NORMALIZE: (),
    StageName.IDENTIFY: (StageName.NORMALIZE,),
    StageName.GROUP: (StageName.NORMALIZE, StageName.IDENTIFY),
    StageName.MEASURE: (),
}

# Sky said, or never tried (no file in a live root): a timeout frees `identify` on the header's
# name, a sky later sends it back (schema `asks_type_sky_*`).
SKY_TRIED = (
    "(EXISTS (SELECT 1 FROM pipeline_solutions ps WHERE ps.frame_id = {frame})"
    " OR NOT EXISTS (SELECT 1 FROM pipeline_files pf JOIN pipeline_roots pr ON pr.id = pf.root_id"
    " WHERE pf.frame_id = {frame} AND pf.state = 'present' AND pf.skip_reason IS NULL"
    " AND pr.retired_at IS NULL))"
)
# the stages that wait for it
AFTER_THE_SKY = frozenset({StageName.IDENTIFY})


def downstream(stage: StageName) -> tuple[StageName, ...]:
    """The stage and every stage that depends on it, directly or not."""
    out, frontier = {stage}, [stage]
    while frontier:
        s = frontier.pop()
        for other, needs in DEPENDS.items():
            if s in needs and other not in out:
                out.add(other)
                frontier.append(other)
    return tuple(s for s in STAGES if s in out)


# `group` stops frames `identify` skipped with their reason, else they stay pending and the
# residue never reaches zero.
SETTLED = {
    (StageName.GROUP, StageName.IDENTIFY): (StageStatus.DONE, StageStatus.SKIPPED),
}

# An unknown-type frame waits before `identify` until a solved sky or a folder `light` answer frees
# it (a `calibration` answer keeps it waiting), or a dark would become hours.
WAITING_FROM = StageName.IDENTIFY
# Stages a waiting frame does not run.
WAITING_STAGES = frozenset({StageName.IDENTIFY, StageName.GROUP, StageName.MEASURE})


# The answer of a frame's folder; the waiting rule itself is the `frame_waits` view in `schema.sql`.
FOLDER_SAYS = f"""(
  SELECT dc.value FROM declarations dc WHERE dc.entity_type = '{decl.EntityType.FOLDER}'
    AND dc.field = '{decl.FOLDER_TYPE}'
    AND dc.entity_key = ({folder.KEY_OF_FRAME}))"""  # noqa: S608 - constants
# a mark on the frame, since `invalidate` resets stage rows; the schema's triggers rewrite it on
# every write to an input of the rule
WAITING_SQL = "f.asks_type = 1"

# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# Frames pending at a stage.
_READY = (
    "SELECT s.frame_id FROM frame_stages s JOIN frames f ON f.id = s.frame_id"
    " WHERE s.stage = ? AND s.status = 'pending'"
)
# `_READY` narrowed to one frame.
_READY_ONE = " AND s.frame_id = ?"
# `_READY` without frames waiting for a type answer.
_READY_NOT_WAITING = f" AND NOT ({WAITING_SQL})"
# `_READY` only for frames whose sky was tried or cannot be.
_READY_SKY_TRIED = " AND " + SKY_TRIED.format(frame="s.frame_id")
# `_READY` only for frames an upstream stage left in one of the given statuses.
_READY_SETTLED = (
    " AND EXISTS (SELECT 1 FROM frame_stages d WHERE d.frame_id = s.frame_id"
    " AND d.stage = ? AND d.status IN ({marks}))"
)
# `_READY` oldest frame first.
_READY_ORDER = " ORDER BY f.id"
# `_READY` capped at a number of frames.
_READY_LIMIT = " LIMIT ?"


def ready(
    conn: sqlite3.Connection,
    stage: StageName,
    limit: int | None = None,
    frame_id: int | None = None,
) -> list[int]:
    """Settled upstream, oldest first; in `WAITING_STAGES` none waiting for a type. `frame_id` asks
    if that one is still ready: removing a folder mid-run can send it back."""
    needs = DEPENDS[stage]
    sql = _READY
    args: list[str | int] = [stage]
    if frame_id is not None:
        sql += _READY_ONE
        args.append(frame_id)
    if stage in WAITING_STAGES:
        sql += _READY_NOT_WAITING
    if stage in AFTER_THE_SKY:
        sql += _READY_SKY_TRIED
    for dep in needs:
        settled = SETTLED.get((stage, dep), (StageStatus.DONE,))
        marks = ",".join("?" * len(settled))  # segnaposto-ok: two statuses, not one per frame
        sql += _READY_SETTLED.format(marks=marks)  # only placeholders, the statuses are bound
        args.append(dep)
        args.extend(settled)
    sql += _READY_ORDER
    if limit is not None:
        sql += _READY_LIMIT
        args.append(limit)
    return [r[0] for r in conn.execute(sql, args)]


def mark_pending(conn: sqlite3.Connection, frame_id: int, now: str | None = None) -> None:
    """Queue a new frame as pending in every stage; rows it already has are kept."""
    now = now or now_iso()
    conn.executemany(
        "INSERT OR IGNORE INTO frame_stages(frame_id, stage, status, updated_at)"
        " VALUES(?, ?, 'pending', ?)",
        [(frame_id, s, now) for s in STAGES],
    )


def set_status(  # noqa: PLR0913
    conn: sqlite3.Connection,
    frame_id: int,
    stage: StageName,
    status: StageStatus,
    reason: str | None = None,
    now: str | None = None,
) -> None:
    """Write a frame's status and reason in one stage; ValueError on an unknown status."""
    if status not in StageStatus:
        raise ValueError(f"stato sconosciuto: {status}")
    conn.execute(
        "INSERT INTO frame_stages(frame_id, stage, status, reason, updated_at)"
        " VALUES(?, ?, ?, ?, ?)"
        " ON CONFLICT(frame_id, stage) DO UPDATE SET status = excluded.status,"
        " reason = excluded.reason, updated_at = excluded.updated_at",
        (frame_id, stage, status, reason, now or now_iso()),
    )


def invalidate(
    conn: sqlite3.Connection,
    frame_ids: Collection[int],
    from_stage: StageName,
    now: str | None = None,
) -> None:
    """The only way back to `pending`, for the stage and everything downstream: every user
    declaration calls it, and the later stages redo themselves."""
    now = now or now_iso()
    stages = downstream(from_stage)
    conn.executemany(
        "UPDATE frame_stages SET status = 'pending', reason = NULL, updated_at = ?"
        " WHERE frame_id = ? AND stage = ?",
        [(now, frame_id, s) for frame_id in frame_ids for s in stages],
    )


# Frames pending in a stage.
_PENDING = "SELECT COUNT(*) FROM frame_stages s WHERE s.stage = ? AND s.status = 'pending'"
# Frames pending in a stage while they wait for a type answer.
_WAITING = (
    "SELECT COUNT(*) FROM frames f CROSS JOIN frame_stages s ON s.frame_id = f.id"  # noqa: S608
    f" WHERE {WAITING_SQL} AND s.stage = ? AND s.status = 'pending'"
)


# the frames the pipeline has still to try: the solve's residue, behind
_SKY_UNTRIED = f"SELECT COUNT(*) FROM frames f WHERE NOT {SKY_TRIED.format(frame='f.id')}"  # noqa: S608


def _blocking(stage: StageName) -> frozenset[StageName]:
    """The upstream stages whose failure holds `stage` for ever, the whole chain up."""
    out: set[StageName] = set()
    for dep in DEPENDS[stage]:
        if StageStatus.FAILED not in SETTLED.get((stage, dep), (StageStatus.DONE,)):
            out.add(dep)
        out |= _blocking(dep)
    return frozenset(out)


def _not_held(stage: StageName) -> str:
    """Without the frames a failed upstream stage holds: no run would ever take them."""
    if not (held := _blocking(stage)):
        return ""
    marks = ",".join(f"'{s}'" for s in sorted(held))  # stage names, a closed set of ours
    return (
        " AND NOT EXISTS (SELECT 1 FROM frame_stages b WHERE b.frame_id = s.frame_id"  # noqa: S608
        f" AND b.stage IN ({marks}) AND b.status = 'failed')"
    )


def _pending_sql(stage: StageName) -> str:
    """SQL counting a stage's pending frames, leaving out those a failed upstream stage holds."""
    return _PENDING + _not_held(stage)


def waiting_sql(stage: StageName) -> str:
    """The same predicate as `WAITING_SQL`, or `ready` and this count would disagree. `CROSS JOIN`
    starts from the marked frames, not from every queued stage row."""
    return _WAITING + _not_held(stage)


def passed_by(conn: sqlite3.Connection, stage: StageName) -> list[int]:
    """The frames the stage has already been through, done or skipped: what a change upstream of
    it sends back (a frame skipped for lack of a name may have one now)."""
    sql = "SELECT frame_id FROM frame_stages WHERE stage = ? AND status IN ('done', 'skipped')"
    return [r[0] for r in conn.execute(sql, (stage,))]


def count_pending(conn: sqlite3.Connection, stage: StageName) -> int:
    """Frames still to work in one stage, those waiting for an answer not counted."""
    return pending_by_stage(conn, (stage,))[stage]


def pending_by_stage(
    conn: sqlite3.Connection, stages: Iterable[StageName] = STAGES
) -> dict[str, int]:
    """Frames waiting for an answer are not work: counted, the residue would never reach zero and
    every run would restart for nothing."""

    # one count per stage on the `frame_stages_pending` index, not one GROUP BY sweep
    def left(s: StageName) -> int:
        if s == StageName.SOLVE:
            return conn.execute(_SKY_UNTRIED).fetchone()[0]
        n = conn.execute(_pending_sql(s), (s,)).fetchone()[0]
        return n - (conn.execute(waiting_sql(s), (s,)).fetchone()[0] if s in WAITING_STAGES else 0)

    return {s: left(s) for s in stages}
