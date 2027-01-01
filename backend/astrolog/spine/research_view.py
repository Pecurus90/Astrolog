"""The Ricerca page's night (ricerca.md, "Stanotte"): the minima at their hour, the NEOs and the
comets where there is room; numbers and instants, the page writes the words."""

import datetime as dt
from collections.abc import Sequence

from . import (
    night_block,
    night_timeline,
    research_campaigns,
    research_events,
    research_moving,
    research_supernovae,
    research_visits,
    research_words,
)
from .night_answer import shared_view
from .night_plan import Night, Saved
from .night_sky import Candidate, Event, Moving
from .night_view import Planned, at, flip_view, planned
from .research_formula import report_code

# An object's own page in the official register. [C Transient Name Server: object pages]
_TNS = "https://www.wis-tns.org/object/"


def page(n: Night, saved: Saved) -> dict:
    """The whole answer: the night, the blocks, the proposals without those already shot."""
    blocks, dropped = planned(n, saved)
    lost = [b.kind for b in dropped]
    moving_lost = sum(k in research_moving.KINDS for k in lost)
    visits_lost = lost.count(research_visits.KIND)
    campaigns_lost = lost.count(research_campaigns.KIND)
    supernovae_lost = lost.count(research_supernovae.KIND)
    others_lost = moving_lost + visits_lost + campaigns_lost + supernovae_lost
    return {
        **shared_view(n, saved, blocks, bool(n.offered)),
        "gap": n.gap,
        "unwritten": list(research_words.unwritten(n, blocks)),
        "gain": n.gain,
        "blocks": [_series(n, p) for p in blocks if p.cand.event is not None],
        "proposals": [proposal(n, c, blocks) for c in n.offered if c.event is not None],
        "dropped": len(lost) - others_lost,
        "transit_gap": n.transit_gap,
        "moving_gap": n.moving_gap,
        "moving_blocks": [_moving_block(n, p) for p in blocks if p.cand.moving],
        "moving": [_moving(n, c, blocks) for c in n.offered if c.moving is not None],
        "moving_dropped": moving_lost,
        "visit_gap": n.visit_gap,
        "visit_blocks": [_visit_block(n, p) for p in blocks if p.cand.visit],
        "visits": [_visit(n, c, blocks) for c in n.offered if c.visit is not None],
        "visits_dropped": visits_lost,
        "campaign_gap": n.campaign_gap,
        "campaign_blocks": [_campaign_block(n, p) for p in blocks if p.cand.campaign],
        "campaigns": [_campaign(n, c, blocks) for c in n.offered if c.campaign is not None],
        "campaigns_dropped": campaigns_lost,
        "supernova_gap": n.supernova_gap,
        "supernova_blocks": [_supernova_block(n, p) for p in blocks if p.cand.supernova],
        "supernovae": [_supernova(n, c, blocks) for c in n.offered if c.supernova is not None],
        "supernovae_dropped": supernovae_lost,
    }


def _event(c: Candidate) -> Event:
    """A minimum always has its event."""
    assert c.event is not None
    return c.event


def _series(n: Night, p: Planned) -> dict:
    """One series: its minimum with the prediction's error, its block, exposure and frames."""
    c, e = p.cand, _event(p.cand)
    return {
        "kind": c.kind,
        "planet": _planet(e),
        "star_id": c.project_id,
        "cycle": c.panel,
        "minimum": at(n, e.at),
        "error_min": e.error.total_seconds() / 60,
        **_block(n, p, e.computed),
        "flip": flip_view(n, p.block, c),
    }


def _planet(e: Event) -> dict | None:
    """What ExoClock says of a transit; None for a minimum."""
    p = e.planet
    if p is None:
        return None
    bright, faint = e.magnitudes
    return {
        "priority": p.priority,
        "recent": p.recent,
        "oc_min": p.oc_min,
        "depth_mmag": (faint - bright) * 1000,
        "aperture_mm": p.aperture_in * research_events.INCH_MM,
        "aperture_known": p.known,
    }


def _moving_block(n: Night, p: Planned) -> dict:
    """One planned NEO or comet: who it is, its block, exposure and frames."""
    m = _its_motion(p.cand)
    return {**_of_moving(p.cand, m), **_block(n, p, m.computed)}


def _block(n: Night, p: Planned, computed: bool) -> dict:
    """What a block of any kind shows; `exposure_s` is its first filter's."""
    b, c = p.block, p.cand
    line = c.lines[0]
    frames = night_block.count(b, p.bands, c, n.rules, wheel=len(c.lines) > 1).frames
    return {
        "id": b.id,
        "name": c.name,
        "start": at(n, b.start),
        "end": at(n, b.end),
        "altitude": night_timeline.altitude(n, p),
        "filter": ", ".join(ln.filter_name for ln in c.lines if ln.filter_name) or None,
        "filters": [
            {
                "name": ln.filter_name,
                "code": report_code(ln.filter_name, ln.passband),
                "exposure_s": ln.exposure_s,
            }
            for ln in c.lines
        ],
        "exposure_s": line.exposure_s,
        "exposure_from": _exposure_from(p, computed),
        "frames": sum(frames.values()),
        "binning": line.binning,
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
        "kind": c.kind,
        "planet": _planet(e),
        "done": e.done,
        "star_id": c.project_id,
        "cycle": c.panel,
        "name": c.name,
        "minimum": at(n, e.at),
        "first": at(n, e.first),
        "last": at(n, e.last),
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
        "exposure_most_s": m.most_s,
    }


def _moving(n: Night, c: Candidate, blocks: Sequence[Planned]) -> dict:
    """One NEO or comet proposed: in the plan, or whether there is still room for it."""
    m = _its_motion(c)
    return {
        **_of_moving(c, m),
        "length_min": m.length.total_seconds() / 60,
        "done": m.done,
        "planned": _in_plan(c, blocks),
        "room": _has_room(n, c, blocks),
    }


def _of_visit(n: Night, c: Candidate) -> dict:
    """What a pulsating variable says of itself, planned or proposed."""
    v = c.visit
    assert v is not None  # the caller's candidate is a visit
    return {
        "kind": c.kind,
        "star_id": c.project_id,
        "name": c.name,
        "type": v.type,
        "period_d": v.period_d,
        "mag_max": v.magnitudes[0],
        "mag_min": v.magnitudes[1],
        "tonight": v.tonight and {"bright": v.tonight[0], "faint": v.tonight[1]},
        "peak": at(n, v.peak),
        "cadence_days": v.cadence_days,
        "last": v.last,
    }


def _visit_block(n: Night, p: Planned) -> dict:
    """One planned visit: whose, its block, exposure and frames."""
    v = p.cand.visit
    assert v is not None  # the caller's block is a visit
    return {**_of_visit(n, p.cand), **_block(n, p, v.computed), "exposure_most_s": v.most_s}


def _visit(n: Night, c: Candidate, blocks: Sequence[Planned]) -> dict:
    """One star due: in the plan, or whether there is still room for it."""
    return {**_of_visit(n, c), "planned": _in_plan(c, blocks), "room": _has_room(n, c, blocks)}


def _of_campaign(c: Candidate) -> dict:
    """What a campaign says of itself, planned or proposed."""
    x = c.campaign
    assert x is not None  # the caller's candidate is a campaign
    return {
        "kind": c.kind,
        "star_id": c.project_id,
        "name": c.name,
        "type": x.type or None,
        "mag_max": x.magnitudes[0],
        "mag_min": x.magnitudes[1],
        "bands": list(x.bands),
        "cadence_days": x.cadence_d,
        "series_h": x.length / dt.timedelta(hours=1) if x.series else None,
        "priority": x.priority,
        "lately": x.lately,
        "last": x.last,
        "note": x.note,
        "notice": x.notice and {"title": x.notice, "url": x.notice_url},
    }


def _campaign_block(n: Night, p: Planned) -> dict:
    """One planned campaign: whose, its block, exposure and frames."""
    x = p.cand.campaign
    assert x is not None  # the caller's block is a campaign
    return {**_of_campaign(p.cand), **_block(n, p, x.computed), "exposure_most_s": x.most_s}


def _campaign(n: Night, c: Candidate, blocks: Sequence[Planned]) -> dict:
    """One campaign due: in the plan, or whether there is still room for it."""
    return {**_of_campaign(c), "planned": _in_plan(c, blocks), "room": _has_room(n, c, blocks)}


def _of_supernova(c: Candidate) -> dict:
    """What a supernova says of itself, planned or proposed."""
    x = c.supernova
    assert x is not None  # the caller's candidate is a supernova
    return {
        "kind": c.kind,
        "star_id": c.project_id,
        "name": c.name,
        "type": x.type or None,
        "host": x.host or None,
        "mag": x.mag,
        "seen": x.seen,
        "peak_mag": x.peak_mag,
        "peak_day": x.peak_day,
        "bands": list(x.bands),
        "cadence_days": x.cadence_days,
        "last": x.last,
        "url": _TNS + x.designation,
        "alone": x.alone,
        "galaxy_night": x.galaxy_night,
    }


def _supernova_block(n: Night, p: Planned) -> dict:
    """One planned supernova: which, its block, exposure and frames."""
    x = p.cand.supernova
    assert x is not None  # the caller's block is a supernova
    return {**_of_supernova(p.cand), **_block(n, p, x.computed), "exposure_most_s": x.most_s}


def _supernova(n: Night, c: Candidate, blocks: Sequence[Planned]) -> dict:
    """One supernova due: in the plan, or whether there is still room for it."""
    return {**_of_supernova(c), "planned": _in_plan(c, blocks), "room": _has_room(n, c, blocks)}


def _has_room(n: Night, c: Candidate, blocks: Sequence[Planned]) -> bool:
    """Whether the plan still has a free stretch for a block that may stand at any hour."""
    others = [p.block for p in blocks]
    return len(research_moving.fill(n.sky, [c], others, n.rules)) > len(others)


def _clash(n: Night, c: Candidate, blocks: Sequence[Planned]) -> dict | None:
    """The planned object in the way, and whether they overlap or only the change lacks."""
    found = research_events.clash(c, [p.block for p in blocks], n.timing.change_s)
    if found is None:
        return None
    name = next(p.cand.name for p in blocks if p.block.id == found[0].id)
    return {"name": name, "overlap": found[1]}
