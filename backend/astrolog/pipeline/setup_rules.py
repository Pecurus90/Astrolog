"""The setup's wind limits from its own frames (ADR 0039, docs/domini/misure.md). Pure."""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from ..robust import MIN_VALUES

# Time doubles where wind adds the calm FWHM^2 once (FWHM x sqrt 2), the frame is lost where it
# adds it three times (FWHM x 2): the seeing rule against the setup floor [P ADR 0039]
UNCERTAIN_SHARE = 1.0
UNUSABLE_SHARE = 3.0  # Wind-added FWHM^2, in calm FWHM^2, that loses a frame. [P ADR 0039]


@dataclass(frozen=True)
class GustLimits:
    """A setup's wind limits from its frames: FWHM in calm air and the gusts
    at which seeing turns uncertain or unusable."""

    calm_fwhm: float  # FWHM with no wind, in the unit of the points
    uncertain_kmh: float
    unusable_kmh: float | None  # None: past the strongest gust measured, not extrapolated


def _theil_sen(x: np.ndarray, y: np.ndarray) -> tuple[float, float] | None:
    """Median of the pairwise slopes, then the median intercept: a cloudy frame does not tilt it.
    [D Sen 1968, JASA 63:1379]"""
    i, j = np.triu_indices(len(x), k=1)
    apart = x[j] != x[i]
    if not apart.any():
        return None
    slope = float(np.median((y[j] - y[i])[apart] / (x[j] - x[i])[apart]))
    return slope, float(np.median(y - slope * x))


def gust_limits(points: Sequence[tuple[float, float]]) -> GustLimits | None:
    """FWHM^2 = calm^2 + c v^4 fitted on (gust km/h, FWHM) points, one per weather hour (the gust
    is hourly). None, and 25 km/h stays: under 10 points, no growth, or past the strongest gust."""
    if len(points) < MIN_VALUES:
        return None
    gust = np.array([p[0] for p in points], dtype=float)
    fwhm = np.array([p[1] for p in points], dtype=float)
    fit = _theil_sen(gust**4, fwhm**2)
    if fit is None:
        return None
    c, calm_sq = fit
    if c <= 0 or calm_sq <= 0:
        return None
    uncertain = (UNCERTAIN_SHARE * calm_sq / c) ** 0.25
    unusable = (UNUSABLE_SHARE * calm_sq / c) ** 0.25
    strongest = float(gust.max())
    if uncertain > strongest:
        return None
    return GustLimits(math.sqrt(calm_sq), uncertain, unusable if unusable <= strongest else None)
