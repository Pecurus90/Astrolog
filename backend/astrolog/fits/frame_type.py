"""The words of `frames.image_type`. The type itself: `pipeline/card.py`; the rewrite mark:
`pipeline/rewrite.py`."""

from enum import StrEnum


class FrameType(StrEnum):
    LIGHT = "light"
    DARK = "dark"
    FLAT = "flat"
    BIAS = "bias"
    DARK_FLAT = "dark_flat"
    STACK = "stack"
    # The type the header did not state: one word, looked for by the typeless question and spine.
    UNKNOWN = "unknown"
