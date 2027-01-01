"""The minima of eclipsing binaries a setup can shoot whole on one night, and their plan
(piano-della-notte.md, "Ricerca"): each at its predicted hour, the least followed stars first."""

import datetime as dt
import re
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Final

import numpy as np

from ..clock import instant, to_jd
from ..ephemeris import bodies, many, sun
from ..site_of import Site
from ..units import SECONDS_PER_HOUR
from ..vocab.filters import MoonBand, Passband
from ..vocab.planets import PRIORITIES
from . import night_compose, project_seasons, research_exposure, research_formula, rig_wheel
from .night_block import flip_zone
from .night_compose import Block, Rules
from .night_sky import Candidate, Event, Line, NightSky, Planet, open_sky, shown
from .planner_create import Filter, rig_filters
from .research_exposure import Reach
from .research_formula import CBB_NAME as _CBB
from .research_formula import I_NAME as _I
from .research_formula import SLOAN_I_NAME as _SLOAN_I
from .research_formula import U_NAME as _U
from .research_formula import V_NAME as _V
from .research_formula import Rig

# A day in seconds.
_DAY_S = 24 * SECONDS_PER_HOUR  # [C ISO 8601: a day is 24 hours]
# A day in minutes.
_DAY_MIN = _DAY_S / 60  # [C ISO 8601: an hour is 60 minutes]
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
# The events' kinds, the plugin's words for them.
MINIMUM = "minimo"
# A planet before its star.
TRANSIT = "transito"
# Every kind at a fixed hour.
KINDS = (MINIMUM, TRANSIT)
# Priorities that pass before the minima.
URGENT = ("alert", "high")  # [C ExoClock, Priorities: late, or poorly known]
# Millimetres of an inch.
INCH_MM = 25.4  # [C the international inch]


class Gap(StrEnum):
    """Why a setup has no event of a kind tonight, before looking at the sky."""

    NO_LIST = "no_list"  # never downloaded
    NO_FILTER = "no_filter"  # no filter that lets a broad band through
    WAITING = "waiting"  # the same, but a place of the wheel waits for the user's answer
    NOT_ASKED = "not_asked"  # the plugin wants other kinds tonight
    NO_KEY = "no_key"  # the campaigns: the user has not given the service's key


class Miss(StrEnum):
    """Why one star is not among the night's minima."""

    NO_MINIMUM = "no_minimum"  # none between two noons
    DAY = "day"  # not all of it inside the setup's dark night
    LOW = "low"  # under the minimum altitude, or behind the site's edges
    BASE = "base"  # the minimum fits, half an hour out of eclipse beside it does not
    FLIP = "flip"  # the meridian flip's zone falls in it
    BRIGHT = "bright"  # it fills its pixel before the shortest frame ends
    SHORT = "short"  # too few frames fit its event
    FAINT = "faint"  # its faintest drowns in the longest frame
    APERTURE = "aperture"  # the planet takes a larger telescope


# Why no night will do: another setup is needed, or the event never holds its frames.
NEVER = (Miss.APERTURE, Miss.BRIGHT, Miss.FAINT, Miss.SHORT)


@dataclass(frozen=True, slots=True)
class Eclipses:
    """A night's events of a kind in the proposals' order, or why none was looked for."""

    found: tuple[Candidate, ...] = ()
    gap: Gap | None = None


# Every star of the list, as arrays by column.
_STARS = (
    "SELECT id, kind, name, t0_jd, t0_err_d, period_d, period_err_d, ra_deg, dec_deg, mag_max,"
    " mag_min, duration_d, type, last_year, priority, recent, oc_min, aperture_in"
    " FROM periodic_stars WHERE kind = ? ORDER BY id"
)
# The telescope of a setup, millimetres.
_APERTURE = (
    "SELECT i.aperture_mm FROM rigs r JOIN instruments i ON i.id = r.optics_id WHERE r.id = ?"
)
# The last night each star's series was shot whole, on any setup (`research_done`).
_DONE = "SELECT name, MAX(night_date) FROM research_done WHERE kind = ? GROUP BY name"
# A filter's group in an order of preference: passbands, or the name of a photometric one.
Order = tuple[frozenset[Passband] | re.Pattern[str], ...]
# Passbands that let all the light through.
_CLEAR = frozenset({Passband.L, Passband.OSC, Passband.OSC_UVIR, Passband.NO_FILTER})
# The green of a colour set.
_GREEN = frozenset({Passband.G})
# Its red.
_RED = frozenset({Passband.R})
# A series of a star's light, best first: V, clear, then the green and red of a colour set.
# [C AAVSO Guide 2022 p. 22: V, or clear when the timing is what matters; p. 109: G is TG]
PHOTOMETRIC: Order = (_V, _CLEAR, _GREEN, _RED)
# Where light alone counts.
CLEAR_FIRST: Order = (_CLEAR, _V, _GREEN, _RED)
# What a colour camera's own pixels are filtered by.
_COLOUR_CAMERA = frozenset({Passband.OSC, Passband.OSC_UVIR})
# A red star: never without a filter, its colour spoils the measure; a colour camera has its green.
# [C AAVSO Guide 2022 8.3; 3.4: V, then B, I, R]
RED_STAR: Order = (
    _V, _GREEN, _COLOUR_CAMERA, frozenset({Passband.B}), _I, _RED,
)  # fmt: skip
# A transit: its timing is the better the redder; green and blue are not for it.
# [C ExoClock I 4.1: R or I Cousins, else luminance or clear; Conti 4.5: r', i', CBB]
RED_FIRST: Order = (_RED, _I, _SLOAN_I, _CBB, _CLEAR)
# A transit is shot with its star over this all along.
TRANSIT_ALT_DEG: Final = 20.0  # [C ExoClock I 3.1.2: at least 20 degrees above the horizon]

# The filters an AAVSO campaign asks for, with what stands for each: a colour set's green, blue and
# red are observed as TG, TB and TR.
BANDS: dict[str, Order] = {  # [C AAVSO Guide 2022 p. 109: tri-colour filters]
    "V": (_V, _GREEN),
    "B": (frozenset({Passband.B}),),
    "R": (_RED,),
    "I": (_I,),
    "U": (_U,),
}

# The order of each kind.
_ORDERS = {MINIMUM: PHOTOMETRIC, TRANSIT: RED_FIRST}


def _rank(f: Filter, order: Order) -> int | None:
    """A filter's place in an order; None: not in it."""
    named = next((p for p in (_V, _U, _I, _SLOAN_I, _CBB) if p.search(f.name)), None)
    if named in order:
        return order.index(named)
    if named in (_V, _U, _I, _SLOAN_I):  # blue blocking lets nearly all the light through
        return None
    groups = ((k, g) for k, g in enumerate(order) if isinstance(g, frozenset))
    return next((k for k, g in groups if f.passband in g), None)


def series_filter(
    conn: sqlite3.Connection, rig_id: int, rig_key: str, wheel: bool, order: Order = PHOTOMETRIC
) -> Filter | None:
    """The setup's first filter of `order`: with N.I.N.A.'s wheel known, only one in it, or the
    plugin refuses the whole night. Without a wheel nothing has to be named."""
    mine = rig_filters(conn, rig_id)
    assert mine is not None  # the caller's setup exists
    names = rig_wheel.names(conn, rig_key, mine.mono is False, None) if wheel else None
    matrix = rig_wheel.matrix(conn, rig_key) if wheel and mine.mono is False else None
    if names is None and not mine.filters and matrix is None:
        bare = Filter("", Passband.NO_FILTER)  # maybe a colour camera: only a mono one is refused
        return bare if order is not RED_STAR or mine.mono is not True else None
    filters = [f for f in mine.filters if names is None or f.key in names]
    if matrix is not None:  # shot through L or an empty place, even before its first frame
        filters.append(Filter(matrix, Passband.OSC))
    ranked = [
        (k, f)
        for f in filters
        if (k := _rank(f, order)) is not None
        and not (order[k] is _COLOUR_CAMERA and mine.mono)  # there it lets all the light through
    ]
    return min(ranked, key=lambda x: x[0])[1] if ranked else None  # the first of equals


def missing_filter(conn: sqlite3.Connection, rig: Rig) -> Gap:
    """Why the setup has no filter for a series: none, or one may wait for the user's answer."""
    return Gap.WAITING if rig[2] and rig_wheel.to_confirm(conn, rig[1]) else Gap.NO_FILTER


def one_row(glass: Filter, exposure_s: float, length: dt.timedelta, binning: int) -> Line:
    """A Ricerca block's only row: the same frame through one filter to its end."""
    length_s = length.total_seconds()
    return Line(
        glass.key, glass.name or None, MoonBand.BROAD, exposure_s, binning, length_s, 0.0, length_s,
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


def light_time_d(ra_deg: np.ndarray, dec_deg: np.ndarray, to_au: np.ndarray) -> np.ndarray:
    """Days to add for the Earth's instant to one of the body `to_au` (x, y, z) away: a star behind
    it is seen later, one opposite sooner."""
    x, y, z = to_au
    a, d = np.radians(ra_deg), np.radians(dec_deg)
    return AU_LIGHT_D * (np.cos(d) * (np.cos(a) * x + np.sin(a) * y) + np.sin(d) * z)


def _seen_from_earth(rows: Sequence[sqlite3.Row], at: dt.datetime) -> np.ndarray:
    """Days to add to each star's own ephemeris for the UTC seen from the Earth: a minimum is
    dated at the Sun, a transit at the barycentre and in TDB."""
    ra, dec = (np.array([r[k] for r in rows]) for k in ("ra_deg", "dec_deg"))
    if rows[0]["kind"] == MINIMUM:
        sun_au = np.asarray(bodies.astrometric("sun", [at]).position.au)[:, 0]
        return light_time_d(ra, dec, sun_au)
    light = light_time_d(ra, dec, bodies.barycentre_au([at])[:, 0])
    return light - bodies.tdb_ahead_s(at) / _DAY_S


def predicted(
    rows: Sequence[sqlite3.Row], lo: dt.datetime, hi: dt.datetime, midnight: dt.datetime
) -> _Predicted:
    """Every event whose middle falls in [lo, hi]; the stars are all of one kind."""

    def column(name: str) -> np.ndarray:
        return np.array([r[name] for r in rows], dtype=float)

    period, m0 = column("period_d"), column("t0_jd")
    m0 = m0 + _seen_from_earth(rows, midnight)
    first = np.ceil((to_jd(lo) - m0) / period).astype(int)
    last = np.floor((to_jd(hi) - m0) / period).astype(int)
    many_of = np.maximum(0, last - first + 1)
    star = np.repeat(np.arange(len(rows)), many_of)
    cycle = first[star] + np.arange(len(star)) - (np.cumsum(many_of) - many_of)[star]
    sigma = np.hypot(column("t0_err_d")[star], cycle * column("period_err_d")[star])
    eclipse = column("duration_d")[star]  # NaN in contact: from one maximum to the next
    half = np.where(np.isnan(eclipse), np.maximum(BRANCH_D, period[star] / 4), eclipse / 2)
    # late by the last observations: both hours are shot, the published one and theirs
    late = np.nan_to_num(np.abs(column("oc_min")))[star] / _DAY_MIN
    at = m0[star] + cycle * period[star]
    return _Predicted(star, cycle, at, half + late + SIGMAS * sigma, sigma)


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
        (instant(float(at)), dt.timedelta(days=float(half)))
        for at, half in zip(p.at_jd, p.half_d, strict=True)
    ]


@dataclass(frozen=True, slots=True)
class Night:
    """What every star of the night is tried against."""

    sky: NightSky
    site: Site
    rules: Rules
    dark: np.ndarray  # per instant: dark enough for a broad band
    edges: tuple[int, int]  # first and past-last slot of a block


def stars(conn: sqlite3.Connection, kind: str) -> list[sqlite3.Row]:
    """Every star of a kind; empty: never downloaded."""
    return conn.execute(_STARS, (kind,)).fetchall()


def aperture_in(conn: sqlite3.Connection, rig_id: int) -> float | None:
    """The setup's telescope in inches; None: not written in Attrezzatura."""
    row = conn.execute(_APERTURE, (rig_id,)).fetchone()
    return row[0] / INCH_MM if row and row[0] else None


def _enough(row: sqlite3.Row, inches: float | None) -> bool:
    """Whether the telescope can measure it; one of unknown size is given the benefit."""
    return row["aperture_in"] is None or inches is None or inches >= row["aperture_in"]


def done(conn: sqlite3.Connection, kind: str) -> dict[str, str]:
    """Star, or object of another kind -> the last night it was shot whole, on any setup."""
    return dict(tuple(r) for r in conn.execute(_DONE, (kind,)))


def candidates(  # noqa: PLR0913
    conn: sqlite3.Connection,
    sky: NightSky,
    site: Site,
    rig: Rig,
    rules: Rules,
    kind: str,
    rows: Sequence[sqlite3.Row] | None = None,
) -> Eclipses:
    """The events of a kind the setup can shoot whole tonight, in the proposals' order; those
    already shot are marked. `rows`: only these stars."""
    rows = stars(conn, kind) if rows is None else rows
    if not rows:
        return Eclipses(gap=Gap.NO_LIST)
    glass = series_filter(conn, *rig[:3], order=_ORDERS[kind])
    if glass is None:
        return Eclipses(gap=missing_filter(conn, rig))
    night = night_of(sky, site, rules)
    if night is None:
        return Eclipses()
    reach = research_formula.reach(conn, rig, glass)
    shot, inches = done(conn, kind), aperture_in(conn, rig[0])
    out = []
    for x in _seen(night, [r for r in rows if _enough(r, inches)]):
        c = _candidate(night, x, glass, reach)
        if isinstance(c, Candidate) and c.event is not None:
            planet = c.event.planet and replace(c.event.planet, known=inches is not None)
            event = replace(c.event, done=shot.get(c.name), planet=planet)
            out.append(replace(c, event=event))
    return Eclipses(tuple(sorted(out, key=order)))


def _middle(sky: NightSky) -> dt.datetime:
    """Halfway between the night's two noons, where the light time is taken."""
    return sky.frame.window_start + dt.timedelta(hours=12)


def night_of(sky: NightSky, site: Site, rules: Rules) -> Night | None:
    """What a star is tried against; None: no room for a block tonight."""
    edges = night_compose.bounds(sky, rules.timing)
    if edges is None or edges[0] >= edges[1]:
        return None
    darkest = project_seasons.darkest(None, rules.prefs)
    dark = np.array([sun.at_least(k, darkest) for k in sky.sky])
    return Night(sky, site, rules, dark, edges)


def why_not(  # noqa: PLR0913
    conn: sqlite3.Connection, sky: NightSky, site: Site, rig: Rig, rules: Rules, row: sqlite3.Row
) -> tuple[Miss, dt.datetime | None]:
    """Why a star `candidates` left out is not there tonight, and its minimum of the night."""
    midnight = _middle(sky)
    if not _enough(row, aperture_in(conn, rig[0])):
        return Miss.APERTURE, None
    p = predicted([row], sky.instants[0], sky.instants[-1], midnight)
    if not len(p.at_jd):
        return Miss.NO_MINIMUM, None
    k = int(np.argmin(np.abs(p.at_jd - to_jd(midnight))))
    nearest, half = instant(float(p.at_jd[k])), dt.timedelta(days=float(p.half_d[k]))
    night = night_of(sky, site, rules)
    if night is None:
        return Miss.DAY, nearest
    glass = series_filter(conn, *rig[:3], order=_ORDERS[row["kind"]])
    seen = _seen(night, [row])
    if glass is None or not seen:
        first, last = (sky.at(i) for i in night.edges)
        whole = first <= nearest - half and nearest + half <= last
        return Miss.LOW if whole else Miss.DAY, nearest
    x = seen[0]
    miss = _candidate(night, x, glass, research_formula.reach(conn, rig, glass))
    assert isinstance(miss, Miss)  # `candidates` would have it
    return miss, x.at


def order(c: Candidate) -> tuple[str, int, float, int, float, int]:
    """Transits already shot last; then the urgent ones, the minima from the least followed star,
    the other transits, those whose telescope is not known; then the highest at its event."""
    e = c.event
    assert e is not None  # `_candidate` gave it
    p = e.planet
    if p is None:
        return "", 1, e.last_year or 0, 0, -e.alt_deg, c.project_id
    if not p.known:  # nobody can say it is in reach: who asks less first
        return e.done or "", 3, p.aperture_in, p.recent, -e.alt_deg, c.project_id
    group = 0 if p.priority in URGENT else 2
    return e.done or "", group, PRIORITIES.index(p.priority), p.recent, -e.alt_deg, c.project_id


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


def _seen(night: Night, rows: Sequence[sqlite3.Row]) -> list[_Seen]:
    """The night's events with what must be shot inside it and above the minimum altitude at
    both ends: a coarse sieve, thousands of stars down to the ones worth a path."""
    if not rows:
        return []
    sky, (first, last) = night.sky, night.edges
    midnight = _middle(sky)
    p = predicted(rows, sky.at(first), sky.at(last), midnight)
    lo, hi = to_jd(sky.at(first)), to_jd(sky.at(last))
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
        j, at = column[int(p.star[k])], instant(float(p.at_jd[k]))
        half, error = (dt.timedelta(days=float(d[k])) for d in (p.half_d, p.error_d))
        if path.alt[sky.index(at), j] > night.rules.prefs.planner_alt_deg:
            row, cycle = rows[int(p.star[k])], int(p.cycle[k])
            out.append(
                _Seen(row, cycle, at, half, error, path.alt[:, j], path.az[:, j], transits[j])
            )
    return out


def _candidate(night: Night, x: _Seen, glass: Filter, reach: Reach) -> Candidate | Miss:
    """The minimum with its block and its row, or why it does not fit whole or the setup cannot
    measure the star."""
    up, walled, roofed = open_sky(x.alt, x.az, night.site, night.rules.prefs)
    high = up & (x.alt >= TRANSIT_ALT_DEG) if x.row["kind"] == TRANSIT else up
    event = _event(night, x, high, reach.measured)
    if isinstance(event, Miss):
        return event
    series_s = series_seconds(event, x.row["kind"])
    bright, soft = x.row["mag_max"], not event.flip  # a flip focuses again
    exposure = research_exposure.start_exposure(reach, bright, x.row["mag_min"], series_s, soft)
    if exposure is None:
        if research_exposure.too_bright(reach, bright, soft):
            return Miss.BRIGHT
        return Miss.SHORT if research_exposure.too_short(series_s) else Miss.FAINT
    bins = research_exposure.binning(reach)
    line = one_row(glass, float(exposure), event.end - event.start, bins)
    row = x.row
    return Candidate(
        row["id"], x.cycle, 1, row["name"], row["ra_deg"], row["dec_deg"], (line,), (),
        up, walled, roofed, (up & night.dark)[:, None], x.transit, closes=False, alt=x.alt,
        event=event, kind=row["kind"], defocus=soft and research_exposure.defocus(reach, bright),
    )  # fmt: skip


def series_seconds(e: Event, kind: str) -> float:
    """The seconds an event's exposure is cut from; a transit's give two minutes at most."""
    most = research_exposure.TRANSIT_S * research_exposure.FRAMES_LEAST
    shot = (e.last - e.first).total_seconds()
    return min(shot, most) if kind == TRANSIT else shot


def _event(night: Night, x: _Seen, up: np.ndarray, computed: bool) -> Event | Miss:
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
    change = dt.timedelta(seconds=night.rules.timing.change_s)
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
        x.at, x.at - x.half, x.at + x.half, a, z, flips, computed,
        float(x.alt[sky.index(x.at)]), x.error, (x.row["mag_max"], x.row["mag_min"]),
        x.row["last_year"], _planet(x.row),
    )  # fmt: skip


def _planet(row: sqlite3.Row) -> Planet | None:
    """What ExoClock says of a transit; None for a minimum."""
    if row["kind"] != TRANSIT:
        return None
    return Planet(row["priority"], row["recent"], row["oc_min"], row["aperture_in"])


def _short(night: Night, x: _Seen, up: np.ndarray) -> Miss:
    """What cuts a minimum that does not fit whole: the day, the horizon, or its base alone."""
    a, z = night.sky.index(x.at - x.half), night.sky.index_from(x.at + x.half)
    if not night.dark[a:z].all():  # inside the night's edges already: `_seen`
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
            clear = clash(c, out, rules.timing.change_s) is None
            if clear and not avoid[sky.index(e.start) : sky.index_from(e.end)].any():
                out.append(block_of(c))
    return sorted(out, key=lambda b: b.start)


def block_of(c: Candidate) -> Block:
    """The block of a minimum, at its own hour."""
    e = c.event
    assert e is not None  # `candidates` gives one to each
    return Block(
        f"{c.kind}.{c.project_id}.{c.panel}", c.kind, c.project_id, c.panel, e.start, e.end
    )


def live(
    cands: Sequence[Candidate], saved: Sequence[Block], change_s: float
) -> tuple[list[Block], list[Block]]:
    """The saved minima as tonight's prediction has them, never cut nor moved; and those dropped: no
    longer whole, or without room for the change after the one before."""
    change = dt.timedelta(seconds=change_s)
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


def clash(c: Candidate, blocks: Sequence[Block], change_s: float) -> tuple[Block, bool] | None:
    """The first block of the plan that keeps this minimum out, and whether they overlap or only
    the change between them lacks; None: there is room."""
    e = c.event
    assert e is not None  # `candidates` gives one to each
    change = dt.timedelta(seconds=change_s)
    for b in blocks:
        if e.end + change > b.start and b.end + change > e.start:
            return b, e.end > b.start and b.end > e.start
    return None
