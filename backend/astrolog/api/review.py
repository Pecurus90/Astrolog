"""Apply writes only the answers: seeing a question does not close it (ADR 0014, S4)."""

import json
import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import asdict
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query, Request

from ..clock import now_iso
from ..db import config
from ..pipeline import night_measures
from ..selection import gone as gone_reader
from ..selection import rewrite as selection_rewrite
from ..site_of import home_tonight
from ..spine import frame_proofs, project_ahead, project_read
from ..spine import mosaic_proposals as mosaic_reader
from ..spine import signature_page as gear_reader
from ..spine import typeless as typeless_reader
from ..spine.stages import StageName
from ..vocab.filters import Passband
from . import lookalike, work
from . import review_page as page
from . import review_write as write
from .deps import get_db
from .models_page import page_of
from .models_review import (
    FilterOut,
    ProjectOffer,
    ReviewOut,
    ReviewSectionKey,
    ReviewSectionOut,
    SettledObjects,
)
from .models_review_apply import ReviewApplied, ReviewApply
from .models_review_groups import (
    FrameRig,
    GearSignature,
    GoneFrames,
    MosaicCandidate,
    TypelessFolder,
)
from .scan import sky_follows

router = APIRouter(prefix="/api/v1", tags=["review"])


def unanswered(rows: Iterable[Mapping[str, Any]]) -> int:
    """An answered group stays on the page, so one can change one's mind, but it is no longer
    something to confirm."""
    return sum(1 for r in rows if r["answer"] is None)


# Only filters with an unknown band: counting the others' frames would grow with the archive.
# Copies and frames set aside out, spelled out: composed SQL is one less safety hold.
_FILTERS = """
SELECT fi.*, (SELECT COUNT(*) FROM frames f
              WHERE f.copy_of IS NULL AND f.set_aside IS NULL AND f.filter_id = fi.id) AS frames
FROM filters fi WHERE fi.passband = ?
"""


@router.get("/review", response_model=ReviewOut)
def review(conn: sqlite3.Connection = Depends(get_db)) -> ReviewOut:
    """The open questions about what the scan found, and the objects."""
    bands = page.bands_by_filter(conn)
    # the most used first
    rows = conn.execute(_FILTERS, (Passband.UNKNOWN,)).fetchall()
    rows.sort(key=lambda r: (-r["frames"], r["name"]))
    asked = json.dumps([r["id"] for r in rows])
    narrow = ("AND f.filter_id IN (SELECT value FROM json_each(?))", (asked,))
    proofs = frame_proofs.of(conn, "f.filter_id", where=narrow[0], args=narrow[1])
    subjects = page.subjects_by(conn, "f.filter_id", *narrow)
    filters = [
        FilterOut(
            id=r["id"],
            name=r["name"],
            brand=r["brand"],
            model=r["model"],
            passband=r["passband"],
            is_none=bool(r["is_none"]),
            bands=bands.get(r["id"], []),
            frames=r["frames"],
            subjects=subjects.get(r["id"], []),
            rigs=[FrameRig(**asdict(g)) for g in proofs.get(r["id"], frame_proofs.Proofs()).rigs],
        )
        for r in rows
    ]

    objects, settled = page.objects(conn)
    unclear = page.unclear_coordinates(conn)
    gear_rows = gear_reader.by_signature(conn)
    typeless_rows = typeless_reader.by_folder(conn)
    undated_rows = page.undated_folders(conn)
    gone = [GoneFrames(**asdict(g)) for g in gone_reader.by_object(conn)]
    mosaic_rows = mosaic_reader.candidates(conn)
    mosaics = [MosaicCandidate(**asdict(m)) for m in mosaic_rows]
    pairs = lookalike.lookalikes(conn)
    offers = [ProjectOffer(**o) for o in project_read.offers(conn)]
    later = config.read(conn).offers_later_at is not None
    # Seeing a question is not answering it: each counts until answered. In the page's order
    # (frontend `sezioniDaConfermare.ts`).
    counts: dict[ReviewSectionKey, int] = {
        # one question over many rows (tavola v72); "Decido dopo" closes it, or it never ends
        "projects": 0 if later else min(len(offers), 1),
        "lookalikes": len(pairs),
        "filters": len(filters),
        # a card counts until every part it asks is answered
        "gear": sum(1 for g in gear_rows if not g["complete"]),
        "objects": sum(1 for o in objects if page.asks(o)),
        "typeless": unanswered(typeless_rows),
        "unclear": sum(1 for p in unclear if p.site is None),
        "undated": sum(1 for u in undated_rows if u.answer is None),
        "gone": sum(1 for g in gone if g.answer is None),
        # a mosaic's no closes it too, or a wrong proposal could only be silenced by accepting it
        "mosaics": sum(1 for m in mosaic_rows if m.answer is None),
    }
    sections = [ReviewSectionOut(key=k, count=n) for k, n in counts.items() if n]
    to_confirm = sum(counts.values())
    return ReviewOut(
        projects=offers,
        projects_later=later,
        lookalikes=pairs,
        filters=filters,
        filter_choices=page.filter_choices(conn),
        rig_choices=page.rig_choices(conn),
        objects=objects,
        settled_objects=len(settled),
        unclear=unclear,
        gear=[GearSignature(**g) for g in gear_rows],
        optics_choices=page.optics_choices(conn),
        typeless=[TypelessFolder(**g) for g in typeless_rows],
        undated=undated_rows,
        gone=gone,
        mosaics=mosaics,
        empty=_empty(conn),
        to_confirm=to_confirm,
        sections=sections,
    )


# Why the archive has no frames: no folders, folders unread, or nothing found; NULL with frames.
_EMPTY = """
SELECT CASE
  WHEN EXISTS (SELECT 1 FROM frames) THEN NULL
  WHEN NOT EXISTS (SELECT 1 FROM pipeline_roots WHERE retired_at IS NULL) THEN 'no_folders'
  WHEN EXISTS (SELECT 1 FROM pipeline_roots f WHERE f.retired_at IS NULL AND NOT EXISTS
    (SELECT 1 FROM pipeline_scans r WHERE r.root_id = f.id AND r.status = 'ok')) THEN 'unread'
  ELSE 'no_frames'
END
"""


def _empty(conn: sqlite3.Connection) -> Literal["no_folders", "unread", "no_frames"] | None:
    """Without frames, why: the gesture differs, choosing folders or reading them (Issue #20)."""
    return conn.execute(_EMPTY).fetchone()[0]


@router.get("/review/objects/settled", response_model=SettledObjects)
def settled_objects(
    limit: int = Query(50, ge=1, le=500),  # [T]
    offset: int = Query(0, ge=0),
    conn: sqlite3.Connection = Depends(get_db),
) -> SettledObjects:
    """The objects the app knows, with nothing to choose, in pages, in the page's order."""
    _, settled = page.objects(conn)
    return SettledObjects(**page_of(settled, limit, offset))


@router.post("/review/apply", response_model=ReviewApplied)
def apply(
    body: ReviewApply, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> ReviewApplied:
    """The answers become rules, and the work restarts on the frames they concern. All of them are
    written together or none is.

    409 `worker_busy`; 404 `not_found` if what an answer points to no longer exists or is no
    longer asked (an old page); 422 `unknown_target` for a catalog slug that does not exist or a
    rig the page does not offer; 422 `merge_refused`; 422 `model_contradicts_bands` for a filter
    model with bands not its own; 409 `name_taken` if a filter answer collides with another
    filter's name. "No filter" said when that row exists joins it (`none_filter_existed`)."""
    state = request.app.state
    work.busy(state)
    now = now_iso()
    with write.writing(conn):
        gone = write.answer_gone(conn, body, now)
        done = write.apply_answers(conn, body, now)
    if done.detached:
        # detached frames: no stage takes them again, their nights' measures go now (#114);
        # after the write block, the rebuild opens its own transaction
        night_measures.rebuild(conn)
    if done.detached or body.gone:
        selection_rewrite.rewrite(conn)  # out of their selection group too, and of the hours
        state.behind.refresh_previews()  # and a group's reference with them (ADR 0051)
    if body.unclear:  # "these coordinates are that site": its sky from the frames follows
        sky_follows(request)
    if body.projects:  # a project born from In corso: its group and next night, after the write
        project_ahead.follow(conn, home_tonight(conn))
        conn.commit()
    # without frames to redo the worker is not taken for nothing
    started = bool(done.requeued) and work.after(state, _stages_touched(body))
    return ReviewApplied(
        changed=gone + done.changed,
        requeued=len(done.requeued),
        run_started=started,
        none_filter_existed=done.none_filter_existed,
    )


def _stages_touched(body: ReviewApply) -> set[StageName]:
    """An answer on objects alone changes nothing upstream, but a MIXED answer needs both stages,
    in this order, or the object answer would wait for someone to click Start."""
    wanted: set[StageName] = set()
    if body.lookalikes or body.filters:
        wanted.add(StageName.NORMALIZE)
    if body.gear:
        wanted.add(StageName.NORMALIZE)  # they change the filter or the rig of their frames
    if body.typeless:
        # their sky is back or hidden (`frame_sky`): its focal, name and night follow the graph
        wanted.add(StageName.NORMALIZE)
    if body.undated:
        wanted.add(StageName.GROUP)  # only the night changes
    if body.objects:
        wanted.add(StageName.IDENTIFY)
    elif body.unclear:
        # a place answer changes only where those frames sit: the last stage is enough
        wanted.add(StageName.GROUP)
    return wanted
