"""One object's card in the Planner (planner.md, "Stanotte e l'anno"): what the sky round wrote
for it, read by its column. The dark and the Moon's track are `/tonight`'s."""

import datetime as dt
import sqlite3
from dataclasses import dataclass
from enum import StrEnum

from ..vocab.filters import MoonBand
from . import catalog_sky, planner_list, project_ahead, project_read
from .planner_list import Criteria, Direction, Entry, Shot, SkyState, direction_of

# Tonight's written point of one object: highest, transit, Moon distance, Moon too near per band.
_POINT = """
SELECT highest_alt, highest_at, highest_az, transit_at, transit_alt, transit_az, moon_deg,
       near_broad, near_oiii, near_narrow
FROM catalog_tonight WHERE key = ?
"""
_BANDS = tuple(MoonBand)  # the columns' order


@dataclass(frozen=True, slots=True)
class Where:
    """An instant of an object's night with its altitude, azimuth and compass direction."""

    at: str  # ISO with the site's offset
    altitude_deg: float
    azimuth_deg: float
    toward: Direction


@dataclass(frozen=True, slots=True)
class TrackPoint:
    """One point of an object's night track: instant, altitude, azimuth and the horizon under it."""

    at: str
    altitude_deg: float
    azimuth_deg: float
    horizon_deg: float | None  # the site's horizon under it; None: none drawn


@dataclass(frozen=True, slots=True)
class Month:
    """One month on an object's card: its visible seconds and whether it is a good month."""

    month: int
    visible_s: int
    good: bool


class Season(StrEnum):
    """Where the object's season stands: Mesi buoni's pill, Salva's toast and summary."""

    NO_SITE = "no_site"  # no home site, or none with a zone
    PENDING = "pending"  # the sky round has not written its year yet
    NEVER = "never"  # no good month
    GOOD = "good"
    WAITING = "waiting"  # out of its good months, back in `back_month`


def season_of(state: str, months: list[Month], back: int | None, until: int | None) -> Season:
    """The season from what `_months` wrote, as `project_ahead` groups a project (#141)."""
    if state == SkyState.NO_SITE:
        return Season.NO_SITE
    if len(months) != 12:  # [C Gregorian calendar]
        return Season.PENDING
    if not any(m.good for m in months):
        return Season.NEVER
    return Season.WAITING if back is not None and until is None else Season.GOOD


@dataclass(frozen=True, slots=True)
class Card:
    """One object's planner card for a night: visibility, highest point, transit, Moon,
    altitude track, months, season and best period."""

    state: SkyState
    night: str | None
    entry: Entry
    altitude_deg: int | None  # the written altitude read, the nearest to the one asked
    visible_min: int | None
    window: tuple[str, str] | None  # first and last instant visible in the dark
    highest: Where | None
    transit: Where | None
    moon_deg: int | None
    moon_near: list[MoonBand]  # nearer the Moon than the band's rule: only moonless dark
    track: list[TrackPoint]
    months: list[Month]
    window_until: int | None
    back_month: int | None
    season: Season
    best: tuple[int, int] | None  # `project_ahead.best_run`: 'Periodo migliore'
    shot: Shot | None
    projects: list[dict]  # `project_read.rows`' rows on this object
    found: list[dict]  # `project_read.found`: rigs with frames and no project


def _column(conn: sqlite3.Connection, part: str, key: str) -> tuple[catalog_sky.Part, int] | None:
    """A written sky part and the object's column in it; None if either is missing."""
    found = catalog_sky.read_part(conn, part)
    if found is None or key not in found.keys:
        return None
    return found, found.keys.index(key)


def _track(conn: sqlite3.Connection, key: str) -> list[TrackPoint]:
    """Tonight's path of the object: altitude, azimuth and horizon below, degrees, per instant."""
    alt, az = _column(conn, "track", key), _column(conn, "track_az", key)
    if alt is None or az is None:
        return []
    floor = _column(conn, "floor", key)
    (a, k), (z, _) = alt, az
    return [
        TrackPoint(
            at, float(a.data[i, k]) / 10, float(z.data[i, k]) / 10,
            None if floor is None else float(floor[0].data[i, floor[1]]) / 10,
        )
        for i, at in enumerate(a.grid["instants"])
    ]  # fmt: skip


def _window(conn: sqlite3.Connection, key: str, altitude: int | None) -> tuple[str, str] | None:
    """First and last instant tonight the object is above this written altitude; None: never."""
    found = _column(conn, "window", key)
    if found is None or altitude is None:
        return None
    part, k = found
    j = part.grid["altitudes"].index(altitude)
    first, last = int(part.data[0, j, k]), int(part.data[1, j, k])
    if first < 0:
        return None
    return part.grid["instants"][first], part.grid["instants"][last]


def _months(conn: sqlite3.Connection, key: str) -> tuple[list[Month], int | None, int | None]:
    """Visible seconds and good flag per month, then the season's window-until and back months."""
    year, good = _column(conn, "year", key), _column(conn, "good", key)
    if year is None or good is None:
        return [], None, None
    (y, k), (g, j) = year, good
    months = [Month(m + 1, int(y.data[m, k]), bool(g.data[m, j])) for m in range(12)]
    season = _column(conn, "season", key)
    if season is None:
        return months, None, None
    s, i = season
    return months, int(s.data[0, i]) or None, int(s.data[1, i]) or None


def _where(at: str | None, alt: float | None, az: float | None) -> Where | None:
    """A sky position at a time with its compass sector; None if any part is missing."""
    if at is None or alt is None or az is None:
        return None
    return Where(at, alt, az, direction_of(az))


def card(
    conn: sqlite3.Connection, key: str, *, altitude_deg: int, moon: str, night: dt.date
) -> Card | None:
    """None: no such object. Without a home site, or before the sky round, only the catalogue
    and the archive."""
    entry = planner_list.entries(conn).get(key)
    if entry is None:
        return None
    sky = planner_list.tonight_sky(conn, Criteria(altitude_deg, 0, moon=moon), night)
    ready = sky.state in (SkyState.READY, SkyState.STALE)
    point = conn.execute(_POINT, (key,)).fetchone() if ready else None
    altitude = (
        min(sky.altitudes, key=lambda a: (abs(a - altitude_deg), -a)) if sky.altitudes else None
    )
    months, until, back = _months(conn, key) if ready else ([], None, None)
    return Card(
        state=sky.state,
        night=sky.night,
        entry=entry,
        altitude_deg=altitude,
        visible_min=None if sky.minutes is None else sky.minutes.get(key),
        window=_window(conn, key, altitude) if ready else None,
        highest=None if point is None else _where(point[1], point[0], point[2]),
        transit=None if point is None else _where(point[3], point[4], point[5]),
        moon_deg=None if point is None else point[6],
        moon_near=[] if point is None else [b for b, n in zip(_BANDS, point[7:], strict=True) if n],
        track=_track(conn, key) if ready else [],
        months=months,
        window_until=until,
        back_month=back,
        season=season_of(sky.state, months, back, until),
        best=project_ahead.best_run([m.good for m in months]) if months else None,
        shot=planner_list.shots(conn).get(key),
        projects=[p for p in project_read.rows(conn) if p["catalog_slug"] == key],
        found=project_read.found(conn, key),
    )
