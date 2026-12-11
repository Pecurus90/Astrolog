"""Rig card on Gear page (board v82): title, ten slots, field box on comparison frame.
Pure; boxes depend on every rig, so counter writes them (`gear_usage.write_fields`)."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum

from ..db.row import Row

# The comparison frame: the widest field plus 15%, never under 0.9 deg, two thirds as tall.
# [T] board Attrezzatura v82, `confronto` 323
FRAME_MARGIN = 1.15
FRAME_MIN_DEG = 0.9  # [T] board `confronto`
FRAME_ASPECT = 1.5  # [T] board `confronto`


class Slot(StrEnum):
    """The ten parts of a rig, in the card's order (board v82 `PARTI`)."""

    OPTICS = "optics"
    CAMERA = "camera"
    REDUCER = "reducer"
    FILTER_WHEEL = "filter_wheel"
    SPACER = "spacer"
    MOUNT = "mount"
    FOCUSER = "focuser"
    GUIDE = "guide"
    GUIDE_CAMERA = "guide_camera"
    SOFTWARE = "software"


# A rig guides with a scope or an OAG (ADR 0021): either fills the one slot.
_SLOT_OF_PART = {
    "reducer": Slot.REDUCER,
    "filter_wheel": Slot.FILTER_WHEEL,
    "spacer": Slot.SPACER,
    "mount": Slot.MOUNT,
    "focuser": Slot.FOCUSER,
    "guide_scope": Slot.GUIDE,
    "oag": Slot.GUIDE,
    "guide_camera": Slot.GUIDE_CAMERA,
    "software": Slot.SOFTWARE,
}


@dataclass(frozen=True)
class Piece:
    """An optics or camera as the title reads it."""

    name: str
    brand: str | None
    model: str | None


# SQL: the columns `piece_of` reads, from the optics `o` and camera `c` that `pieces_join` joins.
PIECE_NAMES = (
    "o.name AS optics, c.name AS camera, o.brand AS optics_brand, o.model AS optics_model,"
    " c.brand AS camera_brand, c.model AS camera_model"
)


def pieces_join(holder: str) -> str:
    """SQL joining `holder`'s optics as `o` and camera as `c`: a rig `g`, or a production row."""
    return (
        f"LEFT JOIN instruments o ON o.id = {holder}.optics_id"
        f" LEFT JOIN instruments c ON c.id = {holder}.camera_id"
    )


def piece_of(row: Row, role: str) -> Piece | None:
    """The optics or camera of a rig row read with `<role>`, `<role>_brand`, `<role>_model`."""
    name = row[role]
    return Piece(name, row[f"{role}_brand"], row[f"{role}_model"]) if name else None


def slots(optics: str | None, camera: str | None, part_kinds: Iterable[str]) -> dict[Slot, bool]:
    """Which slots hold something, in card order. Filters are not a slot: they sit in the ring."""
    held = {_SLOT_OF_PART[k] for k in part_kinds if k in _SLOT_OF_PART}
    if optics:
        held.add(Slot.OPTICS)
    if camera:
        held.add(Slot.CAMERA)
    return {s: s in held for s in Slot}


def field_boxes(
    fields: Mapping[int, tuple[float, float]], moon_deg: float
) -> tuple[dict[int, tuple[float, float]], float | None]:
    """Each rig's field (width, height in degrees) as a box on one frame, in percent, and the full
    Moon on that frame. A box never taller than the frame; no fields, no frame."""
    if not fields:
        return {}, None
    width = max(FRAME_MIN_DEG, *(w for w, _ in fields.values())) * FRAME_MARGIN
    height = width / FRAME_ASPECT
    boxes = {k: (w / width * 100, min(100.0, h / height * 100)) for k, (w, h) in fields.items()}
    return boxes, moon_deg / width * 100


def short(piece: Piece) -> str:
    """The model if written, else the name without its brand, else the whole name. No list of
    brands: only the one written on the piece."""
    if piece.model:
        return piece.model
    brand = piece.brand
    if brand and piece.name.lower().startswith(brand.lower() + " "):
        return piece.name[len(brand) + 1 :].strip() or piece.name
    return piece.name


def title_of(row: Row) -> str:
    """The title of a rig row read with its name and its two pieces' brand and model."""
    return title(row["name"], piece_of(row, "optics"), piece_of(row, "camera"))


def title(name: str | None, optics: Piece | None, camera: Piece | None) -> str:
    """The rig's one name (#141): yours, else its two pieces short, "?" for the missing one
    (board `corto`)."""
    if name:
        return name
    return " · ".join(short(p) if p else "?" for p in (optics, camera))  # glifo-ok: board sep
