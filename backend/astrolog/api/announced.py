"""The frames the N.I.N.A. plugin announces as it saves them (notte-col-plugin.md par. 8)."""

import sqlite3

from fastapi import APIRouter, Depends

from ..db.transaction import transaction
from ..spine import announced_arrival
from .deps import get_db
from .models_announced import AnnouncedFrame
from .plugin_values import Taken

router = APIRouter(prefix="/api/v1", tags=["night plan"])


@router.post("/stanotte/pose", response_model=Taken)  # glossario-ok: agreed route
def announce(body: AnnouncedFrame, conn: sqlite3.Connection = Depends(get_db)) -> Taken:
    """A light frame N.I.N.A. saved: provisional hours of its project until a scan reads the file.
    Unknown or wrong values are kept as text or as null, never refused; the same `id` again
    changes nothing. Written also while a scan runs; if the database stays busy, a 5xx and the
    plugin tries again."""
    with transaction(conn):
        new = announced_arrival.arrive(conn, body.shot())
    return Taken(id=body.id, new=new)
