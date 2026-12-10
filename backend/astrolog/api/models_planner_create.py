"""Crea of the Planner (planner.md, "Crea"; tavola v84 Planner:916-993): the proposal ready for
the screen; the page sends it back as it changes, and saves through `/projects`."""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..spine.planner_create import Scheme
from ..spine.project_panels import MOSAIC_MAX
from .models_planner_frame import TrialIn
from .models_projects import Priority


class FilterRowIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    filter: str | None = Field(
        min_length=1,
        max_length=200,  # [T] a guard
        description="Gear's name; the trial setup's rows: the passband; null: no filter.",
    )
    goal_s: float | None = Field(None, gt=0, description="Per panel; null: to write.")
    exposure_s: float | None = Field(None, gt=0, description="Null: the start of Impostazioni.")
    gain: int | None = Field(
        None,
        ge=0,
        description="Null: as in N.I.N.A.; gain, offset and binning all left out: "
        "Impostazioni > N.I.N.A. (a row just added).",
    )
    offset: int | None = Field(None, ge=0)
    binning: int | None = Field(None, ge=1, le=4)  # [T] a guard, as the schema
    frames: int | None = Field(
        None,
        ge=1,
        le=10000,  # [T] a guard
        description="Stars (tavola v93 Planner:965): the goal is frames x exposure.",
    )


class CreateIn(BaseModel):
    """One of `rig_id` and `trial`."""

    model_config = ConfigDict(extra="forbid")

    rig_id: int | None = None
    trial: TrialIn | None = None
    camera: Literal["mono", "color"] = Field(
        "mono", description="The trial setup's camera (tavola v84:954); a rig knows its own."
    )
    scheme: Scheme | None = Field(None, description="Null: the project's, else the suggested.")
    filters: list[FilterRowIn] | None = Field(
        None,
        max_length=64,  # [T] a guard
        description="The rows as the page shows them; null: the proposal.",
    )
    stars: bool | None = Field(None, description="Null: on if the project has star rows.")
    star_filters: list[FilterRowIn] | None = Field(None, max_length=64)  # [T] a guard
    cols: int | None = Field(
        None, ge=1, le=MOSAIC_MAX, description="Null: the project's, else the frames' grid."
    )
    rows: int | None = Field(
        None, ge=1, le=MOSAIC_MAX, description="Null: the project's, else the frames' grid."
    )

    @model_validator(mode="after")
    def _one_setup(self) -> Self:
        if (self.rig_id is None) == (self.trial is None):
            raise ValueError("serve rig_id oppure trial, uno solo")
        return self


class SchemeOut(BaseModel):
    scheme: Scheme
    offered: bool = Field(description="The setup has every filter of it.")


class CreateFilter(BaseModel):
    name: str
    passband: str


class CreateRow(BaseModel):
    filter_name: str | None = Field(description="Null: no filter, sent back as `filter` null.")
    filter_key: str
    passband: str
    band: Literal["broad", "narrow"]
    goal_s: float | None = Field(description="Per panel; null: 'senza obiettivo'.")
    exposure_s: float
    gain: int | None
    offset: int | None
    binning: int | None
    done_s: float = Field(description="Every panel; stars: 0, the hours count by filter.")
    frames_left: int | None = Field(description="Frames still to shoot, every panel.")
    done_pct: int | None = Field(
        description="Done over the goal of every panel, as the project's; null without a goal."
    )
    reached: bool = Field(description="Done reached the goal: 'obiettivo raggiunto'.")
    left_s: float | None = Field(
        description="Goal of every panel less done, never under 0: 'mancano'; null without a goal."
    )
    added_by_hand: bool = Field(description="Outside the scheme: 'aggiunto a mano'.")
    start_gain: int | None = Field(
        description="Impostazioni > N.I.N.A. for this camera and band: a row that differs reads "
        "'cambiati per questo progetto' (tavola v93 Planner:961)."
    )
    start_offset: int | None
    start_binning: int | None


class CreateStart(BaseModel):
    """'Partenza da Impostazioni > Planner'."""

    hours_min: int
    broad_s: int
    narrow_s: int


class PlannerCreate(BaseModel):
    schemes: list[SchemeOut]
    scheme: Scheme
    filters: list[CreateRow]
    stars: bool
    star_filters: list[CreateRow]
    star_frames: int | None = Field(
        description="Frames of each star filter, per panel: '20 frame ciascuno'; null: no stars."
    )
    stars_s: float = Field(description="The star rows' hours, every panel.")
    star_title: str | None = Field(
        description="'Baader R, G, B': the names, a shared brand once; null: no filter."
    )
    stars_missing: list[str] = Field(
        description="On, mono, no rows: the R, G, B the setup lacks, 'mancano G, B'; [] else."
    )
    addable: list[CreateFilter] = Field(description="The setup's filters not in the rows.")
    others: list[CreateFilter] = Field(description="'Tutti i filtri': Gear's others.")
    panels: int
    total_s: float | None = Field(description="Goal of every panel; null: none written.")
    done_s: float
    left_s: float
    nights: int | None = Field(description="Nights of the best month for what is to do.")
    best_month: int | None
    sky: Literal["known", "not_rising", "unknown"]
    start: CreateStart
    name_default: str
    priority: Priority
    project_id: int | None = Field(description="This object and setup's project: saving updates.")
    other_setups: list[str] = Field(description="Setups of this object's other projects.")
    can_save: bool
    reason: Literal["trial", "no_hours", "no_goal"] | None
