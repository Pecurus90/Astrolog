"""Impostazioni > Setup, the setup's night (piano-della-notte.md, "Impostazioni > Planner e setup"),
and the setups a night plan can be made for: the N.I.N.A. plugin's dropdown."""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from ..db.transaction import transaction
from ..spine import night_setup
from .deps import get_db
from .models_night_plan import NightSetupIn, NightSetupOut, PlannableSetup, PlannableSetups
from .projects import rig_key_by_id

router = APIRouter(prefix="/api/v1", tags=["night plan"])


def setups(conn: sqlite3.Connection) -> list[PlannableSetup]:
    """The dropdown's rows; the 422 `setup_mancante` lists the same."""
    return [
        PlannableSetup(
            id=p.id,
            name=p.name,
            sub_line=night_setup.sub_line(p.colour, p.wheel_slots),
            colour=p.colour,
            wheel_slots=p.wheel_slots,
        )
        for p in night_setup.plannable(conn)
    ]


@router.get("/stanotte/setup", response_model=PlannableSetups)
def plannable_setups(conn: sqlite3.Connection = Depends(get_db)) -> PlannableSetups:
    """The setups a night plan can be made for: those with an open project. The plugin fills its
    dropdown, one choice per N.I.N.A. profile, and sends the `id` as `setup_id`."""
    return PlannableSetups(setup=setups(conn))


def _out(conn: sqlite3.Connection, rig_id: int, key: str) -> NightSetupOut:
    """The written night of one setup."""
    got = night_setup.read(conn, key)
    return NightSetupOut(rig_id=rig_id, **{f: getattr(got, f) for f in night_setup.FIELDS})


@router.get("/settings/setup/{rig_id}/night", response_model=NightSetupOut)
def read_night_setup(rig_id: int, conn: sqlite3.Connection = Depends(get_db)) -> NightSetupOut:
    """The setup's night times, flip and flat; null where the user wrote nothing. 404."""
    return _out(conn, rig_id, rig_key_by_id(conn, rig_id))


@router.put("/settings/setup/{rig_id}/night", response_model=NightSetupOut)
def write_night_setup(
    rig_id: int, body: NightSetupIn, conn: sqlite3.Connection = Depends(get_db)
) -> NightSetupOut:
    """Writes the setup's night whole. 404 `rig_not_found`; 422 `event_without_offset` when an
    event comes without its offset or the other way round."""
    key = rig_key_by_id(conn, rig_id)
    try:
        with transaction(conn):
            night_setup.write(conn, key, body.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=422, detail={"code": "event_without_offset"}) from e
    return _out(conn, rig_id, key)
