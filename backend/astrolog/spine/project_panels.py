"""A project's panels as N.I.N.A.'s Framing Assistant lays them: grid on the image, then
`Coordinates.Shift`, stereographic by default (`ShiftStenographic`, MPL-2.0; planner.md)."""

import math
from dataclasses import dataclass

# [C N.I.N.A. Coordinates.cs ShiftStenographic: asin branch picked when mg misses deltaY by 1e-5]
_BRANCH_TOLERANCE = 1e-5  # plane gap past which `shift` takes asin's other branch
MOSAIC_MAX = 6  # [D tavola v84 Planner:957-958] panels a side, one ceiling for every route
# [C N.I.N.A. Framing Assistant: overlapPercentage = 0.2]
OVERLAP_START_PCT = 20.0  # a new framing's overlap, one default for every route


@dataclass(frozen=True)
class Framing:
    """Angle from North through East, East on the left (planner.md, "Rotazione")."""

    ra_deg: float
    dec_deg: float
    rotation_deg: float
    cols: int
    rows: int
    overlap_pct: float


def mosaic_side(side_deg: float, panels: int, overlap_pct: float) -> float:
    """The whole mosaic along one side: one panel, then a step for each next one."""
    return side_deg * (1 + (panels - 1) * (1 - overlap_pct / 100))


def offsets(f: Framing, width_deg: float, height_deg: float) -> list[tuple[float, float]]:
    """Image offsets of the panel centres in degrees, x right, y down, panel 1 first."""
    step_x = width_deg * (1 - f.overlap_pct / 100)
    step_y = height_deg * (1 - f.overlap_pct / 100)
    return [
        ((i - (f.cols - 1) / 2) * step_x, (j - (f.rows - 1) / 2) * step_y)
        for j in range(f.rows)
        for i in range(f.cols)
    ]


def _turn(f: Framing) -> tuple[float, float]:
    """Cosine and sine of the framing's rotation, turned clockwise as N.I.N.A. does."""
    # N.I.N.A. turns clockwise: its rotation is minus ours
    r = math.radians(-f.rotation_deg)
    return math.cos(r), math.sin(r)


def shift(f: Framing, dx_deg: float, dy_deg: float) -> tuple[float, float]:
    """`ShiftStenographic`: image offset to sky, on the stereographic plane at the centre."""
    x, y = math.radians(-dx_deg), math.radians(-dy_deg)
    c, s = _turn(f)
    x, y = x * c - y * s, y * c + x * s
    d0 = math.radians(f.dec_deg)
    sins = x * x + y * y
    dz = (4.0 - sins) / (4.0 + sins)
    dec = math.asin(_clamp(dz * math.sin(d0) + y * math.cos(d0) * (1.0 + dz) / 2.0))
    ra = math.asin(_clamp(x * (1.0 + dz) / (2.0 * math.cos(dec))))
    mg = (
        2
        * (math.sin(dec) * math.cos(d0) - math.cos(dec) * math.sin(d0) * math.cos(ra))
        / (1.0 + math.sin(dec) * math.sin(d0) + math.cos(dec) * math.cos(d0) * math.cos(ra))
    )
    if abs(mg - y) > _BRANCH_TOLERANCE:
        ra = math.pi - ra
    return (f.ra_deg + math.degrees(ra)) % 360.0, math.degrees(dec)


def _clamp(v: float) -> float:
    """A value held within -1 and 1, so rounding never puts asin out of its domain."""
    return max(-1.0, min(1.0, v))


def unshift(f: Framing, ra_deg: float, dec_deg: float) -> tuple[float, float] | None:
    """The inverse: sky to image offset; `None` on the far side, which has no projection."""
    d0, d = math.radians(f.dec_deg), math.radians(dec_deg)
    d_ra = math.radians(ra_deg - f.ra_deg)
    cos_c = math.sin(d0) * math.sin(d) + math.cos(d0) * math.cos(d) * math.cos(d_ra)
    if 1.0 + cos_c < 1e-9:  # [T the antipode: the projection's own pole, no plane point]
        return None
    k = 2.0 / (1.0 + cos_c)
    x = k * math.cos(d) * math.sin(d_ra)
    y = k * (math.cos(d0) * math.sin(d) - math.sin(d0) * math.cos(d) * math.cos(d_ra))
    c, s = _turn(f)
    x, y = x * c + y * s, y * c - x * s
    return -math.degrees(x), -math.degrees(y)


def panel_centers(f: Framing, width_deg: float, height_deg: float) -> list[tuple[float, float]]:
    """(RA, Dec) of each panel, panel 1 first."""
    return [shift(f, dx, dy) for dx, dy in offsets(f, width_deg, height_deg)]


def panel_of(
    f: Framing, width_deg: float, height_deg: float, ra_deg: float, dec_deg: float
) -> int | None:
    """The panel, from 1, whose field holds the point; in an overlap the nearer centre wins.
    `None` outside every panel. The frame's own angle does not count (planner.md)."""
    point = unshift(f, ra_deg, dec_deg)
    if point is None:
        return None
    x, y = point
    inside = [
        (math.hypot(x - cx, y - cy), n)
        for n, (cx, cy) in enumerate(offsets(f, width_deg, height_deg), start=1)
        if abs(x - cx) <= width_deg / 2 and abs(y - cy) <= height_deg / 2
    ]
    return min(inside)[1] if inside else None
