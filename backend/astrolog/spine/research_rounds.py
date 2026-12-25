"""A few rounds of frames in every filter a star is wanted in (ricerca.md): the block the AAVSO's
campaigns and the supernovae share, and when one already shot asks for another."""

import datetime as dt
import math
import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

import numpy as np

from . import research_exposure
from .night_compose import Rules
from .night_sky import Candidate
from .planner_create import Filter
from .research_events import BANDS, Rig, one_row, series_filter
from .research_exposure import START_S, Reach
from .research_visits import CELL, FRAMES, TYPICAL, Over


@dataclass(frozen=True, slots=True)
class Glasses:
    """The setup's filter for each band, and how far the setup reaches through it."""

    by_band: Mapping[str, Filter]
    reaches: Mapping[str, Reach | None]  # None: its frames do not say yet


@dataclass(frozen=True, slots=True)
class Rounds:
    """One star's block: its bands in turn, the same exposure in each."""

    bands: tuple[str, ...]
    exposure_s: float
    most_s: float  # the longest by hand: over it its frames do not fit the block
    length: dt.timedelta
    computed: bool  # its exposure comes from the setup's own frames


def glasses(conn: sqlite3.Connection, rig: Rig, bands: Iterable[str] = BANDS) -> Glasses:
    """What the setup has of `bands`; empty: none of them."""
    mine = {b: g for b in bands if (g := series_filter(conn, *rig, order=BANDS[b]))}
    reaches = {b: research_exposure.reach(conn, rig[0], g.name) for b, g in mine.items()}
    return Glasses(mine, reaches)


def rounds(g: Glasses, asked: Iterable[str], mag: float, rules: Rules) -> Rounds | None:
    """The block of a star about that bright; None: too bright or too faint for the setup in every
    filter asked."""
    wanted = set(asked)
    exposures = {
        b: e for b in g.by_band if b in wanted and (e := _exposure(g.reaches[b], mag)) is not None
    }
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
        all(g.reaches[b] is not None for b in exposures),
    )  # fmt: skip


def _exposure(reach: Reach | None, mag: float) -> int | None:
    """Seconds of a frame for a star about that bright; None: out of the setup's reach."""
    longest = START_S if reach is None else research_exposure.LONGEST_S
    series_s = longest * research_exposure.FRAMES_LEAST  # a visit has no curve to sample
    return research_exposure.start_exposure(reach or TYPICAL, mag, mag, series_s)


def fits(s: Over, r: Rounds) -> bool:
    """Whether the star is up long enough for its block."""
    return int(np.count_nonzero(s.ok)) * CELL > r.length


def candidate(row: sqlite3.Row, s: Over, g: Glasses, r: Rounds, kind: str) -> Candidate:
    """A star of a list with its block, one row a filter; what it asks is the caller's."""
    length = FRAMES * dt.timedelta(seconds=r.exposure_s)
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
