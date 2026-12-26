"""N.I.N.A. live (notte-col-plugin.md par. 8): the status every few seconds and the last frame's
picture. No queue on the plugin's side: only the last of each counts."""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.concurrency import run_in_threadpool

from ..clock import now_iso
from ..db.connect import connect
from ..db.transaction import transaction
from ..spine import live_picture, live_status
from .body import read_capped
from .deps import get_db
from .models_live import Heard, SentStatus

router = APIRouter(prefix="/api/v1", tags=["control tower"])
# The largest id SQLite holds.
_BIGGEST = 2**63 - 1  # [C SQLite datatypes: INTEGER, up to 8 bytes signed]
# OpenAPI request body of the picture.
_JPEG_BODY = {
    "requestBody": {
        "required": True,
        "content": {"image/jpeg": {"schema": {"type": "string", "format": "binary"}}},
    }
}


@router.post("/stanotte/vivo", response_model=Heard)
def take_status(body: SentStatus, conn: sqlite3.Connection = Depends(get_db)) -> Heard:
    """What N.I.N.A. does now, over the setup's last status. Unknown or wrong values are kept as
    text or as null, never refused. A new object, a flip and the guide star lost or found, seen
    against the status before, go in the night's diary."""
    if body.setup_id is None:
        return Heard(kept=False)
    with transaction(conn):
        kept = live_status.arrive(conn, body.status(body.setup_id, now_iso()), body.project_id)
    return Heard(kept=kept)


@router.post("/stanotte/miniatura", response_model=Heard, openapi_extra=_JPEG_BODY)
async def take_picture(
    request: Request,
    setup_id: int = Query(le=_BIGGEST),
    frame_id: str = Query(alias="posa_id"),
) -> Heard:
    """The last frame's picture, the body a JPEG; `posa_id` the `id` of `/stanotte/pose`, which may
    come later. 413 `too_large` past 2 MB; 422 `not_a_jpeg`."""
    raw = await read_capped(request, live_picture.MAX_BYTES)
    if not live_picture.is_jpeg(raw):
        raise HTTPException(status_code=422, detail={"code": "not_a_jpeg"})
    db_path = request.app.state.db_path
    return await run_in_threadpool(_put, db_path, setup_id, frame_id, raw)


def _put(db_path: str, setup_id: int, frame_id: str, jpeg: bytes) -> Heard:
    """On a connection of its own, off the event loop."""
    conn = connect(db_path)
    try:
        with transaction(conn):
            return Heard(kept=live_picture.put(conn, setup_id, frame_id, jpeg, now_iso()))
    finally:
        conn.close()


# [C RFC 9110 15.3.1: 200 OK]
@router.get(
    "/tower/{setup_id}/picture",
    response_class=Response,
    responses={200: {"content": {"image/jpeg": {}}}},
)
def picture_of_card(setup_id: int, conn: sqlite3.Connection = Depends(get_db)) -> Response:
    """The picture of the setup's last frame, as N.I.N.A. stretched it. 404 `no_picture`."""
    jpeg = live_picture.read(conn, setup_id)
    if jpeg is None:
        raise HTTPException(status_code=404, detail={"code": "no_picture"})
    headers = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}
    return Response(content=jpeg, media_type="image/jpeg", headers=headers)
