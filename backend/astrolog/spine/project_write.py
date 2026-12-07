"""A project born, and the answers to the first reading's question (ADR 0052): Finito stays in
the Archivio, In corso is a project at once, its goal unwritten."""

import sqlite3
from collections.abc import Iterable
from enum import StrEnum

from ..clock import now_iso
from ..db.inserted import inserted_id
from ..pipeline import night_measures
from . import project_frames, project_offers


class Origin(StrEnum):
    """`projects.origin`."""

    PLANNER = "planner"
    FIRST_READING = "first_reading"


# no framing: frames count by name; 1 x 1 at N.I.N.A.'s 20% (`projects` defaults)
NO_FRAMING = (None, None, None, 1, 1, project_offers.OVERLAP_PCT)


def insert(
    conn: sqlite3.Connection,
    slug: str,
    rig_key: str,
    framing: tuple[object, ...] = NO_FRAMING,
    origin: Origin = Origin.PLANNER,
) -> int:
    """Raises `sqlite3.IntegrityError` when the pair has one: one project per object and rig."""
    return inserted_id(
        conn.execute(
            "INSERT INTO projects (catalog_slug, rig_key, ra_deg, dec_deg, rotation_deg, cols,"
            ' "rows", overlap_pct, origin, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
            (slug, rig_key, *framing, origin, now_iso()),
        )
    )


def follow(conn: sqlite3.Connection) -> None:
    """Frames, hours, the question and medians, inside the write."""
    project_frames.write(conn)
    night_measures.rebuild_projects(conn)


_OFFER = (
    "SELECT ra_deg, dec_deg, rotation_deg FROM project_offers"
    " WHERE catalog_slug = ? AND rig_key = ? AND asked = 1"
)


def answer(conn: sqlite3.Connection, slug: str, rig_key: str, *, finished: bool) -> bool:
    """`False` when the pair is no longer asked (an old page). A pair with a project keeps it:
    the project wins over a Finito said before."""
    offer = conn.execute(_OFFER, (slug, rig_key)).fetchone()
    if offer is None:
        return False
    if finished:
        conn.execute(
            "INSERT OR REPLACE INTO project_offer_answers (catalog_slug, rig_key, answered_at)"
            " VALUES (?, ?, ?)",
            (slug, rig_key, now_iso()),
        )
        return True
    framing = NO_FRAMING if offer[0] is None else (*offer, *NO_FRAMING[3:])
    insert(conn, slug, rig_key, framing, Origin.FIRST_READING)
    conn.execute(
        "DELETE FROM project_offer_answers WHERE catalog_slug = ? AND rig_key = ?", (slug, rig_key)
    )
    return True


def answer_all(conn: sqlite3.Connection, answers: Iterable[tuple[str, str, bool]]) -> int:
    """Each `(slug, rig_key, finished)`; then the derived rows follow once."""
    written = sum(answer(conn, s, k, finished=f) for s, k, f in answers)
    if written:
        follow(conn)
    return written


UNANSWERED = """
SELECT o.catalog_slug, o.rig_key FROM project_offers o
WHERE o.asked = 1 AND NOT EXISTS (SELECT 1 FROM project_offer_answers a
                  WHERE a.catalog_slug = o.catalog_slug AND a.rig_key = o.rig_key)
"""


def all_finished(conn: sqlite3.Connection) -> int:
    """Tutti finiti: every pair still asked stays in the Archivio."""
    pairs = conn.execute(UNANSWERED).fetchall()
    return answer_all(conn, [(s, k, True) for s, k in pairs])
