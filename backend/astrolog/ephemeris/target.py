"""How high a fixed object gets tonight from a site, and for how long it is worth shooting
(contract: docs/domini/effemeridi.md, "Quanto sale un oggetto stanotte")."""

import datetime as dt
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

from . import GRID_STEP_MIN, many
from .edges import FREE_DEG
from .grid import between, night_grid

Span = tuple[dt.datetime, dt.datetime]
# Horizon altitude at an azimuth; None where it was not measured: free sky, not zero degrees.
Horizon = Callable[[float], float | None]


@dataclass(frozen=True, slots=True)
class Target:
    """ICRS J2000, as catalogues give them."""

    ra_deg: float
    dec_deg: float


@dataclass(frozen=True, slots=True)
class Highest:
    """The highest point a target reaches in the allowed sky: the instant and the altitude."""

    at: dt.datetime
    altitude_deg: float


@dataclass(frozen=True, slots=True)
class TargetNight:
    """One target over a night: transit, highest point, visible spans and their total seconds."""

    # upper culmination inside the window, dark or not; None if it falls outside
    transit: dt.datetime | None
    # highest inside the allowed sky: what the shooter gets, not always the culmination
    highest: Highest | None
    visible: tuple[Span, ...]
    visible_s: int


@dataclass(frozen=True, slots=True)
class Night:
    """A night's window (`clock.night_window`) at a site."""

    start: dt.datetime
    hours: float
    latitude: float
    longitude: float


def target_night(  # noqa: PLR0913
    target: Target,
    night: Night,
    *,
    sky: Sequence[Span],
    min_altitude_deg: float,
    horizon: Horizon | None,
    ceiling: Horizon | None = None,
) -> TargetNight:
    """`sky` are the stretches the shooter accepts (`sun.sky_spans`). Visible means inside them,
    above the higher of the minimum and the horizon there, under the site's ceiling (planner.md)."""
    start = night.start
    instants = night_grid(start, hours=night.hours, step_min=GRID_STEP_MIN)
    alts, azs, has = many.fixed_altaz(
        target.ra_deg, target.dec_deg, instants, night.latitude, night.longitude
    )
    margins = [
        min(alt - _floor(min_altitude_deg, horizon, az), _top(ceiling, az) - alt)
        for alt, az in zip(alts, azs, strict=True)
    ]
    visible = tuple(_local(s, start) for s in _intersect(_above(instants, margins), sky))
    (top,) = many.highest_many(instants, np.array(alts)[:, None], sky)
    (transit,) = many.transits(instants, np.array(has)[:, None])
    return TargetNight(
        transit=None if transit is None else transit.astimezone(start.tzinfo),
        highest=None if top is None else Highest(top[0].astimezone(start.tzinfo), top[1]),
        visible=visible,
        visible_s=round(sum((b - a).total_seconds() for a, b in visible)),
    )


def _floor(minimum: float, horizon: Horizon | None, az: float) -> float:
    """Lowest usable altitude at an azimuth: the minimum, or the site horizon there if higher."""
    wall = None if horizon is None else horizon(az)
    return minimum if wall is None else max(minimum, wall)


def _top(ceiling: Horizon | None, az: float) -> float:
    """Highest usable altitude at an azimuth: the site's roof there, else no limit."""
    roof = None if ceiling is None else ceiling(az)
    return math.inf if roof is None or roof >= FREE_DEG else roof


def _local(span: Span, start: dt.datetime) -> Span:
    """A span moved into the zone of `start`."""
    return span[0].astimezone(start.tzinfo), span[1].astimezone(start.tzinfo)


def _above(instants: Sequence[dt.datetime], margins: Sequence[float]) -> list[Span]:
    """Stretches with a positive margin, edges interpolated between samples."""
    out: list[Span] = []
    since = instants[0] if margins[0] > 0 else None
    for i in range(len(instants) - 1):
        m0, m1 = margins[i], margins[i + 1]
        if (m0 > 0) == (m1 > 0):
            continue
        # Opposite signs (or one zero and one positive), so the denominator is not zero.
        edge = between(instants[i], instants[i + 1], m0 / (m0 - m1))
        if since is None:
            since = edge
        else:
            out.append((since, edge))
            since = None
    if since is not None:
        out.append((since, instants[-1]))
    return out


def _intersect(a: Sequence[Span], b: Sequence[Span]) -> list[Span]:
    """Overlaps of two lists of time spans, sorted."""
    out = []
    for a0, a1 in a:
        for b0, b1 in b:
            lo, hi = max(a0, b0), min(a1, b1)
            if lo < hi:
                out.append((lo, hi))
    return sorted(out)
