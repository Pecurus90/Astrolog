"""The page's timeline beyond the blocks (piano-della-notte.md, "La linea del tempo"): the strip's
nights, the axis, the sky bands, the Moon, the start, changes and closing with their steps."""

import datetime as dt
from collections.abc import Sequence

from ..clock import midnight_of
from ..db import config
from ..ephemeris import moon, sun
from ..levels import MoonRule, Verdict, moon_level
from . import night_block
from .night_compose import CHANGE_STEPS, CLOSE_STEPS, START_STEPS
from .night_plan import Night
from .night_view import Planned, at


def nights(tonight: str, count: int) -> list[str]:
    """The strip: tonight and the nights after it, `count` in all (the Meteo's nights)."""
    first = dt.date.fromisoformat(tonight)
    return [(first + dt.timedelta(days=k)).isoformat() for k in range(count)]


def axis(n: Night) -> tuple[dt.datetime, dt.datetime] | None:
    """The timeline's span: the app's night chart (Meteo, Dashboard); None without bands."""
    w = sun.chart_window(n.sky.frame.bands)
    return None if w is None else (w.starts_at, w.ends_at)


def sky_bands(n: Night, span: tuple[dt.datetime, dt.datetime]) -> list[dict]:
    """The Sun's bands cut to the axis, edge to edge."""
    lo, hi = span
    out = []
    for b in n.sky.frame.bands:
        a, z = max(b.starts_at, lo), min(b.ends_at, hi)
        if a < z:
            out.append({"kind": b.kind.value, "starts_at": at(n, a), "ends_at": at(n, z)})
    return out


def moon_view(n: Night, span: tuple[dt.datetime, dt.datetime]) -> dict:
    """The Moon at midnight lit, and its altitude on the grid inside the axis; it counts above
    the Moon rule's floor (ADR 0034), where the page dashes it."""
    floor = config.moon_rule(n.rules.prefs).floor_deg
    track = []
    for i, t in enumerate(n.sky.instants):
        if span[0] <= t <= span[1]:
            alt = round(float(n.sky.moon_alt[i]), 1)
            track.append({"at": at(n, t), "alt_deg": alt, "counts": alt > floor})
    lit = _lit(n)
    side = moon.lit_side(lit.phase_key, n.site.latitude)
    return {
        "phase_key": lit.phase_key,
        "illumination_pct": lit.illumination_pct,
        "lit_side": side,
        "track": track,
    }


def _lit(n: Night) -> moon.Phase:
    """The Moon at the night's midnight: one phase for the whole night, as Meteo's."""
    f = n.sky.frame
    (lit,) = moon.phases([midnight_of(f.day, n.site.timezone) or f.window_start])
    return lit


# The page's word for the Moon rule's level while the Moon counts.
_SHOOTING = {Verdict.GO: "broad", Verdict.MARGINAL: "marginal", Verdict.NOGO: "narrow"}


def shooting(n: Night, rule: MoonRule) -> list[dict]:
    """The dark cut by the Moon rule (ADR 0034) where Stanotte cuts it (`moon.dark_spans`):
    broadband, marginal or narrowband only where the Moon counts; with it down, broadband."""
    up = _SHOOTING[moon_level(_lit(n).illumination_pct, rule)]
    sky = n.sky
    dark = sun.sky_spans(sky.frame.bands, sun.Sky.DARK)
    spans = moon.dark_spans_on(sky.instants, list(sky.moon_alt), dark, rule.floor_deg)
    return [
        {"start": at(n, a), "end": at(n, b), "kind": kind}
        for a, b, kind in moon.stretches(spans, up=up, down="broad")
    ]


def altitude(n: Night, p: Planned) -> list[dict]:
    """The block's object altitude on the grid, from its start to its end exactly."""
    alt = p.cand.alt
    if alt is None:
        return []
    b, sky = p.block, n.sky
    s, e = sky.index(b.start), sky.index(b.end)
    points = [{"at": at(n, sky.at(i)), "deg": round(float(alt[i]), 1)} for i in range(s, e + 1)]
    points[0]["at"], points[-1]["at"] = at(n, b.start), at(n, b.end)
    return points


def _steps(n: Night, fields: Sequence[tuple[str, str]]) -> list[dict]:
    """The setup's steps: zero means it has none (no roof) and is left out; unwritten is a
    step without minutes, said apart ('Scrivi i tempi')."""
    ns = n.rules.setup
    out = []
    for step, field in fields:
        minutes = getattr(ns, field)
        if minutes != 0:
            out.append({"step": step, "min": minutes, "n": None})
    return out


def _part(n: Night, kind: str, start: dt.datetime, steps: list[dict]) -> dict:
    """A part of the night from `start` as long as its written steps."""
    minutes = sum(s["min"] or 0 for s in steps)
    end = start + dt.timedelta(minutes=minutes)
    return {
        "kind": kind,
        "start": at(n, start),
        "end": at(n, end),
        "written": minutes > 0,
        "steps": steps,
    }


def parts(n: Night, blocks: Sequence[Planned], first: dt.datetime | None, flats: int) -> list:
    """Start from the first shot, a change before each written-out block, closing after the last
    with the flats of `flats` filters when the setup takes them at the end (not sky flats)."""
    if not blocks or first is None:
        return []
    out = []
    start = _steps(n, START_STEPS)
    if start:
        out.append(_part(n, "start", first, start))
    change = [s for s in _steps(n, CHANGE_STEPS) if s["min"]]
    if change:
        lead = dt.timedelta(minutes=sum(s["min"] for s in change))
        out += [_part(n, "change", p.block.start - lead, change) for p in blocks]
    close = _steps(n, CLOSE_STEPS[:-1]) + _flats(n, flats) + _steps(n, CLOSE_STEPS[-1:])
    if close:
        out.append(_part(n, "close", max(p.block.end for p in blocks), close))
    return out


def _flats(n: Night, filters: int) -> list[dict]:
    """The closing's flats step, as the totals count it; none when they take no time."""
    minutes = night_block.end_flats_min(n.rules.setup, n.sky.frame, filters)
    return [{"step": "flat", "min": minutes, "n": filters}] if minutes else []
