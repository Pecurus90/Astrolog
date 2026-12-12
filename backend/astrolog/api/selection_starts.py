"""The selection's starts in Impostazioni (`docs/domini/selezione.md`, "Dove stanno"): per setup
and filter, the formula per setup; every group follows them until the page changes it."""

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from ..selection import starts
from ..selection.formula import ExpressionError, Measure
from ..selection.rules import Comparison, Kind, Rule, allowed
from . import work
from .deps import get_db
from .models_selection import ExpressionIn, ExpressionRefusal, RuleIn, RuleStartOut

router = APIRouter(prefix="/api/v1/selection/starts", tags=["selection"])
Key = Annotated[str, Query(max_length=500)]  # [T] three names and a focal length, with room


class StartFilterOut(BaseModel):
    """A filter of a setup in the selection's starts: its key, name, passband, FWHM unit."""

    key: str = Field(description="The filter's key for the other routes; '' without a filter.")
    name: str | None = Field(description="Null: frames without a filter.")
    passband: str | None
    arcsec: bool = Field(description="FWHM in arcseconds; false: in px, no sky scale.")


class StartSetupOut(BaseModel):
    """A setup in the selection's starts: its key, name, filters, and whether a start was saved."""

    key: str = Field(description="The setup's key for the other routes; it stays across scans.")
    name: str | None
    changed: bool = Field(description="A start or the formula saved here: Rimetti is on.")
    filters: list[StartFilterOut]


class StartSetupsOut(BaseModel):
    """Answer of `GET /selection/starts`: the setups with groups in the selection, with filters."""

    setups: list[StartSetupOut] = Field(description="The setups with a group in the selection.")


class StartRuleOut(BaseModel):
    """A setup and filter's start row on one measure, beside the app's own start."""

    measure: Measure
    enabled: bool
    kind: Kind
    comparison: Comparison
    amount: float = Field(description="k in Qn, or the value.")
    start: RuleStartOut = Field(description="The app's start, for the line under the row.")
    changed: bool = Field(description="Saved here, not the app's start.")


class StartExpressionOut(BaseModel):
    """A setup's saved discard formula: its text and whether it is on."""

    text: str
    enabled: bool


class StartRowsOut(BaseModel):
    """A setup and filter's start rows and the setup's formula, as read or just saved."""

    rules: list[StartRuleOut] = Field(description="In the board's order.")
    expression: StartExpressionOut | None = Field(description="The setup's; null: none.")


def _known(conn: sqlite3.Connection, rig: str, filter_key: str | None = None) -> None:
    """Refuses a setup (and filter) the selection does not hold: 404 `setup_not_found`."""
    if not starts.known(conn, rig, filter_key):
        raise HTTPException(status_code=404, detail={"code": "setup_not_found"})


def _rows(conn: sqlite3.Connection, rig: str, filter_key: str) -> StartRowsOut:
    """A setup and filter's start rules and its formula."""
    found = starts.starts(conn, rig, filter_key)
    said = found.expression
    return StartRowsOut(
        rules=[StartRuleOut(**r) for r in found.rules],
        expression=None if said is None else StartExpressionOut(text=said[0], enabled=said[1]),
    )


@router.get("", response_model=StartSetupsOut)
def selection_starts(conn: sqlite3.Connection = Depends(get_db)) -> StartSetupsOut:
    """The setups of the selection's groups with their filters. Not paged: one per setup and
    filter (ADR 0011)."""
    return StartSetupsOut(setups=[StartSetupOut(**s) for s in starts.setups(conn)])


@router.get("/rows", response_model=StartRowsOut)
def selection_start_rows(
    rig: Key, filter: Key, conn: sqlite3.Connection = Depends(get_db)
) -> StartRowsOut:
    """The rows of a setup and filter with the app's start beside, and the setup's formula.
    404 `setup_not_found`."""
    _known(conn, rig, filter)
    return _rows(conn, rig, filter)


@router.put("/rule", response_model=StartRowsOut)
def selection_start_rule(
    rig: Key, filter: Key, body: RuleIn, request: Request,
    conn: sqlite3.Connection = Depends(get_db),
) -> StartRowsOut:  # fmt: skip
    """Saves one row for the setup and filter; every group that follows it is judged again at
    once. 404 `setup_not_found`; 409 `worker_busy`; 422 `{code: "rule_not_allowed", measure}`."""
    _known(conn, rig, filter)
    rule = Rule(body.measure, body.enabled, body.kind, body.comparison, body.amount)
    if not allowed(rule):
        raise HTTPException(
            status_code=422, detail={"code": "rule_not_allowed", "measure": rule.measure}
        )
    work.busy(request.app.state)
    starts.save_rule(conn, rig, filter, rule)
    return _rows(conn, rig, filter)


@router.put("/expression", response_model=StartRowsOut)
def selection_start_expression(
    rig: Key, filter: Key, body: ExpressionIn, request: Request,
    conn: sqlite3.Connection = Depends(get_db),
) -> StartRowsOut:  # fmt: skip
    """Saves the setup's formula, for every filter (`filter` only picks the rows answered); a
    blank text leaves none. 404 `setup_not_found`; 409 `worker_busy`; 422 `ExpressionRefusal`."""
    _known(conn, rig, filter)
    work.busy(request.app.state)
    try:
        starts.save_expression(conn, rig, body.text, body.enabled)
    except ExpressionError as err:
        refusal = ExpressionRefusal(code="expression", problem=err.problem, word=err.word)
        raise HTTPException(status_code=422, detail=refusal.model_dump(mode="json")) from err
    return _rows(conn, rig, filter)


@router.delete("", response_model=StartSetupsOut)
def selection_starts_reset(
    rig: Key, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> StartSetupsOut:
    """Rimetti i valori di partenza: every filter of the setup and its formula back to the app's
    starts; the rows a group changed on the page stay. 404 `setup_not_found`; 409 `worker_busy`."""
    _known(conn, rig)
    work.busy(request.app.state)
    starts.reset(conn, rig)
    return selection_starts(conn)
