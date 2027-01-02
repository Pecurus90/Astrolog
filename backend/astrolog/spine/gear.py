"""The gear cards: what the user declares to own. Renaming or merging a piece learns the rule on the
old spelling, or the next scan would recreate it; what changes a frame's meaning requeues it."""

import json
import sqlite3
from collections.abc import Collection, Mapping, Sequence
from typing import Any

from ..db import idlist
from ..db.row import Row
from ..vocab.filters import Passband, passband_from_bands
from ..vocab.instruments import InstrumentKind
from . import counts, gear_usage, previews, rig_filters, rigs, signature
from .declarations import (
    ALIAS_KINDS,
    CAMERA_SPECS,
    EntityType,
    declare_instrument_spec,
    filters_changed,
    follow_filter_key,
    follow_not_same_as,
    forget,
    instrument_key,
    refuse_filter_key_taken,
    rename,
)
from .stages import StageName, invalidate

# Closed like the preference keys: a field that is not here does not get in.
INSTRUMENT_FIELDS = (
    "name", "brand", "model", "optical_design", "camera_type", "sensor", "pixel_size_um",
    "width_px", "height_px", "adc_bits", "cooled", "cooling_c", "aperture_mm", "focal_mm",
    "image_circle_mm", "required_backfocus_mm", "backfocus_tolerance_mm", "reducer_factor",
    "thickness_mm", "prism_mm", "filter_size", "step_um", "total_steps", "weight_kg",
    "payload_kg", "payload_no_cw_kg", "slots", "notes",
    "obstruction_pct", "qe_pct", "e_per_adu", "full_well_e",
)  # fmt: skip
# A filter card's physical fields: size, thickness, mounted, made for fast optics.
FILTER_SPECS = ("filter_size", "thickness_mm", "mounted", "fast_optics")
# Every field a filter card accepts from the user.
FILTER_FIELDS = ("name", "brand", "model", *FILTER_SPECS)


def _set_fields(
    conn: sqlite3.Connection,
    table: str,
    row_id: int,
    fields: Mapping[str, Any],
    allowed: Collection[str],
) -> bool:
    """Updates a row's allowed fields among those given; whether any was there to write."""
    chosen = {k: v for k, v in fields.items() if k in allowed}
    if not chosen:
        return False
    columns = ", ".join(f'"{k}" = ?' for k in chosen)
    conn.execute(
        f"UPDATE {table} SET {columns} WHERE id = ?",  # noqa: S608 - columns from a closed list
        [*chosen.values(), row_id],
    )
    return True


def declare_instrument(
    conn: sqlite3.Connection,
    instrument_id: int,
    fields: Mapping[str, Any],
    now: str | None = None,
) -> bool:
    """A camera's `CAMERA_SPECS` go among the declarations: the column belongs to the files, and
    the spine rewrites it."""
    row = conn.execute(
        "SELECT kind, name FROM instruments WHERE id = ?", (instrument_id,)
    ).fetchone()
    if row is None:
        raise LookupError(f"strumento {instrument_id}")
    new_name: str = fields.get("name") or ""
    renamed = bool(new_name) and new_name != row["name"]
    if renamed and row["kind"] in ALIAS_KINDS:
        rename(conn, row["kind"], row["name"], new_name, now)
    specs = {
        k: v
        for k, v in fields.items()
        if k in CAMERA_SPECS and row["kind"] == InstrumentKind.CAMERA
    }
    columns = [f for f in INSTRUMENT_FIELDS if f not in specs]
    changed = _set_fields(conn, "instruments", instrument_id, fields, columns) or bool(specs)
    for field, value in specs.items():
        if value is None:  # emptied: the files' word is back
            key = instrument_key(row["kind"], row["name"])
            forget(conn, EntityType.INSTRUMENT, key, field)
        else:
            declare_instrument_spec(conn, row["kind"], row["name"], field, value, now)
    if renamed:  # the rig's key carries the piece's name too
        _move_instrument_declarations(conn, row["kind"], row["name"], new_name, merging=False)
        rigs.follow_piece(conn, row["kind"], row["name"], new_name, now)
    if changed:
        # from now on the user said it, not the spine
        conn.execute("UPDATE instruments SET detected = 0 WHERE id = ?", (instrument_id,))
    return changed


def _move_instrument_declarations(
    conn: sqlite3.Connection,
    kind: InstrumentKind,
    old_name: str,
    new_name: str,
    *,
    merging: bool,
) -> None:
    """On a rename what moves wins: the new name holds only leftovers. On a merge the kept piece's
    card wins, and the absorbed one fills only what it left empty."""
    old, new = instrument_key(kind, old_name), instrument_key(kind, new_name)
    if not merging:
        conn.execute(
            "DELETE FROM declarations WHERE entity_type = 'instrument' AND entity_key = ?", (new,)
        )
    conn.execute(
        "UPDATE OR IGNORE declarations SET entity_key = ?"
        " WHERE entity_type = 'instrument' AND entity_key = ?",
        (new, old),
    )
    conn.execute(
        "DELETE FROM declarations WHERE entity_type = 'instrument' AND entity_key = ?", (old,)
    )
    previews.follow_instrument(conn, kind, old_name, new_name, merging=merging)
    if kind == InstrumentKind.CAMERA:
        follow_not_same_as(conn, old_name, new_name)


def camera_specs(conn: sqlite3.Connection) -> dict[int, dict[str, Any]]:
    """`{id: {field: value}}` of every camera: field by field, the user's word beats the files."""
    written: dict[str, dict[str, Any]] = {}
    for r in conn.execute(
        "SELECT entity_key, field, value FROM declarations"
        " WHERE entity_type = 'instrument' AND field IN (SELECT value FROM json_each(?))",
        (json.dumps(CAMERA_SPECS),),
    ):
        written.setdefault(r["entity_key"], {})[r["field"]] = r["value"]
    return {
        r["id"]: {
            f: written.get(instrument_key(r["kind"], r["name"]), {}).get(f, r[f])
            for f in CAMERA_SPECS
        }
        for r in conn.execute(
            f"SELECT id, kind, name, {', '.join(CAMERA_SPECS)} FROM instruments"  # noqa: S608
            " WHERE kind = 'camera'"
        )
    }


def files_told(conn: sqlite3.Connection) -> dict[int, list[str]]:
    """`{camera id: [field]}` the files said and you did not overwrite: only a camera's specs come
    from the files, every other card field is yours."""
    declared = {
        (r["entity_key"], r["field"])
        for r in conn.execute(
            "SELECT entity_key, field FROM declarations WHERE entity_type = 'instrument'"
        )
    }
    return {
        r["id"]: [
            f
            for f in CAMERA_SPECS
            if r[f] is not None and (instrument_key(r["kind"], r["name"]), f) not in declared
        ]
        for r in conn.execute(
            f"SELECT id, kind, name, {', '.join(CAMERA_SPECS)} FROM instruments"  # noqa: S608
            " WHERE kind = 'camera'"
        )
    }


def declare_filter(  # noqa: PLR0913
    conn: sqlite3.Connection,
    filter_id: int,
    fields: Mapping[str, Any],
    bands: Sequence[Mapping[str, Any]] | None = None,
    is_none: bool | None = None,
    now: str | None = None,
) -> list[int]:
    """The canonical band derives from the bands it passes. Returns the frames to requeue: the
    band changes the answers downstream."""
    row = conn.execute(
        "SELECT name, passband, is_none FROM filters WHERE id = ?", (filter_id,)
    ).fetchone()
    if row is None:
        raise LookupError(f"filtro {filter_id}")
    new_name = fields.get("name")
    if new_name and new_name != row["name"] and not row["is_none"]:
        refuse_filter_key_taken(conn, new_name, filter_id)
        # The "no filter" row's name comes from the vocabulary: a rule on "none" would decide for
        # every camera in place of its answer.
        rename(conn, "filter", row["name"], new_name, now)
        signature.follow_filter(conn, row["name"], new_name)  # the answer keeps the NAME
        follow_filter_key(conn, row["name"], new_name)  # the answers under its name too (#125)
    _set_fields(conn, "filters", filter_id, fields, FILTER_FIELDS)
    if is_none is not None:
        # "no filter" IS a band of the closed domain: the switch alone would leave the old band,
        # two homes for one fact; taken back, the band is the saved bands' again
        band = row["passband"]
        if is_none:
            band = Passband.NO_FILTER
        elif row["is_none"]:
            band = _saved_band(conn, filter_id)
        conn.execute(
            "UPDATE filters SET is_none = ?, passband = ? WHERE id = ?",
            (int(is_none), band, filter_id),
        )
    if bands is not None:
        conn.execute("DELETE FROM filter_bands WHERE filter_id = ?", (filter_id,))
        for b in bands:
            conn.execute(
                "INSERT INTO filter_bands(filter_id, band, width_nm) VALUES(?, ?, ?)",
                (filter_id, b["band"], b.get("width_nm")),
            )
        conn.execute(
            "UPDATE filters SET passband = ? WHERE id = ?",
            (passband_from_bands([b["band"] for b in bands]), filter_id),
        )
    after = conn.execute("SELECT passband FROM filters WHERE id = ?", (filter_id,)).fetchone()
    if new_name or after["passband"] != row["passband"]:
        filters_changed(conn, now)  # a name with a known band is a spelling, an unknown one not
    if after["passband"] == row["passband"]:
        # brand, model or a note do not change what a frame means: nothing is redone
        return []
    frames = [r[0] for r in conn.execute("SELECT id FROM frames WHERE filter_id = ?", (filter_id,))]
    invalidate(conn, frames, StageName.NORMALIZE, now=now)
    return frames


def _rigs_using(conn: sqlite3.Connection, instrument_id: int) -> list[int]:
    """The rigs whose key carries that piece's name."""
    return [
        r[0]
        for r in conn.execute(
            "SELECT id FROM rigs WHERE optics_id = ? OR camera_id = ?",
            (instrument_id, instrument_id),
        )
    ]


def _saved_band(conn: sqlite3.Connection, filter_id: int) -> Passband:
    """What the filter's saved bands say, else unknown."""
    saved = [r[0] for r in conn.execute(_SAVED_BANDS, (filter_id,))]
    return passband_from_bands(saved)


# The bands saved on a filter.
_SAVED_BANDS = "SELECT band FROM filter_bands WHERE filter_id = ?"


class MergeRefusedError(ValueError):
    """A merge the spine refuses, with its reason: the route maps it to 422. Any other
    `ValueError` is a fault and stays one."""


def mergeable(src: Row, dst: Row) -> bool:
    """Only kinds with spellings to merge: without the rule the next scan would recreate the old
    one. The page offers these merges and `merge_instrument` refuses the others."""
    return src["id"] != dst["id"] and src["kind"] == dst["kind"] and src["kind"] in ALIAS_KINDS


def merge_instrument(
    conn: sqlite3.Connection, from_id: int, into_id: int, now: str | None = None
) -> list[int]:
    """The rule is learnt, the absorbed row and the rigs using it go, and the frames are requeued:
    `normalize` hooks them to the right piece."""
    src = conn.execute("SELECT id, kind, name FROM instruments WHERE id = ?", (from_id,)).fetchone()
    dst = conn.execute("SELECT id, kind, name FROM instruments WHERE id = ?", (into_id,)).fetchone()
    if src is None or dst is None:
        raise LookupError(f"pezzo {from_id if src is None else into_id}")
    if not mergeable(src, dst):
        raise MergeRefusedError(f"{from_id} non si unisce in {into_id}: non e' `mergeable`")
    rename(conn, src["kind"], src["name"], dst["name"], now)
    rigs.follow_piece(conn, src["kind"], src["name"], dst["name"], now)
    _move_instrument_declarations(conn, src["kind"], src["name"], dst["name"], merging=True)
    rig_ids = _rigs_using(conn, from_id)
    frames = set(_detach_rigs(conn, rig_ids)) | _detach_from_frames(conn, from_id)
    conn.execute("DELETE FROM instruments WHERE id = ?", (from_id,))
    gear_usage.restore_rigs(conn, now)
    invalidate(conn, frames, StageName.NORMALIZE, now=now)
    return sorted(frames)


def _detach_from_frames(conn: sqlite3.Connection, instrument_id: int) -> set[int]:
    """Without it the foreign key keeps the row from being deleted, and the whole Apply fails,
    taking the good answers with it."""
    detached: set[int] = set()
    for kind in counts.CARRIED:
        frames = [
            r[0]
            for r in conn.execute(
                f"SELECT id FROM frames WHERE {kind}_id = ?",  # noqa: S608 - our own kinds
                (instrument_id,),
            )
        ]
        if frames:
            conn.execute(
                f"UPDATE frames SET {kind}_id = NULL WHERE {kind}_id = ?",  # noqa: S608
                (instrument_id,),
            )
            detached.update(frames)
    return detached


def band_unknown(row: Row) -> bool:
    """The "which filter is it?" question of the review page."""
    return row["passband"] == Passband.UNKNOWN


def filter_target(row: Row) -> bool:
    """Whether a filter can receive a merge or be chosen as "one of yours": one home for the
    dropdowns and for whoever merges."""
    return not row["is_none"] and not band_unknown(row)


def filter_mergeable(src: Row, dst: Row) -> bool:
    """Never from "no filter" (a rule on "none" answers every camera); a standard row only into one
    of its band with no standard. The page offers these, `merge_filter` refuses the others."""
    standard_moves = src["standard"] is None or (
        dst["standard"] is None and dst["passband"] == src["passband"]
    )
    return src["id"] != dst["id"] and not src["is_none"] and filter_target(dst) and standard_moves


# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# A filter's row, by id.
FILTER_BY_ID = "SELECT id, name, is_none, passband, standard FROM filters WHERE id = ?"
FILTER_FRAMES = "SELECT id FROM frames WHERE filter_id = ?"  # Frames shot through a filter.
# Unlinks every frame from a filter (filter_id set NULL), by filter id.
_FRAMES_OFF_FILTER = "UPDATE frames SET filter_id = NULL WHERE filter_id = ?"
_DELETE_FILTER = "DELETE FROM filters WHERE id = ?"  # Deletes a filter, by id.
STANDARD_MOVES = "UPDATE filters SET standard = ? WHERE id = ?"  # Gives a filter a standard.


def merge_filter(
    conn: sqlite3.Connection,
    from_id: int,
    into_id: int,
    now: str | None = None,
    *,
    into_none: bool = False,
) -> list[int]:
    """`into_none`: the answer "no filter" given when that row exists, the spelling joins it."""
    src = conn.execute(FILTER_BY_ID, (from_id,)).fetchone()
    dst = conn.execute(FILTER_BY_ID, (into_id,)).fetchone()
    if src is None or dst is None:
        raise LookupError(f"filtro {from_id if src is None else into_id}")
    _, src_name, src_none, _, src_standard = src
    _, dst_name, dst_none, _, _ = dst
    joins_none = into_none and dst_none and not src_none
    if not (joins_none or filter_mergeable(src, dst)):
        raise MergeRefusedError("si unisce un filtro vero in un altro, con la banda nota")
    signature.follow_filter(conn, src_name, dst_name)  # "the same filter" there too
    follow_filter_key(conn, src_name, dst_name)
    frames = [r[0] for r in conn.execute(FILTER_FRAMES, (from_id,))]
    conn.execute(_FRAMES_OFF_FILTER, (from_id,))
    conn.execute(_DELETE_FILTER, (from_id,))
    if src_standard is not None:  # after the delete: one row per standard
        conn.execute(STANDARD_MOVES, (src_standard, into_id))
    rename(conn, "filter", src_name, dst_name, now)
    if any(into_id in held for held in rig_filters.held(conn).values()):
        gear_usage.write_parts(conn)  # a filter in a wheel's place may have no frames to requeue
    invalidate(conn, frames, StageName.NORMALIZE, now=now)
    return frames


def _detach_rigs(conn: sqlite3.Connection, rig_ids: Collection[int]) -> list[int]:
    """Rigs are detected: `normalize` remakes them, identical or better, on the next pass."""
    if not rig_ids:
        return []
    with idlist.holding(conn, rig_ids) as listed:
        frames = [
            r[0]
            for r in conn.execute(
                f"SELECT id FROM frames WHERE rig_id IN {listed}"  # noqa: S608 - our constant
            )
        ]
        conn.execute(f"UPDATE frames SET rig_id = NULL WHERE rig_id IN {listed}")  # noqa: S608
        conn.execute(f"DELETE FROM rigs WHERE id IN {listed}")  # noqa: S608 - our constant
    return frames
