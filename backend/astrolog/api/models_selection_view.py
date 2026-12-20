"""The Selection page for the chosen nights, ready for the screen (`selezione.md`, C4)."""

from typing import Any

from pydantic import BaseModel, Field

from .models_selection import RuleOut, SelectionFrameOut, SelectionGroupOut


class NightOut(BaseModel):
    """A night of the Selection's calendar with how many frames it has."""

    date: str = Field(description="The evening's date, in the site's time zone.")
    frames: int


class TabOut(BaseModel):
    """A filter tab: filter, exposure, gain, offset, binning; the flags say what tells it apart."""

    key: str = Field(description="The tab's key for `GET /frames`.")
    filter_name: str | None
    passband: str | None
    exposure_s: float | None
    gain: Any
    offset: Any
    binning: Any
    frames: int
    shows_exposure: bool = Field(description="Another tab of the same filter has another one.")
    shows_gain: bool
    shows_offset: bool
    shows_binning: bool
    groups: list[str] = Field(description="The groups' keys, one per object and setup.")


class SummaryRowOut(TabOut):
    """A filter tab's row in a summary block: frames and seconds kept against the total."""

    kept: int
    kept_s: float
    total_s: float


class BlockOut(BaseModel):
    """The Selection's summary for one object and setup: a row per filter tab."""

    object_name: str
    object_key: str
    setup_name: str | None
    rows: list[SummaryRowOut]


class FilterCountOut(BaseModel):
    """How many frames to discard in one filter."""

    filter_name: str | None
    frames: int


class SelectionFolderOut(BaseModel):
    """A folder holding frames of the Selection: its path, frames, size and the frames' ids."""

    path: str | None = Field(description="The folder as the user finds it; null: no file known.")
    frames: int
    size_bytes: int
    frame_ids: list[int]


class DiscardFolderOut(SelectionFolderOut):
    """A folder with frames to discard, and where Sposta would move them."""

    to: str | None = Field(description="Where Sposta takes it: `<root>/scartate/<same path>`.")


class AsideFolderOut(SelectionFolderOut):
    """A 'scartate' folder with frames already moved, and where they came from."""

    came_from: str | None = Field(description="Where Riporta indietro takes it back.")


class DiscardOut(BaseModel):
    """The frames to discard and not moved yet: count, time, size, by hand, per filter, folders."""

    frames: int
    seconds: float
    size_bytes: int
    by_hand: int
    by_filter: list[FilterCountOut]
    frame_ids: list[int]
    folders: list[DiscardFolderOut]


class RemainOut(BaseModel):
    """What stays after the discard: frames kept and their time, against every frame chosen."""

    frames: int = Field(description="Kept, by hand and not measured included.")
    seconds: float
    total_s: float = Field(description="Every frame of the choice, 'scartate' included.")
    total_frames: int = Field(description="Every frame of the choice, 'scartate' included.")
    not_measured: int


class AsideOut(BaseModel):
    """The frames already moved to 'scartate': count, size, ids and their folders."""

    frames: int
    size_bytes: int
    frame_ids: list[int]
    folders: list[AsideFolderOut]


class ProjectGoalOut(BaseModel):
    """A filter's goal of a project, every panel together."""

    filter_name: str | None
    passband: str | None
    goal_s: float


class ProjectChoiceOut(BaseModel):
    """A project in progress for the board's dropdown: names, goals per filter, frames held."""

    id: int
    name: str | None = Field(description="The user's name for it; null: the object's.")
    object_name: str
    common_name: str | None
    rig_title: str | None = Field(description="Its setup, as Progetti writes it; null: gone.")
    frames: int
    goals: list[ProjectGoalOut]


class ProjectFilterOut(ProjectGoalOut):
    """A filter's bar under the ring: kept seconds against its goal."""

    kept_s: float
    done_pct: int | None = Field(description="Rounded, never 100 before the goal.")


class ProjectProgressOut(BaseModel):
    """The ring of the project chosen (board `PC`): kept hours against the goal, per filter."""

    id: int
    name: str | None
    object_name: str
    common_name: str | None
    goal_s: float | None = Field(description="Null: the project has no goal written.")
    kept_s: float
    total_s: float = Field(description="Every frame of the project, the ones to discard too.")
    not_kept: int = Field(description="Frames to discard or already in 'scartate'.")
    done_pct: int | None = Field(description="As Progetti counts it; null without a goal.")
    goal_reached: bool
    filters: list[ProjectFilterOut] = Field(description="Only the filters with a goal.")


class SelectionViewOut(BaseModel):
    """Answer of `GET /selection/view`: calendar, summary, discard, remain, set aside, tabs."""

    nights: list[NightOut] = Field(description="Every night with frames, for the calendar.")
    chosen: list[str] = Field(
        description="The nights shown; none asked: the last one; from a project, all of its."
    )
    projects: list[ProjectChoiceOut] = Field(description="The projects in progress.")
    project: ProjectProgressOut | None = Field(description="The project asked; null: nights.")
    blocks: list[BlockOut]
    discard: DiscardOut
    remain: RemainOut
    aside: AsideOut
    tabs: list[TabOut] = Field(description="The filter tabs, in the filters' order.")


class ChartFrameOut(SelectionFrameOut):
    """A frame on a tab's chart, with the key of the group it belongs to."""

    group: str = Field(description="The key of the frame's group.")


class ChartGroupOut(SelectionGroupOut):
    """A group on a tab's chart, with its discard rows."""

    rules: list[RuleOut] = Field(description="Its rows, the draft's when there is one.")


class SelectionChartOut(BaseModel):
    """Answer of `GET /selection/frames`: a filter tab's groups and frames in the chosen nights."""

    groups: list[ChartGroupOut]
    frames: list[ChartFrameOut] = Field(description="By start time.")
