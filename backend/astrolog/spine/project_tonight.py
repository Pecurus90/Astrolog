"""Each running project tonight (planner.md, "La carta della Dashboard"): transit, Moon distance,
seconds visible and what the forecast leaves of them. Written after the groups."""

import datetime as dt
import json
import sqlite3
from collections.abc import Sequence
from enum import StrEnum

from ..db import config
from ..db.replace_table import replace_rows
from ..site_of import home_site
from . import project_seasons
from .project_sky import Nights, Span, ask_of, running

# Raised when a row is computed another way: every row is rewritten.
VERSION = 1  # [T] a counter, not a rule
# Columns of a project's tonight: state, transit, Moon distance, visible and exposure seconds.
COLUMNS = (
    "project_id", "basis", "night_date", "state", "transit", "moon_deg", "visible_s",
    "exposure_s",
)  # fmt: skip
# [T] as weather/nights.py: an hourly value stands for the hour around its instant
HALF_HOUR = dt.timedelta(minutes=30)
# A visible stretch the forecast does not reach, past this, makes the exposure unknown.
_GAP_S = 60  # [T] a minute of rounding at the edges, not a rule
# A night's hourly forecast at a site, from one weather model.
_HOURS = "SELECT hours_json FROM weather_view WHERE site_id = ? AND model = ? AND night_date = ?"


class State(StrEnum):
    """Whether a project's exposure tonight is known, or why not: no forecast, or no place."""

    KNOWN = "known"
    NO_FORECAST = "no_forecast"
    NO_PLACE = "no_place"


def _overlap_s(span: Span, lo: dt.datetime, hi: dt.datetime) -> float:
    """Seconds a time span shares with the interval lo-hi, 0 if apart."""
    return max((min(span[1], hi) - max(span[0], lo)).total_seconds(), 0.0)


def exposure_s(visible: Sequence[Span], hours: Sequence[dict]) -> int | None:
    """Each hour's light (0-100, ADR 0034) times the seconds visible inside it: the Meteo's Ore di
    posa, on this object's sky. None when a visible second has no light to weigh."""
    kept = covered = 0.0
    for h in hours:
        at = dt.datetime.fromisoformat(h["at"])
        seconds = sum(_overlap_s(s, at - HALF_HOUR, at + HALF_HOUR) for s in visible)
        if not seconds:
            continue
        if h.get("transparency") is None:
            return None
        kept += h["transparency"] / 100 * seconds
        covered += seconds
    total = sum((b - a).total_seconds() for a, b in visible)
    return None if total - covered > _GAP_S else round(kept)


def forecast_hours(conn: sqlite3.Connection, site_id: int, day: str) -> list[dict]:
    """The night's hours of the weather model the Impostazioni chose, as the Meteo shows them."""
    row = conn.execute(_HOURS, (site_id, config.read(conn).weather_model, day)).fetchone()
    return json.loads(row[0]) if row else []


def _seen(nights: Nights, ask_args: tuple, day: str, hours: list[dict]) -> tuple[object, ...]:
    """A project's night: forecast state, night-time transit, Moon distance in degrees, visible
    seconds and weighted exposure seconds."""
    ask = ask_of(*ask_args)
    seen = nights.seen(ask, day)
    transit = seen.transit
    if transit is not None and not any(lo <= transit <= hi for lo, hi in nights.sun_down(day)):
        transit = None  # a daytime culmination says nothing about the night
    # No forecast for the night: unknown even where nothing is visible.
    exposure = exposure_s(seen.visible, hours) if hours else None
    state = State.NO_FORECAST if exposure is None else State.KNOWN
    return (
        day, state.value, None if transit is None else transit.isoformat(timespec="minutes"),
        round(nights.moon_apart_deg(ask.target, day)), seen.visible_s, exposure,
    )  # fmt: skip


def refresh(conn: sqlite3.Connection, tonight: dt.date) -> int:
    """Only rows whose inputs moved; a project no longer running loses its row. How many were
    written."""
    site = home_site(conn)
    prefs = config.read(conn)
    day = tonight.isoformat()
    ids = running(conn)
    centres = project_seasons.centres(conn)
    bands = project_seasons.goal_bands(conn)
    place = None if site is None else site.place()
    hours = forecast_hours(conn, site.id, day) if site else []
    light = [(h["at"], h.get("transparency")) for h in hours]
    keys = config.ahead_values(prefs)
    nights = Nights(site, prefs) if site and site.timezone else None
    written = dict(conn.execute("SELECT project_id, basis FROM project_tonight").fetchall())
    rows, kept = [], []
    for pid in ids:
        target = centres.get(pid)
        where = None if target is None else (target.ra_deg, target.dec_deg)
        mine = sorted(bands.get(pid, ()))
        basis = json.dumps([VERSION, day, place, keys, where, mine, light if where else None])
        if written.get(pid) == basis:
            kept.append(pid)
            continue
        if nights is None or target is None:
            rows.append((pid, basis, day, State.NO_PLACE.value, None, None, None, None))
        else:
            rows.append((pid, basis, *_seen(nights, (target, bands.get(pid), prefs), day, hours)))
    _write(conn, rows, kept)
    return len(rows)


def _write(conn: sqlite3.Connection, rows: list[tuple[object, ...]], kept: list[int]) -> None:
    """The new rows, the untouched ones kept, every other gone."""
    same = set(kept)
    cols = ", ".join(COLUMNS)
    old = [tuple(r) for r in conn.execute(f"SELECT {cols} FROM project_tonight") if r[0] in same]  # noqa: S608
    replace_rows(conn, "project_tonight", COLUMNS, old + rows)
