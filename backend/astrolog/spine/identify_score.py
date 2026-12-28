"""Which object in the field is the subject, by weight, not nearest-first: the closest candidate
is often a smaller piece or companion inside the subject. Pure."""

import math
from dataclasses import dataclass

from ..catalog import NearEntry, designation
from ..units import radius_deg
from .identify_geometry import reach_deg

# Magnitude weighs slightly more than containment: it flips the faint clutter nearby.
W_CONTAINMENT = 1.0  # Score weight of the separation against the object's own radius.
W_MAGNITUDE = 1.4  # Score weight of brightness. [M ADR 0038: archive, held out by object]
W_SIZE = 0.6  # Score weight of apparent size. [M ADR 0038: archive, held out by object]
W_CATALOG = 1.0  # Score weight of the catalog's tier.
# Score weight of nearness to the field centre, within reach.
W_CENTERING = 1.2  # [M ADR 0038: archive, held out by object]

# Floor: the solver's error, below which two candidates can't be told apart.
# Ceiling: a huge object need not "contain" half a constellation.
SEP_FLOOR_DEG = 0.05  # [M ADR 0038: archive, held out by object]
# Ceiling of the radius that scales a candidate's separation, deg.
SCALE_CAP_DEG = 3.0  # [M ADR 0038: archive, held out by object]

# Curated, well-known catalogs beat obscure ones; every code `designation.parse` gives has a tier.
# [M ADR 0038: archive, held out by object]
CATALOG_PRIORITY = {
    "M": 1.0, "C": 0.9, "NGC": 0.7, "IC": 0.55,
    "Sh2": 0.4, "LBN": 0.3, "LDN": 0.3, "vdB": 0.3, "Ced": 0.3,
    "B": 0.3, "Abell": 0.3, "RCW": 0.3,
    "Arp": 0.3, "HCG": 0.3, "Mel": 0.3, "Cl": 0.3, "WR": 0.3, "PK": 0.3,
    **dict.fromkeys(designation.LESSER_CODES, 0.3),
}  # fmt: skip
# Only for names the parser cannot read. [M ADR 0038: archive, held out by object]
CATALOG_PRIORITY_DEFAULT = 0.2

# Ambiguity needs both: a competitive score AND an object distinct from the best.
AMBIGUOUS_SCORE_RATIO = 0.6  # [M ADR 0038: archive, held out by object]
# Nested pair (one inside the other): asked only this close, else the piece is no rival.
NESTED_SCORE_RATIO = 0.9  # [M ADR 0038: archive, silent disagreements 37 to 15]
# Fallback, only when neither candidate carries a size.
AMBIGUOUS_SEPARATION_DEG = 0.4  # [M ADR 0038: archive, held out by object]


@dataclass(frozen=True, slots=True)
class Candidate(NearEntry):
    """A cone entry competing for a frame; `in_frame` is `None` without sky."""

    score: float
    in_frame: bool | None


def _magnitude_term(magnitude: float | None) -> float:
    """0..1, brighter is higher; missing is 0: neutral would name M 101 after its HII (ADR 0038)."""
    if magnitude is None:
        return 0.0
    return (12.0 - min(12.0, max(3.0, magnitude))) / 9.0


def _size_term(size_major_arcmin: float | None) -> float:
    """0..1 on the log of the size."""
    if size_major_arcmin is None:
        return 0.0
    return min(1.0, math.log10(max(size_major_arcmin, 1.0)) / 2.5)


def catalog_priority(name: str | None) -> float:
    """Weight of a designation's catalog in the score; the default for unknown or unparsed."""
    parsed = designation.parse(name)
    return (
        CATALOG_PRIORITY.get(parsed[0], CATALOG_PRIORITY_DEFAULT)
        if parsed
        else (CATALOG_PRIORITY_DEFAULT)
    )


def ranking_scale_deg(size_major_arcmin: float | None) -> float:
    """The clamped own radius: a scale that ranks candidates, not an acceptance tolerance."""
    return min(SCALE_CAP_DEG, max(radius_deg(size_major_arcmin), SEP_FLOOR_DEG))


def centering_term(
    separation_deg: float, fov_radius_deg: float | None, size_major_arcmin: float | None = None
) -> float:
    """How present the candidate is: 1 centered, 0 at the edge of reach, neutral if unknown."""
    if fov_radius_deg is None or fov_radius_deg <= 0:
        return 0.5
    return max(0.0, 1.0 - separation_deg / reach_deg(fov_radius_deg, size_major_arcmin))


def score_candidate(entry: NearEntry, fov_radius_deg: float | None = None) -> float:
    """Weighted score of a sky candidate: containment, centering, magnitude, size, catalog."""
    sep = entry.sep_deg
    size = entry.size_major_arcmin
    sep_norm = min(1.0, sep / ranking_scale_deg(size))
    centering = centering_term(sep, fov_radius_deg, size)
    known_field = fov_radius_deg is not None and fov_radius_deg > 0
    return (
        W_CONTAINMENT * (1.0 - sep_norm)
        + (W_CENTERING * centering if known_field else 0.0)
        + W_MAGNITUDE * _magnitude_term(entry.magnitude) * centering
        + W_SIZE * _size_term(size)
        + W_CATALOG * catalog_priority(entry.name)
    )


def _is_inside(
    first: NearEntry,
    second: NearEntry,
    separation_deg: float,
    fov_radius_deg: float | None = None,
) -> bool:
    """Same subject: closer than the larger radius (or the fallback) and within the frame radius,
    beyond which asking beats linking silently; an unknown field sets no bound."""
    sizes = [x.size_major_arcmin for x in (first, second)]
    largest = max((s for s in sizes if s and s > 0), default=None)
    near_in_frame = fov_radius_deg is None or separation_deg <= fov_radius_deg
    if not largest:
        return separation_deg < AMBIGUOUS_SEPARATION_DEG and near_in_frame
    return separation_deg <= radius_deg(largest) and near_in_frame


def is_ambiguous(
    first: NearEntry,
    second: NearEntry | None,
    *,
    separation_deg: float | None,
    fov_radius_deg: float | None = None,
) -> bool:
    """Does the second really contend? One inside the other needs a near tie, or a nebula and its
    own cluster would always go to confirmation."""
    if second is None or separation_deg is None:
        return False
    nested = _is_inside(first, second, separation_deg, fov_radius_deg)
    ratio = NESTED_SCORE_RATIO if nested else AMBIGUOUS_SCORE_RATIO
    best = score_candidate(first, fov_radius_deg)
    return score_candidate(second, fov_radius_deg) >= ratio * best
