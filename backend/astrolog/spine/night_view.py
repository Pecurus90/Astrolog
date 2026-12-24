"""The plan's blocks and proposals as the page and the plugin read them (piano-della-notte.md):
instants in the site's zone, with the offset, or the plugin refuses the plan."""

import calendar
import datetime as dt
from collections.abc import Sequence
from dataclasses import asdict, dataclass, replace

from ..db import config
from ..ephemeris import moon
from ..vocab.filters import MoonBand
from . import night_block, night_compose, research_moving
from .night_compose import Block
from .night_plan import Night, Saved, live
from .night_sky import STEP_MIN, Candidate, Line
from .project_tonight import State

# Project colours of the page, by index: the sheet's `--setup-2` to `--setup-5`.
PALETTE = 4  # [D tavola Piano della notte v100: tema.js `pal`, four tints]
# Days in a week, for the weeks left before a project closes.
_WEEK_DAYS = 7  # [C ISO 8601: a week is seven days]
# A proposal dropped on the timeline lasts what it has to shoot, two hours at most.
_DROP_MAX_S = 2 * 3600  # [D tavola Piano della notte v100: `dsH`, min(120, ore da riprendere)]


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
        if b.exposure_s is not None:  # the user's, for this night; never past today's streak
            most = b.exposure_s if c.moving is None else c.moving.most_s
            rows = tuple(replace(ln, exposure_s=min(b.exposure_s, most)) for ln in c.lines)
            c = replace(c, lines=rows)
        if c.moving is not None:
            c = research_moving.in_block(n.sky, c, b)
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
        "passband": ln.passband,
        "exposure_s": ln.exposure_s,
        "binning": ln.binning,
        "per_round": frames,
    }


def block_view(
    n: Night, p: Planned, others: Sequence[Planned], has_wheel: bool, colour: int
) -> dict:
    """A block for the page: times, bands, the count, the why, conflicts, the flip zone; its
    project's `colour` of the palette."""
    b, c = p.block, p.cand
    cnt = night_block.count(b, p.bands, c, n.rules, has_wheel)
    why = night_block.why(b, p.bands, c, n.sky, n.prefs)
    names = [(o.block, o.cand.name) for o in others]
    clash = night_block.conflicts(b, c, names, n.sky, n.rules)
    clash += night_block.moon_conflict(c, p.bands, n.sky, n.prefs)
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
        "colour": colour,
        "rounds_changed": any(x.changed for x in p.bands),
        # only inside the block, where the page draws it (tavola v100 `trM`)
        "transit": at(n, c.transit) if c.transits_in(b.start, b.end) else None,
        "bands": [_band_view(n, x) for x in p.bands],
        "count": _count_view(cnt, p, n),
        "why": [{**_fields(w), "at": at(n, w.at)} for w in why],
        "conflicts": [{**_fields(x), "at": at(n, x.at)} for x in clash],
        "flip": flip_view(n, b, c),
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
    numbers, a part not written null; `used_s` the parts' sum, `idle_s` the block left empty."""
    rows = {ln.filter_key: ln for x in p.bands for ln, _ in x.rows}
    s = n.setup
    times = {
        "dither": None if s.dither_s is None else {"n": cnt.dithers, "s": s.dither_s},
        "download": None if s.download_s is None else {"n": cnt.downloads, "s": s.download_s},
        "filter_change": None if s.filter_s is None else {"n": cnt.filter_changes, "s": s.filter_s},
        "autofocus": None if s.focus_min is None else {"n": cnt.focuses, "s": s.focus_min * 60},
    }
    out = [
        {
            "filter": rows[k].filter_name,
            "passband": rows[k].passband,
            "frames": f,
            "exposure_s": rows[k].exposure_s,
            "length_s": round(f * rows[k].exposure_s),
        }
        for k, f in cnt.frames.items()
    ]
    flip = night_block.flip_lost_min(s) if cnt.flip else None
    used = sum(r["length_s"] for r in out) + sum(v["n"] * v["s"] for v in times.values() if v)
    used = round(used + (flip or 0) * 60)
    length = round((p.block.end - p.block.start).total_seconds())
    return {
        "rows": out,
        **times,
        "flip_min": flip,
        "length_s": length,
        "used_s": used,
        "idle_s": max(0, length - used),
    }


def flip_view(n: Night, b: Block, c: Candidate) -> dict | None:
    """The flip zone when the block crosses the meridian, for the page."""
    zone = night_block.flip_zone(n.setup, c.transit)
    if zone is None or not c.transits_in(b.start, b.end):
        return None
    return {
        "transit": at(n, c.transit),
        "start": at(n, zone[0]),
        "end": at(n, zone[1]),
        "length_min": n.setup.flip_min,
    }


def proposals(n: Night, blocks: Sequence[Planned]) -> list[dict]:
    """'Cosa si fa stanotte' in the proposals' order: closes, hours of exposure, hours to shoot
    per filter, the Moon per band, in the plan, panels planned of all."""
    out: dict[int, dict] = {}
    for c in n.candidates:
        if _dark_min(n, c) < n.prefs.planner_min_min:
            continue
        mine = {
            p.block.panel
            for p in blocks
            if p.block.project_id == c.project_id and p.block.kind == "oggetto"
        }
        d = out.setdefault(c.project_id, _empty_proposal(n, c, mine))
        d["exposure_s"] = _most(d["exposure_s"], night_compose.exposure_s(c, n.sky))
        for ln in c.lines:
            prev = d["to_shoot"].get(ln.filter_key, (ln, 0.0))[1]
            d["to_shoot"][ln.filter_key] = (ln, prev + ln.to_shoot_s)
        for band, span in _band_spans(n, c).items():
            d["moon_bands"].setdefault(band, span)
    return [_proposal(d, i, n.sky.frame.day) for i, d in enumerate(out.values())]


def _dark_min(n: Night, c: Candidate) -> int:
    """Minutes of dark it is up tonight, Moon aside (tavola v100 `vis`): under the minimum it is
    not proposed (PN par. 2, Telescopius), none without dark."""
    return STEP_MIN * len(_up_in_dark(n, c))


def _up_in_dark(n: Night, c: Candidate) -> list[int]:
    """The dark instants it stands above its floor, whatever the Moon (tavola v100 `ok`)."""
    f = n.sky.frame
    if f.start is None or f.end is None:
        return []
    lo, hi = n.sky.index(f.start.at), n.sky.index(f.end.at)
    return [i for i in range(lo, hi) if c.up[i] and n.sky.sky[i].value == "dark"]


def closes_weeks(day: str, closes: bool) -> int | None:
    """'ultime 3 settimane nei mesi buoni': the nights left in its last good month, tonight
    included, in weeks rounded up; None when the month is not its last."""
    if not closes:
        return None
    d = dt.date.fromisoformat(day)
    left = calendar.monthrange(d.year, d.month)[1] - d.day + 1
    return -(-left // _WEEK_DAYS)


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


def _empty_proposal(n: Night, c: Candidate, panels_planned: set[int]) -> dict:
    """A project's proposal before its panels add up; the narrowband note of its first panel."""
    since = _narrow_from(n, c)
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
        "narrow_from": None if since is None else at(n, n.sky.at(since[0])),
        "narrow_all_night": since is not None and since[1],
    }


def _narrow_from(n: Night, c: Candidate) -> tuple[int, bool] | None:
    """Tavola v100 `metr.nota`: the first dark instant it is up but its broadband rows may not
    shoot (the Moon), and whether that is its first dark instant up; None without broad rows."""
    cols = [j for j, ln in enumerate(c.lines) if ln.band == MoonBand.BROAD]
    up = _up_in_dark(n, c)
    if not cols or not up:
        return None
    broad = c.allowed[:, cols].any(axis=1)
    first = next((i for i in up if not broad[i]), None)
    return None if first is None else (first, first == up[0])


def _proposal(d: dict, i: int, day: str) -> dict:
    """A proposal's lists out of their dicts, how long it lasts dropped on the timeline, the
    weeks left when it closes, its colour: the `i`-th of the palette, round again."""
    shoot = [
        {"filter_key": k, "filter": ln.filter_name, "passband": ln.passband, "s": round(s)}
        for k, (ln, s) in d["to_shoot"].items()
    ]
    bands = [{"band": k, **v} for k, v in d["moon_bands"].items()]
    return {
        **d,
        "closes_weeks": closes_weeks(day, d.pop("closes")),
        "colour": i % PALETTE,
        "to_shoot": shoot,
        "drop_s": min(sum(f["s"] for f in shoot), _DROP_MAX_S),
        "moon_bands": bands,
        "moon_ok": all(b["moon_ok"] for b in bands),
        "moon_deg": bands[0]["moon_deg"] if bands else None,
    }


def _band_spans(n: Night, c: Candidate) -> dict[str, dict]:
    """Per Moon band of its rows: Ore di posa tonight (None without a forecast for them, as
    `night_compose.exposure_s`), first and last instant it may shoot."""
    f = n.sky.frame
    if f.start is None or f.end is None:
        return {}
    lo, hi = n.sky.index(f.start.at), n.sky.index(f.end.at)
    near = night_block.moon_nearest_deg(c, lo, hi, n.sky, n.rules.prefs)
    nearest = None if near is None else round(near)
    out = {}
    for band in dict.fromkeys(MoonBand(ln.band) for ln in c.lines):  # the rows' order (lunaPill)
        cols = [j for j, ln in enumerate(c.lines) if ln.band == band]
        mask = c.allowed[:, cols].any(axis=1)
        ok = [i for i in range(lo, hi) if mask[i]]
        s, known = night_compose.weighed_s(mask, n.sky)
        prefs = n.rules.prefs
        need = round(moon.avoidance_deg(*config.moon_avoidance(prefs, band), n.sky.moon_age))
        out[band.value] = {
            "filter": c.lines[cols[0]].filter_name if band == MoonBand.NARROW else None,
            "exposure_s": s if known else None,
            "start": at(n, n.sky.at(ok[0])) if ok else None,
            "end": at(n, n.sky.at(ok[-1] + 1)) if ok else None,
            "moon_deg": nearest,
            "need_deg": need,
            "moon_ok": nearest is None or nearest >= need,
        }
    return out
