"""The `group` stage: frames into nights (`clock.night_date`, site's zone) and sessions (object x
night x rig). Where a frame was shot is asked, never guessed: nobody notices a misplaced night."""

import logging
import sqlite3
from collections.abc import Iterator
from dataclasses import dataclass
from enum import StrEnum
from functools import partial

from ..clock import night_date, now_iso
from ..db.transaction import transaction
from ..events import Event, receipt
from ..pipeline import frame_judgments, night_measures
from ..selection import rewrite as selection_rewrite
from ..site_of import Site, Sites, known_sites, site_at
from . import archive_criteria, gear_usage, mosaic, night_moons, undated
from . import group_store as store
from .stage_run import FrameError, frame_safely, watched
from .stages import StageName, StageStatus, ready, set_status

log = logging.getLogger(__name__)

COUNTS = ("linked", "nights", "sessions", "waiting", "swept", "errors")
# module level: mutmut changes the case of text in functions, and a log line is read by nobody
_MOON_FALLEN = "notti: la Luna delle notti non scritta"


class GroupReason(StrEnum):
    """Why a frame stays out of a session: a code, never a sentence."""

    NO_ACTIVE_SITE = "no_active_site"  # the same code the settings already show
    SITE_NO_TIMEZONE = "site_no_timezone"  # and the same the site uses for a missing zone
    SITE_UNCLEAR = "site_unclear"
    NO_OBJECT = "no_object"
    NO_DATE = "no_date"


@dataclass(frozen=True, slots=True)
class _Placed:
    """Where a frame goes: the site, its night in the site's zone, whether the user said it."""

    site: Site
    night_date: str
    declared: bool


def group_frames(conn: sqlite3.Connection) -> Iterator[Event]:
    """One event per frame, then the receipt."""
    counts: dict[str, int] = dict.fromkeys(COUNTS, 0)
    errors: list[FrameError] = []
    seen = 0

    def at_end() -> None:
        if seen:  # each piece's nights, only if some frame was worked
            gear_usage.write(conn)
            with transaction(conn):  # a writer between its reads would leave stale counts fresh
                archive_criteria.write(conn)
            night_measures.rebuild(conn)
            frame_judgments.rebuild(conn)  # a frame changed night: its night's judgments
            selection_rewrite.rewrite(conn)  # and its group in the selection
            try:  # the Moon of the nights just made: if it falls, only the Moon waits
                night_moons.refresh(conn)
            except Exception:
                log.exception(_MOON_FALLEN)

    with watched(StageName.GROUP, counts, at_end):
        frame_ids = ready(conn, StageName.GROUP)
        store.detach(conn, frame_ids)
        # At the start, not the end: sky and rig are already decided, and a run stopped halfway
        # would leave grouped frames, no longer ready, that nobody would place.
        mosaic.place(conn, frame_ids)
        # read once per run: nobody writes sites during a run
        site, all_sites = known_sites(conn)
        total = len(frame_ids)
        for frame_id in frame_ids:
            # one that meanwhile is no longer ready is skipped (`stages.ready`)
            if ready(conn, StageName.GROUP, frame_id=frame_id):
                work = partial(_one_frame, conn, frame_id, (site, all_sites), counts)
                frame_safely(conn, StageName.GROUP, frame_id, work, counts, errors)
            seen += 1
            yield {"current": seen, "total": total, **counts}
        counts["swept"] = _sweep(conn)
    yield receipt("ok", None, counts, errors, total=seen)


def _sweep(conn: sqlite3.Connection) -> int:
    """At the end, unlike `identify` which frees unique names: here sweeping first would delete a
    night and recreate it with a new id. Sessions first, or an emptied night stays a whole run."""
    dropped = store.drop_empty_sessions(conn)
    dropped += store.drop_empty_nights(conn)
    if dropped:
        log.info("group: sessioni e notti rimaste vuote, tolte", extra={"quante": dropped})
    return dropped


def _one_frame(
    conn: sqlite3.Connection, frame_id: int, known: Sites, counts: dict[str, int]
) -> None:
    frame = store.frame(conn, frame_id)
    now = now_iso()
    where = _where(conn, frame, known)
    with transaction(conn):
        if isinstance(where, GroupReason):
            set_status(conn, frame_id, StageName.GROUP, StageStatus.SKIPPED, reason=where, now=now)
            counts["waiting"] += 1
        else:
            night_id = _night(conn, where, now, counts)
            session_id = _session(conn, night_id, frame["object_id"], frame["rig_id"], counts)
            store.set_frame_group(conn, frame_id, night_id, session_id)
            set_status(conn, frame_id, StageName.GROUP, StageStatus.DONE, now=now)
            counts["linked"] += 1


def _where(conn: sqlite3.Connection, frame: sqlite3.Row, known: Sites) -> _Placed | GroupReason:
    """What the frame lacks before what the app lacks, or the user fixes the wrong thing. The
    user's answer for those coordinates beats a nearer site declared later."""
    if frame["object_id"] is None:
        return GroupReason.NO_OBJECT
    # without a zone, so "unreadable date" stays apart from "the site's zone does not exist"
    said = None
    if night_date(frame["date_obs"]) is None:
        said = undated.answer_of_frame(conn, frame["id"])  # the evening, already local
        if said is None:
            return GroupReason.NO_DATE
    found = site_at(conn, frame["site_lat"], frame["site_lon"], known)
    if not isinstance(found, tuple):
        return GroupReason(found)  # the same codes
    if said is not None:  # a site without a zone waits like any frame on it
        return (
            _Placed(found[0], said, found[1]) if found[0].timezone else GroupReason.SITE_NO_TIMEZONE
        )
    return _with_timezone(found[0], frame, answered=found[1])


def _with_timezone(site: Site, frame: sqlite3.Row, *, answered: bool) -> _Placed | GroupReason:
    date = night_date(frame["date_obs"], site.timezone) if site.timezone else None
    if date is None:
        return GroupReason.SITE_NO_TIMEZONE
    return _Placed(site, date, answered)


def _night(conn: sqlite3.Connection, placed: _Placed, now: str, counts: dict[str, int]) -> int:
    """`declared` when the site came from the user's answer, even "I was home": such a night is
    moved by nobody, neither a home move nor the sweep, unless its site's zone changed (#16)."""
    site_id, zone = placed.site.id, placed.site.timezone
    row = store.night(conn, site_id, placed.night_date)
    if row is not None:
        if row["cut_tz"] != zone:
            store.recut(conn, row["id"], zone)
        return row["id"]
    counts["nights"] += 1
    return store.create_night(conn, placed.site, placed.night_date, now, declared=placed.declared)


def _session(
    conn: sqlite3.Connection,
    night_id: int,
    object_id: int,
    rig_id: int | None,
    counts: dict[str, int],
) -> int:
    row = store.session(conn, night_id, object_id, rig_id)
    if row is not None:
        return row["id"]
    counts["sessions"] += 1
    return store.create_session(conn, night_id, object_id, rig_id)
