"""The starting exposure of a Ricerca series (piano-della-notte.md, "Ricerca"): as long as the star
does not saturate, from what the setup's own measured frames say; the user changes it."""

import math
import sqlite3
from dataclasses import dataclass, replace

import numpy as np

from ..db.announced import FOCUSED
from ..robust import MIN_VALUES

# The brightest pixel stays under this share of the camera's ceiling.
PEAK_SHARE = 0.65  # [C AAVSO Guide to CCD/CMOS Photometry 2022 3.3.7: 60-70 % of linearity]
# Over this a point of the curve is too wide.
LONGEST_S = 300  # [C AAVSO Guide 2022: time series from 30 s to 5 min]
# The error a frame may have at the star's faintest, in magnitudes.
ERROR_MOST_MAG = 0.054  # [C AAVSO Guide 2022 p. 99: signal to noise over 20]
# A few frames need no longer than this error: only a curve is the better the longer they are.
ENOUGH_MAG = 0.01  # [C AAVSO CCD Observing Manual 2011 pp. 19, 24: .01 mag, error 1/(S/N)]
# The error wanted of a supernova's frames together: under it the colours of the filters rule.
STACK_MAG = 0.03  # [C Stahl et al. 2019: 0.03 mag of systematic uncertainty in BVRI]
# The most frames stacked in a filter.
STACKED_MOST = 16  # [C Richmond and Vietje, JAAVSO 45 (2017): 5 to 16 a filter]
# A transit's longest frame: its edges last a quarter of an hour.
TRANSIT_S = 120  # [D the plugin's research, Exoplanet Watch Observer's Manual 3.2: 30 to 120 s]
# Magnitudes of a relative error of one.
_MAG = 2.5 / math.log(10)  # [C Pogson: m = -2.5 log10 F]
# Frames over the event, both branches: the timing fits a curve, not two points.
FRAMES_LEAST = 50  # [D piano-della-notte.md: enough points on both branches]
# Points on a whole cycle of a star that repeats.
A_CYCLE = 100  # [C AAVSO Guide 2022 8.2: one every hundredth of the period]
# Without measured frames.
START_S = 60  # [C ExoClock I, Kokori et al. 2020: 60 s the reference exposure]
# A length the library of darks has; under the first the air's scintillation rules the error.
# [C AAVSO Guide 2022 4.7.1: exposures of 10 s or more]
STEPS_S = (10, 15, 20, 30, 45, 60, 90, 120, 180, 240, 300)  # [D the usual dark lengths]
# Shorter ones, for a series N.I.N.A. may put out of focus: in focus they spare the pixel too.
_SOFT_S = (2, 3, 5)  # [D the plugin's ACCORDO: whole seconds, 2 at least]
# A star that fills its pixel sooner is put out of focus.
DEFOCUS_S = 30  # [C AAVSO Guide 2022: time series from 30 s to 5 min]
_FRAMES = 50  # [T] the setup's newest frames through the filter
# A Gaussian star's peak pixel over its flux, times FWHM squared.
_PEAK = 4 * math.log(2) / math.pi  # [C 2-D Gaussian, FWHM = 2 sqrt(2 ln 2) sigma]
# A star wider than this many pixels is cut finer than it needs: they go two by two.
WIDE_PX = 6.0  # [C AAVSO Guide to CCD/CMOS Photometry: 2-3 pixels a FWHM; over six, too fine]
# The most pixels put together on a side.
BINNED = 2  # [C the same: over 2x2 is not recommended]
# The star's aperture: its radius in FWHM.
_APERTURE = 1.5  # [D aperture radius in FWHM: the star's light whole]

# What the newest frames of a setup through a filter measured, mono and unbinned.
_MEASURED = f"""
SELECT q.zero_point_mag, f.exposure_s, m.fwhm_px, m.ceiling_adu, m.background_adu, m.noise_adu
FROM frames f JOIN filters x ON x.id = f.filter_id
JOIN pipeline_sqm q ON q.frame_id = f.id JOIN pipeline_measures m ON m.frame_id = f.id
WHERE f.rig_id = ? AND x.name = ? AND f.binning = 1 AND f.exposure_s > 0
  AND q.zero_point_mag IS NOT NULL AND q.colour = 0 AND m.fwhm_px IS NOT NULL
  AND m.ceiling_adu > m.background_adu AND m.noise_adu > 0 AND {FOCUSED}
ORDER BY f.date_obs DESC, f.id DESC LIMIT ?
"""  # noqa: S608 - our constant


@dataclass(frozen=True, slots=True)
class Reach:
    """What a setup sees through a filter, for a star of magnitude zero."""

    full_s: float  # seconds until its brightest pixel reaches `PEAK_SHARE`
    snr_1s: float  # signal over the sky's noise in one second
    fwhm_px: float  # how wide a star is
    measured: bool = True  # False: from the cards, `research_formula`
    sky_s: float = math.inf  # seconds until the sky alone does; measured, it is out of the ceiling

    @property
    def longest_s(self) -> int:
        """The longest frame to start from: short until the setup's own frames say more."""
        return LONGEST_S if self.measured else START_S

    def fills_s(self, mag: float) -> float:
        """Seconds until the brightest pixel of a star that bright reaches `PEAK_SHARE`."""
        return 1 / (10 ** (-0.4 * mag) / self.full_s + 1 / self.sky_s)


def reach(conn: sqlite3.Connection, rig_id: int, filter_name: str) -> Reach | None:
    """The medians of the setup's newest frames; None: fewer than ten were measured."""
    rows = conn.execute(_MEASURED, (rig_id, filter_name, _FRAMES)).fetchall()
    if len(rows) < MIN_VALUES:
        return None
    zero, exposure, fwhm, ceiling, sky, noise = np.array([tuple(r) for r in rows], dtype=float).T
    rate = 10 ** (0.4 * zero) / exposure  # ADU per second of a star of magnitude zero
    full = PEAK_SHARE * (ceiling - sky) / (rate * _PEAK / fwhm**2)
    pixels = math.pi * (_APERTURE * fwhm) ** 2
    snr = rate / (noise / np.sqrt(exposure) * np.sqrt(pixels))
    full_s, snr_1s, fwhm_px = (float(np.median(v)) for v in (full, snr, fwhm))
    return Reach(full_s, snr_1s, fwhm_px)


def binning(r: Reach) -> int:
    """Pixels to put together on a side, by how wide the setup's stars are; one: not measured."""
    return BINNED if r.measured and r.fwhm_px >= WIDE_PX else 1


def too_bright(r: Reach, brightest: float, soft: bool = False) -> bool:
    """Whether a star fills its pixel before the shortest frame ends. `soft`: a series N.I.N.A. may
    put out of focus."""
    return r.fills_s(brightest) < _steps(soft)[0]


def _steps(soft: bool) -> tuple[int, ...]:
    """The exposures to choose from."""
    return (*_SOFT_S, *STEPS_S) if soft else STEPS_S


def defocus(r: Reach, brightest: float) -> bool:
    """Whether a series of a star that bright is better out of focus."""
    return r.fills_s(brightest) < DEFOCUS_S


def on_galaxy(r: Reach) -> Reach:
    """The reach for a star over its galaxy, as bright as a dark sky: twice the light behind it."""
    return replace(r, snr_1s=r.snr_1s / math.sqrt(2))  # [C Freeman 1970: a disc's centre, B 21.65]


def longest_exposure(series_s: float) -> float:
    """Seconds a frame may reach in a series: a point of the curve too wide says no hour."""
    return min(LONGEST_S, series_s / FRAMES_LEAST)


def too_short(series_s: float) -> bool:
    """Whether a series has no room for its frames, even the shortest."""
    return longest_exposure(series_s) < STEPS_S[0]


def points(length_s: float, cycle_s: float | None) -> int:
    """The frames a series has at least: so many a cycle, and enough for one maximum. `cycle_s`
    None: the star repeats nothing known."""
    if cycle_s is None:
        return FRAMES_LEAST
    return max(FRAMES_LEAST, math.ceil(A_CYCLE * length_s / cycle_s))


def series_exposure(  # noqa: PLR0913
    r: Reach, brightest: float, faintest: float, length_s: float, frames: int, download_s: float,
) -> int | None:  # fmt: skip
    """Seconds of a frame of a series with at least `frames`; None: out of the setup's reach."""
    longest = length_s / frames - download_s
    return start_exposure(r, brightest, faintest, longest * FRAMES_LEAST, soft=True)


def _error_mag(r: Reach, mag: float, exposure_s: float) -> float:
    """The error of a frame of a star that bright, magnitudes."""
    return _MAG / (r.snr_1s * 10 ** (-0.4 * mag) * math.sqrt(exposure_s))


def few_exposure(r: Reach, brightest: float, faintest: float, stacked: int = 1) -> int | None:
    """Seconds of each of a few frames: the shortest whose error is small enough, or the longest
    that spares the pixels, always so when not measured; None: out of reach, `stacked` in."""
    # there is no curve to sample
    longest = start_exposure(r, brightest, faintest, LONGEST_S * FRAMES_LEAST, stacked=stacked)
    if longest is None or not r.measured:
        return longest
    good = (s for s in STEPS_S if _error_mag(r, faintest, s) <= ENOUGH_MAG)
    return min(longest, next(good, longest))


def start_exposure(  # noqa: PLR0913
    r: Reach, brightest: float, faintest: float, series_s: float, soft: bool = False,
    stacked: int = 1,
) -> int | None:  # fmt: skip
    """Seconds of a frame for a star between two magnitudes over a series; None: too bright or too
    faint for the setup, so many frames `stacked`. `soft`: as in `too_bright`."""
    most = min(longest_exposure(series_s), r.longest_s, r.fills_s(brightest))
    fit = [s for s in _steps(soft) if s <= most]
    if not fit or too_short(series_s):
        return None
    faint = _error_mag(r, faintest, fit[-1]) / math.sqrt(stacked) > ERROR_MOST_MAG
    return None if faint else fit[-1]


def stack(r: Reach, faintest: float, exposure_s: float) -> int:
    """How many frames of a star that faint say all that is worth, `STACKED_MOST` at most."""
    wanted = math.ceil((_error_mag(r, faintest, exposure_s) / STACK_MAG) ** 2)
    return min(STACKED_MOST, wanted)
