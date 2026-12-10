"""The Selection of frames (`docs/domini/selezione.md`): reads what `selection.rewrite` wrote,
and the user's gestures, each followed by the rewrite."""

import sqlite3
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import StringConstraints

from ..clock import now_iso
from ..selection import files, gestures, read, view
from ..selection.formula import ExpressionError, parse
from ..selection.rewrite import EXPRESSION_RULE
from ..selection.rules import Rule, allowed
from . import work
from .deps import get_db
from .models_selection import (
    EXPRESSION_LENGTH,
    ChoiceIn,
    ChoiceOut,
    DeleteIn,
    DeletionFolderOut,
    DeletionPlanOut,
    DraftIn,
    ExpressionCheckOut,
    ExpressionOut,
    ExpressionRefusal,
    FilesOutcomeOut,
    FrameFailureOut,
    FramesIn,
    RootTrashIn,
    RuleOut,
    SelectionFrameOut,
    SelectionGroupDetailOut,
    SelectionGroupOut,
    SelectionGroupsOut,
    StatOut,
)
from .models_selection_view import SelectionChartOut, SelectionViewOut

router = APIRouter(prefix="/api/v1/selection", tags=["selection"])
NightDate = Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}$")]


def _found(conn: sqlite3.Connection, key: str) -> read.GroupRow:
    """The selection group of a page key; 404 `group_not_found`."""
    keys = gestures.keys_of(key)
    found = None if keys is None else read.group(conn, keys)
    if found is None:
        raise HTTPException(status_code=404, detail="group_not_found")
    return found


@router.get("/groups", response_model=SelectionGroupsOut)
def selection_groups(
    night: Annotated[list[NightDate], Query(max_length=366)] = [],  # noqa: B006
    conn: sqlite3.Connection = Depends(get_db),
) -> SelectionGroupsOut:
    """Every group of the selection, or those with a frame in the `night` evenings given. Not
    paged: a group per object, setup, filter and exposure, it grows with the setups, not the
    frames (ADR 0011)."""
    return SelectionGroupsOut(
        groups=[SelectionGroupOut(**g.summary()) for g in read.groups(conn, night)]
    )


@router.get("/group", response_model=SelectionGroupDetailOut)
def selection_group(
    key: str, conn: sqlite3.Connection = Depends(get_db)
) -> SelectionGroupDetailOut:
    """One group: its rows (the draft's when there is one) with their written bound or why they are
    silent, the formula, the stats, every frame with its state, the draft's beside and why. Not
    paged: the chart draws the whole group (ADR 0011). 404 `group_not_found`."""
    found = _found(conn, key)
    written = read.expression(conn, found)
    return SelectionGroupDetailOut(
        group=SelectionGroupOut(**found.summary()),
        rules=[RuleOut(**r) for r in read.rules(conn, found)],
        expression_discards=read.discards(conn, found).get(EXPRESSION_RULE, 0),
        expression=None if written is None else ExpressionOut(
            text=written.text, enabled=written.enabled, origin=written.origin
        ),
        stats=[StatOut(**dict(s)) for s in read.stats(conn, found)],
        frames=[SelectionFrameOut(**f) for f in read.frames(conn, found)],
    )  # fmt: skip


@router.get("/expression", response_model=ExpressionCheckOut)
def selection_expression(
    text: Annotated[str, Query(max_length=EXPRESSION_LENGTH)],
) -> ExpressionCheckOut:
    """Reads a formula while it is typed, writing nothing: the board's problem and its word, or
    null when it reads. The draft takes it only once it reads."""
    try:
        parse(text)
    except ExpressionError as err:
        return ExpressionCheckOut(problem=err.problem, word=err.word)
    return ExpressionCheckOut(problem=None, word="")


@router.get("/view", response_model=SelectionViewOut)
def selection_view(
    night: Annotated[list[NightDate], Query(max_length=366)] = [],  # noqa: B006
    conn: sqlite3.Connection = Depends(get_db),
) -> SelectionViewOut:
    """The page for the `night` evenings chosen (none: the last with frames): the calendar, the
    summary per object and setup, Da scartare, what remains, In "scartate" per folder, the filter
    tabs. Sums of the written states, sizes and exposures of the chosen frames; no bound redone."""
    return SelectionViewOut(**view.view(conn, night))


@router.get("/frames", response_model=SelectionChartOut)
def selection_chart(
    tab: str,
    night: Annotated[list[NightDate], Query(max_length=366)] = [],  # noqa: B006
    conn: sqlite3.Connection = Depends(get_db),
) -> SelectionChartOut:
    """The chart of one filter tab (`tab` from `GET /view`) in the chosen nights: its groups and
    every frame with its group, by start time. Not paged, like the group (ADR 0011). 404
    `tab_not_found`."""
    found = view.chart(conn, night, tab)
    if found is None:
        raise HTTPException(status_code=404, detail="tab_not_found")
    return SelectionChartOut(**found)


@router.put("/frames/{frame_id}/choice", response_model=ChoiceOut)
def selection_choice(
    frame_id: int, body: ChoiceIn, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> ChoiceOut:
    """Scarta, Tieni, or null to take the hand back; it wins over the rows and holds across scans.
    409 `worker_busy`; 404 `frame_not_found`: not a frame of the selection."""
    work.busy(request.app.state)
    picked = None if body.choice is None else gestures.Choice(body.choice)
    if not gestures.set_choice(conn, frame_id, picked, now_iso()):
        raise HTTPException(status_code=404, detail="frame_not_found")
    state = conn.execute(
        "SELECT state FROM selection_frames WHERE frame_id = ? AND draft = 0", (frame_id,)
    ).fetchone()
    return ChoiceOut(frame_id=frame_id, state=state["state"])


@router.put("/group/draft", response_model=SelectionGroupOut)
def selection_draft(
    key: str, body: DraftIn, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> SelectionGroupOut:
    """Replaces the group's draft; the frames change only at Applica. 404 `group_not_found`;
    409 `worker_busy`; 422 `ExpressionRefusal` for a formula that does not read;
    422 `{code: "rule_not_allowed", measure}` for a row the board does not have (eccentricity
    downward, the object's altitude upward, a relative row without its k); 422
    `{code: "rule_repeated", measure}` for a row given twice. A null `expression` keeps the
    draft's formula."""
    found = _found(conn, key)
    rules = [Rule(r.measure, r.enabled, r.kind, r.comparison, r.amount) for r in body.rules]
    seen: set[str] = set()
    for rule in rules:
        if not allowed(rule):
            raise HTTPException(
                status_code=422, detail={"code": "rule_not_allowed", "measure": rule.measure}
            )
        if rule.measure in seen:
            raise HTTPException(
                status_code=422, detail={"code": "rule_repeated", "measure": rule.measure}
            )
        seen.add(rule.measure)
    work.busy(request.app.state)
    said = body.expression
    expression = None if said is None else (said.text, said.enabled)
    try:
        gestures.save_draft(conn, found.keys, gestures.Draft(rules, expression))
    except ExpressionError as err:
        refusal = ExpressionRefusal(code="expression", problem=err.problem, word=err.word)
        raise HTTPException(status_code=422, detail=refusal.model_dump(mode="json")) from err
    return _summary(conn, found)


@router.post("/group/apply", response_model=SelectionGroupOut)
def selection_apply(
    key: str, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> SelectionGroupOut:
    """Applica: the draft becomes the group's rows. 404 `group_not_found`; 409 `worker_busy`."""
    found = _found(conn, key)
    work.busy(request.app.state)
    gestures.apply(conn, found.keys)
    return _summary(conn, found)


@router.delete("/group/draft", response_model=SelectionGroupOut)
def selection_cancel(
    key: str, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> SelectionGroupOut:
    """Annulla: the draft goes. 404 `group_not_found`; 409 `worker_busy`."""
    found = _found(conn, key)
    work.busy(request.app.state)
    gestures.cancel(conn, found.keys)
    return _summary(conn, found)


@router.delete("/group/rules", response_model=SelectionGroupOut)
def selection_restore(
    key: str, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> SelectionGroupOut:
    """Ripristina: the group goes back to the setup's rows, draft included. 404 `group_not_found`;
    409 `worker_busy`."""
    found = _found(conn, key)
    work.busy(request.app.state)
    gestures.restore(conn, found.keys)
    return _summary(conn, found)


@router.post("/frames/move", response_model=FilesOutcomeOut)
def selection_move(
    body: FramesIn, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> FilesOutcomeOut:
    """Sposta in "scartate": every file of each frame to `<root>/scartate/<same path>`, never over
    another file. Out of hours and counts everywhere until Riporta. 409 `worker_busy`; a frame
    that fails is in `failed` with why (`exists`, `other_disk`, `read_only`, `in_use`,
    `detached`, `missing`, `not_in_selection`)."""
    work.busy(request.app.state)
    return _outcome(files.move_out(conn, body.frame_ids, now_iso()))


@router.post("/frames/return", response_model=FilesOutcomeOut)
def selection_return(
    body: FramesIn, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> FilesOutcomeOut:
    """Riporta indietro: each file back where it was; a vanished folder is made again, a taken
    place is `exists`. 409 `worker_busy`; `not_moved` for a frame not in "scartate"."""
    work.busy(request.app.state)
    return _outcome(files.bring_back(conn, body.frame_ids))


@router.post("/frames/deletion-plan", response_model=DeletionPlanOut)
def selection_deletion_plan(
    body: FramesIn, conn: sqlite3.Connection = Depends(get_db)
) -> DeletionPlanOut:
    """What Elimina would delete, for the confirmation: only frames in "scartate", their size,
    folders, and whether each root has the computer's trash (asked to its disk now; in doubt,
    none). Writes nothing."""
    return _plan(conn, files.deletion_plan(conn, body.frame_ids))


@router.post("/frames/delete", response_model=FilesOutcomeOut)
def selection_delete(
    body: DeleteIn, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> FilesOutcomeOut:
    """Elimina dal disco the frames in "scartate": to the trash where the confirmation said so,
    else for good. 409 `worker_busy`; 409 `{code: "trash_changed", plan}` when a root's trash
    is not the confirmed one: nothing is deleted, ask again with the new plan."""
    work.busy(request.app.state)
    confirmed = {r.root_id: r.trash for r in body.trash}
    try:
        done = _outcome(files.delete(conn, body.frame_ids, confirmed, now_iso()))
    except files.TrashChangedError as err:
        plan = _plan(conn, err.plan).model_dump(mode="json")
        raise HTTPException(
            status_code=409, detail={"code": "trash_changed", "plan": plan}
        ) from err
    request.app.state.behind.refresh_previews()  # a reference deleted: the group's pictures
    return done


def _outcome(out: files.Outcome) -> FilesOutcomeOut:
    """A file gesture's outcome for the API (move, return or delete): frames done, failures,
    bytes, folders, trash or gone."""
    return FilesOutcomeOut(
        done=out.done,
        failed=[FrameFailureOut(frame_id=f, reason=r) for f, r in out.failed.items()],
        size_bytes=out.size,
        folders=len(out.folders),
        to_trash=out.to_trash,
        forever=out.forever,
    )


def _plan(conn: sqlite3.Connection, plan: files.Plan) -> DeletionPlanOut:
    """What Elimina would delete, for the confirmation: frames, bytes, full folder paths, trash."""
    paths = dict(conn.execute("SELECT id, path FROM pipeline_roots").fetchall())
    return DeletionPlanOut(
        frames=plan.frames,
        size_bytes=plan.size,
        folders=[
            DeletionFolderOut(root_id=root, path=str(Path(paths[root]) / folder), frames=n,
                              size_bytes=b, trash=plan.trash[root])
            for root, folder, n, b in plan.folders
        ],
        trash=[RootTrashIn(root_id=r, trash=t) for r, t in sorted(plan.trash.items())],
        forever=plan.forever,
    )  # fmt: skip


def _summary(conn: sqlite3.Connection, before: read.GroupRow) -> SelectionGroupOut:
    """A group's summary read again after a write; the one before if the group is gone."""
    after = read.group(conn, before.keys)
    return SelectionGroupOut(**(after or before).summary())
