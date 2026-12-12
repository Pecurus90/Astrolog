"""The type words of a frame, one home: `pipeline_cards.frame_type` and `frames.image_type`
(`schema.sql`). Reading them from a header: `pipeline/card.py`."""

from enum import StrEnum


class FrameType(StrEnum):
    """What a frame is: light, dark, flat, bias, test snapshot, or unknown and asked later."""

    LIGHT = "light"
    DARK = "dark"
    FLAT = "flat"
    BIAS = "bias"
    SNAPSHOT = "snapshot"  # N.I.N.A. test shot: never in hours
    UNKNOWN = "unknown"  # missing, other word, or IMAGETYP and OBJECT disagree: asked later
