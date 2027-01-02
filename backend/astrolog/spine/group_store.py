"""The queries of the `group` stage, all static. Nights and sessions are derived: found before
created, detached when redone, swept when empty. The user's word lives in `declarations`."""

import sqlite3
from collections.abc import Collection

from ..db import idlist
from ..db.inserted import inserted_id
from ..site_of import Site

# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# What grouping reads of a frame: date, object, rig, place.
_FRAME = "SELECT id, date_obs, object_id, rig_id, site_lat, site_lon FROM frames WHERE id = ?"
# Records the time zone a night is now cut in, by night id.
_RECUT = "UPDATE nights SET cut_tz = ? WHERE id = ?"
# A frame still to be put in a night.
_NO_NIGHT = "night_id IS NULL"
# Deletes nights no session or frame holds. A declared one, cut in its site's zone, waits while a
# frame near its date has no night yet: it may be on its way back.
_DROP_EMPTY_NIGHTS = (
    "DELETE FROM nights"  # noqa: S608 - our constant
    " WHERE (site_source != 'declared' OR (cut_tz IS NOT NULL AND cut_tz IS NOT"
    " (SELECT s.timezone FROM sites s WHERE s.id = nights.site_id))"
    f" OR NOT EXISTS (SELECT 1 FROM frames w WHERE w.{_NO_NIGHT} AND (w.local_night IS NULL"
    " OR abs(julianday(w.local_night) - julianday(nights.night_date)) <= 1)))"
    " AND id NOT IN (SELECT night_id FROM sessions)"
    " AND id NOT IN (SELECT night_id FROM frames WHERE night_id IS NOT NULL)"
)
# SQL: frame `f` does not say where it was shot.
_NO_PLACE = "(f.site_lat IS NULL OR f.site_lon IS NULL)"
# SQL: frame `f` says where it was shot.
_PLACED = "f.site_lat IS NOT NULL AND f.site_lon IS NOT NULL"
# Site and date of nights between two dates with a frame that says where it was shot.
_LENDING = f"""
SELECT n.site_id, n.night_date FROM nights n WHERE n.night_date BETWEEN ? AND ?
AND EXISTS (SELECT 1 FROM frames f WHERE f.night_id = n.id AND {_PLACED})
"""  # noqa: S608 - constant fragments
# A setup's plan of a night at a site, as N.I.N.A. asked it.
_PLANNED = "SELECT 1 FROM asked_plans WHERE setup_id = ? AND site_id = ? AND night_date = ?"
# Earlier frames without a place, one day around the nights this round's placed frames touched;
# only the waits a lent site can end, or a whole round of `waiting` would be counted again.
_NEAR_LENDERS = f"""
WITH touched AS (SELECT DISTINCT n.night_date FROM frames f JOIN nights n ON n.id = f.night_id
                 WHERE f.id IN {{listed}} AND {_PLACED})
SELECT f.id FROM frames f JOIN frame_stages s ON s.frame_id = f.id AND s.stage = 'group'
WHERE {_NO_PLACE} AND f.id NOT IN {{listed}}
AND (s.status = 'done' OR (s.status = 'skipped' AND s.reason IN (?, ?)))
AND EXISTS (SELECT 1 FROM touched t WHERE f.local_night IS NULL
            OR abs(julianday(t.night_date) - julianday(f.local_night)) <= 1)
ORDER BY f.id
"""  # noqa: S608 - constant fragments, `listed` a placeholder


def frame(conn: sqlite3.Connection, frame_id: int) -> sqlite3.Row:
    """What grouping reads of a frame: date, object, rig, coordinates."""
    return conn.execute(_FRAME, (frame_id,)).fetchone()


def night(conn: sqlite3.Connection, site_id: int, night_date: str) -> sqlite3.Row | None:
    """A site's night on a date, with the zone it was cut in; None if not there."""
    return conn.execute(
        "SELECT id, cut_tz FROM nights WHERE site_id = ? AND night_date = ?", (site_id, night_date)
    ).fetchone()


def lending_nights(conn: sqlite3.Connection, first: str, last: str) -> list[sqlite3.Row]:
    """Nights between two dates with at least one frame that says where it was shot."""
    return conn.execute(_LENDING, (first, last)).fetchall()


def planned_there(
    conn: sqlite3.Connection, rig_id: int | None, site_id: int, night_date: str
) -> bool:
    """Whether the plan the setup last asked for that night is of that site."""
    asked = (rig_id, site_id, night_date)
    return conn.execute(_PLANNED, asked).fetchone() is not None


def placed_first(conn: sqlite3.Connection, frame_ids: list[int]) -> list[int]:
    """Frames that say where first: their nights exist when the others look for one."""
    with idlist.holding(conn, frame_ids) as listed:
        no_place = {
            r[0]
            for r in conn.execute(
                f"SELECT f.id FROM frames f WHERE f.id IN {listed} AND {_NO_PLACE}"  # noqa: S608
            )
        }
    return [i for i in frame_ids if i not in no_place] + [i for i in frame_ids if i in no_place]


def near_lenders(
    conn: sqlite3.Connection, frame_ids: Collection[int], waits: tuple[str, str]
) -> list[int]:
    """Ids of `_NEAR_LENDERS`; one without a readable date is always among them, it has no day."""
    with idlist.holding(conn, frame_ids) as listed:
        return [r[0] for r in conn.execute(_NEAR_LENDERS.format(listed=listed), waits)]


def create_night(
    conn: sqlite3.Connection, site: Site, night_date: str, now: str, *, declared: bool = False
) -> int:
    """Cut with the site's zone of now, written beside it (`cut_tz`)."""
    return inserted_id(
        conn.execute(
            "INSERT INTO nights(site_id, night_date, site_source, cut_tz, created_at)"
            " VALUES(?, ?, ?, ?, ?)",
            (site.id, night_date, "declared" if declared else "detected", site.timezone, now),
        )
    )


def recut(conn: sqlite3.Connection, night_id: int, cut_tz: str | None) -> None:
    """Records the zone a night is now cut in."""
    conn.execute(_RECUT, (cut_tz, night_id))


def session(
    conn: sqlite3.Connection, night_id: int, object_id: int, rig_id: int | None
) -> sqlite3.Row | None:
    """A missing rig compares as the schema's key does, or two rigless frames would not meet in
    the same session."""
    return conn.execute(
        "SELECT id FROM sessions WHERE night_id = ? AND object_id = ?"
        " AND COALESCE(rig_id, -1) = COALESCE(?, -1)",
        (night_id, object_id, rig_id),
    ).fetchone()


def create_session(
    conn: sqlite3.Connection, night_id: int, object_id: int, rig_id: int | None
) -> int:
    """Id of a new session for that night, object and rig."""
    return inserted_id(
        conn.execute(
            "INSERT INTO sessions(night_id, object_id, rig_id) VALUES(?, ?, ?)",
            (night_id, object_id, rig_id),
        )
    )


def set_frame_group(
    conn: sqlite3.Connection, frame_id: int, night_id: int, session_id: int
) -> None:
    """Links a frame to its night and session."""
    conn.execute(
        "UPDATE frames SET night_id = ?, session_id = ? WHERE id = ?",
        (night_id, session_id, frame_id),
    )


def detach(conn: sqlite3.Connection, frame_ids: Collection[int]) -> None:
    """Whoever requeued these frames said the old night and session no longer hold."""
    if not frame_ids:
        return
    with idlist.holding(conn, frame_ids) as listed:
        conn.execute(
            f"UPDATE frames SET night_id = NULL, session_id = NULL"  # noqa: S608
            f" WHERE id IN {listed}"
        )


def drop_empty_sessions(conn: sqlite3.Connection) -> int:
    """Deletes sessions no frame points to; how many went."""
    return conn.execute(
        "DELETE FROM sessions"
        " WHERE id NOT IN (SELECT session_id FROM frames WHERE session_id IS NOT NULL)"
    ).rowcount


def drop_empty_nights(conn: sqlite3.Connection) -> int:
    """A night the user declared stays while empty and a frame may still come back to it; unless
    cut with a zone its site no longer has: that cut is wrong, the answer lives in declarations."""
    return conn.execute(_DROP_EMPTY_NIGHTS).rowcount
