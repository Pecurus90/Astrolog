"""The site's open sky by direction: low edge from the horizon file and the points, high edge from
the points only (planner.md, "L'orizzonte del sito")."""

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

from .horizon import FULL_TURN, MIN_POINTS, SPLIT, HorizonError, Point, altitude_at, number

# The zenith: nothing is higher, so a high edge there covers nothing.
FREE_DEG = 90.0  # [C altitude of the zenith]
# One direction per degree: what the page draws and reads.
PROFILE_STEP_DEG = 1  # [T]
_ROUND = 2  # [T] hundredths of a degree: below what any horizon measure holds
_BESIDE_DEG = 0.01  # [T] where an edge stops: a step this wide, below `_ROUND`

type Profile = list[float] | list[float | None] | None  # one value per whole degree of azimuth


class Edge(StrEnum):
    """Which edge a point is on: the parapet below or the roof above."""

    LOW = "low"
    HIGH = "high"


# The word of each edge in a table, whole or its first letter, Italian and English.
_WORDS = {
    "basso": Edge.LOW, "b": Edge.LOW, "low": Edge.LOW, "l": Edge.LOW,
    "alto": Edge.HIGH, "a": Edge.HIGH, "high": Edge.HIGH, "h": Edge.HIGH,
}  # fmt: skip
# A spreadsheet's own separators: with one of them on the line the comma is a decimal point.
_SHEET = re.compile(r"[;\t]")
# "120,5 14,2 basso": spaces separate and the comma, never beside one, is a decimal point.
_DECIMAL_MARK = re.compile(r"\d,\d")
_LIST_MARK = re.compile(r",\s|\s,")  # there the comma separates


@dataclass(frozen=True, slots=True, order=True)
class EdgePoint:
    """A measured point of an edge, in degrees; azimuth from north through east."""

    azimuth: float
    altitude: float
    edge: Edge


@dataclass(frozen=True, slots=True)
class Window:
    """The two lines an altitude is judged on, margin included, each closed from 0 to 360 for
    `horizon.altitude_at`; None without that edge."""

    floor: tuple[Point, ...] | None
    ceiling: tuple[Point, ...] | None  # the zenith where the sky is free


def parse_table(text: str) -> tuple[EdgePoint, ...]:
    """`azimuth; altitude; low|high` lines, or `azimuth lowest highest`; other lines skipped. An
    edge with a single point, or no edge: `HorizonError`."""
    found: dict[tuple[float, Edge], float] = {}
    for raw in text.lstrip("\ufeff").splitlines():
        for p in _line(raw.strip()):
            found[p.azimuth, p.edge] = p.altitude  # the same point again: the last wins
    points = tuple(sorted(EdgePoint(az, alt, edge) for (az, edge), alt in found.items()))
    if not points or not whole(points):
        raise HorizonError
    return points


def whole(points: Iterable[EdgePoint]) -> bool:
    """Every edge that is there has the two points a line needs."""
    edges = [p.edge for p in points]
    return all(edges.count(e) >= MIN_POINTS for e in set(edges))


def _cells(line: str) -> list[str]:
    """A line's cells: by semicolon or tab, or by spaces, with decimal commas; else as N.I.N.A.
    splits."""
    if line.startswith("#"):
        return []
    line = line.replace('"', "")
    if _SHEET.search(line):
        return [c.strip().replace(",", ".") for c in _SHEET.split(line.rstrip("; \t"))]
    words = line.split()
    if len(words) > 1 and _DECIMAL_MARK.search(line) and not _LIST_MARK.search(line):
        return [w.replace(",", ".") for w in words]
    return [c for c in SPLIT.split(line) if c]


def _line(line: str) -> list[EdgePoint]:
    """The points of one line: one with its word, two from azimuth, lowest and highest."""
    cells = _cells(line)
    if len(cells) < 3:
        return []
    azimuth, second, third = number(cells[0]), number(cells[1]), number(cells[2])
    if azimuth is None or second is None or not 0 <= azimuth <= FULL_TURN:
        return []
    azimuth %= FULL_TURN  # 360 is north, like 0
    edge = _WORDS.get(cells[2].casefold())
    if edge is not None:
        found = [EdgePoint(azimuth, second, edge)]
    elif third is not None and len(cells) == 3:
        found = [EdgePoint(azimuth, second, Edge.LOW), EdgePoint(azimuth, third, Edge.HIGH)]
    else:
        return []
    return found if all(-FREE_DEG <= p.altitude <= FREE_DEG for p in found) else []


def _around(points: Iterable[Point], beyond: float | None) -> tuple[Point, ...]:
    """Points joined by straight lines around the turn, north included, from 0 to 360. A stretch
    wider than half a turn was not measured: `beyond` there, None joins it too."""
    turn = sorted(points)
    after = [*turn[1:], (turn[0][0] + FULL_TURN, turn[0][1])]
    line = list(turn)
    for (a, _), (b, _) in zip(turn, after, strict=True):
        if beyond is not None and b - a > FULL_TURN / 2:
            line += [
                ((a + _BESIDE_DEG) % FULL_TURN, beyond),
                ((b - _BESIDE_DEG) % FULL_TURN, beyond),
            ]
    line.sort()
    (last, h0), (first, h1) = line[-1], line[0]
    north = h0 + (h1 - h0) * (FULL_TURN - last) / (first + FULL_TURN - last)
    if first > 0:
        line.insert(0, (0.0, north))
    return (*line, (FULL_TURN, line[0][1]))


def _higher(a: Sequence[Point], b: Sequence[Point]) -> tuple[Point, ...]:
    """The upper of two lines, bending also where they cross."""
    stops = sorted({az for az, _ in (*a, *b)})
    gaps = [altitude_at(a, az) - altitude_at(b, az) for az in stops]
    crossings = [
        stops[i] + (stops[i + 1] - stops[i]) * gaps[i] / (gaps[i] - gaps[i + 1])
        for i in range(len(stops) - 1)
        if gaps[i] * gaps[i + 1] < 0
    ]
    return tuple(
        (az, max(altitude_at(a, az), altitude_at(b, az))) for az in sorted({*stops, *crossings})
    )


def window(hrz: Sequence[Point] | None, points: Sequence[EdgePoint], margin_deg: float) -> Window:
    """The lines the hours are counted on. Low: the higher of the file and the points, both all the
    way round, so jambs at 90 wall off what is behind. High: the points, free past their stretch."""
    low = [(p.azimuth, p.altitude + margin_deg) for p in points if p.edge is Edge.LOW]
    high = [(p.azimuth, _under(p.altitude, margin_deg)) for p in points if p.edge is Edge.HIGH]
    floor = None if hrz is None else tuple((az, alt + margin_deg) for az, alt in hrz)
    if low:
        floor = _around(low, None) if floor is None else _higher(floor, _around(low, None))
    return Window(floor, _around(high, FREE_DEG) if high else None)


def _under(alt: float, margin_deg: float) -> float:
    """A high edge less its margin; the zenith stays."""
    return alt if alt >= FREE_DEG else alt - margin_deg


def profiles(
    hrz: Sequence[Point] | None, points: Sequence[EdgePoint], margin_deg: float
) -> Mapping[str, Profile]:
    """What the page draws and reads, per whole degree: `low_deg` and `high_deg` as measured,
    `from_deg` and `to_deg` with the margin; None where free or without that edge."""
    bare, kept = window(hrz, points, 0), window(hrz, points, margin_deg)
    return {
        "low_deg": _profile(bare.floor),
        "high_deg": _free(_profile(bare.ceiling)),
        "from_deg": _profile(kept.floor),
        "to_deg": _free(_profile(kept.ceiling)),
    }


def _profile(line: Sequence[Point] | None) -> list[float] | None:
    """A line at each whole degree."""
    if line is None:
        return None
    degrees = range(0, int(FULL_TURN), PROFILE_STEP_DEG)
    return [round(altitude_at(line, az), _ROUND) for az in degrees]


def _free(profile: list[float] | None) -> list[float | None] | None:
    """A high edge's profile, None where it covers nothing."""
    return None if profile is None else [None if h >= FREE_DEG else h for h in profile]
