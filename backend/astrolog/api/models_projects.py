"""Project shapes (planner.md, "La pagina Progetti"): numbers ready for the screen, words left to
it. A project's name is its object and its rig, never written."""

from typing import Literal

from pydantic import BaseModel, Field

Group = Literal["running", "waiting", "stalled", "finished"]
Shooting = Literal["broadband", "mixed", "narrowband"]


class Framing(BaseModel):
    """Centre of the field or of the mosaic, J2000; angle from North through East, 0-180."""

    ra_deg: float = Field(ge=0, lt=360)  # [T] the sky's own bounds
    dec_deg: float = Field(ge=-90, le=90)  # [T]
    rotation_deg: float = Field(ge=0, lt=180)  # [P ADR 0023] a field turned 180 is the same
    cols: int = Field(default=1, ge=1, le=20)  # [T] a guard, not a rule
    rows: int = Field(default=1, ge=1, le=20)  # [T]
    # [C N.I.N.A. Framing Assistant: overlapPercentage = 0.2]
    overlap_pct: float = Field(default=20, ge=0, lt=100)


class GoalIn(BaseModel):
    filter: str | None = Field(description="The filter's name as Gear shows it; null: no filter.")
    panel: int = Field(default=0, ge=0, description="0 the whole field, else the mosaic panel.")
    goal_s: float | None = Field(default=None, gt=0)
    exposure_s: float | None = Field(default=None, gt=0)


class ProjectCreate(BaseModel):
    catalog_slug: str = Field(min_length=1)
    rig_id: int
    framing: Framing | None = None
    goals: list[GoalIn] = Field(default_factory=list)


class ProjectEdit(BaseModel):
    """Sent wins, even empty; not sent stays. `framing` null clears it: frames count by name."""

    rig_id: int | None = None
    framing: Framing | None = None
    goals: list[GoalIn] | None = None
    finished: bool | None = None
    confirm: bool = Field(
        default=False,
        description="Save even if hours already shot would stop counting (409 hours_would_drop).",
    )


class FilterHours(BaseModel):
    filter_key: str = Field(description="'' for frames without a filter.")
    filter_name: str | None = Field(description="Gear's name; null: no filter row has that key.")
    passband: str | None
    panel: int
    done_s: float
    frames: int
    goal_s: float | None
    exposure_s: float | None


class NextNight(BaseModel):
    night_date: str
    visible_s: int


class Stalled(BaseModel):
    since: str = Field(description="The last counted night, or the creation, as YYYY-MM-DD.")
    first_month: str = Field(description="The good months that passed empty, YYYY-MM.")
    last_month: str


class ProjectRow(BaseModel):
    id: int
    catalog_slug: str
    object_name: str
    common_name: str | None
    rig_id: int | None = Field(description="Null when no rig has its key any more.")
    rig_title: str | None
    group: Group
    done_s: float = Field(description="Hours of frames that count, every panel and filter.")
    goal_s: float | None = Field(
        description="Sum of the goals per filter; a mosaic's panels replace it only when all are"
        " declared. Null: no goal written."
    )
    missing_s: float | None = Field(description="Goal minus done, never under 0.")
    goal_reached: bool
    last_night: str | None
    next_night: NextNight | None = Field(description="Running only; null without a home site.")
    back_month: int | None = Field(description="Waiting: the month it comes back; null: never.")
    stalled: Stalled | None
    finished_at: str | None
    framing: Framing | None


class ProjectList(BaseModel):
    projects: list[ProjectRow]
    home_site: str | None = Field(description="Null: no home site, so no good months.")


class ProjectNight(BaseModel):
    night_id: int
    night_date: str
    site: str
    integration_s: float
    frames: int
    shooting: Shooting | None = Field(description="Null without Moon, zone or dark.")


class ProjectMonth(BaseModel):
    month: int
    visible_s: int
    good: bool


class ProjectMeasures(BaseModel):
    frames: int = Field(description="Frames with at least one of the four.")
    fwhm_arcsec: float | None
    fwhm_px: float | None
    eccentricity: float | None
    sqm: float | None


class ProjectDetail(ProjectRow):
    filters: list[FilterHours]
    nights: list[ProjectNight]
    months: list[ProjectMonth]
    measures: ProjectMeasures | None


class ProjectDeleted(BaseModel):
    project_id: int
    deleted: bool
