"""The night plan's routes (notte-col-plugin.md par. 5, 6; piano-della-notte.md): the plugin's
read, whose first ask makes and saves the plan, and the page's, which changes it."""

import datetime as dt
import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from ..clock import now_iso, parse_iso
from ..db.transaction import transaction
from ..site_of import Site, SiteMiss, home_site, known_sites, site_at
from ..spine import night_answer, night_frame, night_plan, night_setup
from .deps import get_db
from .models_night_plan import NinaProfile, PageAsk, PagePlan, PluginAsk, PluginPlan
from .night_setup import setups

router = APIRouter(prefix="/api/v1", tags=["night plan"])


def _setup(conn: sqlite3.Connection, setup_id: int | None) -> night_setup.Plannable:
    """The setup asked, or the only one with open projects; else 422 `setup_mancante` with the
    dropdown's list."""
    plannable = night_setup.plannable(conn)
    if setup_id is None and len(plannable) == 1:
        return plannable[0]
    for p in plannable:
        if p.id == setup_id:
            return p
    listed = [s.model_dump() for s in setups(conn)]
    raise HTTPException(status_code=422, detail={"code": "setup_mancante", "setup": listed})


def _site(
    conn: sqlite3.Connection, site_id: int | None, profile: NinaProfile | None, notes: list[str]
) -> Site:
    """`site_id` wins; then the site within 1 km of the profile; else home, with a note (also
    without coordinates, or at 0, 0)."""
    known = known_sites(conn)
    if site_id is not None:
        site = next((s for s in known[1] if s.id == site_id), None)
        if site is None:
            raise HTTPException(status_code=404, detail={"code": "site_not_found"})
        return site
    lat, lon = (profile.lat, profile.lon) if profile else (None, None)
    placed = lat is not None and lon is not None and (lat, lon) != (0, 0)  # 0, 0: never filled in
    found = site_at(conn, lat, lon, known) if placed else None
    if isinstance(found, tuple):
        return found[0]
    home = home_site(conn)
    if home is None:
        raise HTTPException(status_code=422, detail={"code": SiteMiss.NO_ACTIVE_SITE.value})
    why = "non e' vicino a un sito di AstroLog" if placed else "non ha coordinate"
    notes.append(f"Il profilo di N.I.N.A. {why}: si usa {home.name}.")
    return home


def _night(
    conn: sqlite3.Connection, p: night_setup.Plannable, site: Site, night_id: str | None
) -> night_plan.Night:
    """The night asked, or tonight's; 422 `sito_senza_fuso`, `notte_non_valida`, `notte_passata`."""
    if not site.timezone:
        raise HTTPException(status_code=422, detail={"code": "sito_senza_fuso"})
    now = parse_iso(now_iso())
    assert now is not None  # `now_iso` writes a valid instant
    tonight = night_frame.night_of(site, now, night_setup.read(conn, p.rig_key))
    day = night_id or tonight
    if not _is_date(day):
        raise HTTPException(status_code=422, detail={"code": "notte_non_valida"})
    if day < tonight:
        raise HTTPException(status_code=422, detail={"code": "notte_passata"})
    return night_plan.night(conn, p.rig_key, site, day)


def _is_date(day: str) -> bool:
    """AAAA-MM-GG, a real day."""
    try:
        dt.date.fromisoformat(day)
    except ValueError:
        return False
    return len(day) == len("AAAA-MM-GG")


# Unset out: a row without wheel has no `filtro` key at all (par. 6).
@router.post("/stanotte/piano", response_model=PluginPlan, response_model_exclude_unset=True)
def plugin_plan(ask: PluginAsk, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    """The plan for N.I.N.A.: the saved one for the setup, site and night, or the automatic one
    made and saved on the first ask; every ask is stamped ("Chiesto dal plugin alle").
    Without `setup_id` the only setup with open projects; else 422 `setup_mancante` with the
    list of `/stanotte/setup`. Site: `sito_id`, else the AstroLog site within 1 km of
    `nina.lat/lon`, else (also without coordinates or at 0, 0) home with a warning.
    404 `site_not_found`; 422 `sito_senza_fuso`, `notte_non_valida`, `notte_passata`,
    `no_active_site`."""
    notes: list[str] = []
    p = _setup(conn, ask.setup_id)
    site = _site(conn, ask.site_id, ask.profile, notes)
    if ask.profile is not None and ask.profile.panel is not None:
        with transaction(conn):
            night_setup.write_panel(conn, p.rig_key, ask.profile.panel)
    n = _night(conn, p, site, ask.night_id)
    with transaction(conn):
        saved = night_plan.for_plugin(conn, n)
    filters = ask.profile.filters if ask.profile else None
    return night_answer.plugin(n, saved, notes, filters, p.wheel_slots is not None, p.cooled)


@router.post("/stanotte/piano/pagina", response_model=PagePlan)
def page_plan(ask: PageAsk, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    """The plan for the page after its action: blocks with bands, count, why, conflicts and flip;
    proposals; totals; the stamps of the plugin's ask. The 422s of the plugin's route, plus
    `block_not_found`, `candidate_not_found`, `nothing_to_undo`, `bad_span`, `bad_rounds`."""
    p = _setup(conn, ask.setup_id)
    site = _site(conn, ask.site_id, None, [])
    n = _night(conn, p, site, ask.night_id)
    detail = night_plan.Ask(
        ask.block_id, ask.project_id, ask.panel, ask.start, ask.end, ask.filter_key, ask.frames
    )
    try:
        with transaction(conn):
            saved = night_plan.act(conn, n, ask.action, detail)
    except night_plan.PlanError as e:
        raise HTTPException(status_code=422, detail={"code": e.code}) from e
    has_wheel = p.wheel_slots is not None
    return {"setup_id": p.id, "site_id": site.id, **night_answer.page(n, saved, has_wheel)}
