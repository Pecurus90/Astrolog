"""A Ricerca night with every kind in it (ricerca.md): the events at their own hour first, then the
objects that may stand at any hour in what is left."""

import datetime as dt
from collections.abc import Sequence

from . import (
    research_campaigns,
    research_events,
    research_moving,
    research_supernovae,
    research_visits,
)
from .night_compose import Block, Rules
from .night_sky import Candidate, NightSky

# The kinds whose blocks may stand at any hour.
FREE = (
    *research_moving.KINDS, research_visits.KIND, research_campaigns.KIND,
    research_supernovae.KIND,
)  # fmt: skip


def fill(
    sky: NightSky, cands: Sequence[Candidate], kept: Sequence[Block], rules: Rules
) -> list[Block]:
    """'Completa' around `kept`, 'Rifai' from none."""
    fixed = [c for c in cands if c.event is not None]
    # an RR Lyrae's maximum has one hour only: it chooses before those that may stand anywhere
    free = sorted(
        (c for c in cands if c.free is not None), key=lambda c: not (c.visit and c.visit.peak)
    )
    out = research_events.fill(sky, fixed, kept, rules)
    return research_moving.fill(sky, free, out, rules)


def live(
    sky: NightSky, cands: Sequence[Candidate], saved: Sequence[Block], change_s: float
) -> tuple[list[Block], list[Block]]:
    """The saved blocks as tonight has them, and those dropped. An event keeps its hour, so it is
    the other that goes when the two no longer fit."""
    change = dt.timedelta(seconds=change_s)
    events = [b for b in saved if b.kind not in FREE]
    kept, dropped = research_events.live(cands, events, change_s)
    free = {(c.kind, c.project_id): c for c in cands if c.free is not None}
    for b in saved:
        if b.kind not in FREE:
            continue
        c = free.get((b.kind, b.project_id))
        x = None if c is None else research_moving.held(sky, c, b)
        if x is None or any(x.end + change > o.start and o.end + change > x.start for o in kept):
            dropped.append(b)
        else:
            kept.append(x)
    return sorted(kept, key=lambda b: b.start), dropped
