"""A frame's preview picture for the Selezione page (ADR 0051): the file the pipeline wrote,
served as it is; nothing is drawn here."""

import hashlib
import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from .. import frame_previews
from ..frame_previews import View
from .deps import get_db

router = APIRouter(prefix="/api/v1/selection", tags=["selection"])

# A frame's written preview at a version: its file fingerprint, own curve and group curve.
_ROW = (
    "SELECT p.fingerprint, v.curve, v.same_curve FROM pipeline_frames AS p"
    " JOIN pipeline_previews AS v ON v.frame_id = p.id"
    " WHERE p.id = ? AND v.version = ? AND v.outcome = 'written'"
)


# [C RFC 9110 15.3.1: 200 OK]
@router.get(
    "/frames/{frame_id}/preview/{view}",
    response_class=Response,
    responses={200: {"content": {"image/webp": {}}}},
)
def frame_preview(
    request: Request, frame_id: int, view: View, conn: sqlite3.Connection = Depends(get_db)
) -> Response:
    """The frame's picture as WebP: `own` stretched on its own curve, `same` on its group's
    reference curve, `tiles` the 3 x 3 sheet of corners, edges and centre at 100 %, three
    tiles a side, top row first. The page reads it with its token; 304 when it has it already.

    404 `no_preview`: the frame has none written (the row's `preview` says why), or none yet on
    the curve asked. 422 for a view not in the list."""
    row = conn.execute(_ROW, (frame_id, frame_previews.VERSION)).fetchone()
    folder = frame_previews.folder_here(conn)
    curve = None if row is None else (row["same_curve"] if view is View.SAME else row["curve"])
    if row is None or curve is None or folder is None:
        raise HTTPException(status_code=404, detail={"code": "no_preview"})
    tag = (
        '"' + hashlib.sha256(f"{frame_previews.VERSION}|{view}|{curve}".encode()).hexdigest() + '"'
    )
    headers = {
        "ETag": tag,
        "Cache-Control": "private, no-cache",
        "X-Content-Type-Options": "nosniff",
    }
    if request.headers.get("if-none-match") == tag:
        return Response(status_code=304, headers=headers)
    picture = frame_previews.read(folder, row["fingerprint"], view)
    if picture is None:  # the folder was emptied: the next round writes it again
        raise HTTPException(status_code=404, detail={"code": "no_preview"})
    return Response(content=picture, media_type="image/webp", headers=headers)
