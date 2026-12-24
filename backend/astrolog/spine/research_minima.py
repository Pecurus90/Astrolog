"""The minima of eclipsing binaries a setup can shoot whole on one night, and their plan
(piano-della-notte.md, "Ricerca"): each at its predicted hour, the least followed stars first."""

import datetime as dt
import re
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

import numpy as np

from ..clock import midnight_of
from ..ephemeris import bodies, many, sun
from ..site_of import Site
from ..units import SECONDS_PER_HOUR
from ..vocab.filters import MoonBand, Passband
from . import night_compose, project_seasons, research_exposure, rig_wheel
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
    NOT_ASKED = "not_asked"  # the plugin wants other kinds tonight


@dataclass(frozen=True, slots=True)
class Eclipses:
    """A night's minima in the proposals' order, or why none was looked for."""

    found: tuple[Candidate, ...] = ()
    gap: Gap | None = None


# Every star of the list, as arrays by column.
_STARS = (
    "SELECT id, name, m0_hjd, m0_err_d, period_d, period_err_d, last_year, ra_deg, dec_deg,"
    " mag_max, mag_min, eclipse_d FROM eclipsing_binaries ORDER BY id"
)
# A photometric V by its name: the app's passbands have none.
_V = re.compile(r"\bV\b", re.IGNORECASE)
# Filters of a series, best first: V, clear, then the green and red of a colour set.
# [C AAVSO Guide 2022 p. 22: V, or clear when the timing is what matters; p. 109: G is TG]
_CLEAR = frozenset({Passband.L, Passband.OSC, Passband.OSC_UVIR, Passband.NO_FILTER})


def _rank(f: Filter) -> int | None:
    """A filter's place for a series of minima; None: not for photometry (narrow, blue)."""
    if _V.search(f.name):
        return 0
    order = (_CLEAR, {Passband.G}, {Passband.R})
    return next((k + 1 for k, bands in enumerate(order) if f.passband in bands), None)


def series_filter(
    conn: sqlite3.Connection, rig_id: int, rig_key: str, wheel: bool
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
    ranked = [(k, i, f) for i, f in enumerate(filters) if (k := _rank(f)) is not None]
    return min(ranked, default=(0, 0, None), key=lambda x: x[:2])[2]


@dataclass(frozen=True, slots=True)
class _Predicted:
    """Minima predicted inside a span, arrays side by side; `star` indexes the list."""

    star: np.ndarray
    cycle: np.ndarray
    at_jd: np.ndarray  # as seen from Earth, UTC
    half_d: np.ndarray  # half of what must be shot, the prediction's error in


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

    period, m0 = column("period_d"), column("m0_hjd")
    m0 = m0 + light_time_d(column("ra_deg"), column("dec_deg"), midnight)
    first = np.ceil((_jd(lo) - m0) / period).astype(int)
    last = np.floor((_jd(hi) - m0) / period).astype(int)
    many_of = np.maximum(0, last - first + 1)
    star = np.repeat(np.arange(len(rows)), many_of)
    cycle = first[star] + np.arange(len(star)) - (np.cumsum(many_of) - many_of)[star]
    sigma = np.hypot(column("m0_err_d")[star], cycle * column("period_err_d")[star])
    eclipse = column("eclipse_d")[star]  # NaN in contact: from one maximum to the next
    half = np.where(np.isnan(eclipse), np.maximum(BRANCH_D, period[star] / 4), eclipse / 2)
    return _Predicted(star, cycle, m0[star] + cycle * period[star], half + SIGMAS * sigma)


@dataclass(frozen=True, slots=True)
class _Night:
    """What every star of the night is tried against."""

    sky: NightSky
    site: Site
    rules: Rules
    dark: np.ndarray  # per instant: dark enough for a broad band
    edges: tuple[int, int]  # first and past-last slot of a block


def candidates(
    conn: sqlite3.Connection, sky: NightSky, site: Site, rig: tuple[int, str, bool], rules: Rules
) -> Eclipses:
    """The minima the setup (`rig`: id, key, whether it has a wheel) can shoot whole tonight,
    least followed star first, then the highest at its minimum."""
    rows = conn.execute(_STARS).fetchall()
    if not rows:
        return Eclipses(gap=Gap.NO_LIST)
    glass = series_filter(conn, *rig)
    if glass is None:
        return Eclipses(gap=Gap.NO_FILTER)
    edges = night_compose.bounds(sky, rules.timing)
    if edges is None or edges[0] >= edges[1]:
        return Eclipses()
    darkest = project_seasons.darkest(frozenset({MoonBand.BROAD}), rules.prefs)
    dark = np.array([sun.at_least(k, darkest) for k in sky.sky])
    night = _Night(sky, site, rules, dark, edges)
    seen = _seen(night, rows)
    reach = research_exposure.reach(conn, rig[0], glass.name)
    out = [c for x in seen if (c := _candidate(night, x, glass, reach)) is not None]
    return Eclipses(tuple(sorted(out, key=_order)))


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
    stars: list[int] = sorted(set(p.star[kept].tolist()))
    if not stars:
        return []
    place = (night.site.latitude, night.site.longitude)
    ra = np.array([rows[k]["ra_deg"] for k in stars])
    dec = np.array([rows[k]["dec_deg"] for k in stars])
    path = many.fixed_altaz_many(ra, dec, sky.instants, *place)
    transits = many.transits(sky.instants, path.ha)
    column = {k: j for j, k in enumerate(stars)}
    out = []
    for k in kept:
        j, at = column[int(p.star[k])], _instant(float(p.at_jd[k]))
        half = dt.timedelta(days=float(p.half_d[k]))
        if path.alt[sky.index(at), j] > night.rules.prefs.planner_alt_deg:
            row, cycle = rows[int(p.star[k])], int(p.cycle[k])
            out.append(_Seen(row, cycle, at, half, path.alt[:, j], path.az[:, j], transits[j]))
    return out


def _candidate(
    night: _Night, x: _Seen, glass: Filter, reach: research_exposure.Reach | None
) -> Candidate | None:
    """The minimum with its block and its row; None: it does not fit whole, or the setup cannot
    measure the star."""
    up, walled, roofed = open_sky(x.alt, x.az, night.site, night.rules.prefs)
    event = _event(night, x, up & night.dark, reach is not None)
    if event is None:
        return None
    series_s = (event.last - event.first).total_seconds()
    exposure = research_exposure.start_exposure(reach, x.row["mag_max"], x.row["mag_min"], series_s)
    if exposure is None:
        return None
    length = (event.end - event.start).total_seconds()  # one row: its share of the round is one
    line = Line(
        glass.key, glass.name or None, MoonBand.BROAD, float(exposure), 1,
        length, 0.0, length, shown(glass.passband), glass.passband,
    )  # fmt: skip
    row = x.row
    return Candidate(
        row["id"], x.cycle, 1, row["name"], row["ra_deg"], row["dec_deg"], (line,), (),
        up, walled, roofed, (up & night.dark)[:, None], x.transit, closes=False, alt=x.alt,
        event=event,
    )  # fmt: skip


def _event(night: _Night, x: _Seen, free: np.ndarray, computed: bool) -> Event | None:
    """Its block: what must be shot and its base, longer where sky and night allow, clear of the
    flip's zone unless the setup lets a series flip; None when it does not fit whole."""
    sky, (first, last) = night.sky, night.edges
    base = 0.0 if x.row["eclipse_d"] is None else BASE_LEAST_D
    least = max(x.half, dt.timedelta(days=BRANCH_D) - dt.timedelta(days=base))
    least += dt.timedelta(days=base)
    best = max(least, x.half + dt.timedelta(days=BASE_BEST_D if base else 0))
    start, end = sky.index(x.at - least), sky.index_from(x.at + least)
    free = free.copy()
    free[:first] = free[last:] = False
    zone = flip_zone(night.rules, x.transit)
    change = dt.timedelta(minutes=night.rules.timing.change_min)
    if zone is not None and zone[0] < x.at + x.half and zone[1] > x.at - x.half:
        return None
    if zone is not None and not night.rules.setup.research_flip:
        if zone[0] < x.at:  # the change too starts after it: `inizio` holds it
            free[: sky.index_from(zone[1] + change)] = False
        else:
            free[sky.index(zone[0]) :] = False
    if x.at - least < sky.at(start) or not free[start:end].all():
        return None
    while start > 0 and free[start - 1] and sky.at(start) > x.at - best:
        start -= 1
    while end < last and free[end] and sky.at(end) < x.at + best:
        end += 1
    a, z = sky.at(start), sky.at(end)
    flips = zone is not None and zone[0] < z and zone[1] > a - change
    return Event(
        x.at, x.at - x.half, x.at + x.half, a, z, flips, x.row["last_year"], computed,
        float(x.alt[sky.index(x.at)]),
    )  # fmt: skip


def flip_zone(rules: Rules, transit: dt.datetime | None) -> tuple[dt.datetime, dt.datetime] | None:
    """From the pause before the meridian to the latest flip after it (PN, "Meridian flip"); a
    number nobody wrote is zero: the meridian alone."""
    if transit is None:
        return None
    s = rules.setup
    return (
        transit - dt.timedelta(minutes=s.flip_pause_min or 0),
        transit + dt.timedelta(minutes=s.flip_max_min or 0),
    )


def fill(
    sky: NightSky, cands: Sequence[Candidate], kept: Sequence[Block], rules: Rules
) -> list[Block]:
    """'Completa' around `kept`, 'Rifai' from none: in the proposals' order whoever fits whole
    with a change on both sides; first those clear of the poor hours, then the others (rule 6)."""
    change = dt.timedelta(minutes=rules.timing.change_min)
    out = list(kept)
    poor = sky.weather.poor if sky.weather is not None else np.zeros(len(sky.instants), dtype=bool)
    for avoid in (poor, np.zeros_like(poor)):
        for c in cands:
            e = c.event
            assert e is not None  # `candidates` gives one to each
            clear = all(e.end + change <= b.start or b.end + change <= e.start for b in out)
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
    """The saved minima as tonight's prediction has them, and those dropped: no longer whole, or
    without room for the change after the one before. Never cut, never moved to another hour."""
    change = dt.timedelta(minutes=change_min)
    now = {(c.project_id, c.panel): block_of(c) for c in cands}
    kept: list[Block] = []
    dropped = []
    for b in saved:
        x = now.get(b.key)
        if x is None or (kept and x.start < kept[-1].end + change):
            dropped.append(b)
        else:
            kept.append(x)
    return kept, dropped
