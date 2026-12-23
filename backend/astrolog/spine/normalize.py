"""Header raw values to filters, instruments and rigs: learned rule, then vocabulary, then raw. What
stays raw is a question for the user, never a guess."""

import logging
import sqlite3
from collections.abc import Callable, Iterator
from functools import cache, partial
from typing import Any, NamedTuple

from ..clock import now_iso
from ..db.transaction import transaction
from ..events import Event, receipt
from ..units import focal_buckets
from ..vocab.filters import NO_FILTER_NAME, Passband
from ..vocab.instruments import InstrumentKind
from ..vocab.software import normalize_software
from . import (
    camera_sky,
    camera_specs,
    copies,
    declarations,
    frame_filter,
    gear_usage,
    header_asks,
    night_rig,
    rigs,
    signature,
    typeless_folders,
    unfiltered,
)
from . import normalize_store as store
from .gear_create import create_filter, filter_id_by_name
from .normalize_rig import Given, Writing, carried_by_frame, rig_for_frame
from .stage_run import FrameError, frame_safely, watched
from .stages import StageName, StageStatus, invalidate, ready, set_status

log = logging.getLogger(__name__)

# Counters of the normalize stage's progress events and receipt.
COUNTS = ("normalized", "filters", "instruments", "rigs", "copies", "to_review", "errors")

# camera name -> its voted colour
Colours = dict[str, str | None]
# a frame put on a rig reads its camera's pixel: its focal can move it once more [P ADR 0016]
_ROUNDS = 2

# module level: mutmut upper-cases a row key in a function, and `sqlite3.Row` ignores case

_ID = "id"  # Frame row key: its id.
_BAYER = "bayer_pattern"  # Frame row key: the Bayer pattern.
_FILTER_RAW = "filter_raw"  # Frame row key: the filter name as the header writes it.
_FOCAL = "focal_mm"  # Frame row key: the focal length in mm.
_COPY_OF = "copy_of"  # Frame row key: the frame it is a copy of.
_SOFTWARE_RAW = "software_raw"  # Frame row key: the capture program as the header writes it.
# Frame columns compared before writing: a change invalidates the frame's later stages.
_WAS = ("filter_id", "rig_id", "software", _COPY_OF)
# and a log line's text and keys, read by nobody
_FILTER_GONE = "normalize: la risposta dice un filtro sparito"
_FILTER = "filter"  # Extra key of the vanished-filter warning (`_FILTER_GONE`): filter name.
_FRAME_ID = "frame_id"  # Extra key of the vanished-filter warning (`_FILTER_GONE`): frame id.


def normalize_frames(conn: sqlite3.Connection) -> Iterator[Event]:
    """Normalize stage: give ready frames filter, rig, software and copy, in up to two rounds;
    yields progress events and a receipt."""
    counts: dict[str, int] = dict.fromkeys(COUNTS, 0)
    errors: list[FrameError] = []
    seen = 0
    context: _Round | None = None

    def at_end() -> None:
        # once per run and only if a frame moved: the votes and counts are costly
        if seen:
            _at_round_end(conn, context.colours if context else None)
            with transaction(conn):  # a frame announced between its reads would lose its hours
                gear_usage.write(conn)

    with watched(StageName.NORMALIZE, counts, at_end):
        header_asks.fill(conn)  # the scan's frames, judged before anyone asks
        done: set[int] = set()  # a frame of the second round counts once
        for _ in range(_ROUNDS):
            frame_ids, context = _before_the_round(conn)
            total = len(done | set(frame_ids))
            for frame_id in frame_ids:
                work = partial(_one_frame, conn, frame_id, context, counts)
                normalized = counts["normalized"]
                counts["to_review"] += bool(
                    frame_safely(conn, StageName.NORMALIZE, frame_id, work, counts, errors)
                )
                if frame_id in done:
                    counts["normalized"] = normalized
                done.add(frame_id)
                seen = len(done)
                yield {"current": seen, "total": total, **counts}
            if not (moved := store.off_their_focal(conn, frame_ids)):
                break
            with transaction(conn):
                invalidate(conn, moved, StageName.NORMALIZE)
    yield receipt("ok", None, counts, errors, total=seen)


class _Round(NamedTuple):
    """Decided once before writing, so no frame is redone at the end because another moved it."""

    buckets: store.CameraBuckets
    cameras: dict[int, Given]
    copy_of: dict[int, int | None]
    colours: Colours


def _before_the_round(conn: sqlite3.Connection) -> tuple[list[int], _Round]:
    """Frames whose answers these decisions change join this same round."""
    frame_ids = ready(conn, StageName.NORMALIZE)
    if not frame_ids:
        return [], _Round({}, {}, {}, {})
    # a frame that names the camera can change the one its night gives to frames that do not
    neighbours = set(night_rig.in_nights_of(conn, frame_ids)) - set(frame_ids)
    if neighbours:
        invalidate(conn, neighbours, StageName.NORMALIZE)
    frame_ids = ready(conn, StageName.NORMALIZE)
    copy_of, redo = copies.decide(store.broods(conn, frame_ids), frame_ids)
    if redo:
        invalidate(conn, redo, StageName.NORMALIZE)
    frame_ids = ready(conn, StageName.NORMALIZE)
    nights = cache(lambda: night_rig.night_rigs(conn))
    answers = signature.answers(conn)
    cameras: dict[int, Given] = {}
    focals = store.written_focals(conn)
    voting: list[tuple[str, bool]] = []
    for i in frame_ids:
        # one row at a time: only the camera, its focal and its vote stay, not the header
        frame = store.frame(conn, i)
        cameras[i] = _camera_of(conn, frame, nights, answers)
        camera = cameras[i].camera
        focals.setdefault(camera, []).append(frame[_FOCAL])
        if camera and copy_of.get(i, frame[_COPY_OF]) is None:
            voting.append((camera, frame[_BAYER] is not None))
    colours = camera_specs.ahead(conn, frame_ids, voting)
    # frames without a matrix of a camera that changed colour: only their filter changes
    for i in ready(conn, StageName.NORMALIZE):
        if i not in cameras:
            frame = store.frame(conn, i)
            cameras[i] = _camera_of(conn, frame, nights, answers)
            focals.setdefault(cameras[i].camera, []).append(frame[_FOCAL])
            frame_ids.append(i)
    # each camera's groups over the whole archive, so 559, 560 and 561 give one rig in any order of
    # reading; a frame whose group moved joins the round, and its focal is already counted
    buckets = {camera: focal_buckets(values) for camera, values in focals.items()}
    moved = set(store.off_their_group(conn, buckets)) - set(frame_ids)
    if moved:
        invalidate(conn, moved, StageName.NORMALIZE)
        for i in sorted(moved):
            cameras[i] = _camera_of(conn, store.frame(conn, i), nights, answers)
            frame_ids.append(i)
    return frame_ids, _Round(buckets, cameras, copy_of, colours)


def _camera_of(
    conn: sqlite3.Connection,
    frame: sqlite3.Row,
    nights: Callable[[], Any],
    answers: signature.Answers,
) -> Given:
    """Where the header is silent the signature's answer, then the night, name the camera: from the
    rig alone those frames would get a filter nobody could ask them about."""
    camera = declarations.instrument_name(conn, InstrumentKind.CAMERA, frame["instrument_raw"])
    found = signature.answer_for(answers, signature.parts_of(frame))
    answered = found[1] if found else None
    night = None
    if camera is None and (answered is None or answered.camera is None):
        night = night_rig.rig_of_night(conn, frame, nights())
    camera = (
        camera
        or (answered.camera if answered else None)
        or (night.camera if night is not None else None)
    )
    return Given(camera, answered, night)


def _at_round_end(conn: sqlite3.Connection, colours: Colours | None) -> None:
    """What the frames moved: camera votes, sky pixels, empty rigs, folders asking for a type."""
    camera_specs.from_files(conn, colours)
    camera_sky.write(conn)
    rigs.drop_empty(conn)
    typeless_folders.write(conn)


def _one_frame(
    conn: sqlite3.Connection, frame_id: int, context: _Round, counts: dict[str, int]
) -> bool:
    """One frame, one transaction, so what is done stays done. True if it is left to review."""
    frame = store.frame(conn, frame_id)
    given = context.cameras[frame_id]
    now = now_iso()
    writing = Writing(counts, now, context.buckets)
    with transaction(conn):
        # software first: it says how `TELESCOP` is read, before any optics is built on it
        software = normalize_software(frame[_SOFTWARE_RAW])
        filter_id, filter_known = _filter_for(conn, frame, writing, given, context.colours)
        rig_id = rig_for_frame(conn, frame, writing, given, software)
        carried = carried_by_frame(conn, frame, rig_id, software, counts, now)
        copy_of = context.copy_of.get(frame_id, frame[_COPY_OF])
        counts["copies"] += 1 if copy_of is not None else 0
        was = tuple(frame[k] for k in _WAS)
        if (filter_id, rig_id, software, copy_of) != was:
            # these change the answers downstream: always through here, never a hand UPDATE
            invalidate(conn, [frame[_ID]], StageName.NORMALIZE, now=now)
        written = store.Normalized(filter_id, rig_id, software, copy_of, carried)
        store.set_normalized(conn, frame[_ID], written)
        set_status(conn, frame[_ID], StageName.NORMALIZE, StageStatus.DONE, now=now)
        counts["normalized"] += 1
        return not filter_known or rig_id is None


def _filter_for(
    conn: sqlite3.Connection,
    frame: sqlite3.Row,
    writing: Writing,
    given: Given,
    colours: Colours,
) -> tuple[int | None, bool]:
    """(filter id, is it known?). A filter with an unknown band exists but is not known: it stays a
    question until answered."""
    counts, now, answered = writing.counts, writing.now, given.answer
    # colour belongs to the camera, not the frame: a program that omits `BAYERPAT` is not mono
    bayer = bool(frame[_BAYER])
    colour = bayer or unfiltered.is_colour(conn, given.camera, colours)
    raw = frame[_FILTER_RAW]
    said = frame_filter.spelled(conn, raw)
    known = said.standard or said.name or frame_filter.is_broad_word(raw)
    if colour and (unfiltered.says_no_filter(raw) or known):
        return frame_filter.on_colour(conn, raw, said, now, counts)
    # a name no list knows is asked, on colour too (ADR 0031). Without a matrix `none` may be an
    # empty slot: the signature's answer says it (spina-normalize.md).
    if not colour and (unfiltered.says_no_filter(raw) or said.standard == frame_filter.NONE):
        if answered is not None and answered.filter == signature.FilterAnswer.NO_FILTER:
            return _no_filter(conn, frame, now)
        if answered is not None and answered.filter_name:
            return _answered_filter(conn, frame, answered.filter_name)
        return None, False
    return frame_filter.by_name(conn, raw, said, now, counts)


def _answered_filter(
    conn: sqlite3.Connection, frame: sqlite3.Row, name: str
) -> tuple[int | None, bool]:
    """(filter id, known) of the filter a signature answer names; a vanished name is logged."""
    filter_id = filter_id_by_name(conn, name)
    if filter_id is None:
        log.warning(_FILTER_GONE, extra={_FILTER: name, _FRAME_ID: frame[_ID]})
        return None, False
    return filter_id, True


def _no_filter(conn: sqlite3.Connection, frame: sqlite3.Row, now: str) -> tuple[int | None, bool]:
    """The "no filter" row, created when an answer first needs it; if its name already belongs to
    another filter, which one is meant is not guessed and the frame stays to review."""
    filter_id = store.none_filter_id(conn)
    if filter_id is not None:
        return filter_id, True
    if filter_id_by_name(conn, NO_FILTER_NAME) is not None:
        log.warning("normalize: nessun filtro, nome preso", extra={"frame_id": frame["id"]})
        return None, False
    filter_id = create_filter(conn, NO_FILTER_NAME, Passband.NO_FILTER, now, is_none=True)
    return filter_id, True
