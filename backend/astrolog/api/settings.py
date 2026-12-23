"""The first start is a stamp, not a guess: "looks empty" would turn true again after a reset and
reopen the wizard. Key types and defaults live in `db/config.py`; here a refusal becomes a reply."""

import sqlite3
from collections.abc import KeysView
from dataclasses import asdict
from datetime import datetime
from typing import Any, cast

from fastapi import APIRouter, Depends, HTTPException, Request

from ..clock import now_iso
from ..db import config
from ..db.transaction import transaction
from ..orbits import fetch
from ..selection import rewrite as selection_rewrite
from ..site_of import Site, home_site, home_tonight
from ..solver import (
    NO_SOLVER,
    NO_STAR_DATABASE,
    databases_next_to,
    declared_path,
    solver_found,
    solver_path,
    solver_where,
    solver_wrong_env,
)
from ..spine import (
    body_names,
    download_times,
    moon_calendar,
    object_candidates,
    project_ahead,
    project_tonight,
    theme,
)
from ..spine.group import GroupReason
from ..weather import view
from . import orbits, tonight_sky
from .deps import get_db
from .models_site import (
    Missing,
    Range,
    SettingsOut,
    SettingsPatch,
    SolverOut,
    SolverSource,
    ThemeNowOut,
)
from .scan import sky_follows

router = APIRouter(prefix="/api/v1", tags=["settings"])


def _missing(conn: sqlite3.Connection) -> list[Missing]:
    """Codes, not sentences. A home site is never elected silently: nights need one, and a site
    nobody declared is invented data."""
    gaps: list[Missing] = []
    if conn.execute("SELECT 1 FROM sites WHERE is_default = 1").fetchone() is None:
        gaps.append(cast(Missing, GroupReason.NO_ACTIVE_SITE))
    exe_path = solver_path(conn)
    if exe_path is None:
        gaps.append(NO_SOLVER)
    elif not databases_next_to(exe_path):
        # Named only to who has ASTAP, and with the path already in hand: two alarms for one
        # problem send the user after two things, and two searches could disagree.
        gaps.append(cast(Missing, NO_STAR_DATABASE))
    return gaps


def _out(conn: sqlite3.Connection) -> SettingsOut:
    """The settings for the API: values with secrets hinted, missing ones, factory values,
    ranges, choices and the theme shown now."""
    saved = asdict(config.read(conn))
    values = {k: config.hint(v) if k in config.SECRETS else v for k, v in saved.items()}
    site = home_site(conn)
    return SettingsOut(
        values=values,
        wizard_done=values["onboarding_done_at"] is not None,
        missing=_missing(conn),
        factory={k: key.factory for k, key in config.KEYS.items() if key.factory is not None},
        ranges={k: Range(min=lo, max=hi) for k, (lo, hi) in config.RANGES.items()},
        choices={k: list(v) for k, v in config.CHOICES.items()},
        theme_now=_theme_now(conn, saved["theme_mode"], site),
        theme_site=None if site is None else site.name,
    )


def _theme_now(conn: sqlite3.Connection, mode: str, site: Site | None) -> ThemeNowOut | None:
    """In automatic mode, the theme shown now at the site and until when; else None."""
    if mode != "automatico":
        return None
    now = theme.shown(conn, site, datetime.fromisoformat(now_iso()))
    return None if now is None else ThemeNowOut(mode=now.mode, until=now.until)


def _moon_rule_changed(conn: sqlite3.Connection) -> None:
    """A rule that holds (`config.moon_rule_holds`) rewrites at once what it judged: the Moon
    calendar and the forecast of the home site."""
    if not config.moon_rule_holds(config.read(conn)):
        raise HTTPException(
            status_code=422,
            detail={"code": "moon_limit_below_good", "keys": ["moon_limit_pct"]},
        )
    moon_rule_follows(conn)


def _what_follows(conn: sqlite3.Connection, keys: KeysView[str]) -> None:
    """In the writing transaction: what the written keys judged or named, rewritten."""
    if config.MOON_KEYS & keys:
        _moon_rule_changed(conn)
    elif config.VIEW_KEYS & keys:
        forecast_follows(conn)
    if config.AHEAD_KEYS & keys:
        project_ahead.follow(conn, home_tonight(conn))
    elif "weather_model" in keys:  # the forecast it weighs tonight's exposure with
        project_tonight.refresh(conn, home_tonight(conn))
    if "nina_dither_every" in keys:  # which gaps between frames hold a dither
        download_times.follow(conn)
    if config.LANGUAGE in keys:
        body_names.follow_language(conn)  # the Moon's object becomes "Moon"
        object_candidates.write(conn)  # and the first answer on its card


def forecast_follows(conn: sqlite3.Connection) -> None:
    """The home site's forecast written again: its planets culminate from `planner_alt_deg`."""
    home = home_site(conn)
    if home is not None:
        view.rebuild(conn, home)


def moon_rule_follows(conn: sqlite3.Connection) -> None:
    """What the Moon rule judged, rewritten at once: the settings page and a restored backup."""
    home = home_site(conn)
    moon_calendar.refresh(conn, home)
    tonight_sky.rebuild(conn, home)
    forecast_follows(conn)


@router.get("/settings", response_model=SettingsOut)
def read_settings(conn: sqlite3.Connection = Depends(get_db)) -> SettingsOut:
    """The preferences as saved, each secret shown only by its hint (`config.hint`), never whole;
    whether the first start is over (`wizard_done`); and the codes of what the app still lacks
    (`missing`): no home site, no solver, or a solver without its star database. Always 200."""
    return _out(conn)


@router.patch("/settings", response_model=SettingsOut)
def write_settings(
    body: SettingsPatch, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> SettingsOut:
    """Writes the given keys and returns the settings as they now are. Either all pass or nothing
    does: half the preferences written would be worse than none, and whoever got one key wrong
    must not guess which ones went in.

    422 `unknown_setting` with the unknown `keys`; 422 `tried_elsewhere` with the `keys` that are
    tried by their own route before being stored; 422 `out_of_range` with the `keys` outside
    their `ranges`; 422 `moon_limit_below_good` when the Moon's marginal bound would fall under
    its good one; 422 `wrong_type` if a value has the wrong type or is not one of the key's
    allowed choices; 422 `solver_set_by_admin` for `astap_path` on a NAS (a data root), where only
    `ASTROLOG_ASTAP` picks the solver (#95). A change of the Moon rule rewrites at once what it
    judged; the dark of the archive nights follows behind (ADR 0047)."""
    unknown = sorted(k for k in body.values if k not in config.KEYS)
    if unknown:
        raise HTTPException(status_code=422, detail={"code": "unknown_setting", "keys": unknown})
    if request.app.state.data_root and "astap_path" in body.values:
        raise HTTPException(status_code=422, detail={"code": "solver_set_by_admin"})
    tried = sorted(k for k in body.values if k in config.TRIED_ELSEWHERE)
    if tried:
        raise HTTPException(status_code=422, detail={"code": "tried_elsewhere", "keys": tried})
    try:
        with transaction(conn):
            outside: list[str] = []
            for key, value in body.values.items():
                try:
                    config.write(conn, key, value)
                except config.OutOfRangeError:
                    outside.append(key)
            if outside:
                # raised inside the transaction: the keys already written roll back
                raise HTTPException(
                    status_code=422, detail={"code": "out_of_range", "keys": sorted(outside)}
                )
            _what_follows(conn, body.values.keys())
    except ValueError as err:
        raise HTTPException(status_code=422, detail={"code": "wrong_type"}) from err
    _after_commit(conn, request, body.values)
    return _out(conn)


def _after_commit(conn: sqlite3.Connection, request: Request, values: dict[str, Any]) -> None:
    """What follows the written keys outside their transaction: selection, sky, orbits."""
    if config.SELECTION_KEYS & values.keys():
        selection_rewrite.rewrite(conn)  # its own transaction: Moon and altitude rows' starts
    if config.MOON_KEYS & values.keys():
        sky_follows(request)  # the floor moves every night's dark without the Moon: behind
    if values.get(fetch.SETTING) == 1:
        orbits.wake(request.app.state)  # turned on: the first download without the hour's wait


def _solver(
    conn: sqlite3.Connection, where: tuple[str | None, str | None], request: Request
) -> SolverOut:
    """The plate solver's state: path and source in use, declared path, an environment variable
    that stops it, databases beside it, whether the admin set it."""
    return SolverOut(
        path=where[0],
        # The `SolverSource` Literal repeats `astap.Source` on purpose (`models_tonight`).
        source=cast("SolverSource | None", where[1]),
        declared=declared_path(conn),
        wrong_env=solver_wrong_env(conn),
        databases=list(databases_next_to(where[0])),
        set_by_admin=bool(request.app.state.data_root),
    )


@router.get("/solver", response_model=SolverOut)
def read_solver(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> SolverOut:
    """Where the app takes the solver from, and through which channel.

    The **declared** path always comes out, even when it leads nowhere: it is the only thing that
    can be corrected, and hiding it would leave a section saying "not found" without saying why."""
    return _solver(conn, solver_where(conn), request)


@router.post("/solver/search", response_model=SolverOut)
def search_solver(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> SolverOut:
    """*Find it for me*: what the app would find **ignoring the preference**.

    A POST because it looks at the machine's disk and PATH, not because it writes: **it writes
    nothing**. Adopting the proposal is the user's gesture -- silently overwriting a hand-written
    path would remove the only way out when this search picks the wrong program.

    409 `solver_set_by_admin` on a NAS (a data root): there is no path to propose (#95)."""
    if request.app.state.data_root:
        raise HTTPException(status_code=409, detail={"code": "solver_set_by_admin"})
    return _solver(conn, solver_found(), request)


@router.post("/settings/wizard-done", response_model=SettingsOut)
def stamp_wizard(conn: sqlite3.Connection = Depends(get_db)) -> SettingsOut:
    """The first start is over: completing or skipping the wizard is the same stamp. Reopening the
    wizard from Settings does not rewrite it: the stamp keeps the first time.
    Returns the settings."""
    if config.read(conn).onboarding_done_at is None:
        with transaction(conn):
            config.write(conn, "onboarding_done_at", now_iso())
    return _out(conn)
