"""How far a setup reaches before its own frames say it (ricerca.md, "La posa senza frame"): the
star's electrons from the cards in Gear and N.I.N.A.'s profile; one missing is the safe one."""

import math
import re
import sqlite3
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any, NamedTuple

import numpy as np

from ..robust import MIN_VALUES
from ..units import scale_arcsec_px
from ..vocab.filters import Passband
from ..vocab.sensors import light_of
from ..vocab.variables import is_cold
from . import gear, night_setup, research_exposure
from .planner_create import Filter
from .research_exposure import PEAK_SHARE, Reach

# A photometric V by its name: the app's passbands have none.
V_NAME = re.compile(r"\bV\b", re.IGNORECASE)
# The same for U and I, which no colour set has: 'U', 'Ic', 'Cousins I'.
U_NAME, I_NAME = (
    re.compile(rf"^(?:(?:bessell?|johnson|cousins|photometric)\s+)?{x}$", re.IGNORECASE)
    for x in ("U", "Ic?")
)
# The same for the Sloan i': "SDSS i", "i'".
SLOAN_I_NAME = re.compile(
    r"^(?:sdss|sloan)[\s_-]*i['\u2032\u2019p]?$|^i['\u2032\u2019]$", re.IGNORECASE
)
# The Sloan r', an R all the same.
_SLOAN_R_NAME = re.compile(
    r"^(?:sdss|sloan)[\s_-]*r['\u2032\u2019p]?$|^r['\u2032\u2019]$", re.IGNORECASE
)
# The "exoplanet" filter, which stops the blue alone.
CBB_NAME = re.compile(r"\bCBB\b|blue[\s_-]*block|exoplanet", re.IGNORECASE)
# A photometric B or R by its name; without one it is a colour set's.
_JOHNSON_NAME = re.compile(
    r"^(?:bessell?|johnson|cousins|photometric)\s+([BR])c?$|^([R])c$", re.IGNORECASE
)
# The code of a filter in a report to the AAVSO, by its name, then by its passband.
# [C AAVSO Guide 2022 p. 109: TB, TG, TR; AAVSO Exoplanet WebObs, app. B: CV, CBB, SR, SI]
_CODES = ((V_NAME, "V"), (U_NAME, "U"), (I_NAME, "I"), (_SLOAN_R_NAME, "SR"), (SLOAN_I_NAME, "SI"),
          (CBB_NAME, "CBB"))  # fmt: skip
# A colour set's filters, and a colour camera's green.
_TRICOLOUR: dict[str, str] = {
    Passband.R: "TR", Passband.G: "TG", Passband.B: "TB", Passband.OSC: "TG",
    Passband.OSC_UVIR: "TG",
}  # fmt: skip
# All the light, its zero point V's.
_UNFILTERED = "CV"  # [C AAVSO Exoplanet WebObs, app. B]
# Photons a second on a square centimetre from a star of V = 0, by band.
# [C SVO Filter Profile Service, Generic/Bessell: Vega zero point times W_eff over h c / lambda]
_PHOTONS = {"U": 4.68e5, "B": 1.297e6, "V": 8.88e5, "R": 1.114e6, "I": 6.76e5}
# Magnitudes an ordinary star is brighter in a band than in V.
_ORDINARY = {"R": 0.44, "I": 0.85}  # [C Mamajek, EEM_dwarf_UBVIJHK_colors_Teff: K0V]
# The same for a Mira or a semiregular, as cold as an M5 star.
_COLD = {"R": 1.45, "I": 3.28}  # [C Mamajek, same table: 3060 K, V-Rc 1.446 and V-Ic 3.278]
# A colour camera: how much more of a cold star's light the red pixels take than the green.
_RED_PIXEL = 1.2  # [D R's 700 photons an angstrom over 1000, V-Rc 1.45, against V's]
# Light through a filter from 4000 to 7000 angstrom, at V's rate.
_CLEAR = 2.98e6  # [D V's 994 photons an angstrom times 3000]
# The same through no filter at all.
_BARE = 4.3e6  # [D B + V + R + I of a K0 star]
# The band of each passband; a colour camera's pixels see one colour each, the green the most.
_BANDS: dict[str, str] = {
    Passband.R: "R", Passband.G: "V", Passband.B: "B",
    Passband.OSC: "V", Passband.OSC_UVIR: "V",
}  # fmt: skip
# How much more of a cold star's light than of an ordinary one's passes with no filter at all.
_COLD_BARE = 1.6  # [D the same sum with the M5 colours: 19.2 against 4.3]
# What optics and filter let through.
_THROUGH = 0.9 * 0.9  # [D a triplet and a photometric filter, 90 % each]
# What the air leaves, a fifth of a magnitude an airmass at 1.2.
_AIR = 10 ** (-0.4 * 0.2 * 1.2)  # [D a common extinction in V, at 56 degrees]
# The sky, magnitudes a square arcsecond: it takes its part of the pixel.
_SKY_MAG = 19.0  # [D a suburban site]
# Without a number the star fills its pixel the soonest it may: the widest mirror for its focal,
FASTEST = 1.9  # [C Starizona HyperStar 11 v4: f/1.9, 540 mm]
# and its focal, when that is unknown too,
_LONGEST_MM = 540.0  # [C the same telescope]
# the most light turned into electrons,
_BEST_QE = 0.95  # [T] over the 91 % ZWO gives its ASI2600MM
# the sharpest star,
_SHARPEST_ARCSEC = 2.0  # [C astronomy.tools/calculators/ccd_suitability: common seeing 2-4"]
# the fewest bits,
_LEAST_BITS = 12  # [C ZWO ASI1600, ASI294 in bin 1: 12 bit]
# the electrons of a 12 bit camera at a high gain,
_SMALL_WELL_E = 2**_LEAST_BITS / 8  # [T] an eighth of an electron a step, 18 dB over unity
# a full well under the converter's top,
_WELL_SHARE = 0.7  # [T] a CCD's may be: 25 500 electrons of 32 768 on a KAF-8300
# the largest pixel, which holds the whole star,
_LARGEST_UM = 9.0  # [T] the largest of the amateur CCDs, KAF-16803
# and the shortest focal: the star in one pixel again.
_SHORTEST_MM = 135.0  # [T] a photographic lens
# The bias nobody wrote, over the camera's whole range.
_BIAS_SHARE = 1 / 64  # [T] a thousand steps of 65 536, over the usual offsets'
# Designs with nothing in front of the mirror.
_WHOLE = ("refractor", "camera_lens")
# The signal of a second without an aperture is a 10 cm one's, at magnitude zero in V.
_SNR_10CM = 5.8e6  # [D 3.4e7 electrons/s over the sky of 19 mag in 1.5 FWHM]
# That telescope's aperture, millimetres.
_TEN_CM_MM = 100.0  # [D the same telescope]

# The setup's two cards.
_CARDS = """
SELECT r.focal_mm, r.camera_id, o.aperture_mm, o.optical_design, o.obstruction_pct,
  c.sensor, c.adc_bits, c.qe_pct, c.full_well_e, c.e_per_adu, c.pixel_from_sky_um
FROM rigs r LEFT JOIN instruments o ON o.id = r.optics_id
LEFT JOIN instruments c ON c.id = r.camera_id WHERE r.id = ?
"""
# How wide its newest stars are, through any filter.
_WIDTHS = """
SELECT m.fwhm_px FROM frames f JOIN pipeline_measures m ON m.frame_id = f.id
WHERE f.rig_id = ? AND f.binning = 1 AND m.fwhm_px IS NOT NULL
ORDER BY f.date_obs DESC, f.id DESC LIMIT 50
"""
# The highest bias declared for its frames.
_BIAS = """
SELECT MAX(q.bias_adu) FROM pipeline_sqm q JOIN frames f ON f.id = q.frame_id WHERE f.rig_id = ?
"""


@dataclass(frozen=True, slots=True)
class Gear:
    """A setup's numbers as written, or as the profile says; None: nobody does."""

    focal_mm: float | None = None
    pixel_um: float | None = None
    aperture_mm: float | None = None
    obstruction: float | None = None  # of the aperture's diameter
    qe: float | None = None
    range_e: float | None = None  # electrons at the converter's top
    full_well_e: float | None = None
    bias_e: float | None = None
    star_px: float | None = None  # how wide its stars are, from enough measured frames


class Rig(NamedTuple):
    """A setup asked for a Ricerca night; its numbers are read once, not for each filter."""

    id: int
    key: str
    wheel: bool  # whether it has one
    gear: Gear = Gear()
    unwritten: tuple[str, ...] = ()  # the fields of Gear nobody filled


def band_of(glass: Filter) -> str | None:
    """The photometric band a filter stands for; None: it lets all the light through."""
    for band, name in (("V", V_NAME), ("U", U_NAME), ("I", I_NAME), ("I", SLOAN_I_NAME)):
        if name.search(glass.name):
            return band
    return _BANDS.get(glass.passband)


def report_code(name: str | None, passband: str | None) -> str:
    """What a report calls a filter: a colour set's R is no Cousins R, and is said TR."""
    said = name or ""
    if (johnson := _JOHNSON_NAME.search(said)) is not None:
        return (johnson[1] or johnson[2]).upper()
    named = next((code for pattern, code in _CODES if pattern.search(said)), None)
    return named or _TRICOLOUR.get(passband or "", _UNFILTERED)


def redder_mag(glass: Filter, type_: str) -> float:
    """How much brighter than an ordinary star of its V one of this type is through a filter."""
    band = band_of(glass)
    if not is_cold(type_):
        return 0.0
    if glass.passband in (Passband.OSC, Passband.OSC_UVIR):
        return _RED_PIXEL
    if band is None and glass.passband == Passband.NO_FILTER:
        return _COLD_BARE
    return _COLD[band] - _ORDINARY[band] if band in _COLD else 0.0


def _photons(glass: Filter) -> float:
    """Photons a second on a square centimetre from an ordinary star of V = 0."""
    band = band_of(glass)
    if band is None:
        return _BARE if glass.passband == Passband.NO_FILTER else _CLEAR
    return _PHOTONS[band] * 10 ** (0.4 * _ORDINARY.get(band, 0.0))


def _peak(fwhm_px: float) -> float:
    """A star's light in the pixel it is centred on: the worst place. The width is the seeing's; a
    measured one holds the pixel too, a tenth less light than true, well inside `PEAK_SHARE`."""
    return math.erf(math.sqrt(math.log(2)) / fwhm_px) ** 2  # [C 2-D Gaussian over a square pixel]


def estimate(g: Gear, glass: Filter) -> Reach:
    """The reach by the standard formula: aperture, filter, efficiency, star and ceiling; each
    missing number on the side that saturates sooner."""
    scale = scale_arcsec_px(g.pixel_um or _LARGEST_UM, g.focal_mm or _SHORTEST_MM)
    assert scale is not None  # both are over zero
    star_px = g.star_px or _SHARPEST_ARCSEC / scale
    aperture = g.aperture_mm or (g.focal_mm or _LONGEST_MM) / FASTEST
    area_cm2 = math.pi / 4 * (aperture / 10) ** 2 * (1 - (g.obstruction or 0.0) ** 2)
    rate = _photons(glass) * area_cm2 * (g.qe or _BEST_QE) * _THROUGH * _AIR
    range_e = g.range_e or _SMALL_WELL_E
    bias_e = range_e * _BIAS_SHARE if g.bias_e is None else g.bias_e
    ceiling = PEAK_SHARE * min(range_e, g.full_well_e or range_e * _WELL_SHARE) - bias_e
    sky = rate * 10 ** (-0.4 * _SKY_MAG) * scale**2
    return Reach(
        ceiling / (rate * _peak(star_px)),
        _SNR_10CM * (g.aperture_mm or _TEN_CM_MM) / _TEN_CM_MM,
        star_px,
        measured=False,
        sky_s=ceiling / sky,
    )


def _range_e(card: Mapping[str, Any], p: night_setup.Profile) -> float | None:
    """Electrons at the converter's top: the maker's step times the converter's own, whatever scale
    the files have; else the profile's, a step of its files."""
    if card["e_per_adu"] is not None:
        return card["e_per_adu"] * 2 ** (card["adc_bits"] or _LEAST_BITS)
    if p.camera_e_adu is not None:
        return p.camera_e_adu * 2 ** (p.camera_bit or _LEAST_BITS)
    return None


def _obstruction(card: Mapping[str, Any]) -> float | None:
    """The part of the diameter the secondary hides; none on a lens."""
    if card["obstruction_pct"] is not None:
        return card["obstruction_pct"] / 100
    return 0.0 if card["optical_design"] in _WHOLE else None


def read(conn: sqlite3.Connection, rig_id: int, rig_key: str) -> tuple[Gear, tuple[str, ...]]:
    """The setup's numbers, the written before the files' and the profile's; and the fields of Gear
    nobody filled, in the card's order."""
    card = dict(conn.execute(_CARDS, (rig_id,)).fetchone())
    p = night_setup.read_profile(conn, rig_key)
    specs = gear.camera_specs(conn).get(card["camera_id"], {})
    sides = (specs.get(k) for k in ("pixel_size_um", "width_px", "height_px"))
    # the card's silence is filled by what the sensor's makers say
    told = asdict(light_of(card["sensor"], *sides))
    card |= {k: v for k, v in told.items() if card[k] is None}
    focal = card["focal_mm"] or p.focal_mm
    said = p.focal_mm / p.focal_ratio if p.focal_mm and p.focal_ratio else None
    widths = [r[0] for r in conn.execute(_WIDTHS, (rig_id,))]
    range_e, bias = _range_e(card, p), conn.execute(_BIAS, (rig_id,)).fetchone()[0]
    steps = 2 ** (p.camera_bit or 16)  # the bias is in the files' steps, nearly always of 16 bit
    g = Gear(
        focal_mm=focal,
        pixel_um=specs.get("pixel_size_um") or card["pixel_from_sky_um"] or p.pixel_um,
        aperture_mm=card["aperture_mm"] or said,
        obstruction=_obstruction(card),
        qe=card["qe_pct"] and card["qe_pct"] / 100,
        range_e=range_e,
        full_well_e=card["full_well_e"],
        bias_e=None if bias is None or range_e is None else bias / steps * range_e,
        star_px=float(np.median(widths)) if len(widths) >= MIN_VALUES else None,
    )
    given = {
        "focal_mm": g.focal_mm,
        "aperture_mm": g.aperture_mm,
        "obstruction_pct": g.obstruction,
        "pixel_size_um": g.pixel_um,
        "adc_bits": card["adc_bits"],
        "qe_pct": g.qe,
        "e_per_adu": g.range_e,
        "full_well_e": g.full_well_e,
    }
    if card["e_per_adu"] is None:  # they count with the maker's step alone
        del given["adc_bits"]
    return g, tuple(k for k, v in given.items() if v is None)


def reach(conn: sqlite3.Connection, rig: Rig, glass: Filter) -> Reach:
    """How far the setup sees through a filter: its own frames say it, else the formula."""
    return research_exposure.reach(conn, rig.id, glass.name) or estimate(rig.gear, glass)
