"""What a setup's night plans lack (attrezzatura.md, "Cosa manca ai piani"): only data nobody gives,
neither the user, the files nor the N.I.N.A. profile. Null checks on written rows, no computing."""

import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from . import night_compose, night_setup, rig_wheel
from .night_setup import FLIP_FIELDS, SEASON_TEMPS, NightSetup, Plannable


class Where(StrEnum):
    """Where a missing datum is written: a piece's card, the setup, its night in Impostazioni."""

    PIECE = "piece"
    RIG = "rig"
    NIGHT = "night"


@dataclass(frozen=True, slots=True)
class Missing:
    """One datum no plan can count on: a field of a piece's card or of the setup's night, or what
    the setup lacks. `piece_id`: the piece; `position`: the wheel's place to confirm, from 1."""

    what: str  # `resolution`: both sides; `temperature`: the seasons'; `place`: to confirm
    where: Where
    piece_id: int | None = None
    position: int | None = None


def of_rigs(
    conn: sqlite3.Connection,
    rigs: Sequence[Mapping[str, Any]],
    pieces: Mapping[int, Mapping[str, Any]],
) -> dict[int, list[Missing]]:
    """Per rig id, in the page's order: `rigs` and `pieces` as `inventory` reads them."""
    planned = {p.id: p for p in night_setup.every(conn)}
    return {
        r["id"]: [
            *_camera(r, pieces, planned[r["id"]]),
            *_wheel(conn, r, planned[r["id"]]),
            *_night(conn, planned[r["id"]]),
        ]
        for r in rigs
    }


def _camera(
    rig: Mapping[str, Any], pieces: Mapping[int, Mapping[str, Any]], p: Plannable
) -> list[Missing]:
    """The camera itself, or the empty fields of its card a plan reads; the pixel and the sides
    give a mosaic its panels. Not the rig's focal: only files and sky give it, no page does."""
    card = pieces.get(rig["camera_id"])
    if card is None:
        return [Missing("camera", Where.RIG)]
    said = {
        "camera_type": p.colour,
        "cooled": p.cooled,
        "pixel_size_um": card["pixel_size_um"],
        "resolution": card["width_px"] and card["height_px"],
    }
    return [Missing(f, Where.PIECE, card["id"]) for f, v in said.items() if v is None]


def _wheel(conn: sqlite3.Connection, rig: Mapping[str, Any], p: Plannable) -> list[Missing]:
    """Whether there is a wheel, its places, a filter at least, and the places to confirm."""
    if p.wheel_unknown:
        return [Missing("filter_wheel", Where.RIG)]
    if not p.wheel:
        return []
    out = []
    if p.slots_unknown:
        out.append(Missing("slots", Where.PIECE, night_setup.wheel_piece(conn, p.id)))
    asked = rig_wheel.to_confirm(conn, p.rig_key)
    if not asked and not any(part["kind"] == "filter" for part in rig["parts"]):
        out.append(Missing("filters", Where.RIG))
    return out + [Missing("place", Where.RIG, position=n) for n, _ in asked]


def _night(conn: sqlite3.Connection, p: Plannable) -> list[Missing]:
    """The night's times, the flip's numbers, the flats, and one temperature for the seasons."""
    ns = night_setup.for_the_night(conn, p.rig_key)
    times = [f for f in night_compose.timing(ns).missing if f != "flat_min"]
    fields = [*times, *(f for f in FLIP_FIELDS if getattr(ns, f) is None), *_flats(ns)]
    given = night_setup.automatic(night_setup.read_profile(conn, p.rig_key), bool(p.cooled))
    if p.cooled and any(getattr(ns, f) is None and f not in given for f in SEASON_TEMPS):
        fields.append("temperature")
    return [Missing(f, Where.NIGHT) for f in fields]


def _flats(ns: NightSetup) -> list[str]:
    """Flats yes or no; with flats, their minutes and whether there is a panel."""
    if ns.flat_on is None:
        return ["flat_on"]
    asked = ("flat_min", "flat_panel") if ns.flat_on else ()
    return [f for f in asked if getattr(ns, f) is None]
