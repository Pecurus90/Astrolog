"""Shapes of the Ricerca routes (ricerca.md, "Stanotte"): the night's plan of the minima, its
actions, and a star looked for by name."""

from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field

from ..spine.night_plan import Action
from .models_night_plan import AltitudePoint, Flip, SharedPlan


class ResearchAsk(BaseModel):
    """The page's ask: which plan, which action, and what the action needs."""

    setup_id: int | None = Field(default=None, ge=1)
    site_id: int | None = None
    night_id: str | None = Field(default=None, description="AAAA-MM-GG; absent: tonight.")
    action: Action = Field(
        default=Action.OPEN,
        description="`put` moves a NEO, a comet or a visit; an event has its own hour, 422 "
        "`fixed_hour`.",
    )
    block_id: str | None = Field(default=None, description="remove, exposure, put.")
    kind: Literal["minimo", "transito", "variabile", "campagna", "supernova", "neo", "cometa"] = (
        Field(
            default="minimo", description="add: the proposal's kind; each numbers its own objects."
        )
    )
    star_id: int | None = Field(
        default=None, description="add, but a `neo` or a `cometa`: its star."
    )
    cycle: int = Field(default=0, description="add a `minimo` or a `transito`: which of its.")
    target_id: int | None = Field(default=None, description="add a `neo` or a `cometa`.")
    start: AwareDatetime | None = Field(default=None, description="put: the new start.")
    exposure_s: float | None = Field(
        default=None, description="exposure: for this night; null: back to the computed one."
    )
    kinds: (
        list[Literal["minimo", "transito", "variabile", "campagna", "supernova", "neo", "cometa"]]
        | None
    ) = Field(default=None, description="complete, redo: only these are placed; null: all.")


class Planet(BaseModel):
    """What ExoClock says of a transiting planet."""

    priority: Literal["alert", "high", "medium", "low", "unfollowed"] = Field(
        description="ExoClock's; `unfollowed`: a planet of the NASA archive it does not follow."
    )
    recent: int = Field(description="Observations of late, by anybody.")
    oc_min: float = Field(
        description="Minutes the last observations found it late, negative early: the block "
        "holds both hours."
    )
    depth_mmag: float = Field(description="How much the star fades.")
    aperture_mm: float = Field(description="The least telescope that measures it.")
    aperture_known: bool = Field(
        description="False: the setup's telescope has no diameter in Attrezzatura."
    )


class FilterShot(BaseModel):
    """A filter of a block: its name, its code in a report, its exposure."""

    name: str | None
    code: Literal[
        "U", "B", "V", "R", "I", "TB", "TG", "TR", "CV", "CBB", "SR", "SI"
    ] = Field(description="The AAVSO's: a colour set's red is TR, not R.")  # fmt: skip
    exposure_s: float


class Series(BaseModel):
    """A planned series: a minimum or a transit at its predicted hour, never moved."""

    id: str
    kind: Literal["minimo", "transito"]
    planet: Planet | None = Field(description="Null: a minimum.")
    star_id: int
    cycle: int
    name: str
    minimum: str
    error_min: float = Field(description="One standard deviation of the prediction, minutes.")
    start: str
    end: str
    altitude: list[AltitudePoint] = Field(description="On the night's grid, start to end.")
    filter: str | None = Field(description="Null: a setup without a filter to name.")
    filters: list[FilterShot]
    exposure_s: float
    exposure_from: Literal["frames", "start", "hand"] = Field(
        description="Computed from the setup's measured frames, the starting one, or the user's."
    )
    frames: int
    binning: int = Field(description="Two when the measured stars are wide enough.")
    flip: Flip | None = Field(description="The flip's zone when it falls in the block's base.")


class Clash(BaseModel):
    """What keeps a proposal out: 'Si sovrappone a U Cep: escluso.'"""

    name: str
    overlap: bool = Field(description="False: they do not touch, only the change lacks.")


class Minimum(BaseModel):
    """A proposal: a star's minimum, or a planet's transit, tonight."""

    kind: Literal["minimo", "transito"]
    star_id: int
    cycle: int
    name: str
    minimum: str = Field(description="The event's middle.")
    first: str = Field(description="What must be shot, the prediction's error in: from here.")
    last: str
    mag_max: float = Field(description="Out of the event, the brightest; R for a planet.")
    mag_min: float = Field(description="At the minimum.")
    last_year: int | None = Field(
        description="Of the last minimum measured: the oldest come first; null: a transit."
    )
    planet: Planet | None = Field(description="Null: a minimum.")
    done: str | None = Field(
        description="The last night shot whole; a transit then stands at the bottom."
    )
    planned: bool
    clash: Clash | None


class DraggedBlock(BaseModel):
    """What every planned block that may stand at any hour shows; it is dragged whole."""

    id: str
    start: str
    end: str
    altitude: list[AltitudePoint] = Field(description="On the night's grid, start to end.")
    filter: str | None = Field(
        description="Its filters, in the order they are shot; null: a setup without one to name."
    )
    filters: list[FilterShot] = Field(description="Each with its own exposure.")
    exposure_s: float = Field(description="The first filter's; by hand, every one's.")
    exposure_from: Literal["frames", "start", "hand"] = Field(description="As in a series.")
    frames: int = Field(description="In every filter together.")
    binning: int = Field(description="Two when the measured stars are wide enough.")


class MovingObject(BaseModel):
    """What a NEO or a comet says of itself, planned or proposed."""

    kind: Literal["neo", "cometa"]
    target_id: int
    name: str = Field(description="The name the Minor Planet Center and N.I.N.A. find it by.")
    title: str = Field(description="'29P/Schwassmann-Wachmann'; the same as `name` without one.")
    source: Literal["neocp", "mpc"] = Field(
        description="`neocp`: still to confirm, for the user's eyes alone."
    )
    magnitude: float | None
    rate_arcsec_min: float = Field(description="Its motion at its fastest over the usable hours.")
    sigma_arcsec: float | None = Field(
        description="How little its place is known, one standard deviation; null: not said."
    )
    wanted: bool | None = Field(
        description="More positions are useful for its orbit; null: the MPC does not say."
    )
    exposure_most_s: float = Field(
        description="The longest by hand: over it the object trails, or three frames do not fit."
    )


class MovingBlock(MovingObject, DraggedBlock):
    """A planned NEO or comet: it may be dragged, whole."""


class MovingProposal(MovingObject):
    """A NEO or a comet within the setup's reach tonight."""

    length_min: float = Field(description="Its block: an hour, or until it leaves the field.")
    done: str | None = Field(
        description="The last night it was shot well, on any setup: it stands at the bottom."
    )
    planned: bool
    room: bool = Field(description="The plan still has a free stretch for it.")


class Brightness(BaseModel):
    """Between which magnitudes a slow variable is tonight, V."""

    bright: float
    faint: float


class Variable(BaseModel):
    """What a pulsating variable due tonight says of itself, planned or proposed."""

    kind: Literal["variabile"]
    star_id: int
    name: str
    type: Literal[
        "M", "SR", "SRA", "SRB", "SRC", "DCEP", "DCEPS", "CEP", "CWA", "CWB", "CW", "RV", "RVA",
        "RVB", "HADS", "SXPHE", "RRAB", "RRC",
    ] = Field(description="As the VSX writes it.")  # fmt: skip
    period_d: float
    mag_max: float = Field(description="At its brightest, V.")
    mag_min: float = Field(description="At its faintest.")
    tonight: Brightness | None = Field(
        description="From its last maximum and its period, wider the more cycles ago it was; "
        "null: a fast one, it runs through all of its range."
    )
    peak: str | None = Field(
        description="An RR Lyrae: its predicted maximum, the block stands around it; null: another."
    )
    cadence_days: int = Field(description="It asks to be shot every so many days.")
    last: str | None = Field(
        description="The night of the last visit before this one, on any setup; null: never."
    )


class VisitBlock(Variable, DraggedBlock):
    """A planned visit: a few frames, or a fast one's whole cycle; it may be dragged whole."""

    exposure_most_s: float = Field(
        description="Over it its few frames do not fit the block, or a cycle has too few points."
    )


class VisitProposal(Variable):
    """A star due tonight within the setup's reach."""

    planned: bool
    room: bool = Field(description="The plan still has a free stretch for it.")


class Notice(BaseModel):
    """The AAVSO's notice that asks for a star."""

    title: str
    url: str


class RoundsBlock(DraggedBlock):
    """A few frames in each filter in turn: what every such block shows."""

    exposure_most_s: float = Field(description="Over it its few frames do not fit the block.")


class CampaignStar(BaseModel):
    """What a star the AAVSO asks for says of itself, planned or proposed."""

    kind: Literal["campagna"]
    star_id: int = Field(description="The campaign's id.")
    name: str
    type: str | None = Field(description="As the AAVSO writes it; null: not said.")
    mag_max: float = Field(description="At its brightest.")
    mag_min: float | None = Field(description="At its faintest; null: not said.")
    bands: list[Literal["U", "B", "V", "R", "I"]] = Field(
        description="The filters asked that the setup has."
    )
    cadence_days: float = Field(description="An observation wanted every so many days.")
    series_h: float | None = Field(
        description="Hours it is followed for, in one filter; null: a few frames in each."
    )
    priority: bool = Field(description="The AAVSO wants it first.")
    lately: str | None = Field(description="Anybody's last observation, UTC; null: never.")
    last: str | None = Field(description="The night of the user's last visit; null: never.")
    note: str = Field(description="What the AAVSO writes of it, in English; may be empty.")
    notice: Notice | None


class CampaignBlock(CampaignStar, RoundsBlock):
    """A planned campaign: a few frames in each filter; it may be dragged whole."""


class CampaignProposal(CampaignStar):
    """A campaign due tonight within the setup's reach."""

    planned: bool
    room: bool = Field(description="The plan still has a free stretch for it.")


class SupernovaStar(BaseModel):
    """What a supernova says of itself, planned or proposed."""

    kind: Literal["supernova"]
    star_id: int = Field(description="Its id in the list.")
    name: str = Field(description="'SN 2026ahvu'; 'AT 2026apjr' while nobody has classified it.")
    type: str | None = Field(description="'Ia-91T'; null: nobody has classified it.")
    host: str | None = Field(description="Its galaxy; null: not known.")
    mag: float = Field(description="The last anybody measured, on `seen`: not tonight's.")
    seen: str
    peak_mag: float = Field(description="The brightest measured, on `peak_day`.")
    peak_day: str
    bands: list[Literal["B", "V", "R", "I"]] = Field(description="Those the setup has.")
    cadence_days: int = Field(description="It asks to be shot every so many days.")
    last: str | None = Field(description="The night of the user's last visit; null: never.")
    url: str = Field(description="Its page in the Transient Name Server.")
    alone: bool = Field(
        description="Gone, a year after the last visit: its galaxy is shot without it."
    )
    galaxy_night: str | None = Field(
        description="The archive's last night of its galaxy, this setup's, before it blew up."
    )


class SupernovaBlock(SupernovaStar, RoundsBlock):
    """A planned supernova: a few frames in each filter; it may be dragged whole."""


class SupernovaProposal(SupernovaStar):
    """A supernova due tonight within the setup's reach."""

    planned: bool
    room: bool = Field(description="The plan still has a free stretch for it.")


class WheelQuestion(BaseModel):
    """A place of the wheel whose filter waits for the user, as Attrezzatura numbers it."""

    position: int
    name: str


class ResearchPlan(SharedPlan):
    """The Ricerca night for the page: the plan made and saved when first opened."""

    gap: Literal["no_list", "no_filter", "waiting"] | None = Field(
        description="Why nothing was looked for: the list was never downloaded, no filter for "
        "photometry, or one may wait in `to_confirm`."
    )
    unwritten: list[
        Literal[
            "focal_mm", "aperture_mm", "obstruction_pct", "pixel_size_um", "adc_bits", "qe_pct",
            "e_per_adu",
            "full_well_e",
        ]
    ] = Field(
        description="The setup's numbers nobody wrote in Gear: until then exposures stay short "
        "and bright stars out. Empty too when the setup's own frames say the exposure."
    )  # fmt: skip
    gain: int | None = Field(description="The camera's, as N.I.N.A. last said; null: never.")
    to_confirm: list[WheelQuestion]
    blocks: list[Series]
    proposals: list[Minimum] = Field(
        description="The urgent transits, the minima from the least followed star, the other "
        "transits; without the minima already shot whole."
    )
    dropped: int = Field(description="Saved minima and transits no longer whole tonight.")
    transit_gap: Literal["no_list", "no_filter", "waiting"] | None = Field(
        description="The same for the transits, which take a red or a clear filter."
    )
    moving_gap: Literal["no_list", "no_filter", "no_field"] | None = Field(
        description="Why no NEO nor comet was looked for: never downloaded for this site, no "
        "broad filter, or the setup lacks a datum of its field."
    )
    moving_blocks: list[MovingBlock]
    moving: list[MovingProposal] = Field(
        description="Who needs observations first, then who sets first."
    )
    moving_dropped: int = Field(description="Saved NEOs and comets the night no longer allows.")
    visit_gap: Literal["no_list", "no_filter", "waiting"] | None = Field(
        description="As `gap`, for the pulsating variables."
    )
    visit_blocks: list[VisitBlock]
    visits: list[VisitProposal] = Field(
        description="Due tonight: those the user already follows, the latest first, then those "
        "that change the most, a red, a steady, a fast one and an RR Lyrae in turn."
    )
    visits_dropped: int = Field(description="Saved visits the night no longer allows.")
    campaign_gap: Literal["no_key", "no_list", "no_filter", "waiting"] | None = Field(
        description="As `gap`, for the AAVSO's campaigns; `no_key`: the service's key is missing."
    )
    campaign_blocks: list[CampaignBlock]
    campaigns: list[CampaignProposal] = Field(
        description="Due tonight: those wanted first, then those nobody has observed for longer."
    )
    campaigns_dropped: int = Field(description="Saved campaigns no longer due that night.")
    supernova_gap: Literal["no_list", "no_filter", "waiting"] | None = Field(
        description="As `gap`, for the supernovae."
    )
    supernova_blocks: list[SupernovaBlock]
    supernovae: list[SupernovaProposal] = Field(
        description="Due tonight: those the user follows, those near their maximum, the brightest."
    )
    supernovae_dropped: int = Field(description="Saved supernovae no longer due that night.")


class StarFound(BaseModel):
    """'Aggiungi oggetto': what the list says of a name."""

    kind: Literal["minimo", "transito", "variabile", "campagna", "supernova"] | None = Field(
        description="Its event, a visit, a campaign or a supernova; null: in no list."
    )
    name: str | None = Field(description="As the list writes it; null: not in the list.")
    done: str | None = Field(description="The last night its series, or visit, was shot whole.")
    tonight: Minimum | None = Field(description="Its minimum of tonight, whole.")
    miss: (
        Literal[
            "no_minimum", "day", "low", "base", "flip", "bright", "short", "faint", "aperture"
        ]
        | None
    ) = Field(
        description="Why it is not there tonight: none that night, not all in the dark, too "
        "low, under half an hour of base, the flip in it, too bright, too short for its frames, "
        "too faint, a larger telescope needed. A star without an event says `bright` alone."
    )  # fmt: skip
    minimum: str | None = Field(description="With `miss`, the minimum it speaks of.")
    next: str | None = Field(
        description="Its next minimum this setup can shoot whole from here, when tonight's "
        "cannot; null: tonight's can, or none found in a year."
    )
    due: int | None = Field(
        description="A `variabile`, a `campagna` or a `supernova` due tonight: its `star_id`; "
        "with a minimum or a transit that cannot be shot tonight, the star's campaign."
    )
    back: str | None = Field(description="The same, already visited: when it asks again.")
