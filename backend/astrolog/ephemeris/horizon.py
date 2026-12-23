"""Site horizon file read as N.I.N.A. reads it (planner.md, "L'orizzonte del sito").
[C N.I.N.A. NINA.Core/Model/CustomHorizon.cs, MPL-2.0] non-numbers skipped here."""

import bisect
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

Point = tuple[float, float]

# Separators between azimuth and altitude on a horizon line.
# [C N.I.N.A. CustomHorizon.cs, FromReader_Standard: tab, space, comma and semicolon split]
SPLIT = re.compile(r"[\t ,;]+")
# Plain decimals only: float() would also take nan, inf, 1_0 and non-ASCII digits.
_NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)", re.ASCII)
# Fewest azimuth-altitude pairs a horizon file needs.
# [C N.I.N.A. CustomHorizon.cs, GroomHorizonData: fewer than two entries is not a horizon]
MIN_POINTS = 2
# Azimuth of a full turn, degrees.
FULL_TURN = 360.0  # [C N.I.N.A. CustomHorizon.cs, GroomHorizonData: the edges 0 and 360]


class HorizonError(ValueError):
    """Fewer than two azimuth-altitude pairs: the file says nothing about the horizon."""


@dataclass(frozen=True, slots=True)
class HorizonFile:
    """A parsed horizon file: how many pairs it held and its points by azimuth, edges closed."""

    # pairs found in the file, before the edges are closed
    read: int
    # sorted by azimuth, from 0 to 360 inclusive
    points: tuple[Point, ...]


def parse_hrz(text: str) -> HorizonFile:
    """A `.hrz` horizon as azimuth-altitude points, edges 0 and 360 closed; too few: error."""
    by_azimuth: dict[float, float] = {}
    for raw in text.lstrip("\ufeff").splitlines():
        pair = _pair(raw.strip())
        if pair is not None:
            by_azimuth[pair[0]] = pair[1]  # the same azimuth again: the last wins
    if len(by_azimuth) < MIN_POINTS:
        raise HorizonError
    return HorizonFile(len(by_azimuth), closed(by_azimuth))


def number(text: str) -> float | None:
    """A plain decimal; None for anything else, nan and exponents included."""
    return float(text) if _NUMBER.fullmatch(text) else None


def _pair(line: str) -> Point | None:
    """One line as (azimuth, altitude) degrees; comment, wrong count or out of range: None."""
    if not line or line.startswith("#"):
        return None
    columns = [c for c in SPLIT.split(line) if c]
    if len(columns) != 2:
        return None
    azimuth, altitude = number(columns[0]), number(columns[1])
    if azimuth is None or altitude is None:
        return None
    if not (0 <= azimuth <= FULL_TURN and -90 <= altitude <= 90):
        return None
    return azimuth, altitude


def closed(points: Mapping[float, float]) -> tuple[Point, ...]:
    """Altitude by azimuth as a line from 0 to 360. Both missing: the point nearer an edge stands
    for both; one of them: it copies."""
    by_azimuth = dict(points)
    if 0.0 not in by_azimuth and FULL_TURN not in by_azimuth:
        low, high = min(by_azimuth), max(by_azimuth)
        edge = by_azimuth[high if FULL_TURN - high < low else low]
        by_azimuth[0.0] = by_azimuth[FULL_TURN] = edge
    elif 0.0 not in by_azimuth:
        by_azimuth[0.0] = by_azimuth[FULL_TURN]
    elif FULL_TURN not in by_azimuth:
        by_azimuth[FULL_TURN] = by_azimuth[0.0]
    return tuple(sorted(by_azimuth.items()))


def altitude_at(points: Sequence[Point], azimuth: float) -> float:
    """On the straight line between the two points around `azimuth`, taken modulo a turn."""
    az = azimuth % FULL_TURN if not 0 <= azimuth <= FULL_TURN else azimuth
    i = bisect.bisect_left(points, az, key=lambda p: p[0])
    if points[i][0] == az:
        return points[i][1]
    (a0, h0), (a1, h1) = points[i - 1], points[i]
    return h0 + (h1 - h0) * (az - a0) / (a1 - a0)
