"""The rows come from `spine/inventory.py` with the counts the Archive and Nights already use; what
is unknown arrives `null`, not zero, so the page can say why it is missing."""

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends

from ..spine import gear, inventory, night_setup, plan_missing, rig_card, rig_filters
from ..spine import rigs as rigs_spine
from ..units import MOON_DIAMETER_DEG
from ..vocab.filters import band_passbands
from . import instrument_answer
from .deps import get_db
from .gear_ranges import RANGES, Ends
from .models_gear import GearList

router = APIRouter(prefix="/api/v1", tags=["gear"])


@router.get("/gear", response_model=GearList)
def gear_list(conn: sqlite3.Connection = Depends(get_db)) -> GearList:
    """The pieces you own, by kind, with the rigs and the filters.

    No pagination, and not by oversight: anyone's gear fits in one screen -- whoever has a hundred
    thousand frames still has a handful of telescopes -- and paging it would mean one more round to
    see what fits in one."""
    # one snapshot: a run behind may drop a setup between two reads
    conn.execute("BEGIN")
    pieces = inventory.instruments(conn)
    for p in pieces:
        # only the merges the spine accepts: the same rule as the answer
        p["mergeable_into"] = [o["id"] for o in pieces if gear.mergeable(p, o)]
    filters = inventory.filters(conn)
    for f in filters:
        f["mergeable_into"] = [o["id"] for o in filters if gear.filter_mergeable(f, o)]
    rigs = inventory.rigs(conn)
    for r in rigs:
        _card(r)
    _missing(conn, rigs, pieces)
    for r in rigs:
        _places(conn, r)
    # the rig where "Seleziona montatura" opens: the most used still without a mount
    wanting = next((r["id"] for r in rigs if not _holds(r, "mount")), None)
    for p in pieces:
        if p["kind"] == "mount" and p["no_hours"] == "no_rig" and not p["in_rigs"]:
            p["rig_for_mount"] = wanting
    boxes, moon_width_pct = inventory.fields(conn)
    brands = inventory.brands(conn)
    conn.execute("COMMIT")
    return GearList.model_validate(
        {
            "instruments": pieces,
            "rigs": rigs,
            "filters": filters,
            # The api, not the spine, knows which fields a kind's card asks for: the same table
            # with which the answer rejects a field that kind does not have.
            "cards": instrument_answer.CARD,
            "moon_deg": MOON_DIAMETER_DEG,
            "fields": boxes,
            "moon_width_pct": moon_width_pct,
            "brands": brands,
            "band_passbands": band_passbands(),
        }
    )


@router.get("/gear/ranges", response_model=dict[str, Ends])
def gear_ranges() -> dict[str, Ends]:
    """The lowest and highest number each field of a card takes, ends included: what the writes
    refuse, for the form to say before. A fixed list, not paged."""
    return RANGES


def _holds(rig: dict[str, Any], kind: str) -> bool:
    """Whether the rig's slot of that kind (optics, camera, mount...) is filled."""
    return any(s["kind"] == kind and s["filled"] for s in rig["slots"])


def _card(rig: dict[str, Any]) -> None:
    """The index card of a rig: title and slots, from the row it already has."""

    rig["title"] = rig_card.title_of(rig)
    held = rig_card.slots(rig["optics"], rig["camera"], (p["kind"] for p in rig["parts"]))
    rig["slots"] = [{"kind": k, "filled": v} for k, v in held.items()]


def _missing(
    conn: sqlite3.Connection, rigs: list[dict[str, Any]], pieces: list[dict[str, Any]]
) -> None:
    """What the night plans of each rig lack, and of each piece on its rigs."""
    lacks = plan_missing.of_rigs(conn, rigs, {p["id"]: p for p in pieces})
    of_piece: dict[int | None, list[str]] = {}
    for r in rigs:
        r["plan_missing"] = lacks[r["id"]]
        for m in lacks[r["id"]]:
            mine = of_piece.setdefault(m.piece_id, [])
            if m.what not in mine:
                mine.append(m.what)
    for p in pieces:
        p["plan_missing"] = of_piece.get(p["id"], [])


def _places(conn: sqlite3.Connection, rig: dict[str, Any]) -> None:
    """The rig's filters place by place: the wheel's places, empty ones too, else the filters."""
    owned = rig_filters.owned(conn)
    key = rigs_spine.key_of(conn, rig["id"])
    written = {p.position: p for p in rig_filters.read(conn, key)}
    slots = night_setup.wheel_slots(conn, rig["id"], key)
    rig["no_wheel"] = rigs_spine.says_no_wheel(conn, key)
    rig["wheel_slots"] = slots
    # without a wheel's places the filters are a plain list, whatever gaps one left
    shown = sorted(written) if slots is None else range(max([slots - 1, *written]) + 1)
    rig["places"] = [
        {
            "position": n,
            "nina_name": p.nina_name if p else None,
            "nina_was": p.nina_was if p else None,
            "filter_id": rig_filters.of_place(owned, p)[0],
            "confirmed": p.confirmed if p else True,
        }
        for n, p in enumerate((written.get(k) for k in shown), 1)
    ]
    for s in rig["slots"]:
        if s["kind"] == "filter_wheel" and rig["no_wheel"]:
            s["filled"] = True  # none is an answer too
