"""The catalogue's sky at home, written by the sky round for every Criteri choice and the 12
months, so the Planner only reads (planner.md, "Trova", "Stanotte e l'anno")."""

import datetime as dt
import json
import sqlite3
import zlib
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from .. import units
from ..clock import midnight_of, night_window
from ..db import config
from ..ephemeris import GRID_STEP_MIN, TRACK_STEP_MIN, many, moon, sun
from ..ephemeris.grid import night_grid
from ..site_of import Site, home_site
from ..vocab.bodies import ADDED_SLUG
from ..vocab.filters import MoonBand
from . import project_ahead, project_seasons

# Raised when a number here is computed another way: every part is rewritten.
VERSION = 4  # [T]
# Step between the Criteri's minimum altitudes, degrees.
# [P docs/domini/planner.md, "Trova": altitude from 0 to 80 in steps of 5]
STEP_DEG = 5
# Highest minimum altitude the Criteri offer, degrees.
TOP_DEG = 80  # [P docs/domini/planner.md, "Trova"]
# How many direction sectors the sky is cut into, from north.
# [P docs/domini/planner.md, "Trova": eight sectors of 45 degrees from north]
SECTORS = 8
# Width of one direction sector, degrees.
SECTOR_DEG = 360 / SECTORS  # [P docs/domini/planner.md, "Trova"]
# the Criteri's "does not count": no Moon rule, then each `MoonBand`
NO_MOON = "none"
BANDS = (NO_MOON, *[b.value for b in MoonBand])  # Moon choices a part is computed for.
TRACK_EVERY = TRACK_STEP_MIN // GRID_STEP_MIN  # Grid steps between two points of an altitude track.

# Every catalogue entry and added object: key, RA and Dec in degrees, by key.
_OBJECTS = """
SELECT slug AS key, ra_deg, dec_deg FROM catalog_entries
UNION ALL SELECT :added || key, ra_deg, dec_deg FROM added_objects
ORDER BY key
"""
# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

_VERSION = "SELECT version FROM catalog_version"  # The bundled catalogue's version.
# Count of added objects and the latest `added_at` among them.
_ADDED = "SELECT COUNT(*), MAX(added_at) FROM added_objects"
# One stored part of the catalogue sky, by name.
_READ = (
    "SELECT basis, night, keys_json, grid_json, dtype, shape_json, data FROM catalog_sky"
    " WHERE part = ?"
)
# Writes one compressed part, replacing the old one.
_WRITE = (
    "INSERT OR REPLACE INTO catalog_sky"
    " (part, basis, night, keys_json, grid_json, dtype, shape_json, data)"
    " VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
)
# What a written part was computed from.
_BASIS = "SELECT basis FROM catalog_sky WHERE part = ?"
# Deletes one stored part of the catalogue sky, by part name.
_DROP_PART = "DELETE FROM catalog_sky WHERE part = ?"
# Deletes every stored part of the catalogue sky.
_DROP_SKY = "DELETE FROM catalog_sky"
# Drops tonight's per-object points.
_DROP_TONIGHT = "DELETE FROM catalog_tonight"
# One object's points tonight: highest, culmination, Moon distance, each band's rule.
_TONIGHT = "INSERT INTO catalog_tonight VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"


@dataclass(frozen=True, slots=True)
class Objects:
    """Catalogue entries and added objects: keys with RA and Dec arrays in degrees."""

    keys: list[str]
    ra: np.ndarray
    dec: np.ndarray


@dataclass(frozen=True, slots=True)
class Part:
    """A matrix of one night or of the year, objects on the last axis."""

    basis: str
    night: str | None
    keys: list[str]
    grid: dict[str, list]
    data: np.ndarray


def objects(conn: sqlite3.Connection) -> Objects:
    """Catalogue entries and added objects: keys with RA and Dec arrays, degrees."""
    rows = conn.execute(_OBJECTS, {"added": ADDED_SLUG}).fetchall()
    return Objects(
        [r[0] for r in rows],
        np.array([r[1] for r in rows], dtype=float),
        np.array([r[2] for r in rows], dtype=float),
    )


def altitudes_of(prefs: config.Preferences) -> list[int]:
    """The Criteri's steps and the Impostazioni's own altitude, which may sit between two."""
    return sorted({*range(0, TOP_DEG + 1, STEP_DEG), prefs.planner_alt_deg})


def _catalogue(conn: sqlite3.Connection) -> list[object]:
    """Catalogue version, count and latest time of added objects: what makes a part stale."""
    version = conn.execute(_VERSION).fetchone()
    added = conn.execute(_ADDED).fetchone()
    return [version[0] if version else None, *added]


def tonight_basis(conn: sqlite3.Connection, site: Site, night: str, p: config.Preferences) -> str:
    """JSON of what tonight's parts depend on: night, site, settings, catalogue."""
    moon_keys = [config.moon_avoidance(p, b) for b in MoonBand]
    return json.dumps([
        VERSION, night, site.place(), p.planner_alt_deg, p.planner_twilight, moon_keys,
        p.moon_above_deg, _catalogue(conn),
    ])  # fmt: skip


def _year_basis(
    conn: sqlite3.Connection, site: Site, year: int, p: config.Preferences, nautical: frozenset[str]
) -> str:
    """JSON of what the year's parts depend on: year, site, settings, catalogue, the objects
    counted in the nautical twilight."""
    return json.dumps([
        VERSION, year, site.place(), p.planner_alt_deg, p.planner_month_min,
        p.planner_season_pct, _catalogue(conn), sorted(nautical),
    ])  # fmt: skip


def _floor(site: Site, az: np.ndarray) -> np.ndarray | None:
    """The site's horizon altitude at each azimuth, degrees; None without a horizon."""
    return None if site.horizon is None else many.horizon_many(site.horizon, az)


def _between(site: Site, sky: many.Sky, floor: np.ndarray | None) -> np.ndarray | None:
    """Degrees inside the site's two edges, negative behind one; None without edges."""
    low = None if floor is None else sky.alt - floor
    if site.ceiling is None:
        return low
    high = many.horizon_many(site.ceiling, sky.az) - sky.alt
    return high if low is None else np.minimum(low, high)


def _margin(alt: np.ndarray, between: np.ndarray | None, minimum: float) -> np.ndarray:
    """Above the minimum and inside the site's edges in that direction (planner.md)."""
    low = alt - minimum
    return low if between is None else np.minimum(low, between)


def _sector_margin(az: np.ndarray, sector: int) -> np.ndarray:
    """Degrees inside the sector, negative outside: zero on its edges, like an altitude's."""
    off = (az - sector * SECTOR_DEG + 180) % 360 - 180
    return SECTOR_DEG / 2 - np.abs(off)


@dataclass(frozen=True, slots=True)
class _Night:
    """One night's sky for the catalogue: instants, positions, floor, twilight bands, Moon.
    Also the Moon's distance to each object and the site's zone."""

    instants: list[dt.datetime]
    sky: many.Sky
    floor: np.ndarray | None
    between: np.ndarray | None  # degrees inside the site's edges
    bands: list[sun.SkyBand]
    moon: moon.MoonNight
    age: float
    apart: np.ndarray  # Moon to each object at midnight
    zone: dt.tzinfo | None  # the site's, for the instants written


def _cropped(
    instants: list[dt.datetime], widest: Sequence[tuple[dt.datetime, dt.datetime]]
) -> list[dt.datetime]:
    """Only the samples around the Sun under the horizon: day hours never count (a culmination
    by day is none, as on the Dashboard), and cost half. From a quarter hour, as the track."""
    if not widest:
        return instants[:2]
    before = [i for i, t in enumerate(instants) if t <= widest[0][0]]
    lo = before[-1] if before else 0
    after = [i for i, t in enumerate(instants) if t >= widest[-1][1]]
    return instants[lo - lo % TRACK_EVERY : (after[0] if after else len(instants) - 1) + 1]


def _night(site: Site, night: str, objs: Objects) -> _Night:
    """One night at the site: objects' altitude and azimuth with the Sun down, Sun, Moon."""
    start, hours = night_window(night, site.timezone)
    bands = sun.night_bands(start, site.latitude, site.longitude, hours=hours)
    instants = _cropped(
        night_grid(start, hours=hours, step_min=GRID_STEP_MIN),
        sun.sky_spans(bands, sun.Sky.CIVIL),
    )
    sky = many.fixed_altaz_many(objs.ra, objs.dec, instants, site.latitude, site.longitude)
    where = (site.latitude, site.longitude)
    midnight = midnight_of(night, site.timezone) or start
    floor = _floor(site, sky.az)
    return _Night(
        instants,
        sky,
        floor,
        _between(site, sky, floor),
        bands,
        moon.night_track(start, site.latitude, site.longitude, hours=hours),
        moon.ages_days([midnight])[0],
        moon.separations_many_deg(midnight, objs.ra, objs.dec, where),
        start.tzinfo,
    )


def _kind(band: str, p: config.Preferences) -> sun.Sky:
    """The darkest sky a Moon band requires, per the settings."""
    return project_seasons.darkest(None if band == NO_MOON else frozenset({MoonBand(band)}), p)


def _skies(n: _Night, kind: sun.Sky, p: config.Preferences) -> tuple[list, list]:
    """The allowed sky, whole and with the Moon under the rule's floor (ADR 0034)."""
    whole = sun.sky_spans(n.bands, kind)
    return whole, moon.dark_spans(n.moon, whole, config.moon_rule(p).floor_deg).moonless


def _near(n: _Night, band: str, p: config.Preferences) -> np.ndarray:
    """Nearer the Moon than the band's Lorentzian at midnight: only the moonless dark counts."""
    if band == NO_MOON:
        return np.zeros(n.apart.shape, dtype=bool)
    d, w = config.moon_avoidance(p, band)
    return n.apart < moon.avoidance_deg(d, w, n.age)


def _minutes(n: _Night, skies: Sequence[Sequence], alts: list[int]) -> np.ndarray:
    """Skies by directions (all, then the eight sectors) by altitudes by objects. Each margin
    is made once and counted on every sky."""
    out = np.empty((len(skies), SECTORS + 1, len(alts), n.sky.alt.shape[1]))
    for i in range(SECTORS + 1):
        cap = n.between
        if i:
            sector = _sector_margin(n.sky.az, i - 1)
            cap = sector if n.between is None else np.minimum(n.between, sector)
        for j, minimum in enumerate(alts):
            margin = n.sky.alt - minimum
            if cap is not None:
                margin = np.minimum(margin, cap)
            for k, sky in enumerate(skies):
                out[k, i, j] = many.visible_s_many(n.instants, margin, sky)
    return units.whole_minutes(out)


def _hours(n: _Night, p: config.Preferences, alts: list[int]) -> np.ndarray:
    """Bands by directions by altitudes by objects, visible minutes."""
    kinds = sorted({_kind(b, p) for b in BANDS})
    skies = [s for kind in kinds for s in _skies(n, kind, p)]  # whole, moonless per kind
    counted = _minutes(n, skies, alts)
    out = []
    for band in BANDS:
        at = 2 * kinds.index(_kind(band, p))
        whole, moonless = counted[at], counted[at + 1]
        out.append(np.where(_near(n, band, p), moonless, whole))
    return np.stack(out).astype(np.int16)


def _pack(data: np.ndarray) -> bytes:
    """A matrix's raw bytes, zlib-compressed."""
    return zlib.compress(np.ascontiguousarray(data).tobytes())


def read_part(conn: sqlite3.Connection, part: str) -> Part | None:
    """A written part, matrix unpacked; None if not written."""
    row = conn.execute(_READ, (part,)).fetchone()
    if row is None:
        return None
    data = np.frombuffer(zlib.decompress(row[6]), dtype=row[4]).reshape(json.loads(row[5]))
    return Part(row[0], row[1], json.loads(row[2]), json.loads(row[3]), data)


def _write_part(conn: sqlite3.Connection, part: str, value: Part) -> None:
    """Stores a part, matrix compressed with its dtype and shape."""
    conn.execute(
        _WRITE,
        (
            part, value.basis, value.night, json.dumps(value.keys), json.dumps(value.grid),
            value.data.dtype.str, json.dumps(list(value.data.shape)), _pack(value.data),
        ),
    )  # fmt: skip


def _basis_of(conn: sqlite3.Connection, part: str) -> str | None:
    """The basis a written part was computed from; None if not written."""
    row = conn.execute(_BASIS, (part,)).fetchone()
    return row[0] if row else None


def _tonight(conn: sqlite3.Connection, site: Site, night: str, p: config.Preferences) -> bool:
    """Tonight's parts (hours, tracks, horizon, windows, points) if stale; whether it wrote."""
    basis = tonight_basis(conn, site, night, p)
    if _basis_of(conn, "hours") == basis:
        return False
    objs = objects(conn)
    n = _night(site, night, objs)
    alts = altitudes_of(p)
    times = [t.astimezone(n.zone).isoformat() for t in n.instants[::TRACK_EVERY]]
    tracks = {"track": n.sky.alt, "track_az": n.sky.az, "floor": n.floor}
    for part, values in tracks.items():
        if values is None:  # no horizon drawn: none under the track
            conn.execute(_DROP_PART, (part,))
            continue
        tenths = np.round(values[::TRACK_EVERY] * 10).astype(np.int16)
        _write_part(conn, part, Part(basis, night, objs.keys, {"instants": times}, tenths))
    every = [t.astimezone(n.zone).isoformat() for t in n.instants]
    grid = {"altitudes": alts, "instants": every}
    _write_part(conn, "window", Part(basis, night, objs.keys, grid, _windows(n, alts)))
    _write_points(conn, n, objs, p)
    # last: its basis says the whole night is written, a round cut short is done again
    grid = {"bands": list(BANDS), "sectors": SECTORS + 1, "altitudes": alts}
    _write_part(conn, "hours", Part(basis, night, objs.keys, grid, _hours(n, p, alts)))
    return True


def _windows(n: _Night, alts: list[int]) -> np.ndarray:
    """Stretches above the minimum and inside the edges in the dark, the Moon not counted: by first
    and last sample by altitudes by objects; -1 past the last (tavola Planner v84:1027)."""
    dark = _in_dark(n)
    found = [_stretches((_margin(n.sky.alt, n.between, m) >= 0) & dark[:, None]) for m in alts]
    out = np.full((max(len(f) for f in found), 2, len(alts), n.sky.alt.shape[1]), -1, np.int16)
    for j, stretches in enumerate(found):
        out[: len(stretches), :, j] = stretches
    return out


def _in_dark(n: _Night) -> np.ndarray:
    """Per sample: inside the astronomical dark."""
    dark = sun.sky_spans(n.bands, sun.Sky.DARK)
    return np.array([any(a <= t <= b for a, b in dark) for t in n.instants])


def _stretches(ok: np.ndarray) -> np.ndarray:
    """Runs of true samples per object: runs by first and last by objects, -1 past the last run;
    at least one row."""
    edge = np.zeros((1, ok.shape[1]), dtype=bool)
    before, after = np.vstack([edge, ok[:-1]]), np.vstack([ok[1:], edge])
    starts, ends = ok & ~before, ok & ~after
    nth_start, nth_end = np.cumsum(starts, axis=0), np.cumsum(ends, axis=0)
    out = np.full((max(1, int(nth_start[-1].max(initial=0))), 2, ok.shape[1]), -1)
    for r in range(len(out)):
        for side, marks, nth in ((0, starts, nth_start), (1, ends, nth_end)):
            hit = marks & (nth == r + 1)
            out[r, side] = np.where(hit.any(axis=0), np.argmax(hit, axis=0), -1)
    return out


def _nearest(n: _Night, at: dt.datetime) -> int:
    """The sample closest to `at` on the even grid: enough to say a direction."""
    i = round((at - n.instants[0]).total_seconds() / (GRID_STEP_MIN * 60))
    return min(max(i, 0), len(n.instants) - 1)


def _highest(n: _Night) -> list[many.Top | None]:
    """Per object the highest in the dark as `target_night`; behind an edge of the site, the
    highest dark sample inside them, when there is one."""
    tops = many.highest_many(n.instants, n.sky.alt, sun.sky_spans(n.bands, sun.Sky.DARK))
    if n.between is None:
        return tops
    inside = np.where((n.between >= 0) & _in_dark(n)[:, None], n.sky.alt, -np.inf)
    best = np.argmax(inside, axis=0)
    for k, top in enumerate(tops):
        i = int(best[k])
        if top is not None and n.between[_nearest(n, top[0]), k] < 0 and inside[i, k] > -np.inf:
            tops[k] = (n.instants[i], float(n.sky.alt[i, k]))
    return tops


def _write_points(
    conn: sqlite3.Connection, n: _Night, objs: Objects, p: config.Preferences
) -> None:
    """Per object: highest in the dark inside the site's edges, the culmination with the Sun under
    the horizon as the Dashboard (planner.md), the Moon at midnight and each band's rule on it."""
    tops = _highest(n)
    sun_down = sun.sky_spans(n.bands, sun.Sky.CIVIL)
    near = [_near(n, b.value, p) for b in MoonBand]
    tz = n.zone
    rows = []
    for k, (top, transit) in enumerate(zip(tops, many.transits(n.instants, n.sky.ha), strict=True)):
        if transit is not None and not any(a <= transit <= b for a, b in sun_down):
            transit = None
        i, t = (None, None) if top is None else (_nearest(n, top[0]), top)
        m = None if transit is None else _nearest(n, transit)
        rows.append((
            objs.keys[k],
            None if t is None else round(t[1], 1),
            None if t is None else t[0].astimezone(tz).isoformat(),
            None if i is None else round(float(n.sky.az[i, k]), 1),
            None if transit is None else transit.astimezone(tz).isoformat(),
            None if m is None else round(float(n.sky.alt[m, k]), 1),
            # on the meridian: due south or due north, whatever the sample's few degrees off
            None if m is None else 180.0 if np.cos(np.radians(n.sky.az[m, k])) < 0 else 0.0,
            round(float(n.apart[k])),
            *(int(bool(band[k])) for band in near),
        ))  # fmt: skip
    conn.execute(_DROP_TONIGHT)
    conn.executemany(_TONIGHT, rows)


def _year(conn: sqlite3.Connection, site: Site, year: int, p: config.Preferences) -> bool:
    """The 15th of each month, the Moon not counted: as projects' months, astronomical dark, or
    the nautical twilight for an object whose projects all count it (#141)."""
    nautical = project_seasons.nautical_objects(conn, p)
    basis = _year_basis(conn, site, year, p, nautical)
    if _basis_of(conn, "year") == basis:
        return False
    objs = objects(conn)
    twilit = [k for k, key in enumerate(objs.keys) if key in nautical]
    months = np.empty((12, len(objs.keys)))
    for m in range(12):
        day = dt.date(year, m + 1, project_seasons.MID_MONTH).isoformat()
        start, hours = night_window(day, site.timezone)
        bands = sun.night_bands(start, site.latitude, site.longitude, hours=hours)
        dark = sun.sky_spans(bands, sun.Sky.DARK)
        widest = sun.sky_spans(bands, sun.Sky.NAUTICAL) if twilit else dark
        instants = _cropped(night_grid(start, hours=hours, step_min=GRID_STEP_MIN), widest)
        sky = many.fixed_altaz_many(objs.ra, objs.dec, instants, site.latitude, site.longitude)
        between = _between(site, sky, _floor(site, sky.az))
        margin = _margin(sky.alt, between, p.planner_alt_deg)
        months[m] = many.visible_s_many(instants, margin, dark)
        if twilit:
            months[m, twilit] = many.visible_s_many(instants, margin[:, twilit], widest)
    seconds = months.astype(np.int32)
    good = np.array(
        [project_seasons.good_months(seconds[:, k].tolist(), p) for k in range(len(objs.keys))]
    )
    grid = {"months": list(range(1, 13))}
    _write_part(conn, "good", Part(basis, None, objs.keys, grid, good.T.astype(np.int8)))
    # last, as tonight's hours: its basis says the year is written
    _write_part(conn, "year", Part(basis, None, objs.keys, grid, seconds))
    return True


def follow(conn: sqlite3.Connection, night: dt.date) -> bool:
    """Only what is stale; whether anything was written. Without a home site or its zone, no
    sky is known and none is kept."""
    site = home_site(conn)
    if site is None or not site.timezone:
        gone = conn.execute(_DROP_SKY).rowcount
        gone += conn.execute(_DROP_TONIGHT).rowcount
        return gone > 0
    prefs = config.read(conn)
    wrote = _tonight(conn, site, night.isoformat(), prefs)
    wrote = _year(conn, site, night.year, prefs) or wrote
    return _season(conn, night.month) or wrote


def _season(conn: sqlite3.Connection, month: int) -> bool:
    """The night's month in each object's year, as a project's: last good month of the season it
    is in, and the first of the next one out of it (`project_ahead`); 0 for none."""
    good = read_part(conn, "good")
    if good is None:
        return False
    basis = json.dumps([good.basis, month])
    if _basis_of(conn, "season") == basis:
        return False
    out = np.zeros((2, len(good.keys)), dtype=np.int8)
    for k in range(len(good.keys)):
        months = good.data[:, k].astype(bool).tolist()
        out[0, k] = project_ahead.window_until(months, month) or 0
        out[1, k] = project_ahead.back_month(months, month) or 0
    _write_part(conn, "season", Part(basis, None, good.keys, {"rows": ["until", "back"]}, out))
    return True
