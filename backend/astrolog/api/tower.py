"""The control tower (notte-col-plugin.md par. 8): a card per setup and the night's diary."""

import datetime as dt
import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from ..clock import local_iso, night_date, now_iso, parse_iso
from ..site_of import home_timezone
from ..spine import night_diary, tower, tower_charts
from ..spine.tower import Card, Entry, Frame, State
from ..spine.tower_charts import TowerCharts
from ..weather import dew
from .deps import get_db
from .models_tower import (
    DiaryEntry,
    DiarySetup,
    NightDiary,
    Tower,
    TowerCard,
    TowerEntry,
    TowerFocus,
    TowerFrame,
    TowerGear,
    TowerHead,
    TowerNext,
    TowerPicture,
    TowerPlan,
    TowerRow,
)

router = APIRouter(prefix="/api/v1", tags=["control tower"])


def _cards(conn: sqlite3.Connection, now_said: str, home: str | None) -> list[Card]:
    """The cards at this instant."""
    now = parse_iso(now_said)
    assert now is not None  # `now_iso` writes a valid instant
    return tower.cards(conn, now, str(night_date(now_said, home)))


def _zone(c: Card, home: str | None) -> str | None:
    """The card's zone: its plan's site, else home."""
    return c.plan.timezone if c.plan and c.plan.timezone else home


def _local(at: str, zone: str | None) -> str:
    """An instant of the database in the card's zone."""
    return local_iso(at, zone) or at


def _minutes(gone: dt.timedelta) -> int:
    """Whole minutes."""
    return gone // dt.timedelta(minutes=1)


def _entry(e: Entry, zone: str | None) -> TowerEntry:
    """An event for the page."""
    run = e.focus
    return TowerEntry(
        at=_local(e.at, zone),
        kind=e.kind,
        level=e.level,
        object=e.object_name,
        instruction=e.instruction,
        reason=e.reason,
        device=e.device,
        outcome=e.outcome,
        hfr_px=run.hfr_px if run else None,
        position=run.position if run else None,
        clock_error_s=e.clock_error_s,
        clock_precision_s=e.clock_precision_s,
        clock_vote=e.clock_vote,
        clock_unreliable=list(e.unreliable),
    )


def _frame(c: Card, f: Frame, zone: str | None) -> TowerFrame:
    """A frame for the page; its band is the plan's for that name of the wheel."""
    rows = [r for b in c.plan.blocks for r in b.rows] if c.plan else []
    planned = next((r.passband for r in rows if r.filter and r.filter == f.filter_name), None)
    return TowerFrame(
        at=_local(f.at, zone),
        filter=f.filter_name,
        passband=planned or f.passband,
        exposure_s=f.exposure_s,
        hfr_px=f.hfr_px,
        star_count=f.star_count,
        guide_rms_arcsec=f.guide_rms_arcsec,
        guide_ra_arcsec=f.guide_ra_arcsec,
        guide_dec_arcsec=f.guide_dec_arcsec,
        sensor_temp_c=f.sensor_temp_c,
        background_adu=f.median_adu,
    )


def _focus(c: Card, zone: str | None) -> TowerFocus | None:
    """The last autofocus for the page."""
    e = c.focus
    run = e.focus if e else None
    if e is None or run is None:
        return None
    return TowerFocus(
        at=_local(e.at, zone),
        position=run.position,
        hfr_px=run.hfr_px,
        r2=run.r2,
        filter=run.filter_name,
        temp_c=run.temp_c,
    )


def _gear(c: Card) -> TowerGear | None:
    """The equipment for the page, with the dew of the worst sky: clear and still."""
    told = c.gear
    if told is None:
        return None
    gear = TowerGear.model_validate(told)
    limit = dew.threshold_c(told.dew_point_c, 0.0, 0.0, c.plan.elevation_m if c.plan else None)
    margin = told.dew_margin_c
    gear.dew_risk = margin is not None and limit is not None and margin < limit
    return gear


def _picture(c: Card, zone: str | None) -> TowerPicture | None:
    """The last frame's picture in words."""
    p = c.picture
    if p is None:
        return None
    return TowerPicture(
        frame_id=p.frame_id,
        at=_local(p.at, zone),
        filter=p.filter_name,
        exposure_s=p.exposure_s,
    )


def _plan(c: Card, zone: str | None) -> TowerPlan | None:
    """The block going on with its sums; None between blocks."""
    b = c.block
    if b is None:
        return None
    done = sum(x.done * x.row.exposure_s for x in c.rows)
    planned = sum(x.row.frames * x.row.exposure_s for x in c.rows)
    return TowerPlan(
        ends_at=_local(b.end, zone),
        rows=[
            TowerRow(
                filter=x.row.filter,
                passband=x.row.passband,
                exposure_s=x.row.exposure_s,
                done=x.done,
                frames=x.row.frames,
                percent=x.percent,
            )
            for x in c.rows
        ],
        done_s=done,
        planned_s=planned,
        percent=min(100, round(100 * done / planned)) if planned else 0,
    )


def _card(c: Card, home: str | None) -> TowerCard:
    """A card for the page."""
    zone = _zone(c, home)
    block, coming = c.block, c.next
    heard = parse_iso(c.heard_at)
    silent = c.state in (State.SILENT, State.OFFLINE)
    live, gear = c.current, _gear(c)
    error, warning = c.last_error, c.last_warning
    flip = next((x.at for x in coming if x.kind == "flip"), None)
    return TowerCard(
        setup_id=c.setup_id,
        name=c.name,
        site=c.plan.site if c.plan else None,
        night=c.night,
        tonight=c.tonight,
        state=c.state,
        since=local_iso(c.since, zone),
        heard_at=local_iso(c.heard_at, zone),
        silent_min=_minutes(c.now - heard) if heard and silent else None,
        kind=block.kind if block else None,
        object=c.object_name,
        plan=_plan(c, zone),
        altitude_deg=c.altitude_deg,
        flip_at=local_iso(flip, zone),
        frames=len(c.frames),
        last_frame=_frame(c, c.frames[-1], zone) if c.frames else None,
        live=live is not None,
        closed_at=local_iso(c.closed_at, zone),
        waits_until=local_iso(live.wait_ends_at, zone) if live else None,
        star_lost_at=local_iso(c.star_lost_at, zone),
        exposure=c.exposure,
        guide=c.guide,
        focus=_focus(c, zone),
        gear=gear,
        gear_at=local_iso(c.live.arrived_at, zone) if c.live and gear else None,
        picture=_picture(c, zone),
        next=[TowerNext(at=_local(x.at, zone), kind=x.kind, object=x.object_name) for x in coming],
        objects=c.objects,
        exposure_s=sum(o.exposure_s for o in c.objects),
        last_error=_entry(error, zone) if error else None,
        last_warning=_entry(warning, zone) if warning else None,
    )


@router.get("/tower", response_model=Tower)
def tower_page(conn: sqlite3.Connection = Depends(get_db)) -> Tower:
    """A card for every setup the plugin named, with its last night, and the diary of the latest
    of those nights. Not paged: a card per setup, a night of events. `offline`: three live
    statuses missed; `silent`: a plugin that sends none says nothing for three exposures."""
    now, home = now_iso(), home_timezone(conn)
    found = _cards(conn, now, home)
    night = max((c.night for c in found), default=None)
    entries = sorted(
        ((e, c) for c in found if c.night == night for e in c.diary),
        key=lambda x: x[0].at,
        reverse=True,
    )
    gone = tower.all_offline(found)
    return Tower(
        now=_local(now, home),
        night=night,
        tonight=any(c.tonight for c in found),
        shooting=tower.shooting(found),
        offline_min=None if gone is None else _minutes(gone),
        cards=[_card(c, home) for c in found],
        diary=[
            DiaryEntry(setup_id=c.setup_id, **_entry(e, _zone(c, home)).model_dump())
            for e, c in entries
        ],
    )


@router.get("/tower/head", response_model=TowerHead)
def tower_head(conn: sqlite3.Connection = Depends(get_db)) -> TowerHead:
    """The frame's round mark: whether to show it, and how many setups are shooting."""
    found = _cards(conn, now_iso(), home_timezone(conn))
    return TowerHead(connected=tower.connected(conn, found), working=tower.shooting(found))


@router.get("/tower/{setup_id}/charts", response_model=TowerCharts)
def charts_of_card(setup_id: int, conn: sqlite3.Connection = Depends(get_db)) -> TowerCharts:
    """The object's altitude all night, as computed when the plan was asked, and the measures of
    the night's frames, placed. 404 `setup_not_found`: no card for that setup."""
    home = home_timezone(conn)
    c = next((x for x in _cards(conn, now_iso(), home) if x.setup_id == setup_id), None)
    if c is None:
        raise HTTPException(status_code=404, detail={"code": "setup_not_found"})
    return tower_charts.charts(c, _zone(c, home))


@router.get("/nights/{night_id}/diary", response_model=NightDiary)
def diary_of_night(night_id: int, conn: sqlite3.Connection = Depends(get_db)) -> NightDiary:
    """What the N.I.N.A. plugin told of a saved night, its setups' lines together; empty when the
    night was shot without it. Not paged: one night. 404 `night_not_found`."""
    found = night_diary.of(conn, night_id)
    if found is None:
        raise HTTPException(status_code=404, detail={"code": "night_not_found"})
    zone, setups, lines = found
    return NightDiary(
        setups=[DiarySetup(setup_id=i, name=name) for i, name in setups.items()],
        entries=[DiaryEntry(setup_id=i, **_entry(e, zone).model_dump()) for i, e in lines],
    )
