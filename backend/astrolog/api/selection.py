"""The Selection of frames (`docs/domini/selezione.md`): reads what `selection.rewrite` wrote,
and the user's gestures, each followed by the rewrite."""

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import StringConstraints

from ..clock import now_iso
from ..selection import gestures, read
from ..selection.formula import ExpressionError
from ..selection.rules import Rule, allowed
from . import work
from .deps import get_db
from .models_selection import (
    ChoiceIn,
    ChoiceOut,
    DraftIn,
    ExpressionOut,
    ExpressionRefusal,
    RuleOut,
    SelectionFrameOut,
    SelectionGroupDetailOut,
    SelectionGroupOut,
    SelectionGroupsOut,
    StatOut,
)

router = APIRouter(prefix="/api/v1/selection", tags=["selection"])
NightDate = Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}$")]


def _found(conn: sqlite3.Connection, key: str) -> read.GroupRow:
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
        expression=None if written is None else ExpressionOut(
            text=written.text, enabled=written.enabled, origin=written.origin
        ),
        stats=[StatOut(**dict(s)) for s in read.stats(conn, found)],
        frames=[SelectionFrameOut(**f) for f in read.frames(conn, found)],
    )  # fmt: skip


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


def _summary(conn: sqlite3.Connection, before: read.GroupRow) -> SelectionGroupOut:
    after = read.group(conn, before.keys)
    return SelectionGroupOut(**(after or before).summary())
