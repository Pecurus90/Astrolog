"""How high a fixed object gets tonight from a site, and for how long it is worth shooting
(contract: docs/domini/effemeridi.md, "Quanto sale un oggetto stanotte")."""

import bisect
import datetime as dt
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from . import GRID_STEP_MIN, bodies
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
    at: dt.datetime
    altitude_deg: float


@dataclass(frozen=True, slots=True)
class TargetNight:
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


def target_night(
    target: Target,
    night: Night,
    *,
    sky: Sequence[Span],
    min_altitude_deg: float,
    horizon: Horizon | None,
) -> TargetNight:
    """`sky` are the stretches the shooter accepts (`sun.sky_spans`). Visible means inside them
    and above the higher of the minimum and the horizon in that direction (planner.md)."""
    start = night.start
    instants = night_grid(start, hours=night.hours, step_min=GRID_STEP_MIN)
    alts, azs, has = bodies.fixed_altaz(
        target.ra_deg, target.dec_deg, instants, night.latitude, night.longitude
    )
    floors = [_floor(min_altitude_deg, horizon, az) for az in azs]
    above = _above(instants, [a - f for a, f in zip(alts, floors, strict=True)])
    visible = tuple(_local(s, start) for s in _intersect(above, sky))
    top = _highest(instants, alts, sky)
    transit = _transit(instants, has)
    return TargetNight(
        transit=None if transit is None else transit.astimezone(start.tzinfo),
        highest=None if top is None else Highest(top.at.astimezone(start.tzinfo), top.altitude_deg),
        visible=visible,
        visible_s=round(sum((b - a).total_seconds() for a, b in visible)),
    )


def _floor(minimum: float, horizon: Horizon | None, az: float) -> float:
    wall = None if horizon is None else horizon(az)
    return minimum if wall is None else max(minimum, wall)


def _local(span: Span, start: dt.datetime) -> Span:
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
    out = []
    for a0, a1 in a:
        for b0, b1 in b:
            lo, hi = max(a0, b0), min(a1, b1)
            if lo < hi:
                out.append((lo, hi))
    return sorted(out)


def _highest(
    instants: Sequence[dt.datetime], alts: Sequence[float], sky: Sequence[Span]
) -> Highest | None:
    """Edges of each stretch, samples inside, and a parabola through an inner peak: on a 3-minute
    grid the top would otherwise sit up to a sample away."""
    best: Highest | None = None
    for lo, hi in sky:
        candidates = [Highest(t, _alt_at(instants, alts, t)) for t in (lo, hi)]
        inside = [i for i, t in enumerate(instants) if lo < t < hi]
        candidates += [Highest(instants[i], alts[i]) for i in inside]
        candidates += [p for i in inside if (p := _peak(instants, alts, i, lo, hi)) is not None]
        top = max(candidates, key=lambda h: h.altitude_deg)
        if best is None or top.altitude_deg > best.altitude_deg:
            best = top
    return best


def _peak(
    instants: Sequence[dt.datetime], alts: Sequence[float], i: int, lo: dt.datetime, hi: dt.datetime
) -> Highest | None:
    if i == 0 or i == len(alts) - 1:
        return None
    y0, y1, y2 = alts[i - 1], alts[i], alts[i + 1]
    bend = y0 - 2 * y1 + y2
    if not (y1 >= y0 and y1 >= y2 and bend < 0):
        return None
    offset = 0.5 * (y0 - y2) / bend  # in samples, within half of one
    at = instants[i] + (instants[i + 1] - instants[i]) * offset
    if not lo <= at <= hi:
        return None
    return Highest(at, y1 - 0.25 * (y0 - y2) * offset)


def _alt_at(instants: Sequence[dt.datetime], alts: Sequence[float], at: dt.datetime) -> float:
    i = min(max(bisect.bisect_right(instants, at) - 1, 0), len(instants) - 2)
    t0, t1 = instants[i], instants[i + 1]
    fraction = (at - t0) / (t1 - t0)
    return alts[i] + (alts[i + 1] - alts[i]) * fraction


# An hour angle jumping by more than this between two samples is the wrap at 180, not a transit.
_WRAP_DEG = 90.0  # [T]


def _transit(instants: Sequence[dt.datetime], hour_angles: Sequence[float]) -> dt.datetime | None:
    """The local hour angle passing zero from east to west, interpolated."""
    for i in range(len(instants) - 1):
        h0, h1 = hour_angles[i], hour_angles[i + 1]
        if h0 < 0 <= h1 and h1 - h0 < _WRAP_DEG:
            return between(instants[i], instants[i + 1], -h0 / (h1 - h0))
    return None
