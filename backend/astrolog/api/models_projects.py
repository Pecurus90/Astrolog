"""Project shapes (planner.md, "La pagina Progetti"): numbers ready for the screen, words left to
it. A project's name is its object unless the user writes one."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from ..levels import SamplingClass
from ..spine.planner_create import GOAL_STEP_S
from ..spine.project_panels import MOSAIC_MAX
from ..vocab.filters import Shooting
from .models_archive import ArchivePreview
from .models_counts import Counted

Group = Literal["running", "waiting", "stalled", "finished"]


class Framing(BaseModel):
    """Centre of the field or of the mosaic, J2000; angle from North through East, 0-180."""

    ra_deg: float = Field(ge=0, lt=360)  # [T] the sky's own bounds
    dec_deg: float = Field(ge=-90, le=90)  # [T]
    # [P ADR 0023] a field turned 180 is the same
    rotation_deg: float = Field(ge=0, lt=180, description="North through East, 0-180.")
    cols: int = Field(default=1, ge=1, le=MOSAIC_MAX)
    rows: int = Field(default=1, ge=1, le=MOSAIC_MAX)
    # [C N.I.N.A. Framing Assistant: overlapPercentage = 0.2]
    overlap_pct: float = Field(default=20, ge=0, lt=100)


Priority = Literal["high", "medium", "low"]
Role = Literal["light", "stars"]
# [T] 120: a guard, not a rule
_Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
ProjectName = Annotated[
    _Name | None,
    Field(description="Written in Modifica or the Planner, trimmed; null: the object's name."),
]


class Start(BaseModel):
    """A row's binning: Impostazioni > N.I.N.A.'s start, a goal row, a Crea row. Gain and offset
    are the camera's, in N.I.N.A.'s profile; binning null: as there."""

    binning: int | None = Field(default=None, ge=1, le=4)  # [T] a guard, as the schema


class GoalRow(Start):
    """One filter row of a project, as Crea and Progetti send it: one set of rules (#141)."""

    model_config = ConfigDict(extra="forbid")

    filter: str | None = Field(
        min_length=1,
        max_length=200,  # [T] a guard
        description="Gear's name; the trial setup's rows: the passband; null: no filter.",
    )
    goal_s: float | None = Field(None, gt=0, description="Per panel; null: to write.")
    exposure_s: float | None = Field(None, gt=0, description="Null: the start of Impostazioni.")


class GoalIn(GoalRow):
    """Binning not sent keeps what the row had: Modifica sends hours only."""

    panel: int = Field(default=0, ge=0, description="0 the whole field, else the mosaic panel.")


class GoalOut(BaseModel):
    """A saved row of Crea, as written: the Planner opens the project with it."""

    role: Role
    panel: int
    filter_key: str
    filter_name: str | None = Field(description="Gear's name; null: no filter row has that key.")
    passband: str | None
    goal_s: float | None
    exposure_s: float | None
    binning: int | None


class ProjectCreate(BaseModel):
    """Request to create a project: object, rig, optional name and framing, goal and star rows."""

    catalog_slug: str = Field(min_length=1)
    name: ProjectName = None
    rig_id: int
    framing: Framing | None = None
    goals: list[GoalIn] = Field(default_factory=list)
    stars: list[GoalIn] = Field(
        default_factory=list, description="'Frame per le stelle': no goal of the project."
    )
    priority: Priority = "medium"  # [P docs/domini/planner.md] Media, the board's start


class FilterGoal(BaseModel):
    """A filter's goal over the whole project, as the bar shows it: a mosaic's panels together."""

    filter_key: str = Field(description="As the bar's; '' without a filter.")
    goal_s: float = Field(gt=0)


class ProjectEdit(BaseModel):
    """Sent wins, even empty; not sent stays. `framing` null clears it: frames count by name."""

    hours: list[FilterGoal] | None = Field(
        default=None,
        description="Modifica's hours, the changed filters only: shared among the panels that "
        "count, exposures and the other filters as they were.",
    )

    name: ProjectName = None
    rig_id: int | None = None
    framing: Framing | None = None
    goals: list[GoalIn] | None = None
    stars: list[GoalIn] | None = Field(default=None, description="Sent: replaces the star rows.")
    stars_on: bool | None = Field(
        default=None,
        description="Modifica's Stelle: false drops the star rows; true with none writes Crea's.",
    )
    priority: Priority | None = None
    finished: bool | None = None
    confirm: bool = Field(
        default=False,
        description="Save even if hours already shot would stop counting (409 hours_would_drop).",
    )


class FilterHours(BaseModel):
    """A project's hours of one filter on one panel: done, frames, untimed, goal and exposure."""

    filter_key: str = Field(description="'' for frames without a filter.")
    filter_name: str | None = Field(description="Gear's name; null: no filter row has that key.")
    passband: str | None
    panel: int
    done_s: float
    frames: int
    untimed: int = Field(description="Its frames that do not say how long: they are not zero.")
    goal_s: float | None
    exposure_s: float | None


class FilterBar(BaseModel):
    """One filter over every panel: the list's bar and the card's "Per filtro"."""

    filter_key: str
    filter_name: str | None
    passband: str | None
    done_s: float
    untimed: int = Field(description="Its frames that do not say how long: they are not zero.")
    goal_s: float | None
    done_pct: int | None = Field(description="As the project's; the bar's width and its number.")
    frames: int = Field(description="Frames shot, every panel.")
    goal_frames: int | None = Field(
        description="Frames covering the goal at the plan's exposure, ceil; null without either."
    )
    exposure_s: float | None = Field(description="The plan's; null: none, or panels disagree.")


class PanelHours(BaseModel):
    """One mosaic panel's hours of a project, all filters: done, frames, goal, percent done."""

    panel: int = Field(ge=1)
    done_s: float
    frames: int
    untimed: int = Field(description="Its frames that do not say how long: they are not zero.")
    goal_s: float | None = Field(
        description="Its own goals; without any, the whole field's goal shared evenly; null: none."
    )
    done_pct: int | None = Field(description="As the project's, past 100 when past the goal.")


class NextNight(BaseModel):
    """A running project's next night with its object visible, and the seconds it stays visible."""

    night_date: str
    visible_s: int


class ProjectTonight(BaseModel):
    """Running only, at the home site: the Dashboard's row (planner.md, "La carta della
    Dashboard")."""

    night_date: str
    state: Literal["known", "no_forecast", "no_place"] = Field(
        description="known: exposure counted; no_forecast: no clouds for a visible hour;"
        " no_place: no home site, zone or centre (a moving body), so nothing below is known."
    )
    transit: str | None = Field(
        description="Upper culmination with the Sun below the horizon, ISO with the site's zone;"
        " null: by day or outside the night."
    )
    moon_deg: int | None = Field(description="Distance from the Moon at local midnight, 0-180.")
    visible_s: int | None = Field(description="Inside the allowed sky, above the minimum altitude.")
    exposure_s: int | None = Field(
        description="Transparency times the visible seconds, hour by hour: 'di posa stanotte'."
    )


# Declared superset: a mosaic is told by its panels before its bands (`spine/project_read.py`).
Kind = Literal["mosaic", Shooting.BROADBAND, Shooting.NARROWBAND, Shooting.MIXED]


class Stalled(BaseModel):
    """Why a project is stalled: good months passed with no night, since when and for how long."""

    since: str = Field(description="The last counted night, or the creation, as YYYY-MM-DD.")
    first_month: str = Field(description="The good months that passed empty, YYYY-MM.")
    last_month: str
    for_months: int = Field(description="Whole months from `since` to today: 'fermo da'.")


class NotFoundFilter(BaseModel):
    """A filter of the frames not found: Gear's name, its key without one; null: no filter."""

    filter_name: str | None
    passband: str | None


class NotFound(BaseModel):
    """A night whose announced frames no scan found, with their filters."""

    night_date: str | None = Field(description="Null: neither the plan nor the frame says it.")
    filters: list[NotFoundFilter]


class ProjectRow(BaseModel):
    """A project in the Progetti list: object, rig, group, hours against goals, season, tonight."""

    id: int
    catalog_slug: str
    name: str | None = Field(description="Written in Modifica; null: show the object's name.")
    object_name: str
    common_name: str | None
    rig_id: int | None = Field(description="Null when no rig has its key any more.")
    rig_title: str | None
    group: Group
    done_s: float = Field(description="Hours of frames that count, every panel and filter.")
    untimed: int = Field(
        description="Frames that count but do not say how long: `done_s` leaves them out (#141)."
    )
    provisional_s: float = Field(
        description="Announced by the N.I.N.A. plugin, not read by a scan yet: never in `done_s`."
    )
    not_found_s: float = Field(
        description="Announced, and the scan of their night did not find the files: to shoot again."
    )
    goal_s: float | None = Field(
        description="Sum of the goals per filter; a mosaic's panels replace it only when all are"
        " declared. Null: no goal written."
    )
    missing_s: float | None = Field(
        description="Hours missing per filter, summed: one filter's extra does not cover another."
    )
    over_s: float = Field(description="Done past the goal; 0 under it or without one.")
    done_pct: int | None = Field(
        description="Done over goal, rounded, 99 until the goal is reached; null without a goal."
    )
    goal_reached: bool
    bar: list[FilterBar] = Field(description="Per filter, most done first.")
    last_night: str | None
    next_night: NextNight | None = Field(description="Running only; null without a home site.")
    back_month: int | None = Field(description="Waiting: the month it comes back; null: never.")
    stalled: Stalled | None
    finished_at: str | None
    priority: Priority = Field(description="The list's first order, high first.")
    origin: Literal["planner", "first_reading"] = Field(
        description="first_reading: born from 'In corso' after the first reading."
    )
    framing: Framing | None
    kind: Kind | None = Field(
        description="A mosaic by its panels, else the goal filters' bands; null: no goal."
    )
    panel_count: int = Field(ge=1, description="Panels of the framing; 1 without a mosaic.")
    panels: list[PanelHours] = Field(description="Empty for a single field.")
    window_until_month: int | None = Field(
        description="Running: last good month of this season, 'finestra fino a'; null: no end."
    )
    tonight: ProjectTonight | None = Field(description="Running only.")
    goal_step_s: int = Field(default=GOAL_STEP_S, description="A goal stepper's step, as Crea's.")


class OffersOut(BaseModel):
    """The first reading's question, for the cards of Dashboard and Progetti (ADR 0052)."""

    asked: int = Field(
        description="Pairs of object and rig still to answer; 0 before the first reading and"
        " its sky are done."
    )
    later: bool = Field(description="'Decido dopo': the cards hide, Da confermare keeps it.")


class OffersLater(BaseModel):
    """Request to set 'Decido dopo' on the first reading's question (true) or reopen it (false)."""

    later: bool


class ProjectList(BaseModel):
    """Answer of `GET /projects`: every project, the home site, the first reading's question."""

    projects: list[ProjectRow]
    home_site: str | None = Field(description="Null: no home site, so no good months.")
    offers: OffersOut


class ProjectNight(Counted):
    """A night of the project, as `project_frames` wrote it (#141)."""

    night_id: int
    night_date: str
    site: str
    shooting: Shooting | None = Field(description="Null without Moon, zone or dark.")


class SkyMonth(BaseModel):
    """A month of the object's sky, the Planner's and a project's: one row (#141)."""

    month: int
    visible_s: int = Field(
        description="Above the Impostazioni's altitude in the dark, the 15th; in the nautical "
        "twilight too when every project of the object counts it (#141)."
    )
    good: bool


class ProjectMeasures(BaseModel):
    """The medians of a project's frames: FWHM, eccentricity, sky brightness, sampling class."""

    frames: int = Field(description="Frames with at least one of the four.")
    fwhm_arcsec: float | None
    fwhm_px: float | None
    eccentricity: float | None
    sqm: float | None
    sampling: SamplingClass | None = Field(description="Of the FWHM in px (ADR 0022).")


class ProjectDetail(ProjectRow):
    """A project's card: its row plus hours per filter, nights, saved plan, months, measures."""

    filters: list[FilterHours]
    unplaced_frames: int = Field(
        description="A mosaic's frames in no panel: '{n} frame senza pannello: non risolti.'"
    )
    nights: list[ProjectNight]
    not_found: list[NotFound] = Field(description="Of `not_found_s`: which nights and filters.")
    plan: list[GoalOut] = Field(description="Crea's rows as saved, light first.")
    months: list[SkyMonth]
    measures: ProjectMeasures | None
    picture: ArchivePreview | None = Field(
        description="The card's picture: the Archive's photo of the object with this rig's optics"
        " and camera; null: none was put."
    )


class ProjectDeleted(BaseModel):
    """Answer of deleting a project: its id; its frames stay in the archive."""

    project_id: int
    deleted: bool
