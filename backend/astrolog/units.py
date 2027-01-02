"""Units and numbers in one place. Converted upstream, once: whoever shows or averages receives
the comparable number already."""

import math
import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from decimal import Decimal
from typing import Any

import numpy as np

# Arcseconds in a radian, divided by a thousand: micron -> millimetre inside. [C 648000/pi]
ARCSEC_PER_RAD_PER_1000 = 206.265
# Seconds in an hour. [U]
SECONDS_PER_HOUR = 3600
# Arcseconds in a degree. [U]
ARCSEC_PER_DEG = 3600
# Arcminutes in a degree. [U]
ARCMIN_PER_DEG = 60
# Milliseconds in a second. [U]
MS_PER_S = 1000
# SQL: exposure of frame `f` to the ms, a group key: two equal exposures stay equal.
EXPOSURE_MS = f"CAST(round(f.exposure_s * {MS_PER_S}) AS INTEGER) AS exposure_ms"
# The Julian day the Unix clock starts from.
UNIX_JD = 2440587.5  # [C Julian day of 1970-01-01T00:00 UTC]


def in_arcsec(px: float | None, scale: float | None) -> float | None:
    """A length in pixels as arcsec, by the scale in arcsec per pixel; None if either missing."""
    return None if px is None or scale is None else px * scale


def most_frequent[T](weights: Mapping[T, int]) -> T | None:
    """`None` on a tie: between two values with the same files nothing is chosen at random."""
    top = Counter(weights).most_common(2)
    if not top or (len(top) == 2 and top[0][1] == top[1][1]):
        return None
    return top[0][0]


def physical_pixel_um(pixel_um: float | None, binning: int | None) -> float | None:
    """`XPIXSZ` includes binning (`docs/domini/spina-solve.md`): split in decimal, 11.4 / 3 is 3.8.
    Float32 tail cut by the header reader (`pipeline/values`), not here."""
    if pixel_um is None or not binning:
        return None
    return float(Decimal(repr(pixel_um)) / binning)


def hundredths(value: float | None) -> float | None:
    """Beyond the second decimal the page would show digits nobody reads as a measure."""
    return None if value is None else round(value, 2)


def quantile(ordered: Sequence[float], p: float) -> float:
    """`ordered` sorted, not empty; p in 0..1. Between the two neighbours, type 7 of
    Hyndman & Fan 1996, numpy's and R's default. [C Am. Stat. 50:361, 1996]"""
    pos = (len(ordered) - 1) * p
    low = int(pos)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (pos - low)


def median(values: Iterable[float | None]) -> float | None:
    """Median, not mean: from three measures up one bad solve would move the mean and not the
    median; with two, the median is their mean. None missing ones; none at all: None."""
    known = [v for v in values if v is not None]
    return median_of(known) if known else None


def median_of(values: Iterable[float]) -> float:
    """The middle value, or the mean of the middle two, as `statistics.median`; empty raises."""
    ordered = sorted(values)
    if not ordered:
        raise ValueError("no median of nothing")
    half = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[half]
    return (ordered[half - 1] + ordered[half]) / 2


# MAD to sigma on a normal law: 1/Phi^-1(3/4). [C Rousseeuw & Croux, JASA 88:1273, 1993]
MAD_TO_SIGMA = 1.4826


def sigma_from_mad(mad: float) -> float:
    """Robust sigma from a MAD already taken: one multiplication, one home (old/misura.py)."""
    return MAD_TO_SIGMA * mad


def pixel_um_from_scale(
    scale_arcsec_px: float | None, focal_mm: float | None, binning: int | None
) -> float | None:
    """The inverse of `scale_arcsec_px`, divided by binning because the measured scale is of the
    binned pixels. An unknown binning is not 1."""
    if not scale_arcsec_px or not focal_mm or not binning:
        return None
    return scale_arcsec_px * focal_mm / ARCSEC_PER_RAD_PER_1000 / binning


def sensor_side_mm(pixel_um: float, pixels: int) -> float:
    """One side of the sensor: never written, always derived from pixel and count."""
    return pixel_um * pixels / 1000


def focal_from_scale(binned_pixel_um: float | None, scale: float | None) -> int | None:
    """The focal of the whole optical train, reducer included (ADR 0016); the pixel is the binned
    one, as `XPIXSZ`. Rounded to the millimetre: the measure spreads 0.2 %, the mm is below it."""
    if not binned_pixel_um or not scale or binned_pixel_um <= 0 or scale <= 0:
        return None
    return round(binned_pixel_um / scale * ARCSEC_PER_RAD_PER_1000)


def scale_arcsec_px(pixel_um: float | None, focal_mm: float | None) -> float | None:
    """The derived scale knows neither binning nor the real optics: the solver's measured one
    always wins, this is the answer until a measure exists."""
    if not pixel_um or not focal_mm or pixel_um <= 0 or focal_mm <= 0:
        return None
    return pixel_um / focal_mm * ARCSEC_PER_RAD_PER_1000


# A focal group spreads <= 5 % (max/min <= 1.05): it absorbs header jitter without chaining
# different optical setups. [P ADR 0016]
FOCAL_TOLERANCE = 0.05

# The full Moon beside the rigs' fields, for scale.
# [C NASA NSSDC Moon Fact Sheet: apparent diameter 1896 seconds of arc, mean at opposition]
MOON_DIAMETER_DEG = 1896 / ARCSEC_PER_DEG


def known_focal(value: Any) -> float | None:
    """`True` in JSON is an integer, and a zero or negative focal is not a focal: unknown, never
    invented."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        return None
    return float(value)


def same_focal(known: float | None, focal_mm: float | None) -> bool:
    """Unknown on one side only is not the same; unknown on both, it is."""
    if known is None or focal_mm is None:
        return known is None and focal_mm is None
    low, high = sorted((abs(known), abs(focal_mm)))
    return high <= low * (1 + FOCAL_TOLERANCE)  # the groups' rule: max/min, either way round


def focal_buckets(focals: Iterable[Any], tol: float = FOCAL_TOLERANCE) -> dict[float, float]:
    """Each group is anchored to its smallest value, so the result does not depend on order and
    560 -> 570 -> 580 -> ... cannot chain two different optics. Representative: the median."""
    distinct = sorted({f for f in map(known_focal, focals) if f is not None})
    mapping = {}
    i = 0
    while i < len(distinct):
        anchor = distinct[i]
        j = i + 1
        while j < len(distinct) and distinct[j] <= anchor * (1 + tol):
            j += 1
        cluster = distinct[i:j]
        representative = cluster[len(cluster) // 2]
        for value in cluster:
            mapping[value] = representative
        i = j
    return mapping


# Natural night-sky background, else a perfect site has infinite brightness.
# [C Falchi 2016: "22.0 mag/arcsec2, corresponding to 174 ucd/m2"]
NATURAL_SKY_CD_M2 = 174e-6
# Luminance to sky brightness, V = offset - 2.5 log10(cd/m2); gives Falchi's 174 back as 22.00.
# [C Garstang 1986 via Cinzano 2005: "V = 12.603 - 2.5 log10 L"]
GARSTANG_OFFSET_MAG = 12.603

# Bortle gave no bounds: ASTAP's table, as its SQM; strictly above, its 4.5 (>20.49) read as 5.
# [C ASTAP unit_sqm.pas bortle(): 21.99 21.89 21.69 21.25 19.50 18.94 18.38 17.80; software-ok]
BORTLE_FLOORS = ((1, 21.99), (2, 21.89), (3, 21.69), (4, 21.25), (5, 19.50), (6, 18.94),
                 (7, 18.38), (8, 17.80))  # fmt: skip
# Class 1 is natural sky, 9 open below: the ends of the reverse direction.
# [C Falchi 2016: "22.0 mag/arcsec2"]
BORTLE_TOP, BORTLE_BOTTOM = 22.00, 16.00


def sqm_from_brightness(artificial_mcd_m2: float | None) -> float | None:
    """From artificial light in millicandela per square metre, as the services give it, to
    magnitudes per square arcsecond. A negative value is not a brightness."""
    if artificial_mcd_m2 is None or artificial_mcd_m2 < 0:
        return None
    total = artificial_mcd_m2 / 1000.0 + NATURAL_SKY_CD_M2
    return hundredths(GARSTANG_OFFSET_MAG - 2.5 * math.log10(total))


# Outside the meters' own range an answer is a fault, not a sky. `schema.sql` repeats it in a CHECK.
# [C Unihedron SQM-LU FAQ: "about 7 (brightest) to 23 (darkest)"]
SQM_MIN, SQM_MAX = 7.0, 23.0


def believable_sqm(sqm: float | None) -> float | None:
    """An absurd estimate is neither saved nor shown: it is treated as no answer."""
    if sqm is None or not (SQM_MIN <= sqm <= SQM_MAX):
        return None
    return sqm


def bortle_of(sqm: float | None) -> int | None:
    """Bortle class 1-9 of a sky brightness in mag/arcsec2, by ASTAP's floors; None without one."""
    if sqm is None:
        return None
    for bortle, floor in BORTLE_FLOORS:
        if sqm > floor:
            return bortle
    return 9


def bortle_to_propose(
    measured_sqm: float | None, site_sqm: float | None, dismissed: int | None
) -> bool:
    """Whether a measured sky is offered to its site: a class, not the site's (none included),
    not the one the user dismissed."""
    found = bortle_of(measured_sqm)
    return found is not None and found not in (bortle_of(site_sqm), dismissed)


def sqm_of_bortle(bortle: int) -> float | None:
    """Centre of class, so reading back gives same class. Class 1: natural sky, open above."""
    if bortle == 1:
        return BORTLE_TOP
    floors = dict(BORTLE_FLOORS)
    low = floors.get(bortle, BORTLE_BOTTOM)
    high = floors.get(bortle - 1, BORTLE_TOP)
    return hundredths((low + high) / 2)


def scale_from_cd(cd: tuple[float, float, float, float]) -> float:
    """Arcsec per pixel of (CD1_1, CD1_2, CD2_1, CD2_2): root of the pixel area, square or not."""
    cd11, cd12, cd21, cd22 = cd
    # [C astrometry.net util/sip.c tan_pixel_scale: sqrt(fabs(det CD)) * 3600]
    return math.sqrt(abs(cd11 * cd22 - cd12 * cd21)) * ARCSEC_PER_DEG


def field_deg(pixels: int | None, scale_arcsec_px_: float | None) -> float | None:
    """An unknown field is not invented: the solver would rather search by itself than search
    the wrong field."""
    if not pixels or not scale_arcsec_px_ or pixels <= 0 or scale_arcsec_px_ <= 0:
        return None
    # [C ASTAP -fov "field height", N.I.N.A. FoV: pixels x scale]: on the tangent plane, as
    # in_frame and the mosaics measure; a rig's field reads it too (Issue #141)
    return pixels * scale_arcsec_px_ / ARCSEC_PER_DEG


def radius_deg(size_major_arcmin: float | None) -> float:
    """Without a size the object is a point."""
    return size_major_arcmin / 120.0 if size_major_arcmin else 0.0


def separation_deg_from_cosine(cos_sep: float) -> float:
    """The clamp is not caution: two parallel unit vectors give a dot product like
    `1.0000000000000002`, and `acos` of that raises."""
    return math.degrees(math.acos(min(1.0, max(-1.0, cos_sep))))


def angular_separation_deg(
    ra1_deg: float, dec1_deg: float, ra2_deg: float, dec2_deg: float
) -> float:
    """Through unit vectors rather than right-ascension differences, so the 0/360 wrap is not a
    case to remember."""
    return float(angular_separations_deg(ra1_deg, dec1_deg, ra2_deg, dec2_deg))


def whole_minutes(seconds: Any) -> Any:
    """Half a minute goes up, as the page's `oreEMinuti` (Math.round), not numpy's to-even."""
    return np.floor(np.asarray(seconds, dtype=float) / 60 + 0.5)


def angular_separations_deg(ra1_deg: Any, dec1_deg: Any, ra2_deg: Any, dec2_deg: Any) -> Any:
    """The same over numpy arrays, broadcast: one point against a catalogue or a night (#141)."""
    ra1, dec1, ra2, dec2 = (np.radians(v) for v in (ra1_deg, dec1_deg, ra2_deg, dec2_deg))
    cos_sep = np.sin(dec1) * np.sin(dec2) + np.cos(dec1) * np.cos(dec2) * np.cos(ra1 - ra2)
    return np.degrees(np.arccos(np.clip(cos_sep, -1.0, 1.0)))


# Sign, then degrees or hours, minutes and seconds apart by spaces or a colon
_SEXAGESIMAL = re.compile(r"([+-]?)(\d{1,3})(?: +|:)(\d{1,2})(?: +|:)(\d{1,2}(?:\.\d+)?)")


def sexagesimal(written: object) -> float | None:
    """Sign on whole value: '-00 30 00' is -0.5."""
    found = _SEXAGESIMAL.fullmatch(written.strip()) if isinstance(written, str) else None
    if found is None:
        return None
    sign, whole, minutes, seconds = found.groups()
    if int(minutes) >= 60 or float(seconds) >= 60:
        return None
    value = int(whole) + int(minutes) / ARCMIN_PER_DEG + float(seconds) / ARCSEC_PER_DEG
    return -value if sign == "-" else value
