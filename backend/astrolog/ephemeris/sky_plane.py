"""Unit vectors by column, and the picture of the sky around one of them: angles from the North, and
places in arcsec West and South of the middle, as a page draws them."""

import numpy as np

from ..units import ARCSEC_PER_DEG


def unit(v: np.ndarray) -> np.ndarray:
    """Columns brought to length one."""
    return v / np.linalg.norm(v, axis=0)


def dot(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Column by column."""
    return np.sum(a * b, axis=0)


def apart_deg(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Between unit vectors: half the chord, exact where a cosine loses its digits."""
    return np.degrees(2 * np.arcsin(np.minimum(np.linalg.norm(a - b, axis=0) / 2, 1)))


def _axes(line: np.ndarray, north: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """East and North on the sky where one looks along `line`."""
    east = unit(np.cross(north, line, axis=0))
    return east, np.cross(line, east, axis=0)


def sky_angle(line: np.ndarray, north: np.ndarray, towards: np.ndarray) -> np.ndarray:
    """Position angle of a direction seen along `line`: from `north` through east, 0-360."""
    east, up = _axes(line, north)
    return np.degrees(np.arctan2(dot(towards, east), dot(towards, up))) % 360


def offset_arcsec(line: np.ndarray, north: np.ndarray, towards: np.ndarray) -> np.ndarray:
    """Where a direction falls in the picture centred on `line`: West and South, two rows. Exact in
    length on every side, not only near the middle."""
    east, up = _axes(line, north)
    flat = np.stack([-dot(towards, east), -dot(towards, up)])
    size = np.linalg.norm(flat, axis=0)
    away = apart_deg(line, towards) * ARCSEC_PER_DEG
    return flat * np.divide(away, size, out=np.zeros_like(size), where=size > 0)
