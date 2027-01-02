"""Spine shapes. "Don't know" is a coded field, never a silent null; archive row lists are paged
(`Page`), an action's answer is not. Each domain keeps its models in its own `models_*` file."""

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field

from ..clock import RelativeDay
from .models_page import Page


class Health(BaseModel):
    """Answer of `GET /api/health`: the service is up, with API version, table count and catalog."""

    status: Literal["ok"]
    api_version: str
    schema_tables: int
    data_root: str | None
    catalog_entries: int
    catalog_version: str | None


class PathInfo(BaseModel):
    """How paths are written on the server's machine, and the confined data root if there is one."""

    family: Literal["windows", "posix"]
    data_root: str | None


class FolderCreate(BaseModel):
    """Request to register a folder of frames: its path, a name, the folders it replaces."""

    root_path: str = Field(min_length=1)
    name: str | None = None
    replaces: list[int] = Field(
        default_factory=list,
        description="The ids of the registered folders inside root_path the user agreed to"
        " replace, as the 409 `folder_contains` listed them; any other list asks again.",
    )


class PathProbe(BaseModel):
    """Request to look at a path before registering it: `POST /folders/probe`."""

    root_path: str = Field(min_length=1)


class MoveCheck(StrEnum):
    """Whether the probed place is a registered folder moved there."""

    FOUND = "found"
    NONE = "none"
    PLACE_UNREACHABLE = "place_unreachable"
    OUT_OF_TIME = "out_of_time"


class MovedFrom(BaseModel):
    """The registered folder whose files a probed path holds: its id and its old root."""

    id: int
    root_path: str


class Overlapping(BaseModel):
    """A registered folder the probed one holds or sits inside, with its present frames."""

    id: int
    root_path: str
    frames: int


class ProbeOut(BaseModel):
    """What a probed path is: reachable, FITS counted, overlapping folders, a moved folder found."""

    root_path: str
    reachable: bool
    listed: bool = Field(
        description="Already an active folder, however written: adding it is refused (409"
        " `folder_exists`)."
    )
    inside: Overlapping | None = Field(
        description="The active folder this one sits inside: its files are read already, adding it"
        " is refused (409 `folder_inside`). None: inside no folder."
    )
    holds: list[Overlapping] = Field(
        description="The active folders this one holds: adding it replaces them when `replaces`"
        " names these ids. Empty: it holds none."
    )
    fits_count: int | None = Field(
        description="None = not looked at (the folder is unreachable); never reported as 0."
    )
    complete: bool | None = Field(
        description="False = the count stopped at the time limit, or a subfolder did not answer:"
        " there may be more than fits_count."
    )
    moved_from: MovedFrom | None = Field(
        description="The registered folder these same files belonged to; set when moved_check is"
        " `found`."
    )
    moved_check: MoveCheck


class FolderMove(BaseModel):
    """Request to point a registered folder at its files' new place, or to check that place."""

    root_path: str = Field(min_length=1)


class MoveChecked(BaseModel):
    """Answer of a move check that passed: the path the move would write, nothing written yet."""

    root_path: str = Field(description="Canonical: the path `move` would write.")


class FolderEntry(BaseModel):
    """One subfolder in the folder browser: its name and the path to register."""

    name: str
    path: str = Field(description="The path to register, as it is.")


class BrowseOut(BaseModel):
    """One level of the server's folder browser: the path, its parent, its visible subfolders."""

    path: str
    parent: str | None = Field(description="None at the data root: there is no going higher.")
    folders: list[FolderEntry] = Field(description="The visible subfolders, sorted.")


class FolderOut(BaseModel):
    """A registered folder: root, name, whether it answers now, frames present, if it came back."""

    id: int
    name: str | None
    root_path: str
    created_at: str
    reachable: bool
    frames: int = Field(
        description="Positions present: comes from the database, so it holds with the disk "
        "detached too."
    )
    reactivated: bool = False


class FolderList(Page[FolderOut]):
    """The registered folders, paged: answer of `GET /folders`."""


class RetireOut(BaseModel):
    """Answer of retiring a folder: retired now or already, and the frames that stay."""

    folder_id: int
    retired: bool
    kept_frames: int


class ScanStarted(BaseModel):
    """The receipt of one folder's reading started by a scan: run id and folder id."""

    run_id: int
    folder_id: int


class FolderSkipped(BaseModel):
    """A folder the toolbar action did not read, with its reason: `root_unreachable` (the
    detached disk, the NAS switched off) or `scan_running` (another run is already reading it).

    It carries the **path** and not just the row id: that is what the user recognises, and the
    scan route already holds it for its pre-check. Without it the page would have to fetch the
    folder list and stitch two answers together right at the moment of the failure -- and for a
    user with more than a hundred folders they would not even match up."""

    folder_id: int
    root_path: str
    reason: Literal["root_unreachable", "scan_running"]


class ScanAllStarted(BaseModel):
    """What the "read them all" action did: the folders started, each with its receipt, and the
    ones skipped with their reason. Skipped folders are reported instead of vanishing: a
    detached disk is exactly what the user must know, and hiding it would make an incomplete
    scan look complete."""

    started: list[ScanStarted]
    skipped: list[FolderSkipped]


# The words of `pipeline/receipts` for why a file did not get in.
FileError = Literal["file_unreadable", "header_unreadable", "name_not_utf8", "internal_error"]


class FileNotRead(BaseModel):
    """A file a scan could not read, by its path under the root, with the reason code."""

    file: str = Field(
        description="Relative to the root; a name that is not UTF-8 carries `?` in place of the "
        "bad bytes."
    )
    reason: FileError


class ScanErrorList(Page[FileNotRead]):
    """The files a scan did not read, paginated: they can be thousands."""


StageState = Literal["not_run", "running", "stopped", "completed", "completed_with_errors", "error"]


class StageRecord(BaseModel):
    """One pipeline stage in the worker's snapshot: its state, progress, tallies, why it stopped."""

    name: str
    state: StageState
    current: int | None
    total: int | None
    tally: dict[str, Any]
    pct: int | None = Field(
        default=None, description="`current` of `total` in whole percent; `None` without both."
    )
    reason: str | None = Field(
        default=None,
        description="Why the stage stopped, when it stopped on its own: a code, never a sentence.",
    )


class WorkerSnapshot(BaseModel):
    """The background worker now: state, stage running, when it ran, every stage's record."""

    state: Literal["idle", "running", "stopped", "completed", "completed_with_errors", "error"]
    stage: str | None
    started_at: str | None = Field(
        description="None until it has ever started: never an invented instant."
    )
    ended_at: str | None
    ended_day: RelativeDay | None = Field(
        default=None,
        description="`ended_at`'s day by the home site's clock, as in `LastScanOut`; written only "
        "by `/pipeline/status`, `None` in the replies of the gestures.",
    )
    # no `error`: the exception's words go to the log; the page says `state: error` in its own
    stages: list[StageRecord]


class ScanEvent(BaseModel):
    """A scan progress event: the file being read and the counts so far."""

    current: int
    total: int
    file: str
    run_id: int
    folder_id: int
    since: str | None = Field(
        default=None, description="When this folder's reading began: the pace starts here."
    )
    found: int
    new: int
    unchanged: int
    duplicates: int
    missing: int
    skipped: int
    errors: int
    online_only: int


class ScanProgress(BaseModel):
    """The scan of the current run: what the page shows while it runs and when it ends."""

    state: StageState
    folder_id: int
    run_id: int
    last_event: ScanEvent | None
    remaining_s: int | None = Field(
        default=None,
        description="Seconds left for the folder being read, at the pace so far; `None` in the "
        "first minute, before any file and once the reading is over.",
    )
    first: bool = Field(
        default=False,
        description="No folder had ever ended a reading before this gesture: the archive is being "
        "read for the first time, and its counts are still growing.",
    )
    folder_path: str | None = Field(
        default=None,
        description="The root of the folder being read (of the last event, else of the last "
        "started); `None` once the folder is gone.",
    )


PipelineAction = Literal["start", "stop", "resume"]


class ScanTallyOut(BaseModel):
    """One folder's line of the last scan's receipt (Menu v139): its counts, and whether it is
    retired now, its frames kept in the archive."""

    path: str
    retired: bool
    new: int = Field(description="Frames that entered.")
    duplicates: int
    missing: int = Field(description="Files gone from the disk since the reading before.")
    skipped: int = Field(description="Files left out for a reason, online-only ones included.")
    not_read: int


class LastScanOut(BaseModel):
    """The newest gesture whose receipts have all closed, summed: the gear menu's last-scan line
    and its receipt (Menu v139)."""

    ended_at: str
    ended_day: RelativeDay | None = Field(
        default=None,
        description="`ended_at`'s civil day by the home site's clock, when it is today or "
        "yesterday; `None` for older days or without a site, and the page writes the date.",
    )
    new: int
    not_read: int = Field(description="Files the readings could not read (`errors`).")
    found: int = Field(description="FITS files seen, online-only ones included.")
    unchanged: int = Field(description="Files already in the archive, read again or not.")
    duplicates: int = Field(description="Files of a frame already here.")
    missing: int = Field(description="Files gone from the disk since the reading before.")
    skipped: int = Field(description="Files left out for a reason, online-only ones included.")
    folders: list[ScanTallyOut] = Field(description="Folder by folder, in the order read.")


class PipelineStatus(BaseModel):
    """Answer of `GET /pipeline/status`: worker, scan running, frames waiting, the button's verb."""

    last_scan: LastScanOut | None = Field(
        default=None, description="`None` before any gesture has ended."
    )
    worker: WorkerSnapshot
    scan: ScanProgress | None
    pending: dict[str, int] = Field(description="Per stage: how many frames are still missing.")
    action: PipelineAction = Field(
        description="The button's verb, decided here and not in the page: start / stop / resume."
    )


LeftOutReason = Literal[
    "unchanged",
    "duplicates",
    "calibration",
    "rewritten",
    "not_supported",
    "still_writing",
    "online_only",
]


class LeftOutCount(BaseModel):
    """How many files found by a scan stayed out for one reason (unchanged, duplicate, ...)."""

    reason: LeftOutReason
    count: int


class DirLeftOut(BaseModel):
    """A subfolder a scan did not enter, because unreadable or hidden."""

    path: str
    why: Literal["unreadable", "hidden"]


class ScanProgressOut(BaseModel):
    """Progress of a running scan: files read of the folder's total, and the percent."""

    read: int
    total: int
    pct: int


class ScanOut(BaseModel):
    """One scan as the user made it: a gesture, however many folders it read (Impostazioni,
    Scansioni, tavola v82)."""

    id: int = Field(description="The gesture's first receipt: `GET /scans/{id}/unread`.")
    started_at: str
    started_day: RelativeDay | None = Field(
        description="`started_at`'s day by the home site's clock, as in `LastScanOut`."
    )
    duration_s: float | None = Field(description="None while it runs or left open.")
    outcome: Literal["completed", "stopped", "blocked", "running"] = Field(
        description="`stopped` by the user; `blocked` by a fault, or left open by a process that "
        "died. Worst first across the folders."
    )
    reason: Literal["root_unreachable", "internal_error", "database_error", "left_open"] | None = (
        Field(description="Why it is `blocked`; None otherwise.")
    )
    reason_folder: str | None = Field(description="The folder the reason is about.")
    folders: list[str]
    new: int = Field(description="Frames that entered.")
    gone: int = Field(description="Files no longer in their folder, those moved inside it aside.")
    left_out: list[LeftOutCount] = Field(description="Files found that did not enter; no zeros.")
    dirs_left_out: list[DirLeftOut]
    unread: int = Field(description="Files that could not be read.")
    unread_files: list[FileNotRead] = Field(description="The first ones, folder by folder.")
    unread_kept: bool = Field(
        description="False when the list of a receipt is no longer kept (only the last scan of "
        "each folder keeps it): `unread_files` is then partial and the rest is not asked."
    )
    progress: ScanProgressOut | None = Field(
        description="While it runs: files read of the folder being read, once it knows its total."
    )
    can_retry: bool = Field(
        description="The newest scan, blocked, with the worker idle: the page offers Riprova, "
        "which is the gear menu's gesture (`PipelineStatus.action`)."
    )


class ScanList(Page[ScanOut]):
    """The scans as the user made them, paged: answer of `GET /scans`."""


class WorkerOut(BaseModel):
    """Answer of stopping or running the pipeline: the worker after it, folders not read."""

    worker: WorkerSnapshot
    skipped: list[FolderSkipped] = Field(
        default_factory=list,
        description="When Resume reads the folders again, the ones it could not read.",
    )
