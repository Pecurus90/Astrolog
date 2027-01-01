"""Static SQL for the `identify` stage."""

import sqlite3
from typing import Any

from ..db import idlist
from ..db.inserted import inserted_id
from ..ephemeris import mpc
from .objects import OWNER

# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# What identify reads of a frame: header and file-name object, fingerprint, found key.
_FRAME = (
    "SELECT f.id, f.object_raw, f.file_object, s.fingerprint, f.found_key FROM frames f"
    " JOIN pipeline_frames s ON s.id = f.id WHERE f.id = ?"
)


def frame(conn: sqlite3.Connection, frame_id: int) -> sqlite3.Row:
    """The header's own object name, and the fingerprint the user's word on the frame hangs on."""
    return conn.execute(_FRAME, (frame_id,)).fetchone()


def wcs(conn: sqlite3.Connection, frame_id: int) -> dict[str, Any]:
    """The measured sky, or `{}` if unsolved; a dict, not a Row, because the geometry reads it
    with `.get()`."""
    row = conn.execute(
        "SELECT ra_deg, dec_deg, scale_arcsec_px, rotation_deg, width_deg, height_deg"
        " FROM frame_sky WHERE frame_id = ?",
        (frame_id,),
    ).fetchone()
    return dict(row) if row else {}


# Solved, dated frames: time, exposure, header coordinates, measured field; ids appended.
_MOMENTS = (
    "SELECT f.id, f.date_obs, f.exposure_s, f.site_lat, f.site_lon, s.ra_deg, s.dec_deg,"
    " s.scale_arcsec_px, s.rotation_deg, s.width_deg, s.height_deg"
    " FROM frames f JOIN frame_sky s ON s.frame_id = f.id"
    " WHERE f.date_obs IS NOT NULL AND s.ra_deg IS NOT NULL AND f.id IN "
)


def sky_moments(conn: sqlite3.Connection, frame_ids: list[int]) -> list[dict[str, Any]]:
    """The solved, dated frames of a round: when, from where the header says, and the field."""
    if not frame_ids:
        return []
    with idlist.holding(conn, frame_ids) as listed:
        return [dict(r) for r in conn.execute(_MOMENTS + listed)]


# The solved fields whose height reaches a declination, at any rotation.
_SKIES_NEAR = (
    "SELECT ra_deg, dec_deg, scale_arcsec_px, rotation_deg, width_deg, height_deg FROM frame_sky"
    " WHERE abs(dec_deg - ?) <= (width_deg + height_deg) / 2"
)


def skies_near(conn: sqlite3.Connection, dec_deg: float) -> list[dict[str, Any]]:
    """The measured skies that may hold a place at this declination: which do, the caller says."""
    return [dict(r) for r in conn.execute(_SKIES_NEAR, (dec_deg,))]


# Every local MPC orbit line, with its kind.
_ORBITS = "SELECT kind, line FROM minor_bodies"
# Whether a minor body is in the local MPC copy.
_DESIGNATED = "SELECT 1 FROM minor_bodies WHERE designation = ?"


def minor_orbits(conn: sqlite3.Connection) -> list[mpc.Orbit]:
    """The local copy of the MPC's orbits (`orbits.fetch` writes it); empty until downloaded."""
    read = (mpc.comet(line) if kind == mpc.Kind.COMET else mpc.asteroid(line)
            for kind, line in conn.execute(_ORBITS))  # fmt: skip
    return [o for o in read if o is not None]


def has_minor(conn: sqlite3.Connection, designation: str) -> bool:
    """Whether the local MPC copy holds this designation."""
    return conn.execute(_DESIGNATED, (designation,)).fetchone() is not None


def object_by_slug(conn: sqlite3.Connection, slug: str) -> dict[str, Any] | None:
    """The object of a catalog slug; None if none."""
    row = conn.execute("SELECT * FROM objects WHERE catalog_slug = ?", (slug,)).fetchone()
    return dict(row) if row else None


def object_by_name(conn: sqlite3.Connection, name: str | None) -> dict[str, Any] | None:
    """The object owning one of its names; None if no object has it."""
    row = conn.execute(
        f"SELECT * FROM objects WHERE id = ({OWNER})",  # noqa: S608 - a constant
        (name,),
    ).fetchone()
    return dict(row) if row else None


def name_owner(conn: sqlite3.Connection, name: str) -> int | None:
    """Which object already owns this name, if any: one name, one object."""
    row = conn.execute(OWNER, (name,)).fetchone()
    return row[0] if row else None


def create_object(
    conn: sqlite3.Connection,
    *,
    slug: str | None,
    method: str | None,
    confidence: str | None,
    now: str,
) -> int:
    """Id of a new object, with its catalog slug and how it was identified."""
    return inserted_id(
        conn.execute(
            "INSERT INTO objects(catalog_slug, identity_method, identity_confidence,"
            " identified_at, created_at) VALUES(?, ?, ?, ?, ?)",
            (slug, method, confidence, now, now),
        )
    )


def set_identity(
    conn: sqlite3.Connection,
    object_id: int,
    *,
    method: str | None,
    confidence: str | None,
    now: str,
) -> None:
    """Rewrites how an object was identified, how sure, and when."""
    conn.execute(
        "UPDATE objects SET identity_method = ?, identity_confidence = ?, identified_at = ?"
        " WHERE id = ?",
        (method, confidence, now, object_id),
    )


def add_name(
    conn: sqlite3.Connection, object_id: int, name: str, *, origin: str, is_primary: int = 0
) -> bool:
    """True if the object ends up with the name; False only when another object owns it.
    Kept here so the caller does not repeat the ownership query."""
    owner = name_owner(conn, name)
    if owner is not None:
        return owner == object_id
    conn.execute(
        "INSERT INTO object_names(object_id, name, origin, is_primary) VALUES(?, ?, ?, ?)",
        (object_id, name, origin, is_primary),
    )
    return True


# A spelling an object only carries from the headers; the name it shows stays its own.
_FREE_NAME = "DELETE FROM object_names WHERE name = ? AND is_primary = 0 AND origin = 'raw'"


def free_name(conn: sqlite3.Connection, name: str) -> None:
    """A comet's designation left in another object's headers is free for the comet, or it would
    be born without a name (#186)."""
    conn.execute(_FREE_NAME, (name,))


def set_frame_object(conn: sqlite3.Connection, frame_id: int, object_id: int) -> None:
    """Links a frame to its object."""
    conn.execute("UPDATE frames SET object_id = ? WHERE id = ?", (object_id, frame_id))


def set_empty_cone(conn: sqlite3.Connection, frame_id: int, empty: int | None) -> None:
    """Writes whether the frame's sky had no candidate: 1, 0, or None without a sky."""
    conn.execute("UPDATE frames SET empty_cone = ? WHERE id = ?", (empty, frame_id))


def set_found_key(conn: sqlite3.Connection, frame_id: int, key: str | None) -> None:
    """Writes what identify had found for a frame the user called "not an object"."""
    conn.execute("UPDATE frames SET found_key = ? WHERE id = ?", (key, frame_id))


def detach(conn: sqlite3.Connection, frame_ids: list[int]) -> None:
    """Unlinks the object from these frames: a derived value, and the caller has said the
    old one no longer holds."""
    if not frame_ids:
        return
    with idlist.holding(conn, frame_ids) as listed:
        conn.execute(f"UPDATE frames SET object_id = NULL WHERE id IN {listed}")  # noqa: S608


def drop_empty_objects(conn: sqlite3.Connection) -> int:
    """Drops objects with no frames (names and sessions follow by CASCADE), `user` ones
    too: the user's word lives in `declarations`, not in the object."""
    return conn.execute(
        "DELETE FROM objects"
        " WHERE id NOT IN (SELECT object_id FROM frames WHERE object_id IS NOT NULL)"
    ).rowcount
