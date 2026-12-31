"""Impostazioni > Setup, the setup's night (piano-della-notte.md, "Impostazioni > Planner e setup"),
and the setups a night plan can be made for: the N.I.N.A. plugin's dropdown."""

import sqlite3
from typing import Any

from annotated_types import Ge, Gt, Le, Lt
from fastapi import APIRouter, Depends, HTTPException
from pydantic.fields import FieldInfo

from ..db.transaction import transaction
from ..spine import (
    guide_limit,
    night_flats,
    night_frame,
    night_setup,
    planner_create,
    research_moving,
    rig_filters,
    step_times,
)
from ..vocab.filter_tints import tints
from .deps import get_db
from .models_night_plan import (
    FilterTint,
    NightAuto,
    NightLimit,
    NightSetupIn,
    NightSetupOut,
    NightSetupRow,
    NightSetups,
    NightStepTime,
    PlannableSetup,
    PlannableSetups,
    WheelPlace,
)
from .rig_key import rig_key_by_id

router = APIRouter(prefix="/api/v1", tags=["night plan"])


def _places(conn: sqlite3.Connection, rig_key: str) -> list[WheelPlace]:
    """The wheel as N.I.N.A. last said it, each place with its filter's name and tints."""
    owned = rig_filters.owned(conn)
    bands = {f.name: f.passband for f in planner_create.owned(conn)}
    out = []
    for x in rig_filters.read(conn, rig_key):
        if x.nina_name is None:
            continue
        name = rig_filters.of_place(owned, x)[1]
        colours = [] if name is None else tints(bands[name])
        out.append(
            WheelPlace(
                posizione=x.position,
                nome=x.nina_name,
                filtro=name,
                da_confermare=not x.confirmed,
                tinte=[FilterTint(scuro=dark, chiaro=light) for dark, light in colours],
            )
        )
    return out


def setups(conn: sqlite3.Connection) -> list[PlannableSetup]:
    """The dropdown's rows; the 422 `setup_mancante` lists the same."""
    return [
        PlannableSetup(
            id=p.id,
            nome=p.name,
            sotto=p.sub_line,
            colore=p.colour,
            ruota=p.wheel,
            ruota_posti=p.wheel_slots,
            filtri=_places(conn, p.rig_key),
        )
        for p in night_setup.plannable(conn)
    ]


@router.get("/stanotte/setup", response_model=PlannableSetups)
def plannable_setups(conn: sqlite3.Connection = Depends(get_db)) -> PlannableSetups:
    """The setups a night plan can be made for: those with an open project. The plugin fills its
    dropdown, one choice per N.I.N.A. profile, and sends the `id` as `setup_id`."""
    return PlannableSetups(setup=setups(conn))


def _limit(field: FieldInfo) -> NightLimit | None:
    """A field's bounds from its own guards: the PUT's check is the screen's."""
    got: dict[str, Any] = {"min": None, "min_in": True, "max": None, "max_in": True}
    for m in field.metadata:
        if isinstance(m, Ge | Gt):
            got |= {"min": m.ge if isinstance(m, Ge) else m.gt, "min_in": isinstance(m, Ge)}
        if isinstance(m, Le | Lt):
            got |= {"max": m.le if isinstance(m, Le) else m.lt, "max_in": isinstance(m, Le)}
    return None if got["min"] is None and got["max"] is None else NightLimit(**got)


def _limits() -> dict[str, NightLimit]:
    """Every bounded field of the written night."""
    pairs = ((k, _limit(f)) for k, f in NightSetupIn.model_fields.items())
    return {k: v for k, v in pairs if v is not None}


@router.get("/settings/setup/night", response_model=NightSetups)
def night_setups(conn: sqlite3.Connection = Depends(get_db)) -> NightSetups:
    """Impostazioni > N.I.N.A., "Piano della notte": every setup by name, the bounds of each number
    and what an empty field stands for."""
    return NightSetups(
        setups=[
            NightSetupRow(
                id=p.id,
                name=p.name,
                sub_line=p.sub_line,
            )
            for p in night_setup.every(conn)
        ],
        limits=_limits(),
        auto=NightAuto(
            start_event=night_frame.DEFAULT_START,
            end_event=night_frame.DEFAULT_END,
            sky_flat_sun_deg=night_flats.SUN_DEG,
        ),
    )


def _out(conn: sqlite3.Connection, rig_id: int, key: str) -> NightSetupOut:
    """The written night of one setup, with its profile's values beside."""
    got = night_setup.read(conn, key)
    profile = night_setup.read_profile(conn, key)
    measured = step_times.read(conn, key)
    return NightSetupOut(
        rig_id=rig_id,
        from_profile=night_setup.from_profile(got, profile),
        auto={
            **night_setup.automatic(profile, night_setup.cools(conn, key)),
            **research_moving.automatic(conn, rig_id, key),
            **guide_limit.automatic(conn, rig_id, got.guide_loss_pct),
            **{f: t.seconds for f, t in measured.items()},
        },
        measured={
            f: NightStepTime(
                seconds=t.seconds, nights=t.nights, propose=t.far_from(getattr(got, f))
            )
            for f, t in measured.items()
        },
        guide_at_least=guide_limit.at_least(conn, rig_id, got.guide_loss_pct),
        **{f: getattr(got, f) for f in night_setup.FIELDS},
    )


@router.get("/settings/setup/{rig_id}/night", response_model=NightSetupOut)
def read_night_setup(rig_id: int, conn: sqlite3.Connection = Depends(get_db)) -> NightSetupOut:
    """The setup's night times, flip and flat; null where the user wrote nothing. Beside, what the
    plugin's asks said of the N.I.N.A. profile: `from_profile` and `auto`. 404."""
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
