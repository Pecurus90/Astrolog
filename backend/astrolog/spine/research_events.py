"""The minima of eclipsing binaries a setup can shoot whole on one night, and their plan
(piano-della-notte.md, "Ricerca"): each at its predicted hour, the least followed stars first."""

import datetime as dt
import re
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass, replace
from enum import StrEnum

import numpy as np

from ..clock import midnight_of
from ..ephemeris import bodies, many, sun
from ..site_of import Site
from ..units import SECONDS_PER_HOUR
from ..vocab.filters import MoonBand, Passband
from . import night_compose, project_seasons, research_exposure, rig_wheel
from .night_block import flip_zone
from .night_compose import Block, Rules
from .night_sky import Candidate, Event, Line, NightSky, open_sky, shown
from .planner_create import Filter, rig_filters

# A day in seconds.
_DAY_S = 24 * SECONDS_PER_HOUR  # [C ISO 8601: a day is 24 hours]
# The Julian day the Unix clock starts from.
_UNIX_JD = 2440587.5  # [C Julian day of 1970-01-01T00:00 UTC]
# Days light takes over one astronomical unit.
AU_LIGHT_D = 499.004784 / _DAY_S  # [C IAU 2012: au over c, 499.004784 s]
# Each branch of the light curve takes at least this.
BRANCH_D = 1 / 24  # [D piano-della-notte.md, Ricerca: an hour per branch at least]
# Out of eclipse before and after, at least.
BASE_LEAST_D = 30 / 1440  # [C Conti, A Guide to TTV Target Observing 3.4: 30 minutes at least]
# The same, where night, sky and flip allow it.
BASE_BEST_D = 60 / 1440  # [C ExoClock I 4.1: one hour before and after]
# How much of the prediction's error the block holds, each side.
SIGMAS = 2  # [C two standard deviations hold 95 % of the errors]
KIND = "minimo"  # the block's kind, the plugin's word for it


class Gap(StrEnum):
    """Why a setup has no minima tonight, before looking at the sky."""

    NO_LIST = "no_list"  # never downloaded
    NO_FILTER = "no_filter"  # no filter that lets a broad band through
    WAITING = "waiting"  # the same, but a place of the wheel waits for the user's answer
    NOT_ASKED = "not_asked"  # the plugin wants other kinds tonight


class Miss(StrEnum):
    """Why one star is not among the night's minima."""

    NO_MINIMUM = "no_minimum"  # none between two noons
    DAY = "day"  # not all of it inside the setup's dark night
    LOW = "low"  # under the minimum altitude, or behind the site's edges
    BASE = "base"  # the minimum fits, half an hour out of eclipse beside it does not
    FLIP = "flip"  # the meridian flip's zone falls in it
    EXPOSURE = "exposure"  # too bright or too faint for the setup


@dataclass(frozen=True, slots=True)
class Eclipses:
    """A night's minima in the proposals' order, or why none was looked for."""

    found: tuple[Candidate, ...] = ()
    gap: Gap | None = None


# Every star of the list, as arrays by column.
_STARS = (
    "SELECT id, name, t0_jd, t0_err_d, period_d, period_err_d, last_year, ra_deg, dec_deg,"
    " mag_max, mag_min, duration_d FROM periodic_stars WHERE kind = 'minimo' ORDER BY id"
)
# The last night each star's series was shot whole, on any setup (`research_done`).
_DONE = "SELECT name, MAX(night_date) FROM research_done WHERE kind = ? GROUP BY name"
# A photometric V by its name: the app's passbands have none.
_V = re.compile(r"\bV\b", re.IGNORECASE)
# Filters of a series, best first: V, clear, then the green and red of a colour set.
# [C AAVSO Guide 2022 p. 22: V, or clear when the timing is what matters; p. 109: G is TG]
_CLEAR = frozenset({Passband.L, Passband.OSC, Passband.OSC_UVIR, Passband.NO_FILTER})


def _rank(f: Filter, clear_first: bool) -> int | None:
    """A filter's place for a series, V or the clear ones first; None: narrow or blue."""
    if _V.search(f.name):
        return 2 if clear_first else 0
    order = (_CLEAR, {Passband.G}, {Passband.R})
    return next((k + 1 for k, bands in enumerate(order) if f.passband in bands), None)


def series_filter(
    conn: sqlite3.Connection, rig_id: int, rig_key: str, wheel: bool, clear_first: bool = False
) -> Filter | None:
    """The setup's filter for a series: with N.I.N.A.'s wheel known, only one in it, or the
    plugin refuses the whole night. Without a wheel nothing has to be named."""
    mine = rig_filters(conn, rig_id)
    assert mine is not None  # the caller's setup exists
    names = rig_wheel.names(conn, rig_key, mine.mono is False, None) if wheel else None
    matrix = rig_wheel.matrix(conn, rig_key) if wheel and mine.mono is False else None
    if names is None and not mine.filters and matrix is None:
        return Filter("", Passband.NO_FILTER)
    filters = [f for f in mine.filters if names is None or f.key in names]
    if matrix is not None:  # shot through L or an empty place, even before its first frame
        filters.append(Filter(matrix, Passband.OSC))
    ranked = [(k, i, f) for i, f in enumerate(filters) if (k := _rank(f, clear_first)) is not None]
    return min(ranked, default=(0, 0, None), key=lambda x: x[:2])[2]


def one_row(glass: Filter, exposure_s: float, length: dt.timedelta) -> Line:
    """A Ricerca block's only row: the same frame through one filter, unbinned, to its end."""
    length_s = length.total_seconds()
    return Line(
        glass.key, glass.name or None, MoonBand.BROAD, exposure_s, 1, length_s, 0.0, length_s,
        shown(glass.passband), glass.passband,
    )  # fmt: skip


@dataclass(frozen=True, slots=True)
class _Predicted:
    """Minima predicted inside a span, arrays side by side; `star` indexes the list."""

    star: np.ndarray
    cycle: np.ndarray
    at_jd: np.ndarray  # as seen from Earth, UTC
    half_d: np.ndarray  # half of what must be shot, the prediction's error in
    error_d: np.ndarray  # one standard deviation of the prediction


def _jd(t: dt.datetime) -> float:
    """An instant as a Julian day, UTC."""
    return t.timestamp() / _DAY_S + _UNIX_JD


def _instant(jd: float) -> dt.datetime:
    """A Julian day as an instant, UTC."""
    return dt.datetime.fromtimestamp((jd - _UNIX_JD) * _DAY_S, tz=dt.UTC)


def light_time_d(ra_deg: np.ndarray, dec_deg: np.ndarray, at: dt.datetime) -> np.ndarray:
    """Days to add to a heliocentric instant for the Earth's: a star behind the Sun is seen
    later, one opposite sooner."""
    x, y, z = np.asarray(bodies.astrometric("sun", [at]).position.au)[:, 0]  # Earth to Sun, au
    a, d = np.radians(ra_deg), np.radians(dec_deg)
    return AU_LIGHT_D * (np.cos(d) * (np.cos(a) * x + np.sin(a) * y) + np.sin(d) * z)


def predicted(
    rows: Sequence[sqlite3.Row], lo: dt.datetime, hi: dt.datetime, midnight: dt.datetime
) -> _Predicted:
    """Every primary minimum whose middle falls in [lo, hi]."""

    def column(name: str) -> np.ndarray:
        return np.array([r[name] for r in rows], dtype=float)

    period, m0 = column("period_d"), column("t0_jd")
    m0 = m0 + light_time_d(column("ra_deg"), column("dec_deg"), midnight)
    first = np.ceil((_jd(lo) - m0) / period).astype(int)
    last = np.floor((_jd(hi) - m0) / period).astype(int)
    many_of = np.maximum(0, last - first + 1)
    star = np.repeat(np.arange(len(rows)), many_of)
    cycle = first[star] + np.arange(len(star)) - (np.cumsum(many_of) - many_of)[star]
    sigma = np.hypot(column("t0_err_d")[star], cycle * column("period_err_d")[star])
    eclipse = column("duration_d")[star]  # NaN in contact: from one maximum to the next
    half = np.where(np.isnan(eclipse), np.maximum(BRANCH_D, period[star] / 4), eclipse / 2)
    return _Predicted(star, cycle, m0[star] + cycle * period[star], half + SIGMAS * sigma, sigma)


def least_half(star: sqlite3.Row, half: dt.timedelta) -> dt.timedelta:
    """Half of the shortest block around a minimum: what must be shot and its base, never under
    an hour a branch; in contact there is no base."""
    base = dt.timedelta(days=0.0 if star["duration_d"] is None else BASE_LEAST_D)
    return max(half + base, dt.timedelta(days=BRANCH_D))


def eclipses_between(
    star: sqlite3.Row, lo: dt.datetime, hi: dt.datetime
) -> list[tuple[dt.datetime, dt.timedelta]]:
    """One star's minima whose middle falls in [lo, hi], each with half of what must be shot, the
    prediction's error in and the base out."""
    p = predicted([star], lo, hi, lo)
    return [
        (_instant(float(at)), dt.timedelta(days=float(half)))
        for at, half in zip(p.at_jd, p.half_d, strict=True)
    ]


@dataclass(frozen=True, slots=True)
class _Night:
    """What every star of the night is tried against."""

    sky: NightSky
    site: Site
    rules: Rules
    dark: np.ndarray  # per instant: dark enough for a broad band
    edges: tuple[int, int]  # first and past-last slot of a block


# A setup asked for its minima: id, key, whether it has a wheel.
Rig = tuple[int, str, bool]


def stars(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Every star of the list; empty: never downloaded."""
    return conn.execute(_STARS).fetchall()


def done(conn: sqlite3.Connection, kind: str = KIND) -> dict[str, str]:
    """Star, or object of another kind -> the last night it was shot whole, on any setup."""
    return dict(tuple(r) for r in conn.execute(_DONE, (kind,)))


def candidates(  # noqa: PLR0913
    conn: sqlite3.Connection,
    sky: NightSky,
    site: Site,
    rig: Rig,
    rules: Rules,
    rows: Sequence[sqlite3.Row] | None = None,
) -> Eclipses:
    """The minima the setup can shoot whole tonight, least followed star first, then the highest
    at its minimum; those already shot are marked. `rows`: only these stars."""
    rows = stars(conn) if rows is None else rows
    if not rows:
        return Eclipses(gap=Gap.NO_LIST)
    glass = series_filter(conn, *rig)
    if glass is None:
        waits = rig[2] and rig_wheel.to_confirm(conn, rig[1])
        return Eclipses(gap=Gap.WAITING if waits else Gap.NO_FILTER)
    night = night_of(sky, site, rules)
    if night is None:
        return Eclipses()
    reach = research_exposure.reach(conn, rig[0], glass.name)
    shot = done(conn)
    out = []
    for x in _seen(night, rows):
        c = _candidate(night, x, glass, reach)
        if isinstance(c, Candidate) and c.event is not None:
            out.append(replace(c, event=replace(c.event, done=shot.get(c.name))))
    return Eclipses(tuple(sorted(out, key=_order)))


def night_of(sky: NightSky, site: Site, rules: Rules) -> _Night | None:
    """What a star is tried against; None: no room for a block tonight."""
    edges = night_compose.bounds(sky, rules.timing)
    if edges is None or edges[0] >= edges[1]:
        return None
    darkest = project_seasons.darkest(frozenset({MoonBand.BROAD}), rules.prefs)
    dark = np.array([sun.at_least(k, darkest) for k in sky.sky])
    return _Night(sky, site, rules, dark, edges)


def why_not(  # noqa: PLR0913
    conn: sqlite3.Connection, sky: NightSky, site: Site, rig: Rig, rules: Rules, row: sqlite3.Row
) -> tuple[Miss, dt.datetime | None]:
    """Why a star `candidates` left out is not there tonight, and its minimum of the night."""
    f = sky.frame
    midnight = midnight_of(f.day, site.timezone) or f.window_start
    p = predicted([row], sky.instants[0], sky.instants[-1], midnight)
    if not len(p.at_jd):
        return Miss.NO_MINIMUM, None
    k = int(np.argmin(np.abs(p.at_jd - _jd(midnight))))
    nearest, half = _instant(float(p.at_jd[k])), dt.timedelta(days=float(p.half_d[k]))
    night = night_of(sky, site, rules)
    if night is None:
        return Miss.DAY, nearest
    glass = series_filter(conn, *rig)
    seen = _seen(night, [row])
    if glass is None or not seen:
        first, last = (sky.at(i) for i in night.edges)
        whole = first <= nearest - half and nearest + half <= last
        return Miss.LOW if whole else Miss.DAY, nearest
    x = seen[0]
    miss = _candidate(night, x, glass, research_exposure.reach(conn, rig[0], glass.name))
    assert isinstance(miss, Miss)  # `candidates` would have it
    return miss, x.at


def _order(c: Candidate) -> tuple[int, float, int]:
    """Least followed first; the same year, the highest at its minimum."""
    e = c.event
    assert e is not None  # `_candidate` gave it
    return e.last_year, -e.alt_deg, c.project_id


@dataclass(frozen=True, slots=True)
class _Seen:
    """A minimum of a star high enough when it happens, and its path over the whole grid."""

    row: sqlite3.Row
    cycle: int
    at: dt.datetime
    half: dt.timedelta
    error: dt.timedelta
    alt: np.ndarray
    az: np.ndarray
    transit: dt.datetime | None


def _seen(night: _Night, rows: Sequence[sqlite3.Row]) -> list[_Seen]:
    """The night's minima with what must be shot inside it and above the minimum altitude at
    both ends: a coarse sieve, thousands of stars down to the ones worth a path."""
    sky, (first, last) = night.sky, night.edges
    f = sky.frame
    midnight = midnight_of(f.day, night.site.timezone) or f.window_start
    p = predicted(rows, sky.at(first), sky.at(last), midnight)
    lo, hi = _jd(sky.at(first)), _jd(sky.at(last))
    inside = (p.at_jd - p.half_d >= lo) & (p.at_jd + p.half_d <= hi)
    kept = np.flatnonzero(inside)
    found: list[int] = sorted(set(p.star[kept].tolist()))
    if not found:
        return []
    place = (night.site.latitude, night.site.longitude)
    ra = np.array([rows[k]["ra_deg"] for k in found])
    dec = np.array([rows[k]["dec_deg"] for k in found])
    path = many.fixed_altaz_many(ra, dec, sky.instants, *place)
    transits = many.transits(sky.instants, path.ha)
    column = {k: j for j, k in enumerate(found)}
    out = []
    for k in kept:
        j, at = column[int(p.star[k])], _instant(float(p.at_jd[k]))
        half, error = (dt.timedelta(days=float(d[k])) for d in (p.half_d, p.error_d))
        if path.alt[sky.index(at), j] > night.rules.prefs.planner_alt_deg:
            row, cycle = rows[int(p.star[k])], int(p.cycle[k])
            out.append(
                _Seen(row, cycle, at, half, error, path.alt[:, j], path.az[:, j], transits[j])
            )
    return out


def _candidate(
    night: _Night, x: _Seen, glass: Filter, reach: research_exposure.Reach | None
) -> Candidate | Miss:
    """The minimum with its block and its row, or why it does not fit whole or the setup cannot
    measure the star."""
    up, walled, roofed = open_sky(x.alt, x.az, night.site, night.rules.prefs)
    event = _event(night, x, up, reach is not None)
    if isinstance(event, Miss):
        return event
    series_s = (event.last - event.first).total_seconds()
    exposure = research_exposure.start_exposure(reach, x.row["mag_max"], x.row["mag_min"], series_s)
    if exposure is None:
        return Miss.EXPOSURE
    line = one_row(glass, float(exposure), event.end - event.start)
    row = x.row
    return Candidate(
        row["id"], x.cycle, 1, row["name"], row["ra_deg"], row["dec_deg"], (line,), (),
        up, walled, roofed, (up & night.dark)[:, None], x.transit, closes=False, alt=x.alt,
        event=event, kind=KIND,
    )  # fmt: skip


def _event(night: _Night, x: _Seen, up: np.ndarray, computed: bool) -> Event | Miss:
    """Its block: what must be shot and its base, longer where sky and night allow, clear of the
    flip's zone unless the setup lets a series flip; or why it does not fit whole."""
    sky, (first, last) = night.sky, night.edges
    least = least_half(x.row, x.half)
    base = 0.0 if x.row["duration_d"] is None else BASE_BEST_D
    best = max(least, x.half + dt.timedelta(days=base))
    start, end = sky.index(x.at - least), sky.index_from(x.at + least)
    free = up & night.dark
    free[:first] = free[last:] = False
    zone = flip_zone(night.rules.setup, x.transit)
    change = dt.timedelta(minutes=night.rules.timing.change_min)
    if zone is not None and zone[0] < x.at + x.half and zone[1] > x.at - x.half:
        return Miss.FLIP
    if zone is not None and not night.rules.setup.research_flip:
        if zone[0] < x.at:  # the change too starts after it: `inizio` holds it
            free[: sky.index_from(zone[1] + change)] = False
        else:
            free[sky.index(zone[0]) :] = False
    if x.at - least < sky.at(start) or not free[start:end].all():
        return _short(night, x, up)
    while start > 0 and free[start - 1] and sky.at(start) > x.at - best:
        start -= 1
    while end < last and free[end] and sky.at(end) < x.at + best:
        end += 1
    a, z = sky.at(start), sky.at(end)
    flips = zone is not None and zone[0] < z and zone[1] > a - change
    return Event(
        x.at, x.at - x.half, x.at + x.half, a, z, flips, x.row["last_year"], computed,
        float(x.alt[sky.index(x.at)]), x.error, (x.row["mag_max"], x.row["mag_min"]),
    )  # fmt: skip


def _short(night: _Night, x: _Seen, up: np.ndarray) -> Miss:
    """What cuts a minimum that does not fit whole: the day, the horizon, or its base alone."""
    a, z = night.sky.index(x.at - x.half), night.sky.index_from(x.at + x.half)
    if a < night.edges[0] or z > night.edges[1] or not night.dark[a:z].all():
        return Miss.DAY
    return Miss.BASE if up[a:z].all() else Miss.LOW


def fill(
    sky: NightSky, cands: Sequence[Candidate], kept: Sequence[Block], rules: Rules
) -> list[Block]:
    """'Completa' around `kept`, 'Rifai' from none: in the proposals' order whoever fits whole
    with a change on both sides; first those clear of the poor hours, then the others (rule 6)."""
    out = list(kept)
    for avoid in sky.passes:
        for c in cands:
            e = c.event
            assert e is not None  # `candidates` gives one to each
            clear = clash(c, out, rules.timing.change_min) is None
            if clear and not avoid[sky.index(e.start) : sky.index_from(e.end)].any():
                out.append(block_of(c))
    return sorted(out, key=lambda b: b.start)


def block_of(c: Candidate) -> Block:
    """The block of a minimum, at its own hour."""
    e = c.event
    assert e is not None  # `candidates` gives one to each
    return Block(f"{KIND}.{c.project_id}.{c.panel}", KIND, c.project_id, c.panel, e.start, e.end)


def live(
    cands: Sequence[Candidate], saved: Sequence[Block], change_min: float
) -> tuple[list[Block], list[Block]]:
    """The saved minima as tonight's prediction has them, never cut nor moved; and those dropped: no
    longer whole, or without room for the change after the one before."""
    change = dt.timedelta(minutes=change_min)
    kept: list[Block] = []
    dropped = []
    for b in saved:
        c = next((c for c in cands if _same(c, b)), None)
        mine = {"exposure_s": b.exposure_s, "by_hand": b.by_hand}
        x = None if c is None else replace(block_of(c), **mine)
        if x is None or (kept and x.start < kept[-1].end + change):
            dropped.append(b)
        else:
            kept.append(x)
    return kept, dropped


def _same(c: Candidate, b: Block) -> bool:
    """The candidate is the saved block's star, at a minimum inside the block; not by its cycle,
    which a new list counts from another minimum."""
    if (c.kind, c.project_id) != (b.kind, b.project_id) or c.event is None:
        return False
    return b.start <= c.event.at <= b.end


def clash(c: Candidate, blocks: Sequence[Block], change_min: float) -> tuple[Block, bool] | None:
    """The first block of the plan that keeps this minimum out, and whether they overlap or only
    the change between them lacks; None: there is room."""
    e = c.event
    assert e is not None  # `candidates` gives one to each
    change = dt.timedelta(minutes=change_min)
    for b in blocks:
        if e.end + change > b.start and b.end + change > e.start:
            return b, e.end > b.start and b.end > e.start
    return None
