"""Where a fixed point of the sky stood from a site: `ephemeris.many`, the Planner's own code
(ADR 0046, one home). Geometric: the refraction is airmass.apparent_altitude's."""

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from ..ephemeris import bodies
from ..ephemeris.many import fixed_altaz_paired

# Degrees of hour angle in one hour.
_DEG_PER_HOUR = 15.0  # [C 360 degrees in 24 sidereal hours]


@dataclass(frozen=True, slots=True)
class Observed:
    """Where a frame pointed at its time: altitude, azimuth and hour angle."""

    altitude_deg: float
    azimuth_deg: float  # from North towards East, [0, 360)
    hour_angle_h: float  # [-12, +12): negative before the transit (Image Analysis par. 2.1.1)


def observed(
    skies: Sequence[tuple[float, float]],
    instants: Sequence[dt.datetime],
    sites: Sequence[tuple[float, float]],
) -> list[Observed]:
    """Per point (RA, Dec J2000), instant, site (lat, lon East +); one ephemeris call per site.
    Naive instant and lists of different length refused."""
    if not len(skies) == len(instants) == len(sites):
        raise ValueError("lunghezze diverse fra punti, istanti e siti")
    for instant in instants:
        bodies.require_zone(instant)
    found: list[Observed | None] = [None] * len(skies)
    for site in dict.fromkeys(sites):
        at = [i for i, s in enumerate(sites) if s == site]
        ra, dec = (np.array([skies[i][k] for i in at]) for k in (0, 1))
        sky = fixed_altaz_paired(ra, dec, [instants[i] for i in at], *site)
        for k, i in enumerate(at):
            found[i] = Observed(
                float(sky.alt[k]), float(sky.az[k]), float(sky.ha[k]) / _DEG_PER_HOUR
            )
    return [f for f in found if f is not None]
