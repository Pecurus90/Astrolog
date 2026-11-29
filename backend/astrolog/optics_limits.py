"""The smallest star a setup draws with no seeing, F (ADR 0039): the rig's card and the frames'
judgments read the same number. Pure, below pipeline and spine."""

import math

from .units import ARCSEC_PER_RAD_PER_1000

# Airy FWHM in lambda/D. [C en.wikipedia.org/wiki/Airy_disk: "full width at half maximum ... 1.029"]
DIFFRACTION_FWHM_PER_LAMBDA_D = 1.029
# Johnson V, where seeing and stars meet. [C en.wikipedia.org/wiki/Photometric_system: V 551 nm]
V_BAND_NM = 551.0
# A square pixel blurs as variance p^2/12; as FWHM 2 sqrt(2 ln 2) / sqrt(12) = 0.68 p. [P ADR 0039]
PIXEL_FWHM_PER_PIXEL = 2 * math.sqrt(2 * math.log(2)) / math.sqrt(12)


def seeing_floor_arcsec(aperture_mm: float, scale_arcsec_px: float) -> float:
    """F: diffraction and pixel in quadrature (ADR 0039)."""
    # nm over mm is 1e-6 rad; ARCSEC_PER_RAD_PER_1000 carries the other 1e3
    airy = DIFFRACTION_FWHM_PER_LAMBDA_D * V_BAND_NM / aperture_mm * ARCSEC_PER_RAD_PER_1000 / 1000
    return math.hypot(airy, PIXEL_FWHM_PER_PIXEL * scale_arcsec_px)
