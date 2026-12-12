"""Which body is a solved frame's own (step 41.3, ADR 0026): its centre inside the field at the
frame's instant. Pure, like the geometry it leans on."""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from .. import units
from ..ephemeris.in_field import NEEDS_SITE, BodySeen
from ..ephemeris.minor import MinorSeen
from ..ephemeris.mpc import Kind
from . import identify_geometry as geometry


@dataclass(frozen=True, slots=True)
class InField:
    """The Sun, Moon or planet in a frame's field, and whether the site it was placed from is the
    frame's."""

    body: str
    # False: placed from a site the frame does not say (the home), so the Moon may be off.
    sure: bool


def in_the_field(
    wcs: dict[str, Any], seen: Sequence[BodySeen], *, site_said: bool
) -> InField | None:
    """The body whose centre is inside, the nearest the centre if two (a conjunction). A disc
    only grazing the edge is not the frame's subject."""
    if geometry.frame_radius_deg(wcs) is None:
        return None  # a field of unknown size: `in_frame` would take half the sky
    inside = [b for b in seen if geometry.in_frame(wcs, b.ra_deg, b.dec_deg)]
    if not inside:
        return None
    nearest = min(inside, key=lambda b: _off_centre(wcs, b))
    return InField(nearest.body, sure=site_said or nearest.body not in NEEDS_SITE)


# A comet or asteroid is the frame's subject only near its centre ([P ADR 0026]): the
# cone is a quarter of the short side, so a passing asteroid does not take the galaxy.
POINTED_SIDE_FRACTION = 0.25  # [T] the inner half of the short side, across
# On a wide lens a quarter is degrees, and a comet of magnitude 18 sits in that much sky. [T]
POINTED_CAP_DEG = 0.25
# What a frame aims at, at its instant: brighter than the BAA's lists, per kind. Without a
# magnitude (an MPC comet with no H) nothing says it was visible: not a target.
FAINTEST_TARGET = {
    Kind.ASTEROID: 12.0,  # [T] the limit of orbits.fetch, at the instant instead of opposition
    # [U BAA Comet Section, Comet Prospects for 2024: "comets brighter than magnitude 14"]
    Kind.COMET: 14.0,
}


@dataclass(frozen=True, slots=True)
class MinorPointed:
    """A comet or asteroid in a frame's field and its distance from the centre."""

    designation: str
    off_deg: float  # from the field's centre: a catalog object nearer it wins


def pointed_radius_deg(wcs: dict[str, Any]) -> float | None:
    """Radius of the pointed cone, degrees: a share of the short side, capped; None without size."""
    width, height = wcs.get("width_deg"), wcs.get("height_deg")
    if not width or not height:
        return None
    return min(min(width, height) * POINTED_SIDE_FRACTION, POINTED_CAP_DEG)


def minor_pointed(wcs: dict[str, Any], seen: Sequence[MinorSeen]) -> MinorPointed | None:
    """The comet or bright asteroid nearest the centre, inside the pointed cone."""
    radius = pointed_radius_deg(wcs)
    if radius is None:
        return None
    near = [
        MinorPointed(m.designation, units.angular_separation_deg(
            wcs["ra_deg"], wcs["dec_deg"], m.ra_deg, m.dec_deg))
        for m in seen
        if m.magnitude is not None and m.magnitude <= FAINTEST_TARGET[m.kind]
    ]  # fmt: skip
    inside = [p for p in near if p.off_deg <= radius]
    return min(inside, key=lambda p: p.off_deg) if inside else None


def _off_centre(wcs: dict[str, Any], body: BodySeen) -> float:
    """Squared tangent-plane distance of a body from the frame centre, degrees squared."""
    offset = geometry.tangent_offset_deg(wcs["ra_deg"], wcs["dec_deg"], body.ra_deg, body.dec_deg)
    return math.inf if offset is None else offset[0] ** 2 + offset[1] ** 2
