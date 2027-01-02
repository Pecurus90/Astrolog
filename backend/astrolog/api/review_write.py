"""The order in which the answers apply; the rules live in the spine."""

import sqlite3
from collections.abc import Collection, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field

from fastapi import HTTPException

from ..db.transaction import transaction
from ..spine import (
    added_objects,
    gear,
    gear_create,
    gear_numbers,
    gone_frames,
    mosaic,
    object_answer,
    online_names,
    previews,
    project_write,
    rig_wheel,
    rigs,
    typeless_answer,
    undated,
    unnamed,
)
from ..spine import coordinates as places
from ..spine import declarations as decl
from ..spine.declarations import TypeAnswer
from ..spine.group import GroupReason
from ..spine.stages import StageName, invalidate
from . import instrument_answer, lookalike
from . import review_page as page
from . import review_write_folders as folders
from .models_review_apply import (
    CoordinatesEdit,
    FilterCorrection,
    MosaicEdit,
    ObjectEdit,
    ReviewApply,
)

_CONSTRAINT_CODES = {  # a violated database constraint, by its text, as the refusal's code
    "filters.name": "name_taken",
    "instruments.kind": "name_taken",
    "filters.is_none": "none_filter_exists",
}


@dataclass(slots=True)
class Applied:
    """What writing To confirm's answers did: answers written, frames to requeue, side effects."""

    changed: int = 0
    requeued: set[int] = field(default_factory=set)
    none_filter_existed: bool = False  # a "no filter" answer joined the row already there
    detached: bool = False  # a "calibration" answer: its frames left their nights (#114)


def apply_answers(conn: sqlite3.Connection, body: ReviewApply, now: str) -> Applied:
    """Group answers first, then merges (which delete rows), then filters and objects: a merge in
    the same Apply carries the answer along instead of leaving it looking for a vanished name."""
    out = Applied()
    changed = 0
    requeued = out.requeued
    # the rigs and filters to choose from do not change inside Apply: read once
    choices = (
        ({c.id: c for c in page.rig_choices(conn)}, {f.id: f for f in page.filter_choices(conn)})
        if body.gear
        else ({}, {})
    )
    for edit in body.gear:
        requeued.update(folders.answer_gear(conn, edit, now, choices))
        changed += 1
    for edit in body.typeless:
        requeued.update(folders.answer_typeless(conn, edit, now))
        changed += 1
    out.detached = any(edit.kind == TypeAnswer.CALIBRATION for edit in body.typeless)
    if out.detached:
        typeless_answer.rewrite_derived(conn)
    for edit in body.mosaics:
        _answer_mosaic(conn, edit, now)
        changed += 1
    requeued.update(lookalike.answer_all(conn, body.lookalikes, now))
    changed += len(body.lookalikes)
    for edit in body.filters:
        if edit.is_none and (none_id := _other_none_filter(conn, edit.id)) is not None:
            # board v82: not a refusal, the frames use the row already there
            requeued.update(gear.merge_filter(conn, edit.id, none_id, now, into_none=True))
            out.none_filter_existed = True
            changed += 1
            continue
        filter_requeued, written = answer_filter(conn, edit.id, edit, now)
        requeued.update(filter_requeued)
        changed += int(written)
    # objects' answers move no unnamed group in or out: read them once, not once per answer
    groups = (
        {g.key for g in unnamed.by_group(conn)}
        if any(e.key.startswith(page.FRAMES_KEY) for e in body.objects)
        else set()
    )
    for edit in body.objects:
        requeued.update(_answer_object(conn, edit, now, groups))
        changed += 1
    for edit in body.unclear:
        requeued.update(_answer_where(conn, edit, now))
        changed += 1
    for edit in body.undated:
        requeued.update(undated.declare(conn, edit.key, edit.night.isoformat(), now))
        changed += 1
    out.changed = changed + _answer_projects(conn, body)
    return out


def answer_gone(conn: sqlite3.Connection, body: ReviewApply, now: str) -> int:
    """The hours of frames left without files; how many answers were written. Before the others:
    its keys name objects, which an answer may rename."""
    for edit in body.gone:
        gone_frames.answer(conn, edit.key, decl.HoursAnswer(edit.answer), now)
    return len(body.gone)


def _answer_projects(conn: sqlite3.Connection, body: ReviewApply) -> int:
    """The first reading's question; a pair no longer asked is an old page."""
    answers = [(e.catalog_slug, e.rig_key, e.answer == "finished") for e in body.projects]
    if project_write.answer_all(conn, answers) < len(answers):
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    return len(answers)


def _other_none_filter(conn: sqlite3.Connection, filter_id: int) -> int | None:
    """Id of the "no filter" row other than this filter, or None when there is none."""
    row = conn.execute(
        "SELECT id FROM filters WHERE is_none = 1 AND id <> ?", (filter_id,)
    ).fetchone()
    return None if row is None else row["id"]


def answer_filter(
    conn: sqlite3.Connection, filter_id: int, edit: FilterCorrection, now: str
) -> tuple[list[int], bool]:
    """From both doors, the merge or the card with the bands. The flag says whether anything was
    written: an empty card is not."""
    if edit.merge_into is not None:
        return gear.merge_filter(conn, filter_id, edit.merge_into, now), True
    sent = edit.model_dump(exclude_unset=True, exclude={"id", "bands", "is_none", "merge_into"})
    fields = {k: v for k, v in sent.items() if k != "name" or v is not None}  # null empties
    bands = [b.model_dump() for b in edit.bands] if edit.bands is not None else None
    is_none = getattr(edit, "is_none", None)
    requeued = gear.declare_filter(conn, filter_id, fields, bands, is_none, now)
    return requeued, bool(fields) or bands is not None or is_none is not None


@contextmanager
def writing(conn: sqlite3.Connection) -> Iterator[None]:
    """All or nothing, and the refusals of the database or the rules become words a page can show,
    not failures. One home for Apply and for the Gear gestures."""
    photos_before = previews.in_use(conn)
    try:
        with transaction(conn):
            yield
            # a card, a part or a merge moves the rigs' numbers: written here, never on reading
            gear_numbers.write(conn)
    except Exception as err:
        refusal = _refusal(err)
        if refusal is None:
            raise
        raise refusal from err
    # a merge or rename leaves photos without a slot: gone after the commit, kept on a rollback
    previews.drop_unused_here(conn, photos_before)


# The refusals of the rules, as (status, code): words a page can show.
_REFUSALS: tuple[tuple[type[Exception], int, str], ...] = (
    (gear.MergeRefusedError, 422, "merge_refused"),  # [C RFC 9110 15.5.21: 422]
    (folders.NotAskedError, 422, "not_asked"),  # [C RFC 9110 15.5.21: 422]
    (decl.UnknownTargetError, 422, "unknown_target"),  # [C RFC 9110 15.5.21: 422]
    (rigs.NotOfKindError, 422, "not_of_kind"),  # [C RFC 9110 15.5.21: 422]
    (rigs.WrongKindError, 422, "wrong_kind"),  # [C RFC 9110 15.5.21: 422]
    (rig_wheel.PlacesError, 422, "places_do_not_fit"),  # [C RFC 9110 15.5.21: 422]
    (gear_create.SpellingTakenError, 409, "spelling_taken"),  # [C RFC 9110 15.5.10: 409]
    (rigs.RigExistsError, 409, "rig_exists"),  # [C RFC 9110 15.5.10: 409]
    (added_objects.OnlineNotFoundError, 409, "online_not_found"),  # [C RFC 9110 15.5.10: 409]
)


def _refusal(err: Exception) -> HTTPException | None:
    """`None` if the error is a failure of ours."""
    if isinstance(err, instrument_answer.FieldNotOfKindError):
        return instrument_answer.refused(err)
    for error_type, status, code in _REFUSALS:
        if isinstance(err, error_type):
            return HTTPException(status_code=status, detail={"code": code})
    # a `KeyError` is a `LookupError` but a failure of ours: a 404 would tell the user their
    # piece is not there
    if isinstance(err, LookupError) and not isinstance(err, KeyError):
        return HTTPException(status_code=404, detail={"code": "not_found"})
    if isinstance(err, sqlite3.IntegrityError):
        return HTTPException(status_code=409, detail={"code": constraint_code(err)})
    return None


def _answer_mosaic(conn: sqlite3.Connection, edit: MosaicEdit, now: str) -> None:
    """No frame is requeued: the answer itself writes the mosaic on the frames. A name the catalog
    knows as a designation goes to its entry: whoever writes `IC 405` means IC 405."""
    value = decl.MosaicAnswer.NO
    if edit.answer == decl.MosaicAnswer.YES:
        slug, name = object_answer.resolved(conn, None, (edit.name or "").strip())
        value = object_answer.target_value(slug, name)
    mosaic.write_answer(conn, edit.key, value, now)


def _answer_object(
    conn: sqlite3.Connection, edit: ObjectEdit, now: str, groups: Collection[str]
) -> list[int]:
    """The card's key says who writes: the found object's, or the group's of frames with no name
    and no sky. A key with neither head is a card that is not there."""
    if edit.key.startswith(page.FRAMES_KEY):
        key = edit.key.removeprefix(page.FRAMES_KEY)
        return folders.answer_unnamed(conn, key, edit, now, groups)
    if not edit.key.startswith(page.OBJECT_KEY):
        raise LookupError(f"scheda {edit.key}")
    object_key = edit.key.removeprefix(page.OBJECT_KEY)
    if edit.not_an_object:
        return object_answer.declare_not_an_object(conn, object_key, now)
    slug = _added(conn, edit.key, now) if edit.online else edit.slug
    return object_answer.declare_found(conn, object_key, slug=slug, name=edit.name, now=now)


def _added(conn: sqlite3.Connection, key: str, now: str) -> str:
    """Use these coordinates: Sesame's last answer for the card's name becomes an added object."""
    card = next((c for c in page.objects(conn)[0] if c.key == key), None)
    if card is None or not card.name:
        raise LookupError(f"scheda {key}")
    said = online_names.read(conn).get(online_names.key_of(card.name))
    return added_objects.add(conn, said if card.online.can_ask else None, now)


def _answer_where(conn: sqlite3.Connection, edit: CoordinatesEdit, now: str) -> list[int]:
    """Coordinates with no frame and a deleted site are checked before writing, or the declaration
    would point at nothing. The site's NAME is written, since ids are reused."""
    frames = places.frames_at(conn, edit.key, GroupReason.SITE_UNCLEAR)
    if not frames:
        raise LookupError(f"coordinate {edit.key}")
    site = conn.execute("SELECT name FROM sites WHERE id = ?", (edit.site_id,)).fetchone()
    if site is None:
        raise LookupError(f"sito {edit.site_id}")
    decl.declare_coordinates(conn, edit.key, site["name"], now)
    invalidate(conn, frames, StageName.GROUP)
    return frames


def constraint_code(err: sqlite3.IntegrityError) -> str:
    """The refusal code of an integrity error: name taken, "no filter" already there, or generic."""
    for needle, code in _CONSTRAINT_CODES.items():
        if needle in str(err):
            return code
    return "constraint_violated"
