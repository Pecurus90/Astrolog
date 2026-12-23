"""A project born, and the answers to the first reading's question (ADR 0052): Finito stays in
the Archivio, In corso is a project at once, its goal unwritten."""

import sqlite3
from collections.abc import Iterable
from enum import StrEnum

from ..clock import now_iso
from ..db.inserted import inserted_id
from ..pipeline import night_measures
from ..vocab.bodies import added_of_slug, moves
from . import announced_hours, project_frames, project_offers


class Origin(StrEnum):
    """`projects.origin`."""

    PLANNER = "planner"
    FIRST_READING = "first_reading"


# Refusal codes of a new project: a moving object, an object neither in the catalog nor added.
MOVING, NOT_FOUND = "moving_object", "object_not_found"


def refusal(conn: sqlite3.Connection, slug: str) -> str | None:
    """Why `slug` cannot be a project, or None: a body or a comet moves; neither in the catalog
    nor added by hand. The Archive's 'in corso' label asks it too."""
    if moves(slug):
        return MOVING
    found = conn.execute(
        "SELECT 1 FROM catalog_entries WHERE slug = ? UNION ALL"
        " SELECT 1 FROM added_objects WHERE key = ?",
        (slug, added_of_slug(slug)),
    ).fetchone()
    return None if found is not None else NOT_FOUND


def insert(
    conn: sqlite3.Connection,
    slug: str,
    rig_key: str,
    framing: tuple[object, ...] = project_offers.NO_FRAMING,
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
    announced_hours.write(conn)
    night_measures.write(conn)  # medians and the Archive rows the project takes or gives back


# The framing of an (object, rig) pair still asked by the first reading's question.
_OFFER = (
    'SELECT ra_deg, dec_deg, rotation_deg, cols, "rows", overlap_pct FROM project_offers'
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
    insert(conn, slug, rig_key, tuple(offer), Origin.FIRST_READING)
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


# The (object, rig) pairs asked by the first reading's question and not answered yet.
UNANSWERED = """
SELECT o.catalog_slug, o.rig_key FROM project_offers o
WHERE o.asked = 1 AND NOT EXISTS (SELECT 1 FROM project_offer_answers a
                  WHERE a.catalog_slug = o.catalog_slug AND a.rig_key = o.rig_key)
"""


def all_finished(conn: sqlite3.Connection) -> int:
    """Tutti finiti: every pair still asked stays in the Archivio."""
    pairs = conn.execute(UNANSWERED).fetchall()
    return answer_all(conn, [(s, k, True) for s, k in pairs])
