"""The night plan's routes (notte-col-plugin.md par. 5, 6; piano-della-notte.md): the plugin's
read, whose first ask makes and saves the plan, and the page's, which changes it."""

import datetime as dt
import sqlite3
from collections.abc import Sequence

from fastapi import APIRouter, Depends, HTTPException, Request

from ..clock import now_iso, parse_iso
from ..db import config
from ..db.transaction import transaction
from ..site_of import Site, SiteMiss, home_site, known_sites, site_at
from ..spine import (
    asked_plan,
    night_answer,
    night_frame,
    night_plan,
    night_setup,
    night_timeline,
    nina_computers,
    research_words,
    rig_wheel,
    trial_plan,
)
from . import weather
from .deps import get_db
from .models_night_plan import NinaProfile, PageAsk, PagePlan, PluginAsk, PluginPlan, TrialPlan
from .night_setup import setups

router = APIRouter(prefix="/api/v1", tags=["night plan"])


def _setup(
    conn: sqlite3.Connection, setup_id: int | None, *, projects: bool = True
) -> night_setup.Plannable:
    """The setup asked, or the only one with open projects; else 422 `setup_mancante` with the
    dropdown's list. Without `projects` (Ricerca, the trial) any setup asked."""
    plannable = night_setup.plannable(conn)
    if setup_id is None and len(plannable) == 1:
        return plannable[0]
    for p in plannable if projects else night_setup.every(conn):
        if p.id == setup_id:
            return p
    listed = [s.model_dump() for s in setups(conn)]
    raise HTTPException(status_code=422, detail={"code": "setup_mancante", "setup": listed})


def asked_site(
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


def asked_night(  # noqa: PLR0913
    conn: sqlite3.Connection,
    rig_key: str,
    site: Site,
    night_id: str | None,
    sky_flats: bool = True,
    kind: night_plan.NightKind = night_plan.NightKind.DEEPSKY,
) -> tuple[night_plan.Night, str]:
    """The night asked, or tonight's, and tonight, with the 422s of `asked_day`."""
    day, tonight = asked_day(conn, rig_key, site, night_id)
    if kind == night_plan.NightKind.RESEARCH:
        return night_plan.research(conn, rig_key, site, day, sky_flats), tonight
    return night_plan.night(conn, rig_key, site, day, sky_flats), tonight


def asked_day(
    conn: sqlite3.Connection, rig_key: str, site: Site, night_id: str | None
) -> tuple[str, str]:
    """The evening asked, or tonight's, and tonight's; 422 `sito_senza_fuso`, `notte_non_valida`,
    `notte_passata`."""
    if not site.timezone:
        raise HTTPException(status_code=422, detail={"code": "sito_senza_fuso"})
    now = parse_iso(now_iso())
    assert now is not None  # `now_iso` writes a valid instant
    tonight = night_frame.night_of(site, now, night_setup.read(conn, rig_key))
    day = night_id or tonight
    if not _is_date(day):
        raise HTTPException(status_code=422, detail={"code": "notte_non_valida"})
    if day < tonight:
        raise HTTPException(status_code=422, detail={"code": "notte_passata"})
    return day, tonight


def _is_date(day: str) -> bool:
    """AAAA-MM-GG, a real day."""
    try:
        dt.date.fromisoformat(day)
    except ValueError:
        return False
    return len(day) == len("AAAA-MM-GG")


# Unset out: a row without wheel has no `filtro` key at all (par. 6).
@router.post(
    "/stanotte/piano", response_model=PluginPlan | TrialPlan, response_model_exclude_unset=True
)
def plugin_plan(
    ask: PluginAsk, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> dict:
    """The plan for N.I.N.A.: the saved one for the setup, site and night, or the automatic one
    made and saved on the first ask; every ask is stamped ("Chiesto dal plugin alle").
    `notte: ricerca`: the events of the night, on any setup, only the `tipi` asked; the first
    plan gives them their place first.
    `notte: prova`: the short sequence that measures the setup's times, on any setup; never saved,
    the night's plans stay as they are.
    `nina.filtri` is written on the setup, place by place, for Attrezzatura.
    Without `setup_id` the only setup with open projects; else 422 `setup_mancante` with the
    list of `/stanotte/setup`. Site: `sito_id`, else the AstroLog site within 1 km of
    `nina.lat/lon`, else (also without coordinates or at 0, 0) home with a warning.
    404 `site_not_found`; 422 `sito_senza_fuso`, `notte_non_valida`, `notte_passata`,
    `no_active_site`."""
    notes: list[str] = []
    research = ask.kind == night_plan.NightKind.RESEARCH
    projects = ask.kind == night_plan.NightKind.DEEPSKY
    p = _setup(conn, ask.setup_id, projects=projects)
    site = asked_site(conn, ask.site_id, ask.profile, notes)
    if ask.profile is not None and (said := ask.profile.said()):
        with transaction(conn):
            night_setup.write_profile(conn, p.rig_key, said)
    filters = ask.profile.wheel() if ask.profile else None
    # a running scan writes filters too: the names wait for the next ask
    writable = not request.app.state.board.is_running()
    if writable and filters is not None and (not filters or p.takes_wheel):
        with transaction(conn):
            rig_wheel.from_nina(conn, p.rig_key, filters, now_iso())
        p = _setup(conn, p.id, projects=projects)
    computer = getattr(request.state, "computer_id", None)  # None: no key, as on the NAS
    if ask.kind == night_plan.NightKind.TRIAL:
        trial = _trial(conn, p, site, ask.night_id, filters)
        if computer is not None and writable:
            nina_computers.uses(conn, computer, p.rig_key, site.id)
        return trial_plan.answer(trial, notes)
    wheel = p.wheel or (p.takes_wheel and bool(filters))
    if wheel and (asked := rig_wheel.to_confirm(conn, p.rig_key)):
        notes.append(night_answer.confirm_places(asked))
    mismatch = not wheel and bool(filters)  # the plugin skips flats: no cut for them
    if mismatch:
        notes.append(night_answer.WHEEL_MISMATCH)
    if p.cooled is None:
        notes.append(night_answer.cooling_unknown(p.camera))
    n, _ = asked_night(conn, p.rig_key, site, ask.night_id, not mismatch, ask.kind)
    with transaction(conn):
        saved = night_plan.for_plugin(conn, n, ask.types or () if research else ())
    if research:
        n, saved = research_words.asked(n, saved, ask.types, notes)
    if computer is not None and writable:
        nina_computers.uses(conn, computer, p.rig_key, site.id)
    names = rig_wheel.names(conn, p.rig_key, p.colour is True, filters)
    with transaction(conn):
        asked_plan.write(conn, p.id, n, saved, names, wheel, now_iso())
    return night_answer.plugin(n, saved, notes, names, wheel, p.cooled)


def _trial(
    conn: sqlite3.Connection,
    p: night_setup.Plannable,
    site: Site,
    night_id: str | None,
    filters: Sequence[str] | None,
) -> trial_plan.Trial:
    """The trial of the night asked, with a change of filter for each place of the wheel."""
    day, _ = asked_day(conn, p.rig_key, site, night_id)
    now = parse_iso(now_iso())
    assert now is not None  # `now_iso` writes a valid instant
    places = len(filters) if filters is not None else p.wheel_slots or 0
    ns = night_setup.for_the_night(conn, p.rig_key)
    return trial_plan.plan(site, day, now, ns, config.read(conn), places)


@router.post("/stanotte/piano/pagina", response_model=PagePlan)
def page_plan(ask: PageAsk, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    """The plan for the page after its action, opened on the automatic one: the strip's nights,
    the timeline, blocks with bands, count, why, conflicts and flip; proposals; totals; the
    stamps of the plugin's ask. The 422s of the plugin's route, plus `block_not_found`,
    `candidate_not_found`, `nothing_to_undo`, `bad_span`, `bad_rounds`; for Aggiungi `in_plan`
    (already there), `not_up` (no fit hour in the free time), `no_room` (free stretches too
    short). Without open projects the setups stay in the dropdown and nothing is saved."""
    listed = night_setup.listed(conn)
    open_ids = {x.id for x in night_setup.plannable(conn)}
    p = next((x for x in listed if x.id == ask.setup_id), listed[0] if listed else None)
    site = asked_site(conn, ask.site_id, None, [])
    n, tonight = asked_night(conn, p.rig_key if p else BARE, site, ask.night_id)
    projects = p is not None and p.id in open_ids
    detail = night_plan.Ask(
        ask.block_id, ask.project_id, ask.panel, ask.start, ask.end, ask.filter_key, ask.frames
    )
    saved = acted(conn, n, ask.action, detail, plans=projects)
    head = page_head(conn, n, p, listed, tonight)
    return {
        **head,
        "other_site_id": head["other_site_id"] if n.prefs.research_on else None,
        "has_projects": projects,
        **night_answer.page(n, saved, p is not None and p.wheel, projects),
    }


def acted(
    conn: sqlite3.Connection,
    n: night_plan.Night,
    action: night_plan.Action,
    ask: night_plan.Ask,
    *,
    plans: bool,
) -> night_plan.Saved:
    """The plan after the page's action, 422 with its code when refused; without `plans` (no
    setup, no open project) an empty one, never saved."""
    if not plans:
        return night_plan.Saved((), None, now_iso(), None)
    try:
        with transaction(conn):
            return night_plan.act(conn, n, action, ask)
    except night_plan.PlanError as e:
        raise HTTPException(status_code=422, detail={"code": e.code}) from e


def page_head(
    conn: sqlite3.Connection,
    n: night_plan.Night,
    p: night_setup.Plannable | None,
    listed: Sequence[night_setup.Plannable],
    tonight: str,
) -> dict:
    """What the night card says on both pages: setups, site, the strip, the Meteo's verdict,
    whether the other plan has blocks too."""
    summary = weather.summary_of(conn, n.site.id, n.sky.frame.day) or {}
    return {
        "setup_id": p.id if p else None,
        "setups": [_blocks_of(conn, x, n) for x in listed],
        "other_site_id": night_plan.other_plan(conn, n),
        "site_id": n.site.id,
        "site": n.site.name,
        "nights": night_timeline.nights(tonight, weather.MAX_NIGHTS),
        "verdict": {k: summary.get(k) for k in _VERDICT} if summary else None,
    }


# The setup key of the night without a setup: no projects, no written times, nothing saved.
BARE = ""
# The Meteo summary's fields the night card says.
_VERDICT = ("verdict", "exposure_s", "dark_s")


def _blocks_of(conn: sqlite3.Connection, p: night_setup.Plannable, n: night_plan.Night) -> dict:
    """A setup of the dropdown, its line and its saved plan's blocks that night; None: none
    saved."""
    saved = night_plan.load(conn, (p.rig_key, n.site.id, n.sky.frame.day, n.kind))
    return {
        "setup_id": p.id,
        "name": p.name,
        "sub_line": p.sub_line,
        "blocks": None if saved is None else len(saved.blocks),
    }
