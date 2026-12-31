"""The night's errors and warnings from the N.I.N.A. plugin (notte-col-plugin.md par. 8)."""

import logging
import sqlite3

from fastapi import APIRouter, Depends

from ..db.transaction import transaction
from ..spine import night_events, night_steps
from .deps import get_db
from .models_night_events import SentEvent
from .plugin_values import Taken

router = APIRouter(prefix="/api/v1", tags=["night plan"])
log = logging.getLogger(__name__)

# The plugin's `livello` in the log. A level it may add later is not to be missed: a warning.
_LEVELS = {"info": logging.INFO, "avviso": logging.WARNING, "errore": logging.ERROR}


@router.post("/stanotte/stato", response_model=Taken)  # glossario-ok: agreed route
def take_event(body: SentEvent, conn: sqlite3.Connection = Depends(get_db)) -> Taken:
    """An error or a warning of the night: kept, and written in the app's log at its level.
    Unknown or wrong values are kept as text or as null, never refused; the same `id` again
    changes nothing. Written also while a scan runs; if the database stays busy, a 5xx and the
    plugin tries again. A `passo_finito` is no news: its duration goes to the setup's times, and
    `new` is false too for one of no use (no setup of AstroLog, no name, no duration)."""
    if (step := body.finished_step()) is not None:
        with transaction(conn):
            return Taken(id=body.id, new=night_steps.arrive(conn, body.setup_id, step))
    with transaction(conn):
        kept = night_events.arrive(conn, body.event())
    if kept is not None:  # after the commit: an event tried again is in the log once
        level = _LEVELS.get(kept.level or "", logging.WARNING)
        kind = kept.kind or "evento senza tipo"
        # under one key: `level` would take the place of the line's own
        log.log(level, "N.I.N.A.: %s", kind, extra={"event": kept.said()})
    return Taken(id=body.id, new=kept is not None)
