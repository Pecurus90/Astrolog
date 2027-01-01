"""The rig as the declarer sees it: its fingerprint, its key, what the user writes on it. A merge
can delete the row, so name and parts live among the declarations, on a key that outlives it."""

import json
import sqlite3
from collections.abc import Mapping
from dataclasses import replace
from enum import StrEnum
from typing import Any

from ..clock import now_iso
from ..db.declared import declared, declared_by_key
from ..db.inserted import inserted_id
from ..db.replace_table import replace_rows
from ..units import same_focal
from ..vocab.instruments import RIG_KINDS, InstrumentKind
from . import counts, rig_card, rig_filters, signature
from .declarations import (
    EntityType,
    follow_key,
    forget,
    instrument_id,
    name_keyed_rigs,
    renamed_rig_key,
    rig_key,
    rig_key_parts,
    write_declaration,
)
from .stages import StageName, invalidate


class RigField(StrEnum):
    """The fields of a rig's declarations."""

    NAME = "name"
    DECLARED = "declared"
    NO_WHEEL = "no_filter_wheel"  # "Senza ruota"


# A part you give a rig is a declaration too: the kind as field, the piece's name as value.
PART_FIELDS = counts.CARRIED
# Where your word wins over the file's; for the other kinds it only fills the file's silence, since
# a piece the files name is renamed, never replaced.
OVER_THE_FILE = (InstrumentKind.MOUNT,)
# Without frames these say "no rig carries it", not "the files are silent": a rig is the remedy.
NEEDS_A_RIG = (InstrumentKind.MOUNT, *counts.CHOSEN_ONLY, InstrumentKind.SPACER)
# A rig guides with a guide scope or an OAG, never both (ADR 0021): choosing one drops the other.
GUIDES = (InstrumentKind.GUIDE_SCOPE, InstrumentKind.OAG)
# A rig has many spacers, and a declaration one value per field: one field per spacer, its name.
SPACER_FIELD = "spacer:"  # the queries say it as `LIKE 'spacer:%'`


class NotOfKindError(ValueError):
    """The piece given to a rig as a part is not a piece of that kind."""


class WrongKindError(ValueError):
    """A rig is made of an optics and a camera you own: another piece does not fit."""


class RigExistsError(ValueError):
    """You already have that rig: same optics, same camera, focal within `units.FOCAL_TOLERANCE`."""


def rig_for(  # noqa: PLR0913
    conn: sqlite3.Connection,
    optics_id: int | None,
    camera_id: int | None,
    focal_mm: float | None,
    now: str,
    *,
    detected: bool = True,
    buckets: Mapping[float, float] | None = None,
) -> tuple[int, bool]:
    """(id, created?). `rigs.focal_mm` is fixed at creation: nearby focals join without moving it,
    which would rewrite a value the user has already seen."""
    found = find_rig(conn, optics_id, camera_id, focal_mm, buckets)
    if found is not None:
        return found, False
    rig_id = inserted_id(
        conn.execute(
            "INSERT INTO rigs(optics_id, camera_id, focal_mm, detected, created_at)"
            " VALUES(?, ?, ?, ?, ?)",
            (optics_id, camera_id, focal_mm, int(detected), now),
        )
    )
    return rig_id, True


def find_rig(
    conn: sqlite3.Connection,
    optics_id: int | None,
    camera_id: int | None,
    focal_mm: float | None,
    buckets: Mapping[float, float] | None = None,
) -> int | None:
    """The unique index is on exact equality: the focal grouping lives here. With the archive's
    focal groups a rig joins only its own group: the first within tolerance chains 1000 to 1060."""
    grouped = buckets is not None and focal_mm in buckets.values()
    for row in conn.execute(
        "SELECT id, focal_mm FROM rigs WHERE optics_id IS ? AND camera_id IS ? ORDER BY id",
        (optics_id, camera_id),
    ).fetchall():
        if grouped and buckets is not None:
            if buckets.get(row["focal_mm"], row["focal_mm"]) == focal_mm:
                return row["id"]
        elif same_focal(row["focal_mm"], focal_mm):
            return row["id"]
    return None


# What a rig carries to its frames' new key.
CARRIED_FIELDS = (RigField.NAME, RigField.NO_WHEEL, *PART_FIELDS)


def optics_less_key(
    conn: sqlite3.Connection, camera: str | None, focal_mm: float | None
) -> str | None:
    """The key the user named or mounted the optics-less rig on, focal by the rigs' rule: the rig
    may be gone, its declarations are not."""
    keys = conn.execute(
        "SELECT DISTINCT entity_key FROM declarations WHERE entity_type = 'rig'"
        " AND (field IN (SELECT value FROM json_each(?)) OR field LIKE 'spacer:%')"
        " ORDER BY entity_key",
        (json.dumps(CARRIED_FIELDS),),
    )
    for (key,) in keys:
        parts = rig_key_parts(key)
        if parts and parts[0] is None and parts[1] == camera and same_focal(parts[2], focal_mm):
            return key
    return None


def carry_declarations(conn: sqlite3.Connection, old_key: str, rig_id: int, now: str) -> None:
    """Copied, not moved: on a change of mind the new rig finds them there."""
    rig_filters.carry(conn, old_key, key_of(conn, rig_id))
    conn.execute(
        "INSERT INTO declarations(entity_type, entity_key, field, value, created_at)"
        " SELECT entity_type, ?, field, value, ? FROM declarations"
        " WHERE entity_type = 'rig' AND entity_key = ?"
        " AND (field IN (SELECT value FROM json_each(?)) OR field LIKE 'spacer:%')"
        " ON CONFLICT(entity_type, entity_key, field) DO NOTHING",
        (decl_key(_rig(conn, rig_id)), now, old_key, json.dumps(CARRIED_FIELDS)),
    )


def drop_empty(conn: sqlite3.Connection) -> None:
    """Detected rigs left without frames would look real with zero hours; a hand-written one
    stays."""
    conn.execute(
        "DELETE FROM rigs WHERE detected = 1"
        " AND NOT EXISTS (SELECT 1 FROM frames f WHERE f.rig_id = rigs.id)"
    )


def create_declared(
    conn: sqlite3.Connection,
    optics_id: int,
    camera_id: int,
    focal_mm: float,
    now: str | None = None,
) -> int:
    """Also written among the declarations: merging its optics or camera deletes the rigs, and
    `normalize` remakes them only from frames."""
    names: dict[str, str] = {}
    for kind, piece_id in ((InstrumentKind.OPTICS, optics_id), (InstrumentKind.CAMERA, camera_id)):
        row = conn.execute(
            "SELECT name FROM instruments WHERE id = ? AND kind = ?", (piece_id, kind)
        ).fetchone()
        if row is None:
            raise WrongKindError(f"{piece_id} non e' un pezzo di genere {kind}")
        names[kind] = row["name"]
    if find_rig(conn, optics_id, camera_id, focal_mm) is not None:
        raise RigExistsError(f"{names['optics']} + {names['camera']} a {focal_mm} mm")
    rig_id, _ = rig_for(conn, optics_id, camera_id, focal_mm, now or now_iso(), detected=False)
    key = rig_key(names["optics"], names["camera"], focal_mm)
    write_declaration(conn, EntityType.RIG, key, RigField.DECLARED, 1, now)
    return rig_id


def restore_declared(conn: sqlite3.Connection, now: str | None = None) -> list[int]:
    """Remakes your rigs a merge deleted: the key already followed the kept piece
    (`follow_rename`), here the row comes back. Returns the rigs remade."""
    remade: list[int] = []
    for key in declared_by_key(conn, EntityType.RIG, RigField.DECLARED):
        parts = rig_key_parts(key)
        if parts is None:
            continue  # a name with the bar inside: as in `follow_rename`, left alone
        optics, camera, focal = parts
        optics_id = instrument_id(conn, InstrumentKind.OPTICS, optics)
        camera_id = instrument_id(conn, InstrumentKind.CAMERA, camera)
        if optics_id is None or camera_id is None:
            continue
        if find_rig(conn, optics_id, camera_id, focal) is None:
            when = now or now_iso()
            rebuilt, _ = rig_for(conn, optics_id, camera_id, focal, when, detected=False)
            remade.append(rebuilt)
    return remade


# Every rig with focal in mm and its optics' and camera's names, brands and models.
RIG_ROWS = f"""
SELECT g.id, g.focal_mm, {rig_card.PIECE_NAMES}
FROM rigs g {rig_card.pieces_join("g")}
"""  # noqa: S608 - constant fragments of the spine


def titles(conn: sqlite3.Connection) -> dict[int, str]:
    """Each rig as Gear titles it (`rig_card.title`): where a page names a rig away from Gear."""
    names = rig_names(conn)
    return {
        r["id"]: rig_card.title(
            names.get(key), rig_card.piece_of(r, "optics"), rig_card.piece_of(r, "camera")
        )
        for key, r in rigs_with_keys(conn)
    }


def titles_by_key(conn: sqlite3.Connection) -> dict[str, tuple[int, str]]:
    """Rig key -> (rig id, its title)."""
    named = titles(conn)
    return {key: (r["id"], named[r["id"]]) for key, r in rigs_with_keys(conn)}


def rigs_with_keys(conn: sqlite3.Connection) -> list[tuple[str, sqlite3.Row]]:
    """The key read and the key written both come from here, or a rig's name would land on
    another."""
    return [(decl_key(r), r) for r in conn.execute(RIG_ROWS).fetchall()]


def decl_key(row: sqlite3.Row) -> str:
    """A rig's stable key from optics, camera and focal: what its declarations hang on."""
    return rig_key(row["optics"], row["camera"], row["focal_mm"])


def _rig_or_none(conn: sqlite3.Connection, rig_id: int) -> sqlite3.Row | None:
    """One rig's `RIG_ROWS` row, None if there is no such rig."""
    return conn.execute(RIG_ROWS + " WHERE g.id = ?", (rig_id,)).fetchone()


def _rig(conn: sqlite3.Connection, rig_id: int) -> sqlite3.Row:
    """One rig's `RIG_ROWS` row; LookupError if there is no such rig."""
    row = _rig_or_none(conn, rig_id)
    if row is None:
        raise LookupError(f"setup {rig_id}")
    return row


def key_of(conn: sqlite3.Connection, rig_id: int) -> str:
    """A rig's stable key from its id; LookupError if there is no such rig."""
    return decl_key(_rig(conn, rig_id))


def written_field(conn: sqlite3.Connection, rig_id: int) -> tuple[float, float] | None:
    """One panel's sides in degrees, as `gear_numbers` wrote them; None: the rig lacks a datum."""
    side = _numbers(conn, rig_id).get("field", {})
    if side.get("width") is None or side.get("height") is None:
        return None
    return side["width"], side["height"]


def written_scale(conn: sqlite3.Connection, rig_id: int) -> float | None:
    """The rig's scale, arcsec a pixel, as `gear_numbers` wrote it; None: it lacks a datum."""
    return _numbers(conn, rig_id).get("sampling", {}).get("value")


def _numbers(conn: sqlite3.Connection, rig_id: int) -> dict[str, Any]:
    """The rig's numbers as `gear_numbers` wrote them; empty: none yet."""
    row = conn.execute(
        "SELECT numbers_json FROM gear_numbers WHERE subject = ? AND subject_id = ?",
        (counts.Subject.RIG, rig_id),
    ).fetchone()
    return json.loads(row[0]) if row else {}


def says_no_wheel(conn: sqlite3.Connection, rig_key: str) -> bool:
    """Whether the user said the rig has no filter wheel."""
    return declared(conn, EntityType.RIG, rig_key, RigField.NO_WHEEL) is not None


def declare_no_wheel(conn: sqlite3.Connection, rig_id: int, now: str | None = None) -> list[int]:
    """ "Senza ruota": a wheel chosen before goes, and so do N.I.N.A.'s places. Returns the frames
    requeued, as `declare_part`."""
    frames = declare_part(conn, rig_id, InstrumentKind.FILTER_WHEEL, None, now)
    key = key_of(conn, rig_id)
    write_declaration(conn, EntityType.RIG, key, RigField.NO_WHEEL, 1, now)
    left = rig_filters.by_hand(rig_filters.read(conn, key))  # a plain list now, no places
    rig_filters.write(conn, key, [replace(p, position=n) for n, p in enumerate(left)])
    return frames


def declare_part(
    conn: sqlite3.Connection, rig_id: int, kind: str, piece_id: int | None, now: str | None = None
) -> list[int]:
    """`None` drops the user's word and goes back to the files'. Returns the frames requeued to
    `normalize`, which writes the part on each: none if nothing changed."""
    if kind not in PART_FIELDS:
        raise NotOfKindError(f"{kind} non e' una parte che si sceglie")
    key = key_of(conn, rig_id)
    if kind == InstrumentKind.FILTER_WHEEL:
        forget(conn, EntityType.RIG, key, RigField.NO_WHEEL)
    if piece_id is None:
        dropped = forget(conn, EntityType.RIG, key, kind)
        if not dropped:
            return []
    else:
        piece = conn.execute(
            "SELECT name FROM instruments WHERE id = ? AND kind = ?", (piece_id, kind)
        ).fetchone()
        if piece is None:
            raise NotOfKindError(f"{piece_id} non e' un pezzo di genere {kind}")
        if chosen_for(conn, rig_id).get(kind) == piece_id:
            return []
        write_declaration(conn, EntityType.RIG, key, kind, piece["name"], now)
        for other in GUIDES if kind in GUIDES else ():
            if other != kind:
                forget(conn, EntityType.RIG, key, other)
    frames = [r[0] for r in conn.execute("SELECT id FROM frames WHERE rig_id = ?", (rig_id,))]
    invalidate(conn, frames, StageName.NORMALIZE, now=now)
    return frames


# The field is the piece's kind, so a guide camera named like a camera is never taken for it.
_CHOSEN = """
SELECT d.entity_key, d.field AS kind, i.id FROM declarations d
JOIN instruments i ON i.kind = d.field AND i.name = d.value
WHERE d.entity_type = 'rig'
"""


def chosen_parts(conn: sqlite3.Connection) -> dict[str, dict[str, int]]:
    """Per rig key, the piece you gave it for each kind."""
    chosen: dict[str, dict[str, int]] = {}
    for r in conn.execute(_CHOSEN):
        chosen.setdefault(r["entity_key"], {})[r["kind"]] = r["id"]
    return chosen


def chosen_for(conn: sqlite3.Connection, rig_id: int) -> dict[str, int]:
    """`normalize` asks it for every frame: a lookup by key, not all the declarations."""
    row = _rig_or_none(conn, rig_id)
    if row is None:
        return {}
    found = conn.execute(_CHOSEN + " AND d.entity_key = ?", (decl_key(row),))
    return {r["kind"]: r["id"] for r in found}


def declare_spacers(
    conn: sqlite3.Connection, rig_id: int, piece_ids: list[int], now: str | None = None
) -> None:
    """The whole list replaces the one there is. No frame carries a spacer: nothing is requeued,
    and `write_spacers` gives them the rig's hours."""
    key = decl_key(_rig(conn, rig_id))
    names: list[str] = []
    for piece_id in dict.fromkeys(piece_ids):
        piece = conn.execute(
            "SELECT name FROM instruments WHERE id = ? AND kind = 'spacer'", (piece_id,)
        ).fetchone()
        if piece is None:
            raise NotOfKindError(f"{piece_id} non e' un distanziale")
        names.append(piece["name"])
    conn.execute(
        "DELETE FROM declarations WHERE entity_type = 'rig' AND entity_key = ?"
        " AND field LIKE 'spacer:%'",
        (key,),
    )
    for name in names:
        write_declaration(conn, EntityType.RIG, key, SPACER_FIELD + name, name, now)


# Spacers declared on each rig key, by name then id.
_SPACERS = """
SELECT d.entity_key, i.id FROM declarations d
JOIN instruments i ON i.kind = 'spacer' AND i.name = d.value
WHERE d.entity_type = 'rig' AND d.field LIKE 'spacer:%'
ORDER BY d.entity_key, i.name COLLATE NOCASE, i.id
"""


def spacers(conn: sqlite3.Connection) -> dict[int, list[int]]:
    """`{rig id: [spacer id]}` from the declarations: one home for parts, hours and numbers."""
    by_key: dict[str, list[int]] = {}
    for r in conn.execute(_SPACERS):
        by_key.setdefault(r["entity_key"], []).append(r["id"])
    return {rig["id"]: by_key[key] for key, rig in rigs_with_keys(conn) if key in by_key}


def write_spacers(conn: sqlite3.Connection) -> None:
    """Before counting: the hours of a spacer are its rigs'."""
    rows = [(rig_id, piece) for rig_id, pieces in spacers(conn).items() for piece in pieces]
    replace_rows(conn, "rig_spacers", ("rig_id", "piece_id"), rows)


def rig_names(conn: sqlite3.Connection) -> dict[str, str]:
    """Rig key -> the name the user gave it."""
    return declared_by_key(conn, EntityType.RIG, RigField.NAME)


class RigNameTakenError(ValueError):
    """Another rig already has that name, in any case: like two pieces or two filters."""


def declare_rig(conn: sqlite3.Connection, rig_id: int, name: str, now: str | None = None) -> bool:
    """Among the declarations, not in the row a merge can delete: the name comes back by itself
    when `normalize` rebuilds the same rig."""
    row = _rig(conn, rig_id)
    if not name:
        return False
    key = decl_key(row)
    if any(k != key and v.casefold() == name.casefold() for k, v in rig_names(conn).items()):
        raise RigNameTakenError(name)
    write_declaration(conn, EntityType.RIG, key, RigField.NAME, name, now)
    return True


# Only these kinds are in a rig's key (`optics|camera|focal`). `follow_rename` looks at names, not
# kinds, and real guide cameras carry camera-family names: called for one, it would move others'.
KEY_KINDS = RIG_KINDS


# The pieces a rig declaration carries in its value, with the kind as field: the parts you give it.
VALUE_KINDS = PART_FIELDS


def follow_piece(
    conn: sqlite3.Connection,
    kind: InstrumentKind,
    old_name: str,
    new_name: str,
    now: str | None = None,
) -> None:
    """Optics and camera move the rig key and the gear answers, a chosen part the value naming
    it."""
    if kind in KEY_KINDS:
        follow_rename(conn, old_name, new_name, now)
        signature.follow_piece(conn, kind, old_name, new_name, now)  # and the gear answers
    if kind == InstrumentKind.CAMERA and old_name != new_name:
        # N.I.N.A.'s start values by camera name, cameras only: the kept camera's win
        conn.execute(
            "UPDATE OR IGNORE nina_camera_start SET camera = ? WHERE camera = ?",
            (new_name, old_name),
        )
        conn.execute("DELETE FROM nina_camera_start WHERE camera = ?", (old_name,))
    if kind in VALUE_KINDS:
        conn.execute(
            "UPDATE declarations SET value = ?"
            " WHERE entity_type = 'rig' AND field = ? AND value = ?",
            (new_name, kind, old_name),
        )
    if kind == InstrumentKind.SPACER:
        # on a merge a rig may hold both: the kept one stays, once
        conn.execute(
            "UPDATE OR IGNORE declarations SET field = ?, value = ?"
            " WHERE entity_type = 'rig' AND field = ?",
            (SPACER_FIELD + new_name, new_name, SPACER_FIELD + old_name),
        )
        conn.execute(
            "DELETE FROM declarations WHERE entity_type = 'rig' AND field = ?",
            (SPACER_FIELD + old_name,),
        )


# What a rig says of its wheel: the piece, or that there is none.
_WHEEL_FIELDS = (InstrumentKind.FILTER_WHEEL, RigField.NO_WHEEL)


def follow_rename(
    conn: sqlite3.Connection, old_name: str, new_name: str, now: str | None = None
) -> None:
    """The key carries the piece's name: without following it the rig's name would be orphaned and
    the rebuilt rig would come back nameless."""
    rows = conn.execute(
        "SELECT entity_key, field, value FROM declarations WHERE entity_type = 'rig'"
    ).fetchall()
    with_spacers = {r["entity_key"] for r in rows if r["field"].startswith(SPACER_FIELD)}
    with_wheel = {r["entity_key"] for r in rows if r["field"] in _WHEEL_FIELDS}
    for key in name_keyed_rigs(conn):  # the selection's thresholds too (#125)
        if (moved := renamed_rig_key(key, old_name, new_name)) is not None:
            if moved != key and rig_filters.read(conn, moved):
                rig_filters.write(conn, key, [])  # the kept rig's places win whole
            follow_key(conn, "rig_key", key, moved)
    for r in rows:
        new_key = renamed_rig_key(r["entity_key"], old_name, new_name)
        if new_key is None:
            continue
        forget(conn, EntityType.RIG, r["entity_key"], r["field"])
        if r["field"].startswith(SPACER_FIELD) and new_key in with_spacers:
            continue  # the kept rig's spacers win whole, like its mount
        if r["field"] in _WHEEL_FIELDS and new_key in with_wheel:
            continue  # a wheel and "Senza ruota" never together
        conn.execute(
            "INSERT INTO declarations(entity_type, entity_key, field, value, created_at)"
            " VALUES(?, ?, ?, ?, ?) ON CONFLICT(entity_type, entity_key, field)"
            " DO NOTHING",  # if the target rig already has an answer, its own wins
            (EntityType.RIG, new_key, r["field"], r["value"], now or now_iso()),
        )
