"""A site's horizon routes: the N.I.N.A. file, the table of points and the margin (planner.md,
"L'orizzonte del sito"). Each answers the site as it now is; the projects follow at once."""

import sqlite3
from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.concurrency import run_in_threadpool

from ..db.connect import connect
from ..db.transaction import transaction
from ..ephemeris.edges import Edge, EdgePoint
from ..ephemeris.horizon import HorizonError
from ..spine import site_horizon
from .deps import get_db
from .models_site import MarginPut, PointPut, SiteOut
from .sites import site_out, site_row

router = APIRouter(prefix="/api/v1", tags=["sites"])

_HORIZON = "/sites/{site_id}/horizon"  # route of a site's horizon file
_FILE_NAME = Query(min_length=1, max_length=120)  # [T] as a project name (models_projects)
# A direction in a query, degrees.
_AZIMUTH = Query(ge=0, lt=360)  # [C azimuth, a full turn]
# OpenAPI request body of an import: the file's raw text, required.
_TEXT_BODY = {
    "requestBody": {
        "required": True,
        "content": {"text/plain": {"schema": {"type": "string", "format": "binary"}}},
    }
}

type _Put = Callable[[sqlite3.Connection, int, str, bytes], None]


@router.put(_HORIZON, response_model=SiteOut, openapi_extra=_TEXT_BODY)
async def put_horizon(site_id: int, request: Request, name: str = _FILE_NAME) -> SiteOut:
    """Imports or replaces the site's horizon file: the body is the N.I.N.A. file itself
    (`.hrz`, UTF-8 or UTF-16 with its mark), `name` its file name. Returns the site as it now is.

    413 `too_large` past 256 KiB; 422 `horizon_unreadable` with fewer than two azimuth-altitude
    pairs; 404 `site_not_found`."""
    return await _import(site_horizon.put, site_id, request, name)


@router.put(_HORIZON + "/points", response_model=SiteOut, openapi_extra=_TEXT_BODY)
async def put_horizon_points(site_id: int, request: Request, name: str = _FILE_NAME) -> SiteOut:
    """Imports or replaces the site's table of points: the body is its text, `azimuth; altitude;
    low|high` lines (`basso|alto` too) or `azimuth lowest highest`, separated by semicolon, tab,
    comma or space. Returns the site as it now is.

    413 `too_large` past 256 KiB; 422 `horizon_unreadable` when no edge has two points or one has
    a single point; 404 `site_not_found`."""
    return await _import(site_horizon.put_table, site_id, request, name)


async def _import(put: _Put, site_id: int, request: Request, name: str) -> SiteOut:
    """The body read up to the cap, then written off the event loop."""
    raw = bytearray()
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > site_horizon.MAX_BYTES:
            raise HTTPException(status_code=413, detail={"code": "too_large"})
    db_path = request.app.state.db_path
    return await run_in_threadpool(_put, db_path, put, site_id, name, bytes(raw))


def _put(db_path: str, put: _Put, site_id: int, name: str, raw: bytes) -> SiteOut:
    """Its own connection, off the event loop, like every streamed body."""
    conn = connect(db_path)
    try:
        with transaction(conn):
            row = site_row(conn, site_id)
            try:
                put(conn, row["id"], name, raw)
            except HorizonError as err:
                raise HTTPException(status_code=422, detail={"code": "horizon_unreadable"}) from err
        return site_out(site_row(conn, site_id))
    finally:
        conn.close()


@router.delete(_HORIZON, response_model=SiteOut)
def delete_horizon(site_id: int, conn: sqlite3.Connection = Depends(get_db)) -> SiteOut:
    """Takes the horizon file away; the table of points stays. Returns the site as it now is.

    404 `site_not_found`."""
    with transaction(conn):
        site_horizon.remove(conn, site_row(conn, site_id)["id"])
    return site_out(site_row(conn, site_id))


@router.delete(_HORIZON + "/points", response_model=SiteOut)
def delete_horizon_points(site_id: int, conn: sqlite3.Connection = Depends(get_db)) -> SiteOut:
    """Takes the whole table of points away; the horizon file stays. Returns the site as it now
    is.

    404 `site_not_found`."""
    with transaction(conn):
        site_horizon.remove_table(conn, site_row(conn, site_id)["id"])
    return site_out(site_row(conn, site_id))


@router.put(_HORIZON + "/point", response_model=SiteOut)
def put_horizon_point(
    site_id: int, body: PointPut, conn: sqlite3.Connection = Depends(get_db)
) -> SiteOut:
    """Puts one point in the site's table, in place of the one of its edge in that direction: the
    undo of a removal. Returns the site as it now is.

    404 `site_not_found`; 404 `horizon_point_not_found` when the site has no table; 409
    `horizon_last_points`: it would be alone on its edge, and a line needs two."""
    point = EdgePoint(body.azimuth_deg, body.altitude_deg, body.edge)
    with transaction(conn):
        site_row(conn, site_id)
        try:
            site_horizon.put_point(conn, site_id, point)
        except site_horizon.NoSuchPointError as err:
            raise _no_point() from err
        except site_horizon.LastPointsError as err:
            raise _last_points() from err
    return site_out(site_row(conn, site_id))


@router.delete(_HORIZON + "/point", response_model=SiteOut)
def delete_horizon_point(
    site_id: int,
    edge: Edge,
    azimuth_deg: float = _AZIMUTH,
    conn: sqlite3.Connection = Depends(get_db),
) -> SiteOut:
    """Takes one wrong point out of the site's table. Returns the site as it now is.

    404 `site_not_found`, or `horizon_point_not_found`: no such point; 409
    `horizon_last_points`: its edge has only two, and a line needs them."""
    with transaction(conn):
        site_row(conn, site_id)
        try:
            site_horizon.remove_point(conn, site_id, azimuth_deg, edge)
        except site_horizon.NoSuchPointError as err:
            raise _no_point() from err
        except site_horizon.LastPointsError as err:
            raise _last_points() from err
    return site_out(site_row(conn, site_id))


def _no_point() -> HTTPException:
    """404 `horizon_point_not_found`."""
    return HTTPException(status_code=404, detail={"code": "horizon_point_not_found"})


def _last_points() -> HTTPException:
    """409 `horizon_last_points`."""
    return HTTPException(status_code=409, detail={"code": "horizon_last_points"})


@router.put(_HORIZON + "/margin", response_model=SiteOut)
def put_horizon_margin(
    site_id: int, body: MarginPut, conn: sqlite3.Connection = Depends(get_db)
) -> SiteOut:
    """The degrees kept above the site's low edge and under its high one. Returns the site as it
    now is.

    404 `site_not_found`; 422 outside `margin_range` (`GET /sites`)."""
    with transaction(conn):
        site_row(conn, site_id)
        site_horizon.set_margin(conn, site_id, body.margin_deg)
    return site_out(site_row(conn, site_id))
