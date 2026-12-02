"""Which body is a solved frame's own (step 41.3, ADR 0026): its centre inside the field at the
frame's instant. Pure, like the geometry it leans on."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from ..ephemeris.in_field import NEEDS_SITE, BodySeen
from . import identify_geometry as geometry


@dataclass(frozen=True, slots=True)
class InField:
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


def _off_centre(wcs: dict[str, Any], body: BodySeen) -> float:
    offset = geometry.tangent_offset_deg(wcs["ra_deg"], wcs["dec_deg"], body.ra_deg, body.dec_deg)
    return float("inf") if offset is None else offset[0] ** 2 + offset[1] ** 2
