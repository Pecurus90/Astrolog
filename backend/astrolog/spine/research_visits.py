"""The pulsating variables due tonight (ricerca.md): a few frames of a slow one, a whole cycle of a
fast one, the maximum of an RR Lyrae; again only once their cadence has passed."""

import datetime as dt
import math
import sqlite3
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace
from itertools import zip_longest

import numpy as np

from ..clock import instant, to_jd
from ..ephemeris import many
from ..site_of import Site
from ..vocab.variables import FAST, PEAKED, RED, cadence_days
from . import research_exposure, research_formula
from .night_compose import Rules
from .night_sky import STEP_MIN, Candidate, NightSky, Visit, open_sky
from .planner_create import Filter
from .research_events import (
    BASE_LEAST_D,
    BRANCH_D,
    PHOTOMETRIC,
    RED_STAR,
    Gap,
    Night,
    Rig,
    missing_filter,
    night_of,
    one_row,
    predicted,
    series_filter,
    stars,
)
from .research_exposure import START_S, Reach

KIND = "variabile"  # the blocks' kind, the plugin's word for it
# Frames of a visit: one gone wrong shows beside the others.
FRAMES = 3  # [T] the least that tells which one is wrong
# How far from its pace a star strays, in cycles, each cycle since the last maximum known: they
# add up as a random walk. [C Percy and Colivas 1999: so for 391 Miras; T how much]
STRAY_A_CYCLE = 0.03
# Magnitudes a maximum or a minimum may be off the VSX's cosine, each way.
UNSURE_MAG = 1.0  # [T] a Mira's maxima differ by about that much from one cycle to the next
# How far an RR Lyrae's maximum may be from its prediction, each way.
# [P 25/12: nine in ten of 41 stars, against the Milwaukee Astronomical Society's of 2027]
PEAK_OFF = dt.timedelta(hours=1.4)
# Its light rises for an hour at least before the maximum, and is seen to fall after it.
PEAK_BEFORE = PEAK_OFF + dt.timedelta(days=BRANCH_D)
# The same after it.
PEAK_AFTER = PEAK_OFF + dt.timedelta(days=BASE_LEAST_D)
# Stars never shot a plan takes by itself each night, after those the user already follows.
NEW_A_NIGHT = 5  # [T] four visits and a cycle: part of a night, not all of it
# The night of each star's last visit before this one: a visit made tonight keeps its block.
_LAST = (
    "SELECT name, MAX(night_date) FROM research_done WHERE kind = ? AND night_date < ?"
    " GROUP BY name"
)
# A star's type, by its name.
_TYPE = "SELECT type FROM periodic_stars WHERE kind = ? AND name = ?"
CELL = dt.timedelta(minutes=STEP_MIN)  # of the grid blocks stand on


def candidates(
    conn: sqlite3.Connection, sky: NightSky, site: Site, rig: Rig, rules: Rules
) -> tuple[tuple[Candidate, ...], Gap | None]:
    """The stars due: those already followed by how late their visit is, then the ones that change
    the most."""
    rows = stars(conn, KIND)
    if not rows:
        return (), Gap.NO_LIST
    glasses = {red: _glass(conn, rig, red) for red in (True, False)}
    if not any(glasses.values()):
        return (), missing_filter(conn, rig)
    night = night_of(sky, site, rules)
    if night is None:
        return (), None
    last = lasts(conn, sky.frame.day)
    due = [
        r
        for r in rows
        if glasses[r["type"] in RED] and _late(r, last.get(r["name"]), sky.frame.day) >= 1
    ]
    out = []
    for s in over(night, due):
        r, ok = due[s.index], s.ok
        mine = glasses[r["type"] in RED]
        assert mine is not None  # who has none is not due
        glass, reach = mine
        redder = research_formula.redder_mag(glass, r["type"])
        visit = _visit(r, last.get(r["name"]), sky, reach, rules, redder)
        if visit is not None and r["type"] in PEAKED:
            visit, ok = _around(visit, ok, r, sky, s.alt)
        if visit is None or int(np.count_nonzero(ok)) * CELL <= visit.length:
            continue
        line = one_row(glass, visit.exposure_s, visit.length, research_exposure.binning(reach))
        out.append(
            Candidate(
                r["id"], 0, 1, r["name"], r["ra_deg"], r["dec_deg"], (line,), (), s.up, s.walled,
                s.roofed, ok[:, None], s.transit, closes=False, alt=s.alt, kind=KIND, visit=visit,
                defocus=r["type"] in FAST and research_exposure.defocus(reach, r["mag_max"]),
            )
        )  # fmt: skip
    return _ordered(out), None


def _glass(conn: sqlite3.Connection, rig: Rig, red: bool) -> tuple[Filter, Reach] | None:
    """The setup's filter for a red star, or for the others, and how far it reaches through it."""
    glass = series_filter(conn, *rig[:3], order=RED_STAR if red else PHOTOMETRIC)
    return glass and (glass, research_formula.reach(conn, rig, glass))


def too_bright(conn: sqlite3.Connection, rig: Rig, r: sqlite3.Row, sky: NightSky) -> bool:
    """Whether the setup cannot shoot it without filling its pixel."""
    mine = _glass(conn, rig, r["type"] in RED)
    if mine is None:
        return False
    fast = r["type"] in FAST
    brightest = r["mag_max"] if fast else tonight(r, sky.frame.window_start)[0]
    redder = research_formula.redder_mag(mine[0], r["type"])
    return research_exposure.too_bright(mine[1], brightest - redder, soft=fast)


@dataclass(frozen=True, slots=True)
class Over:
    """A star's path over the night: when it is up, and when a block may have it."""

    index: int  # its place among those asked
    alt: np.ndarray
    up: np.ndarray
    walled: np.ndarray
    roofed: np.ndarray
    ok: np.ndarray  # up, dark, and inside the setup's night
    transit: dt.datetime | None


def over(night: Night, rows: Sequence[sqlite3.Row]) -> Iterator[Over]:
    """The path of every star that gets high enough in the night's dark."""
    if not rows:
        return
    sky, site, prefs = night.sky, night.site, night.rules.prefs
    dark = night.dark.copy()
    dark[: night.edges[0]] = dark[night.edges[1] :] = False
    ra, dec = (np.array([r[k] for r in rows]) for k in ("ra_deg", "dec_deg"))
    path = many.fixed_altaz_many(ra, dec, sky.instants, site.latitude, site.longitude)
    transits = many.transits(sky.instants, path.ha)
    for j in np.flatnonzero((path.alt[dark] > prefs.planner_alt_deg).any(axis=0)).tolist():
        up, walled, roofed = open_sky(path.alt[:, j], path.az[:, j], site, prefs)
        yield Over(j, path.alt[:, j], up, walled, roofed, up & dark, transits[j])


def _ordered(cands: list[Candidate]) -> tuple[Candidate, ...]:
    """Who the user follows, the latest first; then who was never shot, the most changing first: a
    red one, a Cepheid or an RV Tauri, a fast one, an RR Lyrae in turn."""
    followed: list[Candidate] = []
    turns: tuple[list[Candidate], ...] = ([], [], [], [])
    for c in sorted(cands, key=_order):
        assert c.visit is not None  # `candidates` gives one to each
        (turns[_turn(c.visit.type)] if c.visit.last is None else followed).append(c)
    new = (c for group in zip_longest(*turns) for c in group if c is not None)
    return (*followed, *new)


def _turn(type_: str) -> int:
    """A type's place when the kinds go in turn."""
    if type_ in PEAKED:
        return 3
    return 0 if type_ in RED else 2 if type_ in FAST else 1


def _order(c: Candidate) -> tuple[float, float, int]:
    """The latest, then the most changing."""
    v = c.visit
    assert v is not None  # `candidates` gives one to each
    return -v.late, v.magnitudes[0] - v.magnitudes[1], c.project_id


def _late(r: sqlite3.Row, last: str | None, day: str) -> float:
    """Cadences passed since the last visit: due from one on; a star never visited is due."""
    if last is None:
        return 1.0
    passed = dt.date.fromisoformat(day) - dt.date.fromisoformat(last)
    return passed.days / cadence_days(r["type"], r["period_d"])


def _visit(  # noqa: PLR0913
    r: sqlite3.Row, last: str | None, sky: NightSky, reach: Reach, rules: Rules, redder: float
) -> Visit | None:
    """What it asks tonight; None: too bright or too faint for the setup. `redder`: how much
    brighter than its V the filter sees it."""
    fast = r["type"] in FAST
    download = rules.setup.download_s or 0.0
    now = None if fast else tonight(r, sky.frame.window_start)
    exposure = _exposure(r, now, reach, download, redder)
    if exposure is None:
        return None
    shot = FRAMES * (exposure + download)
    if fast:
        shot = _series_s(r)
    length = CELL * math.ceil(shot / CELL.total_seconds())
    frames = _points(r) if fast else FRAMES
    most = min(length.total_seconds() / frames - download, research_exposure.LONGEST_S)
    cadence = cadence_days(r["type"], r["period_d"])
    return Visit(
        r["type"], r["period_d"], (r["mag_max"], r["mag_min"]), now and (now[0], now[2]),
        cadence, last,
        _late(r, last, sky.frame.day), exposure, float(int(most)), length,
        reach.measured,
    )  # fmt: skip


def guided(v: Visit, exposure_s: float) -> bool:
    """Whether the guide is worth starting: a series, or long frames, the user's own included."""
    return v.type in FAST or exposure_s > START_S


def _series_s(r: sqlite3.Row) -> float:
    """Seconds of a fast one's series: around its maximum, or a whole cycle, which has a maximum in
    it whatever hour it starts."""
    if r["type"] in PEAKED:
        return (PEAK_BEFORE + PEAK_AFTER).total_seconds()
    return r["period_d"] * dt.timedelta(days=1).total_seconds()


def _points(r: sqlite3.Row) -> int:
    """The frames a fast one's series has at least."""
    cycle_s = r["period_d"] * dt.timedelta(days=1).total_seconds()
    return research_exposure.points(_series_s(r), cycle_s)


def _around(
    v: Visit, ok: np.ndarray, r: sqlite3.Row, sky: NightSky, alt: np.ndarray
) -> tuple[Visit | None, np.ndarray]:
    """The series on the night's maximum it can hold whole, the highest one, and the only cells its
    block may take; None: no maximum fits."""
    midnight = sky.frame.window_start + dt.timedelta(hours=12)
    best, cells = None, v.length // CELL
    for jd in predicted([r], sky.at(0), sky.instants[-1], midnight).at_jd.tolist():
        peak = instant(jd)
        start = sky.index(peak - PEAK_BEFORE)
        if not ok[start : start + cells + 1].all():  # by day it never is: the grid's ends too
            continue
        high = float(alt[sky.index(peak)])
        if best is None or high > best[0]:
            best = high, peak, start
    if best is None:
        return None, ok
    only = np.zeros(len(ok), dtype=bool)
    only[best[2] : best[2] + cells + 1] = True
    return replace(v, peak=best[1]), only


def _exposure(
    r: sqlite3.Row, now: tuple[float, float, float] | None, reach: Reach, download_s: float,
    redder: float,
) -> float | None:  # fmt: skip
    """Seconds of a frame, for all the range a fast star runs through; a slow one must not fill the
    pixels at its brightest tonight, and is measured if it is where its cycle puts it."""
    brightest, faintest = r["mag_max"], r["mag_min"]
    if now is not None:
        exposure = research_exposure.few_exposure(reach, now[0] - redder, now[1])
    else:
        exposure = research_exposure.series_exposure(
            reach, brightest, faintest, _series_s(r), _points(r), download_s
        )
    return None if exposure is None else float(exposure)


def tonight(r: sqlite3.Row, at: dt.datetime) -> tuple[float, float, float]:
    """How bright it may be, where its cycle puts it, how faint: on a cosine between its brightest
    and faintest, less and less sure as the cycles since its last maximum go by."""
    jd = to_jd(at)
    cycles = (jd - r["t0_jd"]) / r["period_d"]
    away = abs(cycles - round(cycles))  # from the nearest maximum: half a cycle at most
    stray = STRAY_A_CYCLE * math.sqrt(abs(cycles))

    def magnitude(from_maximum: float) -> float:
        share = (1 - math.cos(2 * math.pi * min(0.5, max(0.0, from_maximum)))) / 2
        return r["mag_max"] + (r["mag_min"] - r["mag_max"]) * share

    return (
        max(r["mag_max"], magnitude(away - stray) - UNSURE_MAG),
        magnitude(away),
        min(r["mag_min"], magnitude(away + stray) + UNSURE_MAG),
    )


def automatic(cands: Sequence[Candidate]) -> tuple[Candidate, ...]:
    """Those a plan takes by itself: every star followed, and a few new ones."""
    mine = [(c, c.visit or c.campaign or c.supernova) for c in cands]
    followed = [c for c, asked in mine if asked and asked.last is not None]
    return (*followed, *[c for c, asked in mine if asked and asked.last is None][:NEW_A_NIGHT])


def back(conn: sqlite3.Connection, r: sqlite3.Row, day: str) -> str | None:
    """The night after `day` a star already visited asks for another; None: it asks now."""
    last = lasts(conn, day).get(r["name"])
    if last is None:
        return None
    again = dt.date.fromisoformat(last) + dt.timedelta(cadence_days(r["type"], r["period_d"]))
    return again.isoformat() if again > dt.date.fromisoformat(day) else None


def lasts(conn: sqlite3.Connection, day: str, kind: str = KIND) -> dict[str, str]:
    """The night of each star's last visit before `day`."""
    return {name: night for name, night in conn.execute(_LAST, (kind, day))}


def slow(conn: sqlite3.Connection, name: str) -> bool:
    """Whether a star of the list is a slow one: a few frames are its visit."""
    row = conn.execute(_TYPE, (KIND, name)).fetchone()
    return row is not None and row[0] not in FAST
