"""The errors and warnings of the night the N.I.N.A. plugin sends (notte-col-plugin.md par. 8), kept
as they arrived. The log and the control tower say them."""

import sqlite3
from dataclasses import asdict, dataclass, replace
from typing import Any

from ..db.keep_once import keep_once
from ..site_of import night_said


@dataclass(frozen=True, slots=True, kw_only=True)
class NightEvent:
    """One event, its fields the table's columns; None: the plugin did not say it."""

    id: str
    setup_id: int | None = None
    project_id: int | None = None
    night_date: str | None = None
    block: str | None = None
    happened_at: str | None = None
    kind: str | None = None
    level: str | None = None
    object_name: str | None = None
    instruction: str | None = None
    attempts: int | None = None
    reason: str | None = None
    device: str | None = None
    outcome: str | None = None
    focus_json: str | None = None
    clock_error_s: float | None = None
    clock_precision_s: float | None = None
    clock_vote: str | None = None
    arrived_at: str

    def said(self) -> dict[str, Any]:
        """Its fields without the ones nobody said."""
        return {name: value for name, value in asdict(self).items() if value is not None}


def arrive(conn: sqlite3.Connection, event: NightEvent) -> NightEvent | None:
    """Caller's transaction. The event as kept, with its night and only a living project; None
    when its id had already arrived: nothing changes."""
    known = conn.execute("SELECT id FROM projects WHERE id = ?", (event.project_id,)).fetchone()
    kept = replace(
        event,
        project_id=None if known is None else event.project_id,
        night_date=night_said(conn, event.night_date, event.happened_at),
    )
    return kept if keep_once(conn, "night_events", kept) else None
