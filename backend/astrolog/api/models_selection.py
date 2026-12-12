"""The Selection of frames, ready for the screen (`docs/domini/selezione.md`)."""

from typing import Any, Literal

from pydantic import BaseModel, Field

from ..selection.files import Reason
from ..selection.formula import Measure, Problem
from ..selection.preview_read import PreviewReason, PreviewState
from ..selection.rules import Comparison, Kind, Origin

FrameState = Literal["kept", "discard", "kept_by_hand", "discard_by_hand", "not_measured"]
Silent = Literal["few_frames", "no_dispersion", "no_values"]


class SelectionGroupOut(BaseModel):
    """A selection group (object, setup, filter, exposure, camera settings), discard counts."""

    key: str = Field(description="The group's key for the other routes; it stays across rewrites.")
    object_key: str
    object_name: str
    setup_name: str | None
    filter_name: str | None = Field(description="Null: frames without a filter.")
    exposure_s: float | None
    gain: Any
    offset: Any
    binning: Any
    frames: int
    measured: int
    discard: int = Field(description="To discard, by the rows, the formula or the hand.")
    discard_by_rules: int = Field(
        description="By the rows and the formula, hand and scartate apart."
    )
    draft_discard: int | None = Field(description="What the draft would discard; null: no draft.")
    has_draft: bool
    arcsec: bool = Field(description="FWHM and HFD in arcseconds; false: in px, no sky scale.")
    floor_arcsec: float | None = Field(description="The setup's F; null in px or no aperture.")


class RuleStartOut(BaseModel):
    """A discard row's starting setting, the app's or a setup's: on, kind, comparison, amount."""

    enabled: bool
    kind: Kind
    comparison: Comparison
    amount: float


class RuleOut(BaseModel):
    """A group's discard row on one measure: its setting, written bound, frames it takes, origin."""

    measure: Measure
    enabled: bool
    kind: Kind
    comparison: Comparison
    amount: float = Field(description="k in Qn, or the value.")
    origin: Origin
    bound: float | None = Field(description="The written bound; null when off or silent.")
    silent: Silent | None
    discards: int = Field(description="Frames of the group this row takes, at limit apart.")
    setup: RuleStartOut = Field(description="The setup and filter's start, for Ripristina.")
    changed: bool = Field(description="Changed for this group: not the setup's start.")
    below_floor: bool = Field(description="FWHM by value under the setup's F: it takes them all.")


class ExpressionOut(BaseModel):
    """The discard formula that holds for a group: text, on or off, the layer it comes from."""

    text: str
    enabled: bool
    origin: Origin


class StatOut(BaseModel):
    """A group's statistics of one measure: median, Qn dispersion, minimum, maximum, count."""

    measure: Measure
    median: float
    dispersion: float | None = Field(description="Qn; null under 10 frames or all equal.")
    minimum: float
    maximum: float
    n: int


class VerdictOut(BaseModel):
    """A row or the formula that takes a frame, to discard or only at the limit; value and bound."""

    rule: str = Field(description="The row's measure, or `formula`.")
    comparison: Comparison | None = Field(description="The row's; null for the formula.")
    at_limit: bool
    value: float | None
    bound: float | None


class PreviewOut(BaseModel):
    """Whether a frame's preview pictures are ready, coming later or never, and why."""

    state: PreviewState = Field(description="ready: `own` and `tiles` served; later: not yet.")
    reason: PreviewReason | None = Field(description="Why never, with state none; else null.")
    same: PreviewState = Field(description="The 'same for all' picture on the group's curve.")


class SelectionFrameOut(BaseModel):
    """A frame of a selection group: state, verdicts now and under the draft, measures, preview."""

    id: int
    name: str | None
    night: str | None = Field(description="The evening's date, in the site's time zone.")
    start: str | None
    state: FrameState
    in_scartate: bool = Field(description="Moved to 'scartate' by the app; it wins over the state.")
    verdicts: list[VerdictOut]
    draft_state: FrameState | None
    draft_verdicts: list[VerdictOut]
    values: dict[str, float] = Field(description="The chart's measures the frame has.")
    preview: PreviewOut = Field(description="Its pictures at /frames/{id}/preview/{view}.")


class SelectionGroupDetailOut(BaseModel):
    """Answer of `GET /selection/group`: one group, its rows, formula, statistics, all frames."""

    group: SelectionGroupOut
    rules: list[RuleOut] = Field(description="The draft's when there is one, in the board's order.")
    expression: ExpressionOut | None = Field(description="The formula that holds, null: none.")
    expression_discards: int = Field(description="Frames the formula takes, the draft's if any.")
    stats: list[StatOut]
    frames: list[SelectionFrameOut]


class ChoiceIn(BaseModel):
    """Request to discard or keep one frame by hand, or to give it back to the rows."""

    choice: Literal["discard", "keep"] | None = Field(description="Null takes the hand back.")


class ChoiceOut(BaseModel):
    """Answer of a hand choice on a frame: the frame and its state now."""

    frame_id: int
    state: FrameState


class RuleIn(BaseModel):
    """A discard row as sent, for a group's draft or a setup's start: measure, kind, comparison."""

    measure: Measure
    enabled: bool
    kind: Kind
    comparison: Comparison
    amount: float


EXPRESSION_LENGTH = 2000  # [T] a formula of a hundred rows still fits; the parser stays bounded


class ExpressionIn(BaseModel):
    """A discard formula as sent: its text and whether it is on."""

    text: str = Field(max_length=EXPRESSION_LENGTH)
    enabled: bool


class DraftIn(BaseModel):
    """Request replacing a group's draft: its rows and, if sent, its formula."""

    rules: list[RuleIn] = Field(max_length=len(Measure))
    expression: ExpressionIn | None = Field(description="The formula; null leaves it as it is.")


class ExpressionCheckOut(BaseModel):
    """Answer of checking a formula while typed: the problem and its word, or no problem."""

    problem: Problem | None = Field(description="Why it does not read; null: it reads.")
    word: str


class ExpressionRefusal(BaseModel):
    """422 detail for a formula that does not read: the board's problem and its word."""

    code: Literal["expression"]
    problem: Problem
    word: str


MAX_FRAMES = 100_000  # [T] a whole archive in one gesture; the body stays a few MB


class FramesIn(BaseModel):
    """Request naming the frames whose files to move, return or plan the deletion of."""

    frame_ids: list[int] = Field(min_length=1, max_length=MAX_FRAMES)


class FrameFailureOut(BaseModel):
    """A frame whose files did not all move or go, with the reason."""

    frame_id: int
    reason: Reason = Field(description="Why its files did not all go; the ones gone stay gone.")


class FilesOutcomeOut(BaseModel):
    """Answer of moving, returning or deleting frames' files: done, failed, size, folders."""

    done: list[int] = Field(description="Frames all of whose files went.")
    failed: list[FrameFailureOut]
    size_bytes: int
    folders: int = Field(description="The folders the files left.")
    to_trash: int = Field(description="Elimina: frames in the trash; the other done ones are gone.")
    forever: int = Field(description="Elimina: frames gone for good, without the trash.")


class RootTrashIn(BaseModel):
    """For one registered folder: whether its deleted files go to the trash or are gone for good."""

    root_id: int
    trash: bool


class DeleteIn(FramesIn):
    """Request to delete frames in 'scartate', with each folder's trash as the plan showed it."""

    trash: list[RootTrashIn] = Field(description="The trash of each root as confirmed.")


class DeletionFolderOut(BaseModel):
    """One 'scartate' folder in a deletion plan: its frames, their size, whether it has a trash."""

    root_id: int
    path: str = Field(description="The folder in 'scartate', as the user finds it.")
    frames: int
    size_bytes: int
    trash: bool


class DeletionPlanOut(BaseModel):
    """What Elimina would delete, for the confirmation: frames, size, folders, trash per root."""

    frames: list[int] = Field(description="Those in 'scartate': only they are deleted.")
    size_bytes: int
    folders: list[DeletionFolderOut]
    trash: list[RootTrashIn] = Field(description="Each root: the computer's trash is there.")
    forever: int = Field(description="Frames with a file where there is no trash: gone for good.")
