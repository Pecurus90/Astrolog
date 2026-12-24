"""The Ricerca page's night (ricerca.md, "Stanotte"): the minima proposed, the series planned at
their hour; numbers and instants, the page writes the words."""

from collections.abc import Sequence

from . import night_block, night_timeline, research_minima
from .night_answer import shared_view
from .night_plan import Night, Saved
from .night_sky import Candidate, Event
from .night_view import Planned, at, flip_view, planned


def page(n: Night, saved: Saved, has_wheel: bool) -> dict:
    """The whole answer: the night, the blocks, the proposals without those already shot."""
    blocks, dropped = planned(n, saved)
    return {
        **shared_view(n, saved, blocks, bool(n.offered)),
        "gap": n.gap,
        "blocks": [_block(n, p, has_wheel) for p in blocks],
        "proposals": [proposal(n, c, blocks) for c in n.offered],
        "dropped": len(dropped),
    }


def _event(c: Candidate) -> Event:
    """A Ricerca candidate always has its event."""
    assert c.event is not None
    return c.event


def _block(n: Night, p: Planned, has_wheel: bool) -> dict:
    """One series: its minimum with the prediction's error, its block, exposure and frames."""
    b, c, e = p.block, p.cand, _event(p.cand)
    (line,) = c.lines
    frames = night_block.count(b, p.bands, c, n.rules, has_wheel).frames
    return {
        "id": b.id,
        "star_id": c.project_id,
        "cycle": c.panel,
        "name": c.name,
        "minimum": at(n, e.at),
        "error_min": e.error.total_seconds() / 60,
        "start": at(n, b.start),
        "end": at(n, b.end),
        "altitude": night_timeline.altitude(n, p),
        "filter": line.filter_name,
        "exposure_s": line.exposure_s,
        "exposure_from": _exposure_from(p, e),
        "frames": sum(frames.values()),
        "flip": flip_view(n, b, c),
    }


def _exposure_from(p: Planned, e: Event) -> str:
    """Whose the exposure is: the user's, the setup's frames', or the starting one."""
    if p.block.exposure_s is not None:
        return "hand"
    return "frames" if e.computed else "start"


def proposal(n: Night, c: Candidate, blocks: Sequence[Planned]) -> dict:
    """One star: its minimum, magnitudes, last minimum measured; in the plan, or what is in the
    way of it."""
    e = _event(c)
    mine = (c.kind, c.project_id, c.panel)
    planned_here = any((p.block.kind, *p.block.key) == mine for p in blocks)
    return {
        "star_id": c.project_id,
        "cycle": c.panel,
        "name": c.name,
        "minimum": at(n, e.at),
        "mag_max": e.magnitudes[0],
        "mag_min": e.magnitudes[1],
        "last_year": e.last_year,
        "planned": planned_here,
        "clash": None if planned_here else _clash(n, c, blocks),
    }


def _clash(n: Night, c: Candidate, blocks: Sequence[Planned]) -> dict | None:
    """The planned star in the way, and whether they overlap or only the change lacks."""
    found = research_minima.clash(c, [p.block for p in blocks], n.timing.change_min)
    if found is None:
        return None
    name = next(p.cand.name for p in blocks if p.block.id == found[0].id)
    return {"name": name, "overlap": found[1]}
