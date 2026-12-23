"""Each project's good months at the home site (planner.md, "Le soglie dell'utente"), written by
who writes: Progetti reads them. The 15th stands for its month; the Moon does not choose months."""

import datetime as dt
import json
import sqlite3
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from ..clock import night_window
from ..db import config
from ..db.replace_table import replace_rows
from ..ephemeris import sun
from ..ephemeris.target import Night, Target, target_night
from ..site_of import Site, home_site
from ..vocab.bodies import ADDED_SLUG
from ..vocab.filters import MoonBand, moon_band
from .declarations import answer_key

# Raised when a month is computed another way: every row is rewritten.
VERSION = 1
# Day of the month whose night stands for the whole month.
# [P docs/domini/planner.md, "Le soglie dell'utente": the 15th of the month]
MID_MONTH = 15

# Columns of `project_seasons`, in row order.
COLUMNS = ("project_id", "month", "basis", "visible_s", "good")

# framing centre first, else the catalog's, else the added object's
_PROJECTS = """
SELECT p.id, COALESCE(p.ra_deg, c.ra_deg, a.ra_deg) AS ra_deg,
       COALESCE(p.dec_deg, c.dec_deg, a.dec_deg) AS dec_deg
FROM projects p LEFT JOIN catalog_entries c ON c.slug = p.catalog_slug
LEFT JOIN added_objects a ON :added || a.key = p.catalog_slug
"""
# the light's filters: frames for the stars do not make a project broadband
_GOAL_FILTERS = "SELECT DISTINCT project_id, filter_key FROM project_goals WHERE role = 'light'"


@dataclass(frozen=True, slots=True)
class _Project:
    """A project whose seasons are computed: id, target, the brightest sky still counted (dark,
    or nautical twilight for narrowband) and the basis of its months."""

    id: int
    target: Target
    twilight: sun.Sky
    basis: str


def goal_bands(conn: sqlite3.Connection) -> dict[int, frozenset[MoonBand]]:
    """The Moon bands of each project's goal filters; a project without goals is absent."""
    passbands = {
        answer_key("filter", r[0]): r[1] for r in conn.execute("SELECT name, passband FROM filters")
    }
    out: dict[int, set[MoonBand]] = {}
    for project_id, key in conn.execute(_GOAL_FILTERS):
        out.setdefault(project_id, set()).add(moon_band(passbands.get(key)))
    return {p: frozenset(b) for p, b in out.items()}


def darkest(bands: frozenset[MoonBand] | None, prefs: config.Preferences) -> sun.Sky:
    """Nautical only where it is allowed and every goal filter is narrow: a broad one keeps the
    astronomical dark (planner.md, "Crepuscolo ammesso"). Without goals, broad."""
    narrow = bool(bands) and MoonBand.BROAD not in bands
    return sun.Sky.NAUTICAL if prefs.planner_twilight == "nautical" and narrow else sun.Sky.DARK


def nautical_objects(conn: sqlite3.Connection, prefs: config.Preferences) -> frozenset[str]:
    """Catalogue keys whose every project counts the nautical twilight: the Planner's months of
    that object are its projects' (#141); any other object keeps the astronomical dark."""
    bands = goal_bands(conn)
    skies: dict[str, set[sun.Sky]] = {}
    for project_id, key in conn.execute("SELECT id, catalog_slug FROM projects"):
        skies.setdefault(key, set()).add(darkest(bands.get(project_id), prefs))
    return frozenset(k for k, s in skies.items() if s == {sun.Sky.NAUTICAL})


def centres(conn: sqlite3.Connection) -> dict[int, Target]:
    """A body moves: no centre, no season (planner.md, Sistema solare)."""
    return {
        r["id"]: Target(r["ra_deg"], r["dec_deg"])
        for r in conn.execute(_PROJECTS, {"added": ADDED_SLUG})
        if r["ra_deg"] is not None
    }


def _projects(conn: sqlite3.Connection, site: Site, year: int) -> list[_Project]:
    """Each project with a centre: target, brightest sky still counted, basis of its months."""
    prefs = config.read(conn)
    bands = goal_bands(conn)
    out = []
    for pid, target in centres(conn).items():
        sky = darkest(bands.get(pid), prefs)
        basis = json.dumps([
            VERSION, year, site.place(), target.ra_deg,
            target.dec_deg, sky.value, prefs.planner_alt_deg, prefs.planner_month_min,
            prefs.planner_season_pct,
        ])  # fmt: skip
        out.append(_Project(pid, target, sky, basis))
    return out


def _written(conn: sqlite3.Connection) -> dict[int, str]:
    """The basis each project's good months were written with."""
    return dict(conn.execute("SELECT project_id, MIN(basis) FROM project_seasons GROUP BY 1"))


def good_months(visible: Sequence[int], prefs: config.Preferences) -> list[bool]:
    """Enough hours on the 15th and a share of the best month: both from Impostazioni."""
    best = max(visible, default=0)
    floor = max(prefs.planner_month_min * 60, best * prefs.planner_season_pct / 100)
    return [best > 0 and v >= floor for v in visible]


def _months(site: Site, year: int, projects: Sequence[_Project], alt: int) -> dict[int, list[int]]:
    """The night is the expensive part, shared: twelve per site, not twelve per project."""
    seconds: dict[int, list[int]] = {p.id: [] for p in projects}
    low, high = site.horizon_at(), site.ceiling_at()
    for month in range(1, 13):
        start, hours = night_window(dt.date(year, month, MID_MONTH).isoformat(), site.timezone)
        night = Night(start, hours, site.latitude, site.longitude)
        bands = sun.night_bands(start, site.latitude, site.longitude, hours=hours)
        spans = {sky: sun.sky_spans(bands, sky) for sky in {p.twilight for p in projects}}
        for p in projects:
            seen = target_night(
                p.target,
                night,
                sky=spans[p.twilight],
                min_altitude_deg=alt,
                horizon=low,
                ceiling=high,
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
    projects = _projects(conn, site, year)
    gone = set(written) - {p.id for p in projects}
    if gone:  # a project that lost its centre keeps no months
        conn.execute(f"DELETE FROM project_seasons WHERE project_id IN ({_ids(gone)})")  # noqa: S608
    stale = [p for p in projects if written.get(p.id) != p.basis]
    if not stale:
        return 0
    prefs = config.read(conn)
    seconds = _months(site, year, stale, prefs.planner_alt_deg)
    rows = []
    for p in stale:
        for month, (s, good) in enumerate(
            zip(seconds[p.id], good_months(seconds[p.id], prefs), strict=True), 1
        ):
            rows.append((p.id, month, p.basis, s, int(good)))
    where = f"project_id IN ({_ids(p.id for p in stale)})"
    replace_rows(conn, "project_seasons", COLUMNS, rows, where)
    return len(stale)


def _ids(ids: Iterable[int]) -> str:
    """Integer ids from the database, never user text: safe inside the statement."""
    return ", ".join(str(int(i)) for i in ids)
