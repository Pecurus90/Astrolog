"""The report of a period over HTTP: its numbers, the periods it is asked of, how it looks."""

import sqlite3
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query

from ..db.transaction import transaction
from ..research import period_report, report_template
from ..research.period_report import Period, PeriodReport
from ..research.report_template import ReportTemplate
from .deps import get_db

router = APIRouter(prefix="/api/v1/research/report", tags=["research"])


@router.get("", response_model=PeriodReport)
def read_report(
    first: date = Query(description="The first night, counted."),
    last: date = Query(description="The last night, counted."),
    station: str | None = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> PeriodReport:
    """What was measured from a night to another, from a station or from all: counts by station and
    in all, how good the places are, the objects, the circulars. An object out of the counts is in
    none. 422 `backwards`: it ends before it begins."""
    if last < first:
        raise HTTPException(status_code=422, detail={"code": "backwards"})
    return period_report.report(conn, first, last, station)


@router.get("/periods", response_model=list[Period])
def read_periods(conn: sqlite3.Connection = Depends(get_db)) -> list[Period]:
    """The periods a report is asked of without writing the dates, as they are tonight at home."""
    return period_report.periods(conn)


@router.get("/template", response_model=ReportTemplate)
def read_template(conn: sqlite3.Connection = Depends(get_db)) -> ReportTemplate:
    """How the user's report looks; the factory's until they change it."""
    return report_template.read(conn)


@router.put("/template", response_model=ReportTemplate)
def write_template(
    body: ReportTemplate, conn: sqlite3.Connection = Depends(get_db)
) -> ReportTemplate:
    """The template in place of the one there was, with its logo made small. 422 `not_a_logo`: it is
    not a PNG or a JPEG, or is too large."""
    try:
        with transaction(conn):
            report_template.write(conn, body)
    except ValueError as e:
        raise HTTPException(status_code=422, detail={"code": "not_a_logo"}) from e
    return report_template.read(conn)
