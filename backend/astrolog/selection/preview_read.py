"""A frame's preview as the page reads it (ADR 0051): from the rows the pipeline and rewrite
wrote, never from the disk; the pictures come from their route."""

from collections.abc import Mapping
from enum import StrEnum
from typing import Any

from .. import frame_previews
from ..measure_list import Silent


class PreviewState(StrEnum):
    """Whether a frame's preview is ready, will be written next round, or never."""

    READY = "ready"
    LATER = "later"  # not written yet: the next round writes it
    NONE = "none"  # never: `reason` says why


class PreviewReason(StrEnum):
    """Why a frame has no preview: compressed, colour matrix not RGB, unsupported, unreadable,
    gone."""

    FZ = "fz"  # tile-compressed, not read yet
    COLOURS = "colours"  # a colour matrix not R G B
    NOT_SUPPORTED = "not_supported"  # pixels AstroLog cannot read (float, cube): as the Misure
    UNREADABLE = "unreadable"
    MISSING = "missing"  # the file is gone


_REASONS = {  # a preview outcome that will never be written, as the reason the page says
    Silent.FZ_UNSUPPORTED.value: PreviewReason.FZ,
    frame_previews.COLOURS: PreviewReason.COLOURS,
    Silent.NOT_SUPPORTED.value: PreviewReason.NOT_SUPPORTED,
    Silent.UNREADABLE.value: PreviewReason.UNREADABLE,
}

# Columns `of` reads, for a query that joins pipeline_previews AS pv, selection_references AS sr
# and the frame's card file AS pf.
COLUMNS = (
    "pv.outcome AS preview_outcome, pv.version AS preview_version,"
    " pv.same_curve AS preview_same, sr.curve AS preview_wanted, pf.state AS file_state"
)
# Joins of a frame (`f`) to its preview row and its group's reference curve, for `COLUMNS`.
JOINS = (
    " LEFT JOIN pipeline_previews AS pv ON pv.frame_id = f.id"
    " LEFT JOIN selection_references AS sr ON sr.frame_id = f.id"
)


def of(row: Mapping[str, Any]) -> dict[str, Any]:
    """{state, reason, same}: `same` is ready only when the "same for all" picture is on the
    curve rewrite chose for the frame's group. A dict, not a sqlite3.Row: exact key names."""
    current = row["preview_version"] == frame_previews.VERSION
    outcome = row["preview_outcome"] if current else None
    if outcome == "written":
        wanted = row["preview_wanted"]
        same_ready = wanted is not None and row["preview_same"] == wanted
        same = PreviewState.READY if same_ready else PreviewState.LATER
        return {"state": PreviewState.READY, "reason": None, "same": same}
    if outcome in _REASONS:
        return _never(_REASONS[outcome])
    if row["file_state"] == "gone":
        return _never(PreviewReason.MISSING)
    return {"state": PreviewState.LATER, "reason": None, "same": PreviewState.LATER}


def _never(reason: PreviewReason) -> dict[str, Any]:
    """A preview that will never come: state and "same for all" none, with the reason."""
    return {"state": PreviewState.NONE, "reason": reason, "same": PreviewState.NONE}
