"""An autofocus of N.I.N.A. as its report tells it: the position chosen and the points measured."""

import json
from dataclasses import asdict, dataclass


@dataclass(frozen=True, slots=True)
class FocusPoint:
    """A position tried; no HFR with the contrast method."""

    position: float
    hfr_px: float | None


@dataclass(frozen=True, slots=True)
class FocusRun:
    """None: N.I.N.A.'s report does not say it."""

    position: float | None
    hfr_px: float | None  # on the curve, at the position chosen
    r2: float | None  # of the curve N.I.N.A. used
    filter_name: str | None
    temp_c: float | None
    points: tuple[FocusPoint, ...]

    def text(self) -> str:
        """As the database keeps it."""
        return json.dumps(asdict(self))


def read(text: str) -> FocusRun:
    """A kept autofocus."""
    said = json.loads(text)
    return FocusRun(**{**said, "points": tuple(FocusPoint(**p) for p in said["points"])})
