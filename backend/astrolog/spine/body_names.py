"""The Moon's and the planets' objects are named in the app's language: at birth, and again
when the language changes. The key (`body:moon`) never moves."""

import logging
import sqlite3

from ..db import config
from ..vocab.bodies import (
    BODY_SLUG,
    added_of_slug,
    body_of_slug,
    is_body_slug,
    minor_of_slug,
    name_in,
)
from . import added_objects

log = logging.getLogger(__name__)

# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# Solar system body objects, by slug prefix.
_BODIES = "SELECT id, catalog_slug FROM objects WHERE catalog_slug LIKE ? || '%'"
# An object's primary name, by object id.
_PRIMARY = "SELECT name FROM object_names WHERE object_id = ? AND is_primary = 1"
_OWNER = "SELECT object_id FROM object_names WHERE name = ?"  # The object holding a name.
# Takes the primary mark off an object's current main name.
_DEMOTE = "UPDATE object_names SET is_primary = 0 WHERE object_id = ? AND is_primary = 1"
# Makes an existing name of the object its primary, of catalog origin.
_PROMOTE = (
    "UPDATE object_names SET is_primary = 1, origin = 'catalog' WHERE object_id = ? AND name = ?"
)
# Gives a body object a new primary name of catalog origin.
_ADD = "INSERT INTO object_names(object_id, name, origin, is_primary) VALUES(?, ?, 'catalog', 1)"
# Log message: the body's name already belongs to another object.
_TAKEN = "identify: il nome del corpo e' gia' di un altro oggetto"


def name_now(conn: sqlite3.Connection, body: str) -> str:
    """A body's name in the app's current language."""
    return name_in(body, config.read(conn).language)


# A minor body's name, by its MPC designation.
_MINOR_NAME = "SELECT name FROM minor_bodies WHERE designation = ?"


def builtin_name(conn: sqlite3.Connection, slug: str | None) -> str | None:
    """The name of an app key: a body in the app's language, a minor body as the MPC writes it, an
    added object as its header did. `None`: not one, or one the local tables do not hold."""
    if is_body_slug(slug):
        return name_now(conn, body_of_slug(slug) or "")
    if added_of_slug(slug):
        return added_objects.name_of(conn, slug)
    designation = minor_of_slug(slug)
    row = conn.execute(_MINOR_NAME, (designation,)).fetchone() if designation else None
    return row[0] if row else None


def follow_language(conn: sqlite3.Connection) -> int:
    """Each body object's primary name in the current language; the old one stays beside it.
    Returns how many moved. A name another object holds is left there, and logged."""
    language = config.read(conn).language
    moved = 0
    for object_id, slug in conn.execute(_BODIES, (BODY_SLUG,)).fetchall():
        wanted = name_in(body_of_slug(slug) or "", language)
        primary = conn.execute(_PRIMARY, (object_id,)).fetchone()
        if primary is not None and primary[0] == wanted:
            continue
        owner = conn.execute(_OWNER, (wanted,)).fetchone()
        if owner is not None and owner[0] != object_id:
            log.warning(_TAKEN, extra={"nome": wanted, "obj": owner[0]})
            continue
        conn.execute(_DEMOTE, (object_id,))
        conn.execute(_PROMOTE if owner else _ADD, (object_id, wanted))
        moved += 1
    return moved
