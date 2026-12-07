"""The Planner's Trova (planner.md, "Trova"): by name on the whole catalogue, Sesame of the CDS
only at the user's gesture, the answer added when the user flies to it."""

import sqlite3
from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from .. import net
from ..clock import now_iso
from ..db import config
from ..db.transaction import transaction
from ..site_of import home_tonight
from ..spine import (
    added_objects,
    online_names,
    planner_frame,
    planner_list,
    planner_object,
    planner_search,
    planner_setups,
    project_panels,
)
from ..spine.planner_frame import Shape
from ..spine.planner_setups import Trial
from ..spine.project_panels import Framing
from .deps import get_db
from .models_planner import (
    ListQuery,
    ListRow,
    ListShot,
    NameRow,
    NameSearch,
    ObjectQuery,
    OnlineName,
    PlannerAdded,
    PlannerList,
    PlannerObject,
    PlannerOnline,
    SkyMonth,
    SkyTrackPoint,
    SkyWhere,
)
from .models_planner_frame import FrameIn, PlannerFrame, SamplingOut, SetupFrame
from .models_projects import ProjectRow
from .models_review import OnlineFound

router = APIRouter(prefix="/api/v1", tags=["planner"])


@router.get("/planner/search", response_model=NameSearch)
def planner_search_name(
    q: str = Query("", max_length=200),  # [T]
    limit: int = Query(7, ge=1, le=20),  # [D tavola v84 Planner:749: 7 on the desktop]
    conn: sqlite3.Connection = Depends(get_db),
) -> NameSearch:
    """Objects of the catalogue and added ones whose designation or common name matches `q`; the
    Criteri do not count.

    - **Designation** in any common spelling (`m31`, `Messier 31`, `NGC 224`): the one written is
      `name`, the main one `primary`. While typing, designations that start so (`M 3`: `M 31`).
    - **Common name** from three characters: whole, its start, a word's start, inside.
    - **`misspelt`**: only when nothing else is found, from four characters, one letter off.

    Strongest match first, then objects in the archive, then the known and the brighter. A blank
    `q` finds nothing. `total` counts them all."""
    found = planner_search.find(conn, q, limit=limit)
    return NameSearch(
        total=found.total,
        rows=[NameRow.model_validate(asdict(r)) for r in found.rows],
    )


def _criteria(conn: sqlite3.Connection, q: ListQuery) -> planner_list.Criteria:
    prefs = config.read(conn)
    fields = []
    for rig_id in q.rig:
        side = planner_list.rig_field(conn, rig_id, q.cols, q.rows, q.overlap_pct)
        if side is None:
            raise HTTPException(status_code=409, detail={"code": "no_field", "rig_id": rig_id})
        fields.append(side)
    return planner_list.Criteria(
        altitude_deg=prefs.planner_alt_deg if q.altitude_deg is None else q.altitude_deg,
        duration_min=prefs.planner_min_min if q.duration_min is None else q.duration_min,
        moon=q.moon,
        directions=frozenset(q.direction),
        types=frozenset(q.kind),
        catalogues=frozenset(q.catalogue),
        archive=q.archive,
        fields=tuple(fields),
        magnitude_max=q.magnitude_max,
        surface_max=q.surface_max,
        size_min=q.size_min,
        size_max=q.size_max,
        dec_min=q.dec_min,
        dec_max=q.dec_max,
        ra_min=q.ra_min,
        ra_max=q.ra_max,
        constellation=q.constellation,
    )


def _list_row(r: planner_list.Row) -> ListRow:
    e = r.entry
    return ListRow(
        key=e.key, name=e.name, common_name=e.common_name, type_code=e.type_code,
        constellation=e.constellation, ra_deg=e.ra_deg, dec_deg=e.dec_deg,
        size_arcmin=e.size_major, magnitude=e.magnitude, surface_brightness=e.surface,
        visible_min=r.visible_min, highest_alt=r.highest_alt, highest_at=r.highest_at,
        moon_deg=r.moon_deg, shot=None if r.shot is None else ListShot(**asdict(r.shot)),
        project=None if r.project is None else ProjectRow.model_validate(r.project),
    )  # fmt: skip


@router.get("/planner/list", response_model=PlannerList)
def planner_list_rows(
    q: Annotated[ListQuery, Query()], conn: sqlite3.Connection = Depends(get_db)
) -> PlannerList:
    """A list of the Planner tonight at home, read from what the sky round wrote.

    - **`best`**, Migliori di stanotte: every object of the catalogue and added one that meets all
      the Criteri, in `order`; ties go to the known (a common name or Messier), then the brighter.
    - **`projects`**, Progetti in corso: the running projects, most hours first.
    - **`shots`**, Le mie riprese: the archive's objects in the catalogue, longest exposure first.

    Visible minutes = above the altitude and the site's horizon in the allowed dark, the Moon by
    its band (planner.md, "Trova"). An altitude not written reads the nearest. 409 `no_field`:
    a rig asked lacks the data of its field."""
    found = planner_list.listing(
        conn, q.which, _criteria(conn, q), night=home_tonight(conn), order=q.order
    )
    return PlannerList(
        state=found.state,
        night=found.night,
        altitudes=found.altitudes,
        archive_empty=found.archive_empty,
        total=len(found.rows),
        rows=[_list_row(r) for r in found.rows[: q.limit]],
    )


@router.get("/planner/object/{key}", response_model=PlannerObject)
def planner_object_card(
    key: str, q: Annotated[ObjectQuery, Query()], conn: sqlite3.Connection = Depends(get_db)
) -> PlannerObject:
    """One object's card tonight at home and over the year, read from what the sky round wrote:
    its curve every 15 minutes with the site's horizon under it, the window above the altitude in
    the dark, highest and culmination with their direction, which bands the Moon is near, the 12
    months with the good ones and the season. The dark and the Moon: `/tonight`.

    404 `not_found`: no object with this key."""
    prefs = config.read(conn)
    altitude = prefs.planner_alt_deg if q.altitude_deg is None else q.altitude_deg
    c = planner_object.card(conn, key, altitude_deg=altitude, moon=q.moon, night=home_tonight(conn))
    if c is None:
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    row = planner_list.Row(
        c.entry, c.visible_min,
        None if c.highest is None else c.highest.altitude_deg,
        None if c.highest is None else c.highest.at,
        None if c.transit is None else c.transit.at, c.moon_deg, c.shot,
    )  # fmt: skip
    return PlannerObject(
        state=c.state,
        night=c.night,
        row=_list_row(row),
        size_minor_arcmin=c.entry.size_minor,
        angle_deg=c.entry.angle_deg,
        altitude_deg=c.altitude_deg,
        window=None if c.window is None else list(c.window),
        highest=None if c.highest is None else SkyWhere(**asdict(c.highest)),
        transit=None if c.transit is None else SkyWhere(**asdict(c.transit)),
        moon_near=c.moon_near,
        track=[SkyTrackPoint(**asdict(p)) for p in c.track],
        months=[SkyMonth(**asdict(m)) for m in c.months],
        window_until=c.window_until,
        back_month=c.back_month,
        projects=[ProjectRow.model_validate(p) for p in c.projects],
    )


def _setups(conn: sqlite3.Connection, body: FrameIn) -> list[planner_setups.Setup]:
    out = (
        [] if body.trial is None else [planner_setups.trial_setup(Trial(**body.trial.model_dump()))]
    )
    for rig_id in body.rigs:
        try:
            found = planner_setups.rig_setup(conn, rig_id)
        except planner_setups.NoFieldError:
            raise HTTPException(
                status_code=409, detail={"code": "no_field", "rig_id": rig_id}
            ) from None
        if found is None:
            raise HTTPException(status_code=404, detail={"code": "no_rig", "rig_id": rig_id})
        out.append(found)
    return out


def _setup_frame(
    s: planner_setups.Setup, f: Framing, shape: Shape, seeing: float | None
) -> SetupFrame:
    return SetupFrame(
        rig_id=s.rig_id, name=s.name, width_deg=s.width_deg, height_deg=s.height_deg,
        total_width_deg=project_panels.mosaic_side(s.width_deg, f.cols, f.overlap_pct),
        total_height_deg=project_panels.mosaic_side(s.height_deg, f.rows, f.overlap_pct),
        scale_arcsec_px=s.scale_arcsec_px, focal_ratio=s.focal_ratio,
        fit=planner_frame.fit(shape, f, s.width_deg, s.height_deg),
        panels=planner_frame.panels(f, s.width_deg, s.height_deg),
        sampling=SamplingOut(**asdict(planner_setups.sampling(s, seeing))),
    )  # fmt: skip


@router.post("/planner/object/{key}/frame", response_model=PlannerFrame)
def planner_object_frame(
    key: str, body: FrameIn, conn: sqlite3.Connection = Depends(get_db)
) -> PlannerFrame:
    """The object in the field of each setup, at the angle, mosaic and centre asked: a
    calculation on the gesture's input, nothing written (planner.md, "Il setup", "I giudizi").

    - **`fit`**: the object's ellipse (catalogue axes and angle; a circle of the major without
      an angle) inside the whole field; `fits_rotated`: another angle holds it, same centre.
    - **Shapes** on the screen plane at the field's centre, North up and East left.
    - **Sampling** against the median forecast seeing over the object's visible hours tonight,
      above the altitude; `seeing_state` says why there is none.

    404 `not_found`: no object; 404 `no_rig`; 409 `no_field`: a rig lacks its field or scale."""
    prefs = config.read(conn)
    altitude = prefs.planner_alt_deg if body.altitude_deg is None else body.altitude_deg
    night = home_tonight(conn)
    card = planner_object.card(conn, key, altitude_deg=altitude, moon="none", night=night)
    if card is None:
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    e = card.entry
    shape = Shape(e.size_major, e.size_minor, e.angle_deg, e.ra_deg, e.dec_deg)
    f = Framing(
        e.ra_deg if body.ra_deg is None else body.ra_deg,
        e.dec_deg if body.dec_deg is None else body.dec_deg,
        body.rotation_deg, body.cols, body.rows, body.overlap_pct,
    )  # fmt: skip
    setups = _setups(conn, body)
    seeing, state = planner_setups.sky_seeing(conn, card)
    return PlannerFrame(
        outline=planner_frame.outline(shape, f),
        seeing_arcsec=seeing,
        seeing_state=state,
        setups=[_setup_frame(s, f, shape, seeing) for s in setups],
    )


def _known(conn: sqlite3.Connection, said: online_names.Lookup) -> str | None:
    if said.slug:
        return said.slug
    added = added_objects.entry(conn, said.name)
    return added.slug if added else None


@router.post("/planner/online", response_model=PlannerOnline)
def planner_online(body: OnlineName, conn: sqlite3.Connection = Depends(get_db)) -> PlannerOnline:
    """Asks Sesame of the CDS for a name the catalogue lacks, every gesture anew. Only the name
    leaves the app; the answer is written, nothing is added."""
    said = online_names.ask(conn, body.name, now_iso())
    if isinstance(said, net.Failure):
        return PlannerOnline(status="offline", answer=None, key=None)
    if not said.found:
        return PlannerOnline(status="not_found", answer=None, key=None)
    return PlannerOnline(status="found", answer=OnlineFound.of(said), key=_known(conn, said))


@router.post("/planner/added", response_model=PlannerAdded)
def planner_add_found(body: OnlineName, conn: sqlite3.Connection = Depends(get_db)) -> PlannerAdded:
    """Fly there: the object Sesame found for `name` joins the added objects.

    404 `not_found` if never asked or not found; 409 `in_catalog` if the answer lands on a
    catalogue entry, which is already there."""
    said = online_names.read(conn).get(online_names.key_of(body.name))
    if said is None or not said.found:
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    if said.slug:
        raise HTTPException(status_code=409, detail={"code": "in_catalog"})
    with transaction(conn):
        key = added_objects.add(conn, said, now_iso())
    return PlannerAdded(key=key)
