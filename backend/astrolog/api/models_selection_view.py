"""The Selection page for the chosen nights, ready for the screen (`selezione.md`, C4)."""

from typing import Any

from pydantic import BaseModel, Field

from .models_selection import RuleOut, SelectionFrameOut, SelectionGroupOut


class NightOut(BaseModel):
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
    kept: int
    kept_s: float
    total_s: float


class BlockOut(BaseModel):
    object_name: str
    object_key: str
    setup_name: str | None
    rows: list[SummaryRowOut]


class FilterCountOut(BaseModel):
    filter_name: str | None
    frames: int


class SelectionFolderOut(BaseModel):
    path: str | None = Field(description="The folder as the user finds it; null: no file known.")
    frames: int
    size_bytes: int
    frame_ids: list[int]


class DiscardFolderOut(SelectionFolderOut):
    to: str | None = Field(description="Where Sposta takes it: `<root>/scartate/<same path>`.")


class AsideFolderOut(SelectionFolderOut):
    came_from: str | None = Field(description="Where Riporta indietro takes it back.")


class DiscardOut(BaseModel):
    frames: int
    seconds: float
    size_bytes: int
    by_hand: int
    by_filter: list[FilterCountOut]
    frame_ids: list[int]
    folders: list[DiscardFolderOut]


class RemainOut(BaseModel):
    frames: int = Field(description="Kept, by hand and not measured included.")
    seconds: float
    total_s: float = Field(description="Every frame of the choice, 'scartate' included.")
    total_frames: int = Field(description="Every frame of the choice, 'scartate' included.")
    not_measured: int


class AsideOut(BaseModel):
    frames: int
    size_bytes: int
    frame_ids: list[int]
    folders: list[AsideFolderOut]


class SelectionViewOut(BaseModel):
    nights: list[NightOut] = Field(description="Every night with frames, for the calendar.")
    chosen: list[str] = Field(description="The nights shown; none asked: the last one.")
    blocks: list[BlockOut]
    discard: DiscardOut
    remain: RemainOut
    aside: AsideOut
    tabs: list[TabOut] = Field(description="The filter tabs, in the filters' order.")


class ChartFrameOut(SelectionFrameOut):
    group: str = Field(description="The key of the frame's group.")


class ChartGroupOut(SelectionGroupOut):
    rules: list[RuleOut] = Field(description="Its rows, the draft's when there is one.")


class SelectionChartOut(BaseModel):
    groups: list[ChartGroupOut]
    frames: list[ChartFrameOut] = Field(description="By start time.")
