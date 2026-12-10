"""A measure's word, the weather's and a frame's alike (glossario.md, `level`): one home under the
weather and the pipeline, which do not know each other."""

from dataclasses import dataclass
from enum import StrEnum

from .twilight import RISESET_DEG


class Verdict(StrEnum):
    GO = "go"
    MARGINAL = "marginal"
    NOGO = "nogo"


# Tilt across the field, percent, up to which it is good.
TILT_GOOD_PCT = 10.0  # [C ASTAP manual: "equal or less than 10% ... good"; software-ok]
# Tilt across the field, percent, from which it is a problem.
TILT_PROBLEM_PCT = 20.0  # [C ASTAP manual: "equal or more than 20% ... tilt problem"; software-ok]
# FWHM in pixels: under 1.5 badly undersampled, 2-3 ideal, past 3 oversampled
SEVERE_UNDER_PX = 1.5  # [C Howell et al. 1996, PASP 108:1074]
# Lower edge of the ideal star FWHM, pixels.
IDEAL_LOW_PX = 2.0  # [C AAVSO CCD Photometry Guide; Diffraction Limited]
# Upper edge of the ideal star FWHM, pixels; past it oversampled.
IDEAL_HIGH_PX = 3.0  # [C AAVSO CCD Photometry Guide; Diffraction Limited]


# The Moon's lit percent: dark time under 0.25, grey to 0.65, then bright
MOON_GREY_PCT = 25.0  # [C ING Technical Note 127: dark time lit fraction under 0.25]
# Moon lit percent from which the time is bright, past grey.
MOON_BRIGHT_PCT = 65.0  # [C ING Technical Note 127: grey time to 0.65, then bright]


@dataclass(frozen=True, slots=True)
class MoonRule:
    """The broadband Moon rule, one for the app (ADR 0034): good under `good_pct`, marginal under
    `limit_pct`, then narrowband; counts above `floor_deg`. User's: `config.moon_rule`."""

    good_pct: float = MOON_GREY_PCT
    limit_pct: float = MOON_BRIGHT_PCT
    floor_deg: float = RISESET_DEG


def moon_level(lit_pct: float, rule: MoonRule) -> Verdict:
    """The Meteo's Moon scale, the hour's and the Moon calendar's night alike: broadband good,
    marginal, narrowband only. Both bounds belong to the step above."""
    if lit_pct >= rule.limit_pct:
        return Verdict.NOGO
    return Verdict.MARGINAL if lit_pct >= rule.good_pct else Verdict.GO


class Shooting(StrEnum):
    BROADBAND = "broadband"
    NARROWBAND = "narrowband"
    MIXED = "mixed"


def broadband_dark_s(lit_pct: float, dark_s: float, moonless_s: float, rule: MoonRule) -> float:
    """The dark good for broadband: all of it under the rule's limit (grey time is still broadband,
    ING TN 127), past it only the dark with the Moon under the floor."""
    return dark_s if lit_pct < rule.limit_pct else min(moonless_s, dark_s)


def shooting(broadband_s: float, narrowband_s: float) -> Shooting | None:
    """The night's kind from its two parts, the one writer of it (#141); None without either."""
    if broadband_s <= 0:
        return Shooting.NARROWBAND if narrowband_s > 0 else None
    return Shooting.MIXED if narrowband_s > 0 else Shooting.BROADBAND


class SamplingClass(StrEnum):
    SEVERE_UNDER = "severe_under"
    UNDER = "under"
    IDEAL = "ideal"
    OVER = "over"


# Arcsec as the page shows them, so "limite 0,7" and an hour at 0,7 agree. [T]
SHOWN_DIGITS = 1


def sampling_of(seeing_from: float, seeing_to: float, seeing: float) -> SamplingClass:
    """Ideal inside the band the rig's scale is best for, edges included (ADR 0021); all as
    shown, to a tenth: Meteo and the Planner judge alike."""
    seeing_from, seeing_to = round(seeing_from, SHOWN_DIGITS), round(seeing_to, SHOWN_DIGITS)
    seeing = round(seeing, SHOWN_DIGITS)
    if seeing < seeing_from:
        return SamplingClass.UNDER
    return SamplingClass.OVER if seeing > seeing_to else SamplingClass.IDEAL


def tilt_level(tilt_pct: float) -> Verdict:
    """ADR 0044: a frame's tilt, or a night's median of it."""
    if tilt_pct <= TILT_GOOD_PCT:
        return Verdict.GO
    return Verdict.MARGINAL if tilt_pct < TILT_PROBLEM_PCT else Verdict.NOGO


def sampling_class(fwhm_px: float | None) -> SamplingClass | None:
    """ADR 0022: a frame's FWHM in px, or a night's median of it."""
    if fwhm_px is None:
        return None
    if fwhm_px < SEVERE_UNDER_PX:
        return SamplingClass.SEVERE_UNDER
    if fwhm_px < IDEAL_LOW_PX:
        return SamplingClass.UNDER
    return SamplingClass.IDEAL if fwhm_px <= IDEAL_HIGH_PX else SamplingClass.OVER
