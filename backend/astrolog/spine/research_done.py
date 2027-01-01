"""The Ricerca events shot whole (ricerca.md, "Gia' fatta"): written as the plugin announces the
frames of a series, read by the night's proposals."""

import datetime as dt
import sqlite3
from collections import Counter
from collections.abc import Sequence

from ..clock import iso_z, parse_iso
from ..ephemeris import bodies
from . import (
    night_plan,
    research_campaigns,
    research_events,
    research_moving,
    research_plan,
    research_supernovae,
    research_visits,
    rigs,
)
from .announced_frames import Shot

# A hole this long, as a share of what must be shot, interrupts a series.
HOLE_MOST = 0.1  # [D ricerca.md, "Gia' fatta": a tenth of it, edges too]
# The same of a NEO or a comet: N.I.N.A. finds and centres it again between its parts.
_HOLE_MOVING = 0.25  # [T] a change of ten minutes in the shortest hour
# The kinds whose frames say something is done.
_KINDS = (*research_events.KINDS, *research_plan.FREE)
# A star of a list by its name.
_STAR = "SELECT * FROM periodic_stars WHERE kind = ? AND name = ?"
# A NEO or a comet by its name, one row per site; a fast variable, a campaign.
_TARGETS = (
    "SELECT id FROM moving_targets WHERE kind = :kind AND name = :name"
    " UNION ALL SELECT id FROM periodic_stars WHERE kind = :kind AND name = :name"
    " UNION ALL SELECT id FROM campaigns WHERE :kind = 'campagna'"
    " AND name = :name"
)
# The frames of one series: same setup, object and night, by start; not those a wrong clock puts far
# from their night.
_SERIES = (
    "SELECT start_utc, exposure_s, filter_name FROM announced_frames WHERE setup_id IS ?"
    " AND block = ? AND object_name = ? AND night_date = ? AND exposure_s > 0"
    " AND start_utc BETWEEN date(night_date, '-1 day')"
    " AND date(night_date, '+3 days') ORDER BY start_utc"
)
# One event, once: two setups on it write the same row.
_WRITE = (
    "INSERT INTO research_done (kind, name, event_at, night_date) VALUES (?, ?, ?, ?)"
    " ON CONFLICT DO NOTHING"
)
# The setups that shot the star that night, even in part.
_SHOT_BY = (
    "SELECT DISTINCT setup_id FROM announced_frames"
    " WHERE block = ? AND object_name = ? AND night_date = ?"
)
# Whether the star already has a row that night.
_KNOWN = "SELECT 1 FROM research_done WHERE kind = ? AND name = ? AND night_date = ?"

# From and to of a frame, or of an event.
Span = tuple[dt.datetime, dt.datetime]


def arrive(conn: sqlite3.Connection, shot: Shot) -> None:
    """After a frame of a series is kept: its event, or its NEO or comet, is done once the series'
    frames cover it, a visit once it has its few. Caller's transaction."""
    kind, name, night = shot.block, shot.object_name, shot.night_date
    if name is None or night is None or kind not in _KINDS:
        return
    supernova = kind == research_supernovae.KIND
    listed = research_supernovae.listed_as(conn, name) if supernova else name
    if conn.execute(_KNOWN, (kind, listed, night)).fetchone():
        return
    rows = conn.execute(_SERIES, (shot.setup_id, kind, name, night)).fetchall()
    frames = [
        (start, start + dt.timedelta(seconds=r[1])) for r in rows if (start := parse_iso(r[0]))
    ]
    if not frames:
        return
    rounds = max(Counter(r[2] for r in rows).values())
    if kind in research_events.KINDS:
        _event(conn, kind, name, night, frames)
    elif _visited(conn, kind, name, rounds) or _followed(
        conn, shot.setup_id, (kind, name, night), frames
    ):
        conn.execute(_WRITE, (kind, listed, iso_z(frames[0][0]), night))


def _event(
    conn: sqlite3.Connection, kind: str, name: str, night: str, frames: Sequence[Span]
) -> None:
    """Writes the events the frames cover. A minimum's star leaves the automatic plans already
    saved; a planet is wanted again, and stays."""
    star = conn.execute(_STAR, (kind, name)).fetchone()
    if star is None or not bodies.covers(frames[0][0]):
        return
    events = research_events.eclipses_between(star, frames[0][0], frames[-1][1])
    whole = [at for at, half in events if covered((at - half, at + half), frames)]
    for at in whole:
        conn.execute(_WRITE, (kind, name, iso_z(at), night))
    if whole and kind == research_events.MINIMUM:
        ids = {r[0] for r in conn.execute(_SHOT_BY, (kind, name, night))}
        # frames of a setup unnamed or gone: whose plan is still running is not known
        night_plan.take_out(conn, kind, star["id"], night, _keys(conn, ids))


def _visited(conn: sqlite3.Connection, kind: str, name: str, rounds: int) -> bool:
    """Whether a campaign, a supernova or a slow variable has its few frames; a fast one, or a
    campaign's series, is followed over its whole block. `rounds`: the most frames a filter has."""
    few = (
        kind == research_supernovae.KIND
        or (kind == research_campaigns.KIND and research_campaigns.few(conn, name))
        or (kind == research_visits.KIND and research_visits.slow(conn, name))
    )
    return few and rounds >= research_visits.FRAMES


def _followed(
    conn: sqlite3.Connection, setup_id: int | None, what: tuple[str, str, str],
    frames: Sequence[Span],
) -> bool:  # fmt: skip
    """Whether a NEO's, a comet's or a long series' frames fill the block planned for that
    setup: enough, without a hole. Its hour does not count: N.I.N.A. may start late."""
    kind, name, night = what
    ids = [r[0] for r in conn.execute(_TARGETS, {"kind": kind, "name": name})]
    blocks = night_plan.planned(conn, kind, ids, night, _keys(conn, {setup_id}))
    if not blocks or len(frames) < research_moving.POSITIONS:
        return False
    asked = min(b.end - b.start for b in blocks)
    span = (frames[0][0], max(end for _, end in frames))
    hole = _HOLE_MOVING if kind in research_moving.KINDS else HOLE_MOST
    return span[1] - span[0] >= asked * (1 - HOLE_MOST) and covered(span, frames, hole)


def _keys(conn: sqlite3.Connection, ids: set[int | None]) -> set[str] | None:
    """The setups' keys; None: one is unnamed or gone, and may be any."""
    keys = {key for key, r in rigs.rigs_with_keys(conn) if r["id"] in ids}
    return keys if len(keys) == len(ids) else None


def covered(event: Span, frames: Sequence[Span], hole: float = HOLE_MOST) -> bool:
    """Whether frames by start leave no hole over that share of the event, its edges too."""
    first, last = event
    most = (last - first) * hole
    seen = first
    for start, end in frames:
        if start - seen > most:
            return False
        seen = max(seen, end)
        if seen >= last:
            return True
    return last - seen <= most
