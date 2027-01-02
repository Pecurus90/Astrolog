"""The kind decides a card's fields, here and not in the page: the browser is not the only caller,
and the schema alone would let a mount be born with a telescope's aperture."""

import sqlite3
from collections.abc import Collection
from typing import Any, Final

from fastapi import HTTPException

from ..db import idlist
from ..spine import gear
from ..spine import unfiltered as unfiltered_reader
from ..spine.stages import StageName, invalidate
from ..vocab.instruments import InstrumentKind
from .models_gear import InstrumentCorrection

# The maker's sheet, kind by kind and in reading order (ADR 0021). The camera's file-told fields
# are `declarations.CAMERA_SPECS`, kept among the declarations; the guide camera's are not.
_COMMON = ("brand", "model")
_ON_EVERY_PIECE = ("weight_kg", "notes")  # Card fields closing every kind's sheet.
# [T] board v82 `TEC` camera: sensor, resolution, pixel, mono or colour, ADC
_SENSOR = ("sensor", "width_px", "height_px", "pixel_size_um", "camera_type", "adc_bits")
# What the imaging camera makes of the light (`research_formula`).
_ELECTRONS = ("qe_pct", "e_per_adu", "full_well_e")
# Back-end fields of optics and reducers: image circle and back focus, mm.
_BACK_END = ("image_circle_mm", "required_backfocus_mm", "backfocus_tolerance_mm")
# Card fields of each instrument kind, in reading order: common, own, then weight and notes.
CARD: Final[dict[InstrumentKind, tuple[str, ...]]] = {
    kind: (*_COMMON, *own, *_ON_EVERY_PIECE)
    for kind, own in {
        InstrumentKind.OPTICS: (
            "optical_design",
            "aperture_mm",
            "obstruction_pct",
            "focal_mm",
            *_BACK_END,
        ),
        InstrumentKind.CAMERA: (*_SENSOR, *_ELECTRONS, "cooled", "cooling_c", "thickness_mm"),
        InstrumentKind.MOUNT: ("payload_kg", "payload_no_cw_kg"),
        InstrumentKind.REDUCER: ("reducer_factor", *_BACK_END),
        InstrumentKind.FILTER_WHEEL: ("slots", "filter_size", "thickness_mm"),
        InstrumentKind.GUIDE_SCOPE: ("aperture_mm", "focal_mm"),
        InstrumentKind.GUIDE_CAMERA: (*_SENSOR, "thickness_mm"),
        InstrumentKind.FOCUSER: ("step_um", "total_steps"),
        InstrumentKind.OAG: ("thickness_mm", "prism_mm"),
        InstrumentKind.SPACER: ("thickness_mm",),
    }.items()
}


class FieldNotOfKindError(ValueError):
    """A field that kind's card does not ask for; the route that exposes it makes it a 422."""

    def __init__(self, kind: InstrumentKind, fields: list[str]) -> None:
        """Names the kind and the stray fields; keeps the fields for the 422's detail."""
        super().__init__(f"{kind} non ha {', '.join(fields)}")
        self.fields = fields


def of_the_kind(kind: InstrumentKind, fields: dict[str, Any]) -> dict[str, Any]:
    """Refused, not dropped: a field the kind lacks is the caller's mistake, and swallowing it would
    accept an answer that did not do what it said."""
    # they say which piece and its name, for every kind: not card fields
    stray = sorted(set(fields) - {"kind", "name", "merge_into", *CARD[kind]})
    if stray:
        raise FieldNotOfKindError(kind, stray)
    return fields


def refused(err: FieldNotOfKindError) -> HTTPException:
    """A code, not a sentence. Here because more than one route translates it, and separate
    translations of one exception drift at the first field added."""
    return HTTPException(
        status_code=422, detail={"code": "field_not_of_kind", "fields": err.fields}
    )


def answer(
    conn: sqlite3.Connection, instrument_id: int, edit: InstrumentCorrection, now: str
) -> set[int]:
    """The corrected card, or the merge with another piece. Returns the frames to requeue."""
    if edit.merge_into is not None:
        return merge(conn, instrument_id, edit.merge_into, now)
    colour_before = _colour(conn, instrument_id)
    pixel_before = _pixel(conn, instrument_id)
    kind = _kind(conn, instrument_id)  # None: `declare_instrument` raises the LookupError
    sent = edit.model_dump(exclude_unset=True)
    card = {k: v for k, v in sent.items() if k != "name" or v is not None}  # null empties
    if kind is not None:
        of_the_kind(kind, card)
    if not gear.declare_instrument(conn, instrument_id, card, now):
        return set()
    requeued: set[int] = set()
    # The colour also answers for the frames that do not name their filter, requeued only if it
    # changes: "mono" on a camera already treated as mono moves nothing.
    if "camera_type" in card and _colour(conn, instrument_id) != colour_before:
        requeued.update(unfiltered_reader.requeue(conn, instrument_id))
    if _pixel(conn, instrument_id) != pixel_before:
        requeued.update(focal_again(conn, instrument_id, now))
    return requeued


# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# Frames shot with a camera, through their rig; `focal_again` keeps those without a pixel size.
_CAMERA_FRAMES = "SELECT f.id FROM frames f JOIN rigs r ON r.id = f.rig_id WHERE r.camera_id = ?"
_NO_PIXEL = " AND pixel_size_um IS NULL"  # Filter: frames whose header gives no pixel size.


def focal_again(conn: sqlite3.Connection, camera_id: int, now: str) -> list[int]:
    """The frames without `XPIXSZ` measure their focal with the card's pixel (Issue #62)."""
    frames = [r[0] for r in conn.execute(_CAMERA_FRAMES, (camera_id,))]
    return _without_pixel(conn, frames, now)


def _without_pixel(conn: sqlite3.Connection, frames: Collection[int], now: str) -> list[int]:
    """Of these frames, the ones without `XPIXSZ` go back to `normalize`: their focal is the
    sky's scale with the camera's pixel (ADR 0016), no new solve."""
    with idlist.holding(conn, frames) as listed:
        bare = [
            r[0]
            for r in conn.execute(
                f"SELECT id FROM frames WHERE id IN {listed}{_NO_PIXEL}"  # noqa: S608
            )
        ]
    invalidate(conn, bare, StageName.NORMALIZE, now=now)
    return bare


def _pixel(conn: sqlite3.Connection, instrument_id: int) -> float | None:
    """A camera's pixel as the page and normalize read it, your word over the files'."""
    return gear.camera_specs(conn).get(instrument_id, {}).get("pixel_size_um")


def merge(conn: sqlite3.Connection, instrument_id: int, into_id: int, now: str) -> set[int]:
    """The merge of two spellings. Returns the frames to requeue."""
    colour_before = _colour(conn, into_id)
    pixel_before = _pixel(conn, into_id)
    absorbed_pixel = _pixel(conn, instrument_id)
    merged = gear.merge_instrument(conn, instrument_id, into_id, now)
    requeued = set(merged)
    # the absorbed camera's answer passes to the kept one: its frames feel it if it changes
    if _colour(conn, into_id) != colour_before:
        requeued.update(unfiltered_reader.requeue(conn, into_id))
    pixel = _pixel(conn, into_id)
    if pixel != pixel_before:
        requeued.update(focal_again(conn, into_id, now))
    # the absorbed camera's frames, already off their rigs, now read the kept pixel (Issue #64)
    if pixel != absorbed_pixel:
        requeued.update(_without_pixel(conn, merged, now))
    return requeued


def _kind(conn: sqlite3.Connection, instrument_id: int) -> InstrumentKind | None:
    """The kind of an instrument by id, or None when no such instrument exists."""
    row = conn.execute("SELECT kind FROM instruments WHERE id = ?", (instrument_id,)).fetchone()
    return None if row is None else row["kind"]


def _colour(conn: sqlite3.Connection, instrument_id: int) -> bool:
    """The same fact `normalize` reads (`unfiltered.is_colour`), read by id: the answer may also
    rename the camera."""
    row = conn.execute(
        "SELECT kind, name FROM instruments WHERE id = ?", (instrument_id,)
    ).fetchone()
    return (
        row is not None
        and row["kind"] == InstrumentKind.CAMERA
        and unfiltered_reader.is_colour(conn, row["name"])
    )
