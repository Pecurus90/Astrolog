"""The object in the field at the angle chosen (planner.md, "I giudizi"): a gesture's calculation,
nothing written. Screen plane: North up, East left; x West, y South, arcmin."""

import datetime as dt
import math
import statistics
from collections.abc import Sequence
from dataclasses import dataclass, replace
from enum import StrEnum

from ..units import ARCMIN_PER_DEG
from . import project_panels
from .project_panels import Framing
from .project_tonight import HALF_HOUR

# [T] the outline's points: a smooth ellipse at any size on the page
OUTLINE_POINTS = 72
# [T] whole degrees: the page turns by 1, a finer search finds nothing to show
TURN_STEP_DEG = 1


class Fit(StrEnum):
    """Tavola v84 Planner:960: "entra nel campo", "entra se lo ruoti", "esce dal campo"."""

    FITS = "fits"
    FITS_ROTATED = "fits_rotated"
    OUT = "out"
    UNKNOWN = "unknown"  # the catalogue has no size


@dataclass(frozen=True, slots=True)
class Shape:
    """The object: catalogue axes in arcmin, angle from North through East, place; no minor or
    no angle: a circle of the major (planner.md:180)."""

    major_arcmin: float | None
    minor_arcmin: float | None
    angle_deg: float | None
    ra_deg: float
    dec_deg: float

    def axes_deg(self) -> tuple[float, float, float]:
        """Half axes in degrees and the angle; a circle has angle 0."""
        assert self.major_arcmin is not None
        a = self.major_arcmin / 120
        if self.minor_arcmin is None or self.angle_deg is None:
            return a, a, 0.0
        return a, self.minor_arcmin / 120, self.angle_deg


def _inside(shape: Shape, f: Framing, w: float, h: float) -> bool:
    """Whether the object's ellipse, at the framing's angle, lies within a w x h degree field."""
    offset = project_panels.unshift(f, shape.ra_deg, shape.dec_deg)
    if offset is None:
        return False
    a, b, angle = shape.axes_deg()
    turn = math.radians(angle - f.rotation_deg)  # both from North through East
    half_y = math.sqrt((a * math.cos(turn)) ** 2 + (b * math.sin(turn)) ** 2)
    half_x = math.sqrt((a * math.sin(turn)) ** 2 + (b * math.cos(turn)) ** 2)
    return abs(offset[0]) + half_x <= w / 2 and abs(offset[1]) + half_y <= h / 2


def fit(shape: Shape, f: Framing, width_deg: float, height_deg: float) -> Fit:
    """One panel's sides; the mosaic's whole field holds the object. "Se lo ruoti": another whole
    angle holds it with the same centre."""
    if shape.major_arcmin is None:
        return Fit.UNKNOWN
    w = project_panels.mosaic_side(width_deg, f.cols, f.overlap_pct)
    h = project_panels.mosaic_side(height_deg, f.rows, f.overlap_pct)
    if _inside(shape, f, w, h):
        return Fit.FITS
    turns = range(0, 180, TURN_STEP_DEG)  # a half turn covers the same sky
    if any(_inside(shape, replace(f, rotation_deg=t), w, h) for t in turns):
        return Fit.FITS_ROTATED
    return Fit.OUT


def _screen(f: Framing) -> Framing:
    """The framing unturned, angle 0: the screen's plane, North up."""
    return replace(f, rotation_deg=0.0)


def outline(shape: Shape, f: Framing, points: int = OUTLINE_POINTS) -> list[tuple[float, float]]:
    """The ellipse around the object's place on the screen; empty without a size or on the far
    side of the centre. Major axis toward the angle: North (0, -1), East (-1, 0)."""
    centre = project_panels.unshift(_screen(f), shape.ra_deg, shape.dec_deg)
    if shape.major_arcmin is None or centre is None:
        return []
    half_a, half_b, angle = shape.axes_deg()
    a, b, rad = half_a * ARCMIN_PER_DEG, half_b * ARCMIN_PER_DEG, math.radians(angle)
    ux, uy = -math.sin(rad), -math.cos(rad)
    vx, vy = -uy, ux
    cx, cy = centre[0] * ARCMIN_PER_DEG, centre[1] * ARCMIN_PER_DEG
    return [
        (
            cx + a * math.cos(t) * ux + b * math.sin(t) * vx,
            cy + a * math.cos(t) * uy + b * math.sin(t) * vy,
        )
        for t in (2 * math.pi * i / points for i in range(points))
    ]


def panels(f: Framing, width_deg: float, height_deg: float) -> list[list[tuple[float, float]]]:
    """Each panel's four corners on the screen, panel 1 first: image corners to the sky with the
    project's angle, back to the screen with none (no hand-turned matrix)."""
    screen = _screen(f)
    shapes = []
    for cx, cy in project_panels.offsets(f, width_deg, height_deg):
        corners = []
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            sky = project_panels.shift(f, cx + sx * width_deg / 2, cy + sy * height_deg / 2)
            at = project_panels.unshift(screen, *sky)
            assert at is not None  # a panel's corner lies within a half turn of its centre
            corners.append((at[0] * ARCMIN_PER_DEG, at[1] * ARCMIN_PER_DEG))
        shapes.append(corners)
    return shapes


def seeing(hours: Sequence[dict], windows: Sequence[tuple[str, str]]) -> float | None:
    """Mean forecast seeing, as Meteo's night value, of the hours touching a visible stretch
    (planner.md, "I giudizi"); hours without it skipped."""
    seen = [tuple(dt.datetime.fromisoformat(t) for t in w) for w in windows]
    values = [
        h["seeing_arcsec"]
        for h in hours
        if h.get("seeing_arcsec") is not None and _touches(h["at"], seen)
    ]
    return statistics.fmean(values) if values else None


def _touches(hour: str, spans: Sequence[tuple[dt.datetime, ...]]) -> bool:
    """Half an hour around the instant overlaps one of the spans."""
    at = dt.datetime.fromisoformat(hour)
    return any(at - HALF_HOUR < hi and at + HALF_HOUR > lo for lo, hi in spans)
