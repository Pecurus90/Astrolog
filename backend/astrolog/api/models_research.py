"""Shapes of the Ricerca routes (ricerca.md, "Stanotte"): the night's plan of the minima, its
actions, and a star looked for by name."""

from typing import Literal

from pydantic import BaseModel, Field

from ..spine.night_plan import Action
from .models_night_plan import AltitudePoint, Flip, SharedPlan


class ResearchAsk(BaseModel):
    """The page's ask: which plan, which action, and what the action needs."""

    setup_id: int | None = Field(default=None, ge=1)
    site_id: int | None = None
    night_id: str | None = Field(default=None, description="AAAA-MM-GG; absent: tonight.")
    action: Action = Field(
        default=Action.OPEN, description="`put` is refused, 422 `fixed_hour`: an event has its own."
    )
    block_id: str | None = Field(default=None, description="remove, exposure.")
    star_id: int | None = Field(default=None, description="add: the proposal's star.")
    cycle: int = Field(default=0, description="add: the proposal's minimum.")
    exposure_s: float | None = Field(
        default=None, description="exposure: for this night; null: back to the computed one."
    )


class Series(BaseModel):
    """A planned series: one star's minimum at its predicted hour, never moved."""

    id: str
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
    """A proposal: a star's minimum tonight."""

    star_id: int
    cycle: int
    name: str
    minimum: str
    mag_max: float = Field(description="Out of eclipse, the brightest.")
    mag_min: float = Field(description="At the minimum.")
    last_year: int = Field(description="Of the last minimum measured: the oldest come first.")
    planned: bool
    clash: Clash | None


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
        description="The least followed star first; without those already shot whole."
    )
    dropped: int = Field(description="Saved minima no longer whole tonight.")


class StarFound(BaseModel):
    """'Aggiungi oggetto': what the list says of a name."""

    name: str | None = Field(description="As the list writes it; null: not in the list.")
    done: str | None = Field(description="The last night its series was shot whole.")
    tonight: Minimum | None = Field(description="Its minimum of tonight, whole.")
    miss: Literal["no_minimum", "day", "low", "base", "flip", "exposure"] | None = Field(
        description="Why it is not there tonight: none that night, not all in the dark, too low, "
        "under half an hour of base, the flip in it, too bright or too faint."
    )
    minimum: str | None = Field(description="With `miss`, the minimum it speaks of.")
    next: str | None = Field(
        description="Its next minimum this setup can shoot whole from here, when tonight's "
        "cannot; null: tonight's can, or none found in a year."
    )
