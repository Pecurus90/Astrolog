"""A few rounds of frames in every filter a star is wanted in (ricerca.md): the block the AAVSO's
campaigns and the supernovae share, and when one already shot asks for another."""

import datetime as dt
import math
import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

import numpy as np

from . import research_exposure, research_formula
from .night_compose import Rules
from .night_sky import Candidate
from .planner_create import Filter
from .research_events import BANDS, Rig, one_row, series_filter
from .research_exposure import Reach
from .research_visits import CELL, FRAMES, Over

# The filters a series is shot in, the best first.
SERIES_BANDS = ("V", "B", "I", "R", "U")  # [C AAVSO Guide 2022 3.4: V, then B, I, R]


@dataclass(frozen=True, slots=True)
class Glasses:
    """The setup's filter for each band, and how far the setup reaches through it."""

    by_band: Mapping[str, Filter]
    reaches: Mapping[str, Reach]


@dataclass(frozen=True, slots=True)
class Star:
    """How bright a star may be tonight, in V: the first must not fill its pixel, the second must
    be measured; its type says how red it is."""

    brightest: float
    faintest: float
    type: str = ""


@dataclass(frozen=True, slots=True)
class Rounds:
    """One star's block: its bands in turn, the same exposure in each."""

    bands: tuple[str, ...]
    exposure_s: float
    most_s: float  # the longest by hand: over it its frames do not fit the block
    length: dt.timedelta
    computed: bool  # its exposure comes from the setup's own frames
    long: bool = False  # one series in one filter, not a few frames in each
    defocus: bool = False  # in focus it fills its pixel too soon for a series


def glasses(conn: sqlite3.Connection, rig: Rig, bands: Iterable[str] = BANDS) -> Glasses:
    """What the setup has of `bands`; empty: none of them."""
    mine = {b: g for b in bands if (g := series_filter(conn, *rig[:3], order=BANDS[b]))}
    reaches = {b: research_formula.reach(conn, rig, g) for b, g in mine.items()}
    return Glasses(mine, reaches)


def too_bright(g: Glasses, asked: Iterable[str], star: Star, soft: bool = False) -> bool:
    """Whether it fills its pixel in every filter asked that the setup has."""
    mine = [b for b in g.by_band if b in set(asked)]
    return bool(mine) and all(
        research_exposure.too_bright(g.reaches[b], _brightest(g, b, star), soft) for b in mine
    )


def _brightest(g: Glasses, band: str, star: Star) -> float:
    """Its brightest as the filter sees it: a red star's V says little of its I."""
    return star.brightest - research_formula.redder_mag(g.by_band[band], star.type)


def rounds(g: Glasses, asked: Iterable[str], star: Star, rules: Rules) -> Rounds | None:
    """The block of a star; None: too bright or too faint for the setup in every filter asked."""
    wanted = set(asked)
    found = {
        b: research_exposure.few_exposure(g.reaches[b], _brightest(g, b, star), star.faintest)
        for b in g.by_band
        if b in wanted
    }
    exposures = {b: e for b, e in found.items() if e is not None}
    if not exposures:
        return None
    exposure = float(min(exposures.values()))  # one for all: no filter fills its pixels
    download, change = rules.setup.download_s or 0.0, rules.setup.filter_s or 0.0
    around = download + (change if len(exposures) > 1 else 0.0)  # what each frame takes besides
    lap = len(exposures) * (exposure + around)
    length = CELL * math.ceil(FRAMES * lap / CELL.total_seconds())
    most = length.total_seconds() / (FRAMES * len(exposures)) - around
    return Rounds(
        tuple(exposures), exposure, float(int(min(most, research_exposure.LONGEST_S))), length,
        all(g.reaches[b].measured for b in exposures),
    )  # fmt: skip


def series(  # noqa: PLR0913
    g: Glasses, asked: Iterable[str], star: Star, length_s: float, cycle_s: float | None,
    rules: Rules,
) -> Rounds | None:  # fmt: skip
    """The block of a star followed for hours, in the first filter asked that measures it; None:
    too bright or too faint in every one."""
    wanted, download = set(asked), rules.setup.download_s or 0.0
    frames = research_exposure.points(length_s, cycle_s)
    for b in SERIES_BANDS:
        if b not in wanted or b not in g.by_band:
            continue
        reach = g.reaches[b]
        exposure = research_exposure.series_exposure(
            reach, _brightest(g, b, star), star.faintest, length_s, frames, download
        )
        if exposure is not None:
            length = CELL * math.ceil(length_s / CELL.total_seconds())
            most = min(length.total_seconds() / frames - download, research_exposure.LONGEST_S)
            soft = research_exposure.defocus(reach, _brightest(g, b, star))
            return Rounds(
                (b,), float(exposure), float(int(most)), length, reach.measured, True, soft
            )
    return None


def fits(s: Over, r: Rounds) -> bool:
    """Whether the star is up long enough for its block."""
    return int(np.count_nonzero(s.ok)) * CELL > r.length


def candidate(row: sqlite3.Row, s: Over, g: Glasses, r: Rounds, kind: str) -> Candidate:
    """A star of a list with its block, one row a filter; what it asks is the caller's."""
    # the row's seconds: its few frames, or the whole series
    length = r.length if r.long else FRAMES * dt.timedelta(seconds=r.exposure_s)
    lines = tuple(
        one_row(g.by_band[b], r.exposure_s, length, research_exposure.binning(g.reaches[b]))
        for b in r.bands
    )
    return Candidate(
        row["id"], 0, 1, row["name"], row["ra_deg"], row["dec_deg"], lines, (), s.up, s.walled,
        s.roofed, np.repeat(s.ok[:, None], len(lines), axis=1), s.transit, closes=False, alt=s.alt,
        kind=kind,
    )  # fmt: skip


def again(last: str | None, cadence_d: float, day: str) -> str | None:
    """The night after `day` one shot on `last` asks for more; None: it asks now."""
    if last is None:
        return None
    back = dt.date.fromisoformat(last) + dt.timedelta(math.ceil(cadence_d))
    return back.isoformat() if back > dt.date.fromisoformat(day) else None
