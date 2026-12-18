"""The plan's blocks and proposals as the page and the plugin read them (piano-della-notte.md):
instants in the site's zone, with the offset, or the plugin refuses the plan."""

import datetime as dt
from collections.abc import Sequence
from dataclasses import asdict, dataclass

from ..vocab.filters import MoonBand
from . import night_block, night_compose
from .night_compose import Block
from .night_plan import Night, Saved, live
from .night_sky import Candidate, Line
from .project_tonight import State


def at(n: Night, t: dt.datetime | None) -> str | None:
    """An instant in the site's zone, ISO with its offset."""
    return None if t is None else t.astimezone(n.sky.frame.window_start.tzinfo).isoformat()


@dataclass(frozen=True)
class Planned:
    """One block with what it holds, computed once for the page and the plugin."""

    block: Block
    cand: Candidate
    bands: list[night_block.Band]


def planned(n: Night, saved: Saved) -> tuple[list[Planned], list[Block]]:
    """The live blocks with their bands, and the dropped ones."""
    kept, dropped = live(n, saved)
    out = []
    for b in kept:
        c = n.candidate(b)
        assert c is not None  # `live` kept only these
        out.append(Planned(b, c, _bands(n, b, c)))
    return out, dropped


def _bands(n: Night, b: Block, c: Candidate) -> list[night_block.Band]:
    """An object's bands; a star block is one band, every star row at its frames (D4)."""
    if b.kind == "stelle":
        rows = tuple((ln, max(1, round(ln.to_shoot_s / ln.exposure_s))) for ln in c.stars)
        return [night_block.Band(b.start, b.end, rows)]
    return night_block.bands(b, c, n.sky)


def _row(ln: Line, frames: int) -> dict:
    """One row of a band."""
    return {
        "filter_key": ln.filter_key,
        "filter": ln.filter_name,
        "exposure_s": ln.exposure_s,
        "binning": ln.binning,
        "per_round": frames,
    }


def block_view(n: Night, p: Planned, others: Sequence[Planned], has_wheel: bool) -> dict:
    """A block for the page: times, bands, the count, the why, conflicts, the flip zone."""
    b, c = p.block, p.cand
    cnt = night_block.count(b, p.bands, c, n.rules, has_wheel)
    why = night_block.why(b, p.bands, c, n.sky, n.prefs)
    names = [(o.block, o.cand.name) for o in others]
    clash = night_block.conflicts(b, c, names, n.sky, n.rules)
    return {
        "id": b.id,
        "kind": b.kind,
        "project_id": b.project_id,
        "panel": b.panel,
        "panels": c.panel_count,
        "name": c.name,
        "start": at(n, b.start),
        "end": at(n, b.end),
        "by_hand": b.by_hand,
        "transit": at(n, c.transit),
        "bands": [_band_view(n, x) for x in p.bands],
        "count": _count_view(cnt, p, n),
        "why": [{**_fields(w), "at": at(n, w.at)} for w in why],
        "conflicts": [{**_fields(x), "at": at(n, x.at)} for x in clash],
        "flip": _flip(n, b, c),
    }


def _fields(x: night_block.Why | night_block.Conflict) -> dict:
    """A reason's or a conflict's fields as they are."""
    return {k: list(v) if isinstance(v, tuple) else v for k, v in asdict(x).items()}


def _band_view(n: Night, x: night_block.Band) -> dict:
    """A band with its rows."""
    return {
        "start": at(n, x.start),
        "end": at(n, x.end),
        "rows": [_row(ln, k) for ln, k in x.rows],
    }


def _count_view(cnt: night_block.Count, p: Planned, n: Night) -> dict:
    """'Ha 12 x 300 s = 1 h / dither 4 x 34 s / filtro 8 s / autofocus 1 x 3 min -> 1 h 05':
    numbers; a part without a written time is null."""
    rows = {ln.filter_key: ln for x in p.bands for ln, _ in x.rows}
    s = n.setup
    return {
        "rows": [
            {"filter": rows[k].filter_name, "frames": f, "exposure_s": rows[k].exposure_s}
            for k, f in cnt.frames.items()
        ],
        "dither": None if s.dither_s is None else {"n": cnt.dithers, "s": s.dither_s},
        "download": None if s.download_s is None else {"n": cnt.downloads, "s": s.download_s},
        "filter_change": None if s.filter_s is None else {"n": cnt.filter_changes, "s": s.filter_s},
        "autofocus": None if s.focus_min is None else {"n": cnt.focuses, "s": s.focus_min * 60},
        "flip_min": s.flip_min if cnt.flip else None,
        "length_s": round((p.block.end - p.block.start).total_seconds()),
    }


def _flip(n: Night, b: Block, c: Candidate) -> dict | None:
    """The flip zone when the block crosses the meridian (PN, "Meridian flip"): from the pause
    before the transit to the latest flip after it."""
    t = c.transit
    if t is None or not c.transits_in(b.start, b.end):
        return None
    s = n.setup
    pause = dt.timedelta(minutes=s.flip_pause_min or 0)
    late = dt.timedelta(minutes=s.flip_max_min or 0)
    return {
        "transit": at(n, t),
        "start": at(n, t - pause),
        "end": at(n, t + late),
        "length_min": s.flip_min,
    }


def proposals(n: Night, blocks: Sequence[Planned]) -> list[dict]:
    """'Cosa si fa stanotte' in the proposals' order: closes, hours of exposure, hours to shoot
    per filter, the Moon per band, in the plan, panels planned of all."""
    out: dict[int, dict] = {}
    for c in n.candidates:
        mine = {
            p.block.panel
            for p in blocks
            if p.block.project_id == c.project_id and p.block.kind == "oggetto"
        }
        d = out.setdefault(c.project_id, _empty_proposal(c, mine))
        d["exposure_s"] = _most(d["exposure_s"], night_compose.exposure_s(c, n.sky))
        for ln in c.lines:
            prev = d["to_shoot"].get(ln.filter_key, (ln.filter_name, 0.0))[1]
            d["to_shoot"][ln.filter_key] = (ln.filter_name, prev + ln.to_shoot_s)
        for band, span in _band_spans(n, c).items():
            d["moon_bands"].setdefault(band, span)
    return [_proposal(d) for d in out.values()]


def _most(a: int | None, b: int | None) -> int | None:
    """The panels' largest Ore di posa; unknown if one panel's is (first panel: `a` is 0)."""
    return None if a is None or b is None else max(a, b)


def weather(n: Night) -> dict:
    """The Meteo row of the timeline: whether the night has a forecast, and its stretches."""
    w = n.sky.weather
    if w is None:
        return {"forecast": State.NO_FORECAST.value, "weather": []}
    spans = [{"start": at(n, a), "end": at(n, b), "verdict": v} for a, b, v in w.spans]
    return {"forecast": State.KNOWN.value, "weather": spans}


def _empty_proposal(c: Candidate, panels_planned: set[int]) -> dict:
    """A project's proposal before its panels add up."""
    return {
        "project_id": c.project_id,
        "name": c.name,
        "closes": c.closes,
        "exposure_s": 0,
        "to_shoot": {},
        "moon_bands": {},
        "planned": bool(panels_planned),
        "panels": c.panel_count,
        "panels_planned": len(panels_planned),
    }


def _proposal(d: dict) -> dict:
    """A proposal's lists out of their dicts."""
    return {
        **d,
        "to_shoot": [
            {"filter_key": k, "filter": v[0], "s": round(v[1])} for k, v in d["to_shoot"].items()
        ],
        "moon_bands": [{"band": k, **v} for k, v in d["moon_bands"].items()],
    }


def _band_spans(n: Night, c: Candidate) -> dict[str, dict]:
    """Per Moon band of its rows: Ore di posa tonight (None without a forecast for them, as
    `night_compose.exposure_s`), first and last instant it may shoot."""
    f = n.sky.frame
    if f.start is None or f.end is None:
        return {}
    lo, hi = n.sky.index(f.start.at), n.sky.index(f.end.at)
    out = {}
    for band in MoonBand:
        cols = [j for j, ln in enumerate(c.lines) if ln.band == band]
        if not cols:
            continue
        mask = c.allowed[:, cols].any(axis=1)
        ok = [i for i in range(lo, hi) if mask[i]]
        s, known = night_compose.weighed_s(mask, n.sky)
        out[band.value] = {
            "exposure_s": s if known else None,
            "start": at(n, n.sky.at(ok[0])) if ok else None,
            "end": at(n, n.sky.at(ok[-1] + 1)) if ok else None,
        }
    return out
