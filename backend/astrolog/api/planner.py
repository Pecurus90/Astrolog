"""The Planner's Trova (planner.md, "Trova"): by name on the whole catalogue, Sesame of the CDS
only at the user's gesture, the answer added when the user flies to it."""

import sqlite3
from dataclasses import asdict, replace
from typing import Annotated, Literal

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
    project_read,
    rigs,
)
from ..spine import planner_create as pc
from ..spine.planner_frame import Shape
from ..spine.planner_setups import Trial
from ..spine.project_panels import Framing
from ..vocab import sensors
from ..vocab.sensors import Use
from . import settings_nina
from .deps import get_db
from .models_planner import (
    FoundSetup,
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
from .models_planner_create import (
    CreateFilter,
    CreateIn,
    CreateRow,
    CreateStart,
    FilterRowIn,
    PlannerCreate,
    SchemeOut,
)
from .models_planner_frame import (
    FrameIn,
    PlannerFrame,
    SamplingOut,
    SensorGroup,
    SensorList,
    SensorOut,
    SetupFrame,
    TrialIn,
)
from .models_projects import NotFound, ProjectRow
from .models_review import OnlineFound
from .rig_key import rig_key_by_id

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
    """The Planner list's criteria from the query, settings filling altitude and duration;
    409 `no_field` for a rig whose field is unknown."""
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


def list_row(r: planner_list.Row) -> ListRow:
    """A Planner list row for the API: the catalogue entry, tonight's visibility, shot, project."""
    e = r.entry
    return ListRow(
        key=e.key, name=e.name, common_name=e.common_name, type_code=e.type_code,
        constellation=e.constellation, ra_deg=e.ra_deg, dec_deg=e.dec_deg,
        candidate=e.candidate, size_arcmin=e.size_major, magnitude=e.magnitude,
        surface_brightness=e.surface, visible_min=r.visible_min, highest_alt=r.highest_alt,
        highest_at=r.highest_at, moon_deg=r.moon_deg,
        shot=None if r.shot is None else ListShot(**asdict(r.shot)),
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
        rows=[list_row(r) for r in found.rows[: q.limit]],
    )


@router.get("/planner/object/{key}", response_model=PlannerObject)
def planner_object_card(
    key: str, q: Annotated[ObjectQuery, Query()], conn: sqlite3.Connection = Depends(get_db)
) -> PlannerObject:
    """One object's card tonight at home and over the year, read from what the sky round wrote:
    its curve every 15 minutes with the site's horizon under it, the stretches above the altitude in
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
        row=list_row(row),
        size_minor_arcmin=c.entry.size_minor,
        angle_deg=c.entry.angle_deg,
        altitude_deg=c.altitude_deg,
        windows=[list(w) for w in c.windows],
        highest=None if c.highest is None else SkyWhere(**asdict(c.highest)),
        transit=None if c.transit is None else SkyWhere(**asdict(c.transit)),
        moon_near=c.moon_near,
        track=[SkyTrackPoint(**asdict(p)) for p in c.track],
        months=[SkyMonth(**asdict(m)) for m in c.months],
        window_until=c.window_until,
        back_month=c.back_month,
        season=c.season,
        best_from=None if c.best is None else c.best[0],
        best_to=None if c.best is None else c.best[1],
        projects=[ProjectRow.model_validate(p) for p in c.projects],
        found=[FoundSetup.model_validate(f) for f in c.found],
    )


def asked_setups(
    conn: sqlite3.Connection, trial: TrialIn | None, rigs: list[int]
) -> list[planner_setups.Setup]:
    """The setups to frame with: the trial setup first if sent, then each rig asked;
    404 `no_rig`, 409 `no_field`."""
    out = [] if trial is None else [planner_setups.trial_setup(Trial(**trial.model_dump()))]
    for rig_id in rigs:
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
    """One setup's framing of the object: field and mosaic size in degrees, scale, fit, panels
    and sampling for the seeing."""
    return SetupFrame(
        rig_id=s.rig_id, name=s.name, width_deg=s.width_deg, height_deg=s.height_deg,
        total_width_deg=project_panels.mosaic_side(s.width_deg, f.cols, f.overlap_pct),
        total_height_deg=project_panels.mosaic_side(s.height_deg, f.rows, f.overlap_pct),
        scale_arcsec_px=s.scale_arcsec_px, focal_ratio=s.focal_ratio, focal_mm=s.focal_mm,
        fit=planner_frame.fit(shape, f, s.width_deg, s.height_deg),
        panels=planner_frame.panels(f, s.width_deg, s.height_deg),
        sampling=SamplingOut(**asdict(planner_setups.sampling(s, seeing))),
    )  # fmt: skip


@router.get("/planner/sensors", response_model=SensorList)
def planner_sensors(
    first: Annotated[Literal["deep_sky", "planetary", "solar"], Query()] = "deep_sky",
) -> SensorList:
    """Our list of sensors for the trial setup, grouped by the use the makers declare
    (planner.md, "Il setup"): `first` opens on that group (Planetario in the solar system, Solare
    with the Sun), `other` last. A sensor of two uses sits in both groups."""
    return SensorList(
        groups=[
            SensorGroup(
                use=g.use,
                sensors=[
                    SensorOut(
                        id=s.id,
                        name=s.name,
                        pixel_um=s.pixel_um,
                        width_px=s.width_px,
                        height_px=s.height_px,
                        width_mm=s.width_mm,
                        height_mm=s.height_mm,
                        color=s.color,
                        url=s.url,
                    )  # fmt: skip
                    for s in g.sensors
                ],
            )
            for g in sensors.groups(Use(first))
        ]
    )


@router.post("/planner/object/{key}/frame", response_model=PlannerFrame)
def planner_object_frame(
    key: str, body: FrameIn, conn: sqlite3.Connection = Depends(get_db)
) -> PlannerFrame:
    """The object in the field of each setup, at the angle, mosaic and centre asked: a
    calculation on the gesture's input, nothing written (planner.md, "Il setup", "I giudizi").

    - **`fit`**: the object's ellipse (catalogue axes and angle; a circle of the major without
      an angle) inside the whole field; `fits_rotated`: another angle holds it, same centre.
    - **Shapes** on the screen plane at the field's centre, North up and East left.
    - **Sampling** against the mean forecast seeing over the object's visible hours tonight,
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
    setups = asked_setups(conn, body.trial, body.rigs)
    seeing, state = planner_setups.sky_seeing(conn, card)
    return PlannerFrame(
        outline=planner_frame.outline(shape, f),
        seeing_arcsec=seeing,
        seeing_state=state,
        setups=[_setup_frame(s, f, shape, seeing) for s in setups],
    )


def create_setup(
    conn: sqlite3.Connection, body: CreateIn, slug: str
) -> tuple[pc.Setup, pc.Project | None, str | None, int]:
    """The setup, this object's project with it, the rig's title, and the panels the project or
    the frames without one hold (a confirmed mosaic's grid)."""
    if body.rig_id is None:
        return pc.Setup(pc.trial_filters(body.camera == "mono"), pc.owned(conn),
                        body.camera == "mono", trial=True), None, None, 1  # fmt: skip
    rig = pc.rig_filters(conn, body.rig_id)
    if rig is None:
        raise HTTPException(status_code=404, detail={"code": "no_rig", "rig_id": body.rig_id})
    key = rig_key_by_id(conn, body.rig_id)
    project = pc.project_of(conn, slug, key)
    found = settings_nina.starts(conn)
    nina: dict[str, int | None] = {}
    for band in ("broad", "narrow"):
        # a colour camera has one row, broad (tavola v93 SezioneServizi:51)
        written = "broad" if rig.mono is False else band
        if (start := (rig.camera or "", written)) in found:
            nina[band] = found[start]
    setup = pc.Setup(
        rig.filters, pc.owned(conn), rig.mono, starts=nina,
        saved=project.saved if project else {}, saved_stars=project.saved_stars if project else {},
        done=project.done if project else pc.found_done(conn, slug, key),
        provisional=project.provisional if project else {},
        not_found=project.not_found if project else {},
    )  # fmt: skip
    panels = project.panels if project else pc.found_panels(conn, slug, key)
    return setup, project, rigs.titles(conn).get(body.rig_id), panels


def _panels(body: CreateIn, held: int) -> int:
    """Not sent: the panels held, as the hours done count every one."""
    if body.cols is None and body.rows is None:
        return held
    return (body.cols or 1) * (body.rows or 1)


def _ask(body: CreateIn, panels: int) -> pc.Ask:
    """The Crea request for the project calculation: scheme, filter and star rows, panels."""

    def rows(found: list[FilterRowIn] | None) -> list[pc.RowAsk] | None:
        if found is None:
            return None
        # binning not sent: a row just added, from Impostazioni
        return [
            pc.RowAsk(**r.model_dump(), binning_sent="binning" in r.model_fields_set) for r in found
        ]

    return pc.Ask(body.scheme, rows(body.filters), body.stars, rows(body.star_filters), panels)


def _create_row(r: pc.Row, panels: int) -> CreateRow:
    """A Crea filter row for the API: goal over all panels, percent done, reached, seconds left."""
    goal = None if r.goal_s is None else r.goal_s * panels
    return CreateRow.model_validate({
        **asdict(r), "filter_name": r.filter_name or None,
        "done_pct": project_read.done_pct(r.done_s, goal),
        "reached": goal is not None and r.done_s >= goal,
        "left_s": None if goal is None else max(0.0, goal - r.done_s),
    })  # fmt: skip


def _not_found(conn: sqlite3.Connection, project: pc.Project | None) -> list[NotFound]:
    """The nights whose announced frames no scan found; none without a project."""
    if project is None:
        return []
    return [NotFound.model_validate(n) for n in project_read.not_found(conn, project.id)]


def _star_frames(rows: list[pc.Row]) -> int | None:
    """The page moves the star rows together: the first one's frames per panel."""
    if not rows or rows[0].goal_s is None:
        return None
    return round(rows[0].goal_s / rows[0].exposure_s)


@router.post("/planner/object/{key}/create", response_model=PlannerCreate)
def planner_object_create(
    key: str, body: CreateIn, conn: sqlite3.Connection = Depends(get_db)
) -> PlannerCreate:
    """Crea's proposal for the object on a rig or the trial setup: a calculation on the gesture's
    input, nothing written; saving goes through `/projects` (planner.md, "Crea").

    - **Scheme** from the type (emission SHO, planetary and remnants HOO, the rest LRGB; colour:
      Multibanda, Nessun filtro), the first the setup has every filter of.
    - **Rows**: the project's saved rows; a new project: Impostazioni > Planner's hours split by
      the scheme's weights in half hours (largest remainder), the exposure by band; another scheme
      on a running project: its goals kept, a new filter without one (#141). Binning from
      Impostazioni > N.I.N.A. by camera and band. `filters` sent: those rows, recounted.
    - **Stars**: their own rows, out of the goal (mono R, G, B; colour one filter).
    - **To shoot** (`to_shoot_s`, `frames_left`): (goal - done) x (1 + margin) - announced, per
      filter; `left_s` is goal less done alone (notte-col-plugin.md par. 2).
    - **Nights**: what is to shoot over the visible hours of the best month.

    404 `not_found`: no object; 404 `no_rig`; 422 `unknown_filter`: a row names no Gear filter."""
    prefs = config.read(conn)
    card = planner_object.card(
        conn, key, altitude_deg=prefs.planner_alt_deg, moon="none", night=home_tonight(conn)
    )
    if card is None:
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    setup, project, title, held = create_setup(conn, body, key)
    months = [m.visible_s for m in card.months] or None
    setup = replace(setup, months=months)
    panels = _panels(body, held)
    try:
        p = pc.propose(setup, card.entry.type_code, _ask(body, panels), prefs)
    except LookupError as err:
        raise HTTPException(
            status_code=422, detail={"code": "unknown_filter", "filter": str(err)}
        ) from None
    others = [r["rig_title"] or "" for r in card.projects if r["rig_id"] != body.rig_id]
    dot = " · "  # glifo-ok: the tavola's name separator
    name = card.entry.name if not others or title is None else f"{card.entry.name}{dot}{title}"
    return PlannerCreate(
        schemes=[SchemeOut(scheme=s, offered=o) for s, o in p.schemes], scheme=p.scheme,
        filters=[_create_row(r, panels) for r in p.rows], stars=p.stars,
        star_filters=[_create_row(r, panels) for r in p.star_rows],
        star_frames=_star_frames(p.star_rows),
        stars_s=sum(r.goal_s or 0 for r in p.star_rows) * panels,
        star_title=pc.star_title([r.filter_name for r in p.star_rows]),
        stars_missing=p.stars_missing,
        addable=[CreateFilter(**asdict(f)) for f in p.addable],
        others=[CreateFilter(**asdict(f)) for f in p.others], panels=panels,
        total_s=p.total_s, done_s=p.done_s, provisional_s=p.provisional_s, left_s=p.left_s,
        to_shoot_s=p.to_shoot_s, margin_pct=prefs.planner_margin_pct,
        not_found=_not_found(conn, project),
        not_found_s=sum(setup.not_found.values()),
        nights=p.nights, best_month=p.best_month,
        sky="pending" if card.season == planner_object.Season.PENDING else p.sky,
        start=CreateStart(hours_min=prefs.planner_new_min, broad_s=prefs.planner_broad_s,
                          narrow_s=prefs.planner_narrow_s),
        name_default=name, priority=project.priority if project else "medium",
        project_id=project.id if project else None, other_setups=others,
        can_save=p.can_save, reason=p.reason,
    )  # fmt: skip


def _known(conn: sqlite3.Connection, said: online_names.Lookup) -> str | None:
    """Key of the object Sesame named, if the catalogue or the added objects hold it already."""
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
