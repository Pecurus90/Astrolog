"""Rules against the setup (ADR 0039, docs/domini/misure.md): eccentricity out on one tail, the
"elongated stars" warning, low signal, gusts; focus, SNR, HFD in the group, the floor. Pure."""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from ..robust import MIN_VALUES, relative_bounds
from ..units import median_of, quantile

# Median star eccentricity above which a setup's stars count as elongated
ELONGATED_ECCENTRICITY = 0.6  # [U ADR 0039: b/a 0.8, forum usage; sqrt(1 - 0.8^2) = 0.6]
# Time doubles where wind adds the calm FWHM^2 once (FWHM x sqrt 2), the frame is lost where it
# adds it three times (FWHM x 2): the seeing rule against the setup floor [P ADR 0039]
UNCERTAIN_SHARE = 1.0
UNUSABLE_SHARE = 3.0  # Wind-added FWHM^2, in calm FWHM^2, that loses a frame. [P ADR 0039]
# Low signal (DSPX's clouds, low sky too): PSF signal weight under half the group median, or stars
# under the relative low bound; a rule over a third of the group says the group, not accidents.
LOW_SIGNAL_SHARE = 0.5  # [C DSPX manual, pre-processing.html 9.2.4 Clouds; software-ok]
# Share of a group flagged past which a rule describes the group and says nothing.
GROUP_SHARE = 1 / 3  # [C DSPX manual, pre-processing.html 9.2.4, after the table; software-ok]
# Focus worse: HFD past 5% over the night's best, the best its 10th percentile (misure.md).
FOCUS_WORSE_SHARE = 0.05  # [C N.I.N.A. AutofocusAfterHFRIncreaseTrigger.cs, Amount Default = 5]
# Percentile of the night's HFD taken as its best focus.
FOCUS_BEST_PERCENTILE = 0.10  # [P ADR 0022: the 10th percentile of the night and filter]
# Largest setup FWHM floor the setup-limit rule still judges, arcsec.
JUDGEABLE_FLOOR_ARCSEC = 3.0  # [P ADR 0022: F over 3" is "not judgeable on this setup"]


@dataclass(frozen=True)
class GustLimits:
    """A setup's wind limits from its frames: FWHM in calm air and the gusts
    at which seeing turns uncertain or unusable."""

    calm_fwhm: float  # FWHM with no wind, in the unit of the points
    uncertain_kmh: float
    unusable_kmh: float | None  # None: past the strongest gust measured, not extrapolated


def eccentricity_outliers(values: Sequence[float]) -> set[int]:
    """Indexes over median + 2.5 Qn of the setup; rounder stars are never out. Empty under 10."""
    bounds = relative_bounds(values)
    if bounds is None:
        return set()
    return {i for i, value in enumerate(values) if value > bounds.high}


def elongated_stars(values: Sequence[float]) -> bool | None:
    """The setup's median eccentricity over 0.6; None under 10 frames."""
    if len(values) < MIN_VALUES:
        return None
    return median_of(values) > ELONGATED_ECCENTRICITY


def low_signal_outliers(weights: Sequence[float | None], stars: Sequence[int | None]) -> set[int]:
    """Indexes of a group's frames with a PSF signal weight under half its median, or with stars
    under its relative low bound; a frame without weight counts by its stars. Empty under 10."""
    if len(weights) < MIN_VALUES:
        return set()
    known = [w for w in weights if w is not None]
    floor = LOW_SIGNAL_SHARE * median_of(known) if len(known) >= MIN_VALUES else None
    counted = [float(n) for n in stars if n is not None]
    bounds = relative_bounds(counted)
    out = set()
    for i, (weight, n) in enumerate(zip(weights, stars, strict=True)):
        if (floor is not None and weight is not None and weight < floor) or (
            bounds is not None and n is not None and n < bounds.low
        ):
            out.add(i)
    return out


def focus_worse(hfds: Sequence[float]) -> set[int]:
    """Indexes past 5% over the night's best tenth (N.I.N.A.'s refocus trigger). Empty under 10."""
    if len(hfds) < MIN_VALUES:
        return set()
    best = quantile(sorted(hfds), FOCUS_BEST_PERCENTILE)
    return {i for i, hfd in enumerate(hfds) if hfd > (1 + FOCUS_WORSE_SHARE) * best}


def under_low_bound(values: Sequence[float]) -> set[int]:
    """Indexes under median - 2.5 Qn (ADR 0039). Empty under 10 or with Qn zero."""
    bounds = relative_bounds(values)
    return set() if bounds is None else {i for i, v in enumerate(values) if v < bounds.low}


def over_high_bound(values: Sequence[float]) -> set[int]:
    """Indexes over median + 2.5 Qn (ADR 0039). Empty under 10 or with Qn zero."""
    bounds = relative_bounds(values)
    return set() if bounds is None else {i for i, v in enumerate(values) if v > bounds.high}


def at_setup_limit(fwhm_arcsec: float, floor_arcsec: float) -> bool:
    """Stars under F, the setup's own floor; a floor over 3" judges nothing (ADR 0022)."""
    return floor_arcsec <= JUDGEABLE_FLOOR_ARCSEC and fwhm_arcsec < floor_arcsec


def too_many_to_say(flagged: int, frames: int) -> bool:
    """Over a third of the group flagged: the rule says nothing, the group is like that."""
    return flagged > GROUP_SHARE * frames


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
