"""Where an object is seen from a place on the Earth, once it is known where the Earth's centre sees
it: one question about its orbit is then enough for every observatory."""

import datetime as dt
import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from skyfield.framelib import itrs

from . import bodies

# The Earth's equatorial radius over the astronomical unit: the MPC gives its places in radii.
_RADIUS_AU = 6378.137 / 149_597_870.7  # [C WGS 84; IAU 2012 B2]


@dataclass(frozen=True, slots=True)
class Observatory:
    """A place as the Minor Planet Center writes it."""

    longitude_deg: float  # east
    from_axis: float  # Earth radii
    from_equator: float  # the same, north of its plane


def seen_from(
    centre: np.ndarray, instants: Sequence[dt.datetime], places: Sequence[Observatory]
) -> np.ndarray:
    """Right ascension and declination from each place at its instant, degrees; `centre`: the same
    from the Earth's centre with the distance, au, a row an instant."""
    ra, dec = np.radians(centre[:, 0]), np.radians(centre[:, 1])
    toward = np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])
    here = np.array(
        [
            (p.from_axis * math.cos(lon), p.from_axis * math.sin(lon), p.from_equator)
            for p in places
            for lon in (math.radians(p.longitude_deg),)
        ]
    ).T
    turned = itrs.rotation_at(bodies.as_times(instants))  # from the sky's axes to the Earth's
    x, y, z = toward * centre[:, 2] - np.einsum("jin,jn->in", turned, here) * _RADIUS_AU
    return np.stack(
        [np.degrees(np.arctan2(y, x)) % 360, np.degrees(np.arctan2(z, np.hypot(x, y)))], 1
    )
