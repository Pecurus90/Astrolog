"""A body of the Solar system in a setup's field (docs/domini/sistema-solare.md): sampling, longest
video, panels. Screen plane in arcsec from the middle of the disc: x toward West, y toward South."""

import math
from dataclasses import dataclass, replace
from enum import StrEnum

import numpy as np

from ..ephemeris.bodies import Body
from ..ephemeris.globe import RADIUS_KM, rotation_h
from ..units import ARCSEC_PER_DEG, ARCSEC_PER_RAD_PER_1000, SECONDS_PER_HOUR
from .project_panels import OVERLAP_START_PCT


class PlanetaryFilter(StrEnum):
    """The filters the critical ratio is known for; none, or a colour camera, counts as violet."""

    NONE = "none"
    L = "l"
    R = "r"
    G = "g"
    B = "b"
    IR685 = "ir685"
    CH4 = "ch4"
    HA = "ha"
    CONTINUUM = "continuum"
    CAK = "cak"


# Middle of each filter's passband in nanometres, the shortest wavelength without one.
# [P docs/domini/planner.md, tavola v139 PlannerSolare2: 400 nm without a filter]
WAVELENGTH_NM: dict[PlanetaryFilter, int] = {
    PlanetaryFilter.NONE: 400, PlanetaryFilter.L: 550, PlanetaryFilter.R: 600,
    PlanetaryFilter.G: 530, PlanetaryFilter.B: 450, PlanetaryFilter.IR685: 685,
    PlanetaryFilter.CH4: 889, PlanetaryFilter.HA: 656, PlanetaryFilter.CONTINUUM: 540,
    PlanetaryFilter.CAK: 393,
}  # fmt: skip
# The planets whose turning blurs a long video.
_TURNING = frozenset({"mars", "jupiter", "saturn"})
# The outer edge of Saturn's A ring in km, what must enter the field.
_RINGS_KM = 136775  # [C NASA Saturnian Rings Fact Sheet]
# Past so many panels nobody shoots the mosaic: it is counted by its grid alone. [T]
_PANELS_MOST = 1000
# Points on each side of what is to be shot: 4 arcsec apart on the Moon. [T]
_SIDE_POINTS = 720
# Decimals that make two numbers of a computation the same. [T]
_SAME_DIGITS = 9

type Point = tuple[float, float]


@dataclass(frozen=True, slots=True)
class Optics:
    """A setup's numbers as a body needs them; `ratio` None: no aperture written."""

    focal_mm: float
    scale_arcsec_px: float
    width_arcsec: float
    height_arcsec: float
    ratio: float | None

    @property
    def pixel_um(self) -> float:
        """The pixel behind scale and focal."""
        return self.scale_arcsec_px * self.focal_mm / ARCSEC_PER_RAD_PER_1000

    def with_factor(self, factor: float) -> "Optics":
        """Behind a Barlow (over 1) or a reducer (under 1)."""
        return Optics(
            self.focal_mm * factor,
            self.scale_arcsec_px / factor,
            self.width_arcsec / factor,
            self.height_arcsec / factor,
            None if self.ratio is None else self.ratio * factor,
        )


@dataclass(frozen=True, slots=True)
class CriticalRatio:
    """The critical ratio, whether the setup reaches it (None: no ratio to judge), and the Barlow
    on the bare setup that would."""

    ratio: float
    reached: bool | None
    factor_needed: float | None


def critical_ratio(pixel_um: float, planetary_filter: PlanetaryFilter) -> float:
    """Two pixels in the finest detail the aperture passes. [C Nyquist on the diffraction cutoff]"""
    return 2 * pixel_um / (WAVELENGTH_NM[planetary_filter] / 1000)


def reached_ratio(
    optics: Optics, bare_ratio: float | None, planetary_filter: PlanetaryFilter
) -> CriticalRatio:
    """`optics` with its Barlow, `bare_ratio` without. The critical ratio is a least: from there up
    the sampling is full, never too much."""
    critical = critical_ratio(optics.pixel_um, planetary_filter)
    if optics.ratio is None or bare_ratio is None:
        return CriticalRatio(critical, None, None)
    if round(critical / optics.ratio, _SAME_DIGITS) <= 1:
        return CriticalRatio(critical, True, None)
    return CriticalRatio(critical, False, critical / bare_ratio)


def longest_clip_s(body: Body, diameter_arcsec: float, scale_arcsec_px: float) -> int | None:
    """Seconds in which the middle of the disc moves by a pixel, rounded down: it is a most.
    [U P. Tanga, Saturn-ALPO 2003, CMO n. 286]"""
    if body not in _TURNING:
        return None
    turn_s = rotation_h(body) * SECONDS_PER_HOUR
    return math.floor(turn_s * scale_arcsec_px / (math.pi * diameter_arcsec))


def km_per_px(scale_arcsec_px: float, distance_km: float) -> float:
    """What a pixel covers in the middle of the disc."""
    return math.radians(scale_arcsec_px / ARCSEC_PER_DEG) * distance_km


def width_arcsec(body: Body, diameter_arcsec: float) -> float:
    """What must enter the field: Saturn with its rings."""
    return diameter_arcsec * _RINGS_KM / RADIUS_KM[body] if body == "saturn" else diameter_arcsec


def fits(optics: Optics, body: Body, diameter_arcsec: float) -> bool:
    """Whole in the short side, at any angle."""
    return width_arcsec(body, diameter_arcsec) <= min(optics.width_arcsec, optics.height_arcsec)


@dataclass(frozen=True, slots=True)
class Disc:
    """The disc to cover: its size and which part of it is lit."""

    diameter_arcsec: float
    lit_fraction: float
    bright_limb_deg: float


@dataclass(frozen=True, slots=True)
class Zone:
    """Two opposite corners of a rectangle drawn on the screen plane."""

    x0: float
    y0: float
    x1: float
    y1: float


@dataclass(frozen=True, slots=True)
class Mosaic:
    """How the user wants it: the whole body or a zone, overlap, the camera's angle."""

    zone: Zone | None = None
    overlap_pct: float = OVERLAP_START_PCT
    rotation_deg: float = 0


@dataclass(frozen=True, slots=True)
class Panels:
    """The grid that covers it, and its panels worth shooting in order, on the whole Moon from the
    terminator: four corners each, the camera's top left first. `count` None: too many to list."""

    cols: int
    rows: int
    count: int | None
    panels: list[list[Point]]


def _turned(points: np.ndarray, degrees: float) -> np.ndarray:
    """Points by two turned on the screen, where a growing angle goes from North to East, left."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return points @ np.array([[c, -s], [s, c]])


def _terminator(across: np.ndarray, lit_fraction: float) -> np.ndarray:
    """How far toward the bright limb the terminator is, at each distance from the line that joins
    limb and centre: in radii, negative past half."""
    return (1 - 2 * lit_fraction) * np.sqrt(np.abs(1 - across**2))


def _edge(disc: Disc, zone: Zone | None) -> np.ndarray:
    """The outline of what is to be shot, on the screen plane."""
    if zone is not None:
        xs, ys = np.array([zone.x0, zone.x1]), np.array([zone.y0, zone.y1])
        t = np.linspace(0, 1, _SIDE_POINTS)
        x, y = xs[0] + t * (xs[1] - xs[0]), ys[0] + t * (ys[1] - ys[0])
        sides = [(x, np.full_like(t, v)) for v in ys] + [(np.full_like(t, v), y) for v in xs]
        return np.concatenate([np.stack(side, axis=1) for side in sides])
    # the limb's half, then the terminator back, with the bright limb up; then turned to its place
    turn = np.linspace(-math.pi / 2, math.pi / 2, _SIDE_POINTS)
    across = np.sin(turn)
    limb = np.stack([across, -np.cos(turn)], axis=1)
    shadow = np.stack([across, -_terminator(across, disc.lit_fraction)], axis=1)
    return _turned(np.concatenate([limb, shadow]), disc.bright_limb_deg) * disc.diameter_arcsec / 2


def _inside(points: np.ndarray, disc: Disc, zone: Zone | None) -> np.ndarray:
    """Which points fall on what is to be shot."""
    if zone is not None:
        (x0, x1), (y0, y1) = sorted((zone.x0, zone.x1)), sorted((zone.y0, zone.y1))
        x, y = points.T
        return (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)
    across, down = _turned(points, -disc.bright_limb_deg).T / (disc.diameter_arcsec / 2)
    return (across**2 + down**2 <= 1) & (-down >= _terminator(across, disc.lit_fraction))


def _step(side: float, overlap_pct: float) -> float:
    """From a panel to the next."""
    return side * (1 - overlap_pct / 100)


def _needed(stretch: float, side: float, overlap_pct: float) -> int:
    """The fewest panels that cover a stretch; a rounding over a whole number asks no more."""
    beyond = (stretch - side) / _step(side, overlap_pct)
    return 1 + max(0, math.ceil(round(beyond, _SAME_DIGITS)))


def _centres(middle: float, count: int, side: float, overlap_pct: float) -> np.ndarray:
    """Of so many panels, evenly around the middle."""
    return middle + (np.arange(count) - (count - 1) / 2) * _step(side, overlap_pct)


def _panel(optics: Optics, centre: np.ndarray, rotation_deg: float) -> list[Point]:
    """Four corners on the screen of a field whose centre is given in the camera's frame."""
    w, h = optics.width_arcsec, optics.height_arcsec
    corners = centre + np.array([(-w, -h), (w, -h), (w, h), (-w, h)]) / 2
    return [(float(x), float(y)) for x, y in _turned(corners, rotation_deg)]


def field(optics: Optics, rotation_deg: float) -> list[Point]:
    """The sensor in the middle of the disc: its four corners."""
    return _panel(optics, np.zeros(2), rotation_deg)


def mosaic(optics: Optics, body: Body, disc: Disc, asked: Mosaic) -> Panels:
    """The Moon only where it is lit, from the terminator, whose shadows move in half an hour; a
    zone and the Sun row by row. A panel that would hold nothing of it is not shot."""
    shown = disc if body == "moon" else replace(disc, lit_fraction=1)
    edge = _turned(_edge(shown, asked.zone), -asked.rotation_deg)
    w, h = optics.width_arcsec, optics.height_arcsec
    low, high = edge.min(axis=0), edge.max(axis=0)
    cols, rows = (
        _needed(float(high[i] - low[i]), side, asked.overlap_pct) for i, side in enumerate((w, h))
    )
    if cols * rows > _PANELS_MOST:  # before any of them takes memory
        return Panels(cols, rows, None, [])
    middle = (low + high) / 2
    xs = _centres(middle[0], cols, w, asked.overlap_pct)
    ys = _centres(middle[1], rows, h, asked.overlap_pct)
    centres = np.array([(x, y) for y in ys for x in xs])
    away = np.abs(edge[None, :, :] - centres[:, None, :])
    # how far each point of the edge stays out of each panel, zero inside it
    out = np.hypot(*np.moveaxis(np.clip(away - np.array([w / 2, h / 2]), 0, None), 2, 0))
    # it holds a piece of the edge, or it lies all inside
    kept = (out == 0).any(axis=1) | _inside(_turned(centres, asked.rotation_deg), shown, asked.zone)
    centres, out = centres[kept], out[kept]
    if body == "moon" and asked.zone is None:
        # the edge's second half is the terminator; the panels it crosses stay row by row
        from_shadow = out[:, _SIDE_POINTS:].min(axis=1)
        near = from_shadow.round(_SAME_DIGITS).tolist()
        centres = centres[sorted(range(len(near)), key=near.__getitem__)]
    drawn = [_panel(optics, c, asked.rotation_deg) for c in centres]
    return Panels(cols, rows, len(drawn), drawn)
