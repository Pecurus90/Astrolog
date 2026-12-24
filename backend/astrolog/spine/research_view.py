"""The Ricerca page's night (ricerca.md, "Stanotte"): the minima at their hour, the NEOs and the
comets where there is room; numbers and instants, the page writes the words."""

from collections.abc import Sequence

from . import night_block, night_timeline, research_minima, research_moving
from .night_answer import shared_view
from .night_plan import Night, Saved
from .night_sky import Candidate, Event, Moving
from .night_view import Planned, at, flip_view, planned


def page(n: Night, saved: Saved, has_wheel: bool) -> dict:
    """The whole answer: the night, the blocks, the proposals without those already shot."""
    blocks, dropped = planned(n, saved)
    lost = [b.kind in research_moving.KINDS for b in dropped]
    return {
        **shared_view(n, saved, blocks, bool(n.offered)),
        "gap": n.gap,
        "blocks": [_series(n, p, has_wheel) for p in blocks if p.cand.event is not None],
        "proposals": [proposal(n, c, blocks) for c in n.offered if c.event is not None],
        "dropped": lost.count(False),
        "moving_gap": n.moving_gap,
        "moving_blocks": [_moving_block(n, p, has_wheel) for p in blocks if p.cand.moving],
        "moving": [_moving(n, c, blocks) for c in n.offered if c.moving is not None],
        "moving_dropped": lost.count(True),
    }


def _event(c: Candidate) -> Event:
    """A minimum always has its event."""
    assert c.event is not None
    return c.event


def _series(n: Night, p: Planned, has_wheel: bool) -> dict:
    """One series: its minimum with the prediction's error, its block, exposure and frames."""
    c, e = p.cand, _event(p.cand)
    return {
        "star_id": c.project_id,
        "cycle": c.panel,
        "minimum": at(n, e.at),
        "error_min": e.error.total_seconds() / 60,
        **_block(n, p, has_wheel, e.computed),
        "flip": flip_view(n, p.block, c),
    }


def _moving_block(n: Night, p: Planned, has_wheel: bool) -> dict:
    """One planned NEO or comet: who it is, its block, exposure and frames."""
    m = _its_motion(p.cand)
    return {**_of_moving(p.cand, m), **_block(n, p, has_wheel, m.computed)}


def _block(n: Night, p: Planned, has_wheel: bool, computed: bool) -> dict:
    """What a block of any kind shows."""
    b, c = p.block, p.cand
    (line,) = c.lines
    frames = night_block.count(b, p.bands, c, n.rules, has_wheel).frames
    return {
        "id": b.id,
        "name": c.name,
        "start": at(n, b.start),
        "end": at(n, b.end),
        "altitude": night_timeline.altitude(n, p),
        "filter": line.filter_name,
        "exposure_s": line.exposure_s,
        "exposure_from": _exposure_from(p, computed),
        "frames": sum(frames.values()),
    }


def _exposure_from(p: Planned, computed: bool) -> str:
    """Whose the exposure is: the user's, the setup's frames', or the starting one."""
    if p.block.exposure_s is not None:
        return "hand"
    return "frames" if computed else "start"


def _in_plan(c: Candidate, blocks: Sequence[Planned]) -> bool:
    """Whether the plan already has it."""
    mine = (c.kind, c.project_id, c.panel)
    return any((p.block.kind, *p.block.key) == mine for p in blocks)


def proposal(n: Night, c: Candidate, blocks: Sequence[Planned]) -> dict:
    """One star: its minimum, magnitudes, last minimum measured; in the plan, or what is in the
    way of it."""
    e = _event(c)
    planned_here = _in_plan(c, blocks)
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


def _its_motion(c: Candidate) -> Moving:
    """A NEO or a comet always has its motion."""
    assert c.moving is not None
    return c.moving


def _of_moving(c: Candidate, m: Moving) -> dict:
    """What a NEO or a comet says of itself, planned or proposed."""
    return {
        "kind": c.kind,
        "target_id": c.project_id,
        "name": c.name,
        "title": m.title,
        "source": m.source,
        "magnitude": m.magnitude,
        "rate_arcsec_min": m.rate_arcsec_min,
        "sigma_arcsec": m.sigma_arcsec,
        "wanted": m.wanted,
        "exposure_most_s": m.exposure_s,
    }


def _moving(n: Night, c: Candidate, blocks: Sequence[Planned]) -> dict:
    """One NEO or comet proposed: in the plan, or whether there is still room for it."""
    m = _its_motion(c)
    planned_here = _in_plan(c, blocks)
    others = [p.block for p in blocks]
    placed = others if planned_here else research_moving.fill(n.sky, [c], others, n.rules)
    return {
        **_of_moving(c, m),
        "length_min": m.length.total_seconds() / 60,
        "planned": planned_here,
        "room": len(placed) > len(others),
    }


def _clash(n: Night, c: Candidate, blocks: Sequence[Planned]) -> dict | None:
    """The planned object in the way, and whether they overlap or only the change lacks."""
    found = research_minima.clash(c, [p.block for p in blocks], n.timing.change_min)
    if found is None:
        return None
    name = next(p.cand.name for p in blocks if p.block.id == found[0].id)
    return {"name": name, "overlap": found[1]}
