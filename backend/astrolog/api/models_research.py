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
        description="`put` moves a NEO or a comet; an event has its own hour, 422 `fixed_hour`.",
    )
    block_id: str | None = Field(default=None, description="remove, exposure, put.")
    kind: Literal["minimo", "transito", "neo", "cometa"] = Field(
        default="minimo", description="add: the proposal's kind; each numbers its own objects."
    )
    star_id: int | None = Field(default=None, description="add a `minimo`, a `transito`: its star.")
    cycle: int = Field(default=0, description="add a `minimo` or a `transito`: which of its.")
    target_id: int | None = Field(default=None, description="add a `neo` or a `cometa`.")
    start: AwareDatetime | None = Field(default=None, description="put: the new start.")
    exposure_s: float | None = Field(
        default=None, description="exposure: for this night; null: back to the computed one."
    )
    kinds: list[Literal["minimo", "transito", "neo", "cometa"]] | None = Field(
        default=None, description="complete, redo: only these are placed; null: all."
    )


class Planet(BaseModel):
    """What ExoClock says of a transiting planet."""

    priority: Literal["alert", "high", "medium", "low"]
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
    exposure_s: float
    exposure_from: Literal["frames", "start", "hand"] = Field(
        description="Computed from the setup's measured frames, the starting one, or the user's."
    )
    frames: int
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


class MovingBlock(MovingObject):
    """A planned NEO or comet: it may be dragged, whole."""

    id: str
    start: str
    end: str
    altitude: list[AltitudePoint] = Field(description="On the night's grid, start to end.")
    filter: str | None = Field(description="Null: a setup without a filter to name.")
    exposure_s: float
    exposure_from: Literal["frames", "start", "hand"] = Field(description="As in a series.")
    frames: int


class MovingProposal(MovingObject):
    """A NEO or a comet within the setup's reach tonight."""

    length_min: float = Field(description="Its block: an hour, or until it leaves the field.")
    done: str | None = Field(
        description="The last night it was shot well, on any setup: it stands at the bottom."
    )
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


class StarFound(BaseModel):
    """'Aggiungi oggetto': what the list says of a name."""

    kind: Literal["minimo", "transito"] | None = Field(description="Its event; null: in no list.")
    name: str | None = Field(description="As the list writes it; null: not in the list.")
    done: str | None = Field(description="The last night its series was shot whole.")
    tonight: Minimum | None = Field(description="Its minimum of tonight, whole.")
    miss: Literal["no_minimum", "day", "low", "base", "flip", "exposure", "aperture"] | None = (
        Field(
            description="Why it is not there tonight: none that night, not all in the dark, too "
            "low, under half an hour of base, the flip in it, too bright or too faint, a "
            "larger telescope needed."
        )
    )
    minimum: str | None = Field(description="With `miss`, the minimum it speaks of.")
    next: str | None = Field(
        description="Its next minimum this setup can shoot whole from here, when tonight's "
        "cannot; null: tonight's can, or none found in a year."
    )
