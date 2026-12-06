"""Each project's good months at the home site (planner.md, "Le soglie dell'utente"), written by
who writes: Progetti reads them. The 15th stands for its month; the Moon does not choose months."""

import datetime as dt
import json
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass

from ..clock import night_window
from ..db import config
from ..db.replace_table import replace_rows
from ..ephemeris import sun
from ..ephemeris.target import Night, Target, target_night
from ..site_of import Site, home_site
from ..vocab.bodies import ADDED_SLUG
from ..vocab.filters import SCREW_ON
from .declarations import answer_key

# Raised when a month is computed another way: every row is rewritten.
VERSION = 1
# [P docs/domini/planner.md, "Le soglie dell'utente": the 15th of the month]
MID_MONTH = 15

COLUMNS = ("project_id", "month", "basis", "visible_s", "good")

# framing centre first, else the catalog's, else the added object's
_PROJECTS = """
SELECT p.id, COALESCE(p.ra_deg, c.ra_deg, a.ra_deg) AS ra_deg,
       COALESCE(p.dec_deg, c.dec_deg, a.dec_deg) AS dec_deg
FROM projects p LEFT JOIN catalog_entries c ON c.slug = p.catalog_slug
LEFT JOIN added_objects a ON :added || a.key = p.catalog_slug
"""
_GOAL_FILTERS = "SELECT DISTINCT project_id, filter_key FROM project_goals"


@dataclass(frozen=True, slots=True)
class _Project:
    id: int
    target: Target
    twilight: sun.Sky
    basis: str


def _passbands(conn: sqlite3.Connection) -> dict[str, str]:
    return {
        answer_key("filter", r[0]): r[1] for r in conn.execute("SELECT name, passband FROM filters")
    }


def _darkest(conn: sqlite3.Connection, prefs: config.Preferences) -> dict[int, sun.Sky]:
    """Nautical only where it is allowed and every goal filter is narrow: a broad one keeps the
    astronomical dark (planner.md, "Crepuscolo ammesso"). Without goals, broad."""
    bands = _passbands(conn)
    narrow: dict[int, bool] = {}
    for project_id, key in conn.execute(_GOAL_FILTERS):
        is_narrow = bands.get(key) in SCREW_ON
        narrow[project_id] = narrow.get(project_id, True) and is_narrow
    lets = prefs.planner_twilight == "nautical"
    return {p: sun.Sky.NAUTICAL if lets and n else sun.Sky.DARK for p, n in narrow.items()}


def _projects(conn: sqlite3.Connection, site: Site, year: int) -> list[_Project]:
    prefs = config.read(conn)
    darkest = _darkest(conn, prefs)
    out = []
    for r in conn.execute(_PROJECTS, {"added": ADDED_SLUG}):
        if r["ra_deg"] is None:
            continue  # a body moves: no season (planner.md, Sistema solare)
        sky = darkest.get(r["id"], sun.Sky.DARK)
        basis = json.dumps([
            VERSION, year, site.latitude, site.longitude, site.timezone, r["ra_deg"],
            r["dec_deg"], sky.value, prefs.planner_alt_deg, prefs.planner_month_min,
            prefs.planner_season_pct,
        ])  # fmt: skip
        out.append(_Project(r["id"], Target(r["ra_deg"], r["dec_deg"]), sky, basis))
    return out


def _written(conn: sqlite3.Connection) -> dict[int, str]:
    return dict(conn.execute("SELECT project_id, MIN(basis) FROM project_seasons GROUP BY 1"))


def _good(visible: Sequence[int], prefs: config.Preferences) -> list[bool]:
    """Enough hours on the 15th and a share of the best month: both from Impostazioni."""
    best = max(visible, default=0)
    floor = max(prefs.planner_month_min * 60, best * prefs.planner_season_pct / 100)
    return [best > 0 and v >= floor for v in visible]


def _months(site: Site, year: int, projects: Sequence[_Project], alt: int) -> dict[int, list[int]]:
    """The night is the expensive part, shared: twelve per site, not twelve per project."""
    seconds: dict[int, list[int]] = {p.id: [] for p in projects}
    for month in range(1, 13):
        start, hours = night_window(dt.date(year, month, MID_MONTH).isoformat(), site.timezone)
        night = Night(start, hours, site.latitude, site.longitude)
        bands = sun.night_bands(start, site.latitude, site.longitude, hours=hours)
        spans = {sky: sun.sky_spans(bands, sky) for sky in {p.twilight for p in projects}}
        for p in projects:
            seen = target_night(
                p.target, night, sky=spans[p.twilight], min_altitude_deg=alt, horizon=None
            )
            seconds[p.id].append(seen.visible_s)
    return seconds


def refresh(conn: sqlite3.Connection, today: dt.date) -> int:
    """Only the stale projects; how many were written. Without a home site, or its zone, no
    month is known and none is kept."""
    site = home_site(conn)
    if site is None or not site.timezone:
        conn.execute("DELETE FROM project_seasons")
        return 0
    year = today.year
    written = _written(conn)
    stale = [p for p in _projects(conn, site, year) if written.get(p.id) != p.basis]
    if not stale:
        return 0
    prefs = config.read(conn)
    seconds = _months(site, year, stale, prefs.planner_alt_deg)
    rows = []
    for p in stale:
        for month, (s, good) in enumerate(
            zip(seconds[p.id], _good(seconds[p.id], prefs), strict=True), 1
        ):
            rows.append((p.id, month, p.basis, s, int(good)))
    ids = ", ".join(str(p.id) for p in stale)
    replace_rows(conn, "project_seasons", COLUMNS, rows, f"project_id IN ({ids})")
    return len(stale)
