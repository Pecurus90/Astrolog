"""The `group` stage: frames into nights (`clock.night_date`, site's zone) and sessions (object x
night x rig). Where is read or asked, never guessed; a frame silent on it takes its night's site."""

import datetime as dt
import logging
import sqlite3
from collections.abc import Iterator
from dataclasses import dataclass
from enum import StrEnum
from functools import partial

from ..clock import night_date, now_iso
from ..db.transaction import transaction
from ..events import Event, receipt
from ..pipeline import frame_judgments, night_measures, sky_measure
from ..selection import rewrite as selection_rewrite
from ..site_of import Site, Sites, known_sites, site_at
from . import announced_hours, archive_criteria, gear_usage, mosaic, night_moons, undated
from . import group_store as store
from .stage_run import FrameError, frame_safely, watched
from .stages import StageName, StageStatus, ready, set_status

log = logging.getLogger(__name__)

# What the group stage counts in its done event.
COUNTS = ("linked", "nights", "sessions", "waiting", "swept", "errors")
# module level: mutmut changes the case of text in functions, and a log line is read by nobody

_MOON_FALLEN = "notti: la Luna delle notti non scritta"  # Log: the nights' Moon rows not written.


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
        if not seen:  # a scan that found nothing new still tells the announced frames not found
            with transaction(conn):
                announced_hours.write(conn)
        else:  # each piece's nights, only if some frame was worked
            with transaction(conn):  # a frame announced between its reads would lose its hours
                gear_usage.write(conn)
            with transaction(conn):  # a writer between its reads would leave stale counts fresh
                archive_criteria.write(conn)
            sky_measure.follow_sites(conn, now_iso())  # the nights just made may say where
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
        known = known_sites(conn)
        frame_ids = store.placed_first(conn, frame_ids)
        total = len(frame_ids)
        for frame_id in frame_ids:
            # one that meanwhile is no longer ready is skipped (`stages.ready`)
            if ready(conn, StageName.GROUP, frame_id=frame_id):
                work = partial(_one_frame, conn, frame_id, known, counts)
                frame_safely(conn, StageName.GROUP, frame_id, work, counts, errors)
            seen += 1
            yield {"current": seen, "total": total, **counts}
        _lend_to_earlier(conn, frame_ids, known, counts, errors)
        counts["swept"] = _sweep(conn)
    yield receipt("ok", None, counts, errors, total=seen)


def _lend_to_earlier(
    conn: sqlite3.Connection,
    frame_ids: list[int],
    known: Sites,
    counts: dict[str, int],
    errors: list[FrameError],
) -> None:
    """Earlier frames without a place near this round's nights: a site lent, or taken back. Detached
    first, or one now waiting keeps its old night; counted apart, the receipt counts this round."""
    waits = (GroupReason.NO_ACTIVE_SITE, GroupReason.SITE_NO_TIMEZONE)
    again = store.near_lenders(conn, frame_ids, waits)
    store.detach(conn, again)
    apart: dict[str, int] = dict.fromkeys(COUNTS, 0)
    for frame_id in again:
        work = partial(_one_frame, conn, frame_id, known, apart)
        frame_safely(conn, StageName.GROUP, frame_id, work, apart, errors)
    for key in ("nights", "sessions", "errors"):
        counts[key] += apart[key]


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
    """Puts one frame in its night and session, or marks it waiting with the reason."""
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
    if frame["site_lat"] is None or frame["site_lon"] is None:
        lent = _lent(conn, frame, said, known[1]) or _planned(conn, frame, said, known[1])
        if lent is not None:
            return lent
    found = site_at(conn, frame["site_lat"], frame["site_lon"], known)
    if not isinstance(found, tuple):
        return GroupReason(found)  # the same codes
    if said is not None:  # a site without a zone waits like any frame on it
        return (
            _Placed(found[0], said, found[1]) if found[0].timezone else GroupReason.SITE_NO_TIMEZONE
        )
    return _with_timezone(found[0], frame, answered=found[1])


def _lent(
    conn: sqlite3.Connection, frame: sqlite3.Row, said: str | None, all_sites: list[Site]
) -> _Placed | None:
    """The site of the frames of its night that say where, if they name one (ADR 0026); each
    night is tried in its own site's zone. None: home, as for any frame without a place."""
    utc = said or night_date(frame["date_obs"])
    if utc is None:
        return None
    day = dt.date.fromisoformat(utc)
    by_id = {s.id: s for s in all_sites}
    found: dict[int, _Placed] = {}
    first, last = (day - dt.timedelta(days=1)).isoformat(), (day + dt.timedelta(days=1)).isoformat()
    for r in store.lending_nights(conn, first, last):
        site = by_id.get(r["site_id"])
        if site is None or not site.timezone:
            continue
        if (said or night_date(frame["date_obs"], site.timezone)) == r["night_date"]:
            found[site.id] = _Placed(site, r["night_date"], declared=False)
    return next(iter(found.values())) if len(found) == 1 else None


def _planned(
    conn: sqlite3.Connection, frame: sqlite3.Row, said: str | None, all_sites: list[Site]
) -> _Placed | None:
    """The site of the plan N.I.N.A. asked for the frame's setup that night (ADR 0026): its
    profile said where. None: no plan, or two that disagree."""
    found: dict[int, _Placed] = {}
    for site in all_sites:
        night = said or (night_date(frame["date_obs"], site.timezone) if site.timezone else None)
        if night and store.planned_there(conn, frame["rig_id"], site.id, night):
            found[site.id] = _Placed(site, night, declared=False)
    return next(iter(found.values())) if len(found) == 1 else None


def _with_timezone(site: Site, frame: sqlite3.Row, *, answered: bool) -> _Placed | GroupReason:
    """The frame placed at the site on its night in the site's zone; a reason if no zone."""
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
    """Id of the session of that night, object and rig, created and counted if new."""
    row = store.session(conn, night_id, object_id, rig_id)
    if row is not None:
        return row["id"]
    counts["sessions"] += 1
    return store.create_session(conn, night_id, object_id, rig_id)
