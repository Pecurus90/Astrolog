"""The "To confirm" page: what the app cannot settle alone."""

from typing import Literal, Self

from pydantic import BaseModel, Field

from ..catalog.sesame import Resolver
from ..spine.online_names import Lookup
from .models_counts import Counted
from .models_page import Page
from .models_review_groups import (
    FrameRig,
    GearSignature,
    GoneFrames,
    MosaicCandidate,
    Subject,
    TypelessFolder,
    UnclearCoordinates,
    UndatedFolder,
    UnnamedGroup,
)

InstrumentKind = Literal[
    "optics", "camera", "mount", "reducer", "filter_wheel", "guide_scope", "guide_camera",
    "focuser", "oag", "spacer",
]  # fmt: skip
# The closed words of a card, glued by a test to `vocab.instruments` and the schema CHECKs.
OpticalDesign = Literal["refractor", "newtonian", "sct", "rc", "maksutov", "camera_lens", "other"]
FilterSize = Literal["1.25in", "31mm", "36mm", "2in", "50mm_square"]
# Only physical bands can be declared, never a derived label: no filter lets "duo" through. A test
# keeps these words equal to `vocab.filters.BANDS`, since a `Literal` wants constants.
Band = Literal["L", "R", "G", "B", "HA", "HB", "OIII", "SII"]
# The words of the schema CHECK and of `spine.declarations`, kept glued by a test.
CameraType = Literal["mono", "color"]
# The fields a card can ask for; which ones per kind is `instrument_answer.CARD`. A test keeps this
# list glued to it and to the fields the answer accepts.
CardField = Literal[
    "brand", "model", "optical_design", "camera_type", "sensor", "pixel_size_um", "width_px",
    "height_px", "adc_bits", "qe_pct", "e_per_adu", "full_well_e", "cooled", "cooling_c",
    "aperture_mm", "focal_mm", "obstruction_pct",
    "image_circle_mm", "required_backfocus_mm", "backfocus_tolerance_mm", "reducer_factor",
    "thickness_mm", "prism_mm", "filter_size", "step_um", "total_steps", "weight_kg",
    "payload_kg", "payload_no_cw_kg", "slots", "notes",
]  # fmt: skip
# A test keeps these glued to `spine.identify_decide`, which is in turn guarded against the schema
# CHECK.
IdentityMethod = Literal[
    "coord_confirmed",
    "coord_review",
    "exact_name",
    "historic_name",
    "file_name",
    "ephemeris",
    "user",
]
IdentityConfidence = Literal["certain", "high", "low", "user"]


class BandOut(BaseModel):
    """One band a filter declares, with its width in nm when known."""

    band: Band
    width_nm: float | None = Field(
        description="Optional: a light-pollution filter does not declare it."
    )


class FilterCandidate(BaseModel):
    """One of your filters, among which an answer is chosen: one with a known band."""

    id: int
    name: str
    passband: str
    bands: list[BandOut] = Field(
        description="Its declared bands with their widths, the line under it. Empty: none declared."
    )


class FilterOut(BaseModel):
    """A filter whose passband is unknown, to answer in To confirm: bands, frames, objects, rigs."""

    id: int
    name: str
    brand: str | None
    model: str | None
    passband: str
    is_none: bool
    bands: list[BandOut]
    frames: int
    subjects: list[Subject] = Field(description="The objects in the field, the most taken first.")
    rigs: list[FrameRig] = Field(description="Optics and camera of its frames, most used first.")


class RigChoice(BaseModel):
    """One of your rigs, among which one chooses which camera took some frames: only those with a
    camera, because one without does not answer that part."""

    id: int
    name: str | None = Field(
        description="The one you gave it; without it, the page shows the two pieces."
    )
    optics: str | None
    camera: str
    focal_mm: float | None


class LookalikeOut(BaseModel):
    """Two spellings that look very much like the same piece: "are they the same piece?". Yes
    merges `id` into `into_id`, no stops proposing it."""

    id: int
    kind: InstrumentKind = Field(description="Both share it: the proof shows it.")
    name: str
    frames: int
    into_id: int
    into_name: str
    into_frames: int
    width_px: int | None = Field(
        description="The sensor of `id`, the proof they are one camera; empty for other kinds."
    )
    height_px: int | None
    pixel_um: float | None


class ObjectCandidate(BaseModel):
    """An entry the sky found in the field of this object: it is what one clicks to answer. The
    identification writes it, and the page reads it."""

    slug: str
    name: str
    common_name: str | None
    in_frame: bool | None = Field(
        description="None when the sky carries no sides or rotation: it was called a circle."
    )
    type_code: str | None = Field(description="The catalog's type, which tells two namesakes apart")
    source: Literal["sky", "file_name", "name", "online"] = Field(
        description="Who proposes it: the sky, the file name of an unnamed group (ADR 0026), "
        'which on screen reads "dal nome del file", a name of more than one object with no sky to '
        "say which (`Abell 31`), or Sesame, which brought the card's name to "
        'this entry ("trovato online come ...").'
    )


OnlineStatus = Literal["found", "not_found", "offline"]


class OnlineFound(BaseModel):
    """What Sesame of the CDS answered for the card's name (step 41.5), as written at the click."""

    found: bool
    name: str | None = Field(description="Sesame's main name for it, spaces made single.")
    ra_deg: float | None
    dec_deg: float | None
    type_code: str | None = Field(description="In the catalog's codes; empty if none fits.")
    source: Resolver | None = Field(
        description="Which list of the CDS knew it: on screen with Sesame and the CDS."
    )

    @classmethod
    def of(cls, said: Lookup) -> Self:
        """The API shape of a Sesame lookup: name, coordinates, type code, resolver."""
        return cls(
            found=said.found,
            name=said.oname,
            ra_deg=said.ra_deg,
            dec_deg=said.dec_deg,
            type_code=said.type_code,
            source=said.resolver,
        )


class CardOnline(BaseModel):
    """An object card's online search: whether Sesame can be asked, and its last answer."""

    can_ask: bool = Field(
        description="Search online is offered: an open card of a name the catalog lacks, no sky."
    )
    answer: OnlineFound | None = Field(description="The last answer; none before the first click.")


class ObjectAnswer(BaseModel):
    """What the user said on a card: a catalog object (`value` is the slug), a written name, or "it
    is not an object" (`value` empty). `name` is how the object shows: the entry's, or the written
    one."""

    kind: Literal["catalog", "name", "none"]
    value: str | None
    name: str | None


class ObjectCard(Counted):
    """One card per group of frames, asking what object they are (ADR 0014, S3): the frames
    `identify` put on one object, or -- `group` -- frames the header does not name and the sky says
    nothing about. Same answer for both. `name`, `slug`, `method`, `confidence` are what the app
    found: empty on a `group`, and `method`/`confidence` also on frames put out as "not an object",
    which no longer have an object. Asked: a group or a doubt (`low`), until answered (S4)."""

    key: str = Field(
        description="What one answers with: `object:` and the found object's stable key, or "
        "`frames:` and the group's key."
    )
    name: str | None
    slug: str | None
    common_name: str | None = Field(description="The catalog entry's common name, if it has one.")
    method: IdentityMethod | None
    confidence: IdentityConfidence | None
    searched: bool = Field(
        description='The sky has looked at every frame: false is "not searched yet", which is '
        'not "no object found".'
    )
    nights: list[str] = Field(description="The nights of a found object's frames, in order.")
    rigs: list[FrameRig] = Field(description="Optics and camera of its frames, most used first.")
    group: UnnamedGroup | None = Field(
        description="Where and when, for frames with no name and no sky; empty otherwise."
    )
    candidates: list[ObjectCandidate] = Field(
        description="What the sky found, to click: on doubts and on frames put out; zero is a card "
        "too."
    )
    answer: ObjectAnswer | None = Field(
        description="An answered card stays on the page, so one can change one's mind."
    )
    online: CardOnline = Field(default=CardOnline(can_ask=False, answer=None))


class SettledObjects(Page[ObjectCard]):
    """The objects the app knows, with nothing to choose, in pages: they are not questions, and
    they grow with the archive. They open from the Objects section, and are corrected from there."""


class OfferFilter(BaseModel):
    """Hours already shot in one filter by an object and rig with no project yet."""

    filter_key: str = Field(description="'' for frames without a filter.")
    filter_name: str | None = Field(description="Gear's name; null: no filter row has that key.")
    passband: str | None
    done_s: float
    frames: int
    untimed: int = Field(description="Its frames that do not say how long: they are not zero.")


class ProjectOffer(BaseModel):
    """One object and rig of the first reading without a project (ADR 0052): Finito stays in the
    Archivio, In corso becomes a project at once."""

    catalog_slug: str
    rig_key: str
    object_name: str
    common_name: str | None
    rig_title: str | None
    done_s: float = Field(description="The hours the project would start from, as it counts them.")
    frames: int
    last_night: str | None = Field(description="YYYY-MM-DD; null: no frame knows its night.")
    filters: list[OfferFilter] = Field(description="Most done first.")


class ReviewOut(BaseModel):
    """The whole page in one response: it is not a paged list, it is the open questions."""

    projects: list[ProjectOffer] = Field(
        description="The first reading's question: which objects already shot are finished."
        " Empty until the first reading and its sky are done."
    )
    projects_later: bool = Field(
        description="'Decido dopo': the section shows closed and does not count in `to_confirm`."
    )

    lookalikes: list[LookalikeOut] = Field(
        description="Two spellings that look like the same camera."
    )
    filters: list[FilterOut]
    rig_choices: list[RigChoice] = Field(
        description="The rigs among which one answers a card that asks the camera."
    )
    objects: list[ObjectCard] = Field(
        description="The object cards to decide and the answered ones; open questions on top."
    )
    settled_objects: int = Field(
        description="How many the others are, which the app knows: they are read in pages."
    )
    unclear: list[UnclearCoordinates] = Field(
        description="The places the app asks about: empty when it does not ask."
    )
    gear: list[GearSignature] = Field(
        description="The header signatures whose frames leave out camera, optics or filter."
    )
    filter_choices: list[FilterCandidate] = Field(
        description="The filters with a known band, among which one answers."
    )
    optics_choices: list[str] = Field(
        description="The optics you own, among which one answers a card that asks the optics."
    )
    typeless: list[TypelessFolder] = Field(
        description="The folders whose frames do not tell what file they are."
    )
    undated: list[UndatedFolder] = Field(
        description="The folders whose frames do not tell when they were taken."
    )
    gone: list[GoneFrames] = Field(
        description="The frames whose files are gone, per object: whether their hours go too."
    )
    mosaics: list[MosaicCandidate] = Field(description="The regions taken in side-by-side panels.")
    empty: Literal["no_folders", "unread", "no_frames"] | None = Field(
        description="Why the archive holds no frame yet: no folder chosen, folders never read, or "
        "folders read without frames; there is nothing to ask, not nothing left. `None` once "
        "there are frames."
    )
    to_confirm: int
    sections: list["ReviewSectionOut"] = Field(
        description="The sections with open questions, in the page's order, each with how many: "
        "they add up to `to_confirm`. The toolbar's Da confermare panel reads them."
    )


ReviewSectionKey = Literal[
    "projects",
    "lookalikes",
    "filters",
    "gear",
    "objects",
    "typeless",
    "unclear",
    "undated",
    "gone",
    "mosaics",
]


class ReviewSectionOut(BaseModel):
    """A section of To confirm with open questions, and how many it holds."""

    key: ReviewSectionKey
    count: int
