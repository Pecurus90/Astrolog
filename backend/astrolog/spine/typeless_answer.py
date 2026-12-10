"""The user's answer on a typeless folder: what it requeues and what it detaches. Apart from the
question because the scan reads the question, and must not reach the stores of other stages."""

import sqlite3

from ..db.row import Row
from . import (
    camera_sky,
    gear_usage,
    group_store,
    identify_store,
    mosaic,
    object_candidates,
    typeless,
    typeless_folders,
)
from . import frame_folder as folder
from .declarations import TypeAnswer
from .stages import WAITING_FROM, WAITING_SQL, StageName, invalidate


def detach(conn: sqlite3.Connection, frame_ids: list[int]) -> None:
    """Object, night, session, measured sky and mosaic panel. The stages that would redo them no
    longer take these frames, so without this their hours would stay for good."""
    if not frame_ids:
        return
    identify_store.detach(conn, frame_ids)
    group_store.detach(conn, frame_ids)
    # without a sky the frame is in no panel or mosaic, and the mosaics it leaves are reweighed
    mosaic.settle(conn, mosaic.leave(conn, frame_ids))


def apply_answer(
    conn: sqlite3.Connection, row: Row, now: str | None = None, *, rewrite: bool = True
) -> list[int]:
    """Returns the requeued frames. "Photos" go on, their sky back with the waiting mark (schema
    `frame_sky`); "calibration" stops and detaches them."""
    # `rewrite=False` leaves the derived tables to one `rewrite_derived` after many answers
    frames = typeless.frames_of(conn, row)
    if row["answer"] == TypeAnswer.LIGHT:
        # their sky is back: the focal it measures can move their rig (ADR 0016)
        invalidate(conn, frames, StageName.NORMALIZE, now)
        if rewrite:
            rewrite_derived(conn)  # their sky is back
    else:
        _stop(conn, frames, now, rewrite=rewrite)
    return frames


# What it carries, not the state of `identify`: an `invalidate` meanwhile makes it pending without
# detaching anything. Without a live folder nothing is detached: nobody could answer.
_WAITING_AND_ATTACHED = f"""
SELECT f.id FROM frames f
WHERE {WAITING_SQL} AND (f.object_id IS NOT NULL OR f.night_id IS NOT NULL)
  AND ({folder.KEY_OF_FRAME}) IS NOT NULL
"""  # noqa: S608 - constant fragments of the spine


def detach_waiting(conn: sqlite3.Connection, now: str | None = None) -> list[int]:
    """For whoever changes a frame's folder: it reads the waiting mark they already rewrote.
    Returns the frames stopped and detached; those freed see their sky again (`frame_sky`)."""
    frames = [r[0] for r in conn.execute(_WAITING_AND_ATTACHED)]
    if frames:
        _stop(conn, frames, now)
    typeless_folders.write(conn)
    return frames


def _stop(
    conn: sqlite3.Connection, frames: list[int], now: str | None, *, rewrite: bool = True
) -> None:
    """Requeue frames from where waiting starts and detach what they gave; then the derived
    tables are rewritten, unless `rewrite` is off."""
    invalidate(conn, frames, WAITING_FROM, now)
    detach(conn, frames)
    if rewrite:
        rewrite_derived(conn)


def rewrite_derived(conn: sqlite3.Connection) -> None:
    """No stage works stopped frames any more, so the derived tables they moved are rewritten
    here: whole, so once after many answers gives what once per answer gave."""
    camera_sky.write(conn)
    gear_usage.write(conn)
    object_candidates.write(conn)
