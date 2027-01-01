"""Whether the hours of a Ricerca night can be trusted: how far N.I.N.A.'s clock was, as the plugin
measured it at each start (notte-col-plugin.md par. 8), against what each block needs."""

from collections.abc import Sequence
from typing import Final, NamedTuple

from . import research_campaigns, research_moving, research_supernovae, research_visits
from .asked_plan import AskedBlock
from .research_events import KINDS

# The plugin's event of a measure, and the group it carries.
CLOCK: Final = "orologio"
# Seconds a series' hour may be off.
_SERIES_S = 1.0  # [D the plugin's ADR-006, from ExoClock's 1-2 s]
# A fast NEO's pace, and the share of a pixel its place may move by.
_FAST_ARCSEC_S, _SHARE_PX = 0.5, 0.1  # [D the plugin's ADR-006: 30 arcsec a minute]
# Seconds a NEO's hour may be off while the setup's scale is not known.
_MOVING_S = 0.2  # [D the plugin's ADR-006]
# The blocks shot for their light.
_LIGHT = frozenset(
    {*KINDS, research_visits.KIND, research_campaigns.KIND, research_supernovae.KIND}
)
# Those shot for their place; the other kinds keep no hour.
_PLACE = frozenset(research_moving.KINDS)


class Measure(NamedTuple):
    """One measure of the clock: the computer's hour less the server's, and how sure."""

    at: str
    error_s: float
    precision_s: float


def most_s(kind: str, scale_arcsec_px: float | None) -> float | None:
    """Seconds the clock may be off for a block; None: its hour does not matter."""
    if kind in _LIGHT:
        return _SERIES_S
    if kind not in _PLACE:
        return None
    if scale_arcsec_px is None:
        return _MOVING_S
    return min(_SERIES_S, _SHARE_PX * scale_arcsec_px / _FAST_ARCSEC_S)


def unreliable(
    measures: Sequence[Measure], blocks: Sequence[AskedBlock], scale_arcsec_px: float | None
) -> dict[Measure, list[str]]:
    """The objects whose hour each measure makes unreliable. A block takes the last measure before
    its start, or the night's first."""
    out: dict[Measure, list[str]] = {}
    ordered = sorted(measures)
    for b in blocks if ordered else ():
        mine = next((m for m in reversed(ordered) if m.at <= b.start), ordered[0])
        most = most_s(b.kind, scale_arcsec_px)
        if most is None or abs(mine.error_s) + mine.precision_s <= most:
            continue
        names = out.setdefault(mine, [])
        if b.name not in names:
            names.append(b.name)
    return out
