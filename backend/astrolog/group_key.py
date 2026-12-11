"""ADR 0050's object group, one shape for the frames' judgments and the Selezione. Pure, below
pipeline and selection."""

import sqlite3
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class GroupKey:
    """Object, setup, filter, exposure, gain, offset, binning (DSPX's group, ADR 0050)."""

    object_id: int
    rig_id: int
    filter_id: int | None
    exposure_ms: int | None
    gain: Any
    offset: Any
    binning: Any

    @classmethod
    def of(cls, row: sqlite3.Row) -> "GroupKey":
        """The key of a frame row read with `units.EXPOSURE_MS` and the frame's own columns."""
        return cls(
            row["object_id"], row["rig_id"], row["filter_id"], row["exposure_ms"], row["gain"],
            row["offset"], row["binning"],
        )  # fmt: skip
