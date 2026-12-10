"""What the header knows of the sky: hints only, the solver measures it. `OBJCTROT` is never read:
it is a sentinel more than a measurement, and its sign against CROTA2 is unknown."""

import math

from .header_keys import HeaderLike, as_float, first

ROTATION_KEYS = ("CROTA2", "CROTA1")  # header keys of the old-style rotation angle, first wins
# module level: mutmut changes the case of keys in a function, and a FITS header ignores case

_CD_KEYS = ("CD1_1", "CD1_2", "CD2_1", "CD2_2")  # Header keys of the CD rotation-scale matrix.


def solved(header: HeaderLike) -> bool:
    """`PLTSOLVD` true, `WCSAXES`, or the CD matrix. A bare `CRVAL1` is the mount's pointing, not a
    solution."""
    plt = header.get("PLTSOLVD")
    if plt is True or (isinstance(plt, str) and plt.strip().upper() in ("T", "TRUE")):
        return True
    if header.get("WCSAXES") is not None:
        return True
    return any(header.get(k) is not None for k in _CD_KEYS)


def scale_from_cd(cd: tuple[float, float, float, float]) -> float:
    """Arcsec per pixel of (CD1_1, CD1_2, CD2_1, CD2_2): root of the pixel area, square or not."""
    cd11, cd12, cd21, cd22 = cd
    # [C astrometry.net util/sip.c tan_pixel_scale: sqrt(fabs(det CD)) * 3600]
    return math.sqrt(abs(cd11 * cd22 - cd12 * cd21)) * 3600.0


def wcs_scale(header: HeaderLike) -> float | None:
    """Arcseconds per pixel, binning included: from the CD matrix (a missing cell reads 0, WCS
    Paper I), falling back to `CDELT1`."""
    cd11, cd12, cd21, cd22 = (as_float(header.get(k)) or 0.0 for k in _CD_KEYS)
    if scale := scale_from_cd((cd11, cd12, cd21, cd22)):
        return scale
    cdelt1 = as_float(header.get("CDELT1"))
    if cdelt1 is not None:
        return abs(cdelt1) * 3600.0
    return None


def wcs_rotation_deg(header: HeaderLike) -> float | None:
    """CROTA2 convention in [0, 360). A matrix without `CD1_2` reads 0 (WCS Paper I); with `CD1_2`
    and `CD2_2` both zero it is degenerate and the angle stays unknown."""
    cells = {k: as_float(header.get(k)) for k in _CD_KEYS}
    if any(v is not None for v in cells.values()):
        cd12, cd22 = cells["CD1_2"] or 0.0, cells["CD2_2"] or 0.0
        if cd12 or cd22:
            return round(math.degrees(math.atan2(-cd12, cd22)) % 360.0, 2)
    crota = as_float(first(header, *ROTATION_KEYS))
    if crota is not None:
        return round(crota % 360.0, 2)
    return None
