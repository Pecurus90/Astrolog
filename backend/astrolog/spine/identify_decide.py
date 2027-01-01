"""Which object a frame is (one of `Branch`), by which method and confidence.
Pure: the caller did the lookups; `user` is never written here."""

from dataclasses import dataclass
from enum import StrEnum

from .. import units
from ..catalog import NamedEntry, NearEntry
from ..vocab.bodies import body_named, minor_slug, slug_of
from ..vocab.moving import designation_of, is_moving_designation
from . import identify_score as score
from .identify_bodies import InField, MinorPointed
from .identify_score import Candidate


# The two closed vocabularies of `objects`, also in the schema CHECK.
class IdentityMethod(StrEnum):
    """How a frame's object was found: coordinates, name, file name, ephemeris, or the user."""

    COORD_CONFIRMED = "coord_confirmed"
    COORD_REVIEW = "coord_review"
    EXACT_NAME = "exact_name"
    HISTORIC_NAME = "historic_name"
    FILE_NAME = "file_name"  # a moving designation in the file name (ADR 0026)
    EPHEMERIS = "ephemeris"  # a body's centre in the solved field (step 41.3)
    USER = "user"


class IdentityConfidence(StrEnum):
    """How sure a frame's object is: certain, high, low, or said by the user."""

    CERTAIN = "certain"
    HIGH = "high"
    LOW = "low"
    USER = "user"


class Branch(StrEnum):
    """Which path the identification took: a body, a moving object, name and sky, sky or name
    alone."""

    BODY = "body"
    MOVING = "moving"
    NAME_AND_SKY_AGREE = "name_and_sky_agree"
    SKY_DISAGREES = "sky_disagrees"
    SKY_ONLY = "sky_only"
    SKY_AMBIGUOUS = "sky_ambiguous"
    NAME_ONLY = "name_only"
    FREE_NAME_ONLY = "free_name_only"
    NOTHING = "nothing"


class IdentifyReason(StrEnum):
    """Why a frame got no object: no name and no sky, or the user said it is not an object."""

    # No name, and no sky or an empty cone: not a fault, just nothing to deduce from.
    NO_NAME_NO_SKY = "no_name_no_sky"
    # A frame the user has said is "not an object" (a test shot, a focus run).
    NOT_AN_OBJECT = "not_an_object"


@dataclass(frozen=True, slots=True)
class Decision:
    """A catalog `slug` or a free `name`; both only for a comet without orbits, its key and the
    name to show. `nothing` carries neither. A body is a slug, named by the language at link."""

    branch: Branch
    slug: str | None = None
    name: str | None = None
    method: IdentityMethod | None = None
    confidence: IdentityConfidence | None = None
    review: bool = False


# Confidence ranking, from the best; `user` is absent, it never competes.
# [P docs/domini/spina-identify.md] only the order counts
_RANK: dict[str | None, int] = {
    IdentityConfidence.CERTAIN: 0,
    IdentityConfidence.HIGH: 1,
    IdentityConfidence.LOW: 2,
}

# The only confidence that is a QUESTION: `high` is a way of knowing, not a doubt.
DOUBT = IdentityConfidence.LOW


def confidence_after(current: str | None, new: str | None) -> str | None:
    """`low` is absorbing (a doubt persists until answered); otherwise the best of the two."""
    if current is None:
        return new
    if DOUBT in (current, new):
        return DOUBT
    return min((current, new), key=lambda c: _RANK.get(c, len(_RANK)))


def decide(
    *,
    raw_name: str | None,
    hit: NamedEntry | None,
    cands: list[Candidate],
    fov_radius_deg: float | None,
    body: InField | MinorPointed | None = None,
) -> Decision:
    """`hit`: catalog entry of `raw_name`; `cands` best first; `body` the Moon or planet centred
    in the field, else the comet or asteroid pointed at. Only a name the sky confirms beats it."""
    name = (raw_name or "").strip()

    confirmed = hit is not None and any(c.slug == hit.slug for c in cands)
    if isinstance(body, InField) and not confirmed:
        return _the_body(body, cands)
    pointed = (
        _the_minor(body, cands, name) if isinstance(body, MinorPointed) and not confirmed else None
    )
    if pointed:
        return pointed
    if is_moving_designation(name):
        # A comet moves: the cone would confidently return the fixed object behind it.
        return Decision(
            Branch.MOVING,
            name=name,
            method=IdentityMethod.EXACT_NAME,
            confidence=IdentityConfidence.HIGH,
        )
    if cands:
        return _from_the_sky(hit, cands, fov_radius_deg)
    named_body = body_named(name)
    if named_body:
        # So an unsolved Moon and a solved one are one object, in any order.
        return Decision(
            Branch.BODY,
            slug=slug_of(named_body),
            method=IdentityMethod.EXACT_NAME,
            confidence=IdentityConfidence.HIGH,
        )
    if hit:
        method = IdentityMethod.EXACT_NAME if hit.is_primary else IdentityMethod.HISTORIC_NAME
        return Decision(
            Branch.NAME_ONLY, slug=hit.slug, method=method, confidence=IdentityConfidence.HIGH
        )
    if name:
        return Decision(
            Branch.FREE_NAME_ONLY,
            name=name,
            method=IdentityMethod.EXACT_NAME,
            confidence=IdentityConfidence.LOW,
            review=True,
        )
    return Decision(Branch.NOTHING)


def _the_body(body: InField, cands: list[Candidate]) -> Decision:
    """Certain alone; it asks when the Moon's site is a guess, or a catalog object is also inside
    the field (which of the two did the user point at?)."""
    doubt = not body.sure or any(c.in_frame for c in cands)
    return Decision(
        Branch.BODY,
        slug=slug_of(body.body),
        method=IdentityMethod.EPHEMERIS,
        confidence=IdentityConfidence.LOW if doubt else IdentityConfidence.CERTAIN,
        review=doubt,
    )


def _the_minor(minor: MinorPointed, cands: list[Candidate], name: str) -> Decision | None:
    """A catalog object nearer the centre was the aim, not the comet passing by. Farther out, or
    with the frame naming another comet, the comet wins but asks, unless the frame names it."""
    if any(c.in_frame and c.sep_deg < minor.off_deg for c in cands):
        return None
    said = designation_of(name)
    doubt = said != minor.designation and (said is not None or any(c.in_frame for c in cands))
    return Decision(
        Branch.MOVING,
        slug=minor_slug(minor.designation),
        method=IdentityMethod.EPHEMERIS,
        confidence=IdentityConfidence.LOW if doubt else IdentityConfidence.CERTAIN,
        review=doubt,
    )


def _from_the_sky(
    hit: NamedEntry | None, cands: list[Candidate], fov_radius_deg: float | None
) -> Decision:
    """Decision with sky candidates: name confirmed, name doubted, ambiguous, or sky alone."""
    named = next((c for c in cands if c.slug == hit.slug), None) if hit else None
    if named:
        return Decision(
            Branch.NAME_AND_SKY_AGREE,
            slug=named.slug,
            method=IdentityMethod.COORD_CONFIRMED,
            confidence=IdentityConfidence.CERTAIN,
        )
    if hit:
        # Stays linked as a hypothesis until the user answers the question.
        return Decision(
            Branch.SKY_DISAGREES,
            slug=hit.slug,
            method=IdentityMethod.COORD_REVIEW,
            confidence=IdentityConfidence.LOW,
            review=True,
        )

    best = cands[0]
    second = cands[1] if len(cands) > 1 else None
    if second and score.is_ambiguous(
        best, second, separation_deg=_between(best, second), fov_radius_deg=fov_radius_deg
    ):
        return Decision(
            Branch.SKY_AMBIGUOUS,
            slug=best.slug,
            method=IdentityMethod.COORD_REVIEW,
            confidence=IdentityConfidence.LOW,
            review=True,
        )
    return Decision(
        Branch.SKY_ONLY,
        slug=best.slug,
        method=IdentityMethod.COORD_CONFIRMED,
        confidence=IdentityConfidence.CERTAIN,
    )


def _between(first: NearEntry, second: NearEntry) -> float:
    """True angular distance, not the difference of offsets from the center, which can cancel."""
    return units.angular_separation_deg(first.ra_deg, first.dec_deg, second.ra_deg, second.dec_deg)
