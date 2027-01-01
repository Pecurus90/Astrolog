"""What a planned block holds (piano-della-notte.md; tavola v97 470-506, 674-684): bands, count,
why, conflicts, flip, and the night's totals. Numbers and instants: the page writes the words."""

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

from ..db import config
from ..ephemeris import moon
from ..units import SECONDS_PER_HOUR, angular_separations_deg
from ..vocab.filters import MoonBand
from .night_compose import Block, Rules, Timing, per_round
from .night_frame import NightFrame
from .night_setup import NightSetup
from .night_sky import Candidate, Line, NightSky
from .project_tonight import overlap_s


@dataclass(frozen=True, slots=True)
class Band:
    """A stretch of a block where the same rows may shoot, and their frames per round."""

    start: dt.datetime
    end: dt.datetime
    rows: tuple[tuple[Line, int], ...]  # (row, frames per round)
    changed: frozenset[str] = frozenset()  # filter keys whose frames per round differ tonight


@dataclass
class Count:
    """'Ha 12 x 300 s = 1 h / dither 4 x 34 s / filtro 8 s / autofocus 1 x 3 min -> 1 h 05'."""

    frames: dict[str, int] = field(default_factory=dict)  # filter key -> frames in the block
    dithers: int = 0
    downloads: int = 0
    filter_changes: int = 0
    focuses: int = 0
    flip: bool = False


def bands(b: Block, c: Candidate, sky: NightSky) -> list[Band]:
    """The block cut where the allowed rows change. A stretch where none may shoot (a block put
    by hand) keeps the rows of the stretch before it, or after it: the conflict says why."""
    s, e = sky.index(b.start), sky.index(b.end)
    if e <= s:
        return []
    keys = [frozenset(int(j) for j in np.flatnonzero(c.allowed[i])) for i in range(s, e)]
    filled = _fill_gaps(keys) or [frozenset(range(len(c.lines)))] * len(keys)
    out: list[Band] = []
    run_from = 0
    for i in range(1, len(filled) + 1):
        if i == len(filled) or filled[i] != filled[run_from]:
            lines = [c.lines[j] for j in sorted(filled[run_from])]
            start = b.start if run_from == 0 else sky.at(s + run_from)
            end = b.end if i == len(filled) else sky.at(s + i)
            out.append(Band(start, end, *_with_rounds(lines, b)))
            run_from = i
    return out


def _fill_gaps(keys: list[frozenset[int]]) -> list[frozenset[int]] | None:
    """Empty stretches take the rows before them, or after them at the start; None: all empty."""
    if not any(keys):
        return None
    out = list(keys)
    last = next(k for k in out if k)
    for i, k in enumerate(out):
        out[i] = k or last
        last = out[i]
    return out


def _with_rounds(
    lines: Sequence[Line], b: Block
) -> tuple[tuple[tuple[Line, int], ...], frozenset[str]]:
    """Each row with its frames per round: the user's for this night where written (D11); and
    the rows where those differ from the project's."""
    rounds = per_round(lines)
    mine = dict(b.per_round)
    rows = [ln for ln in lines if ln.filter_key in rounds or ln.filter_key in mine]
    changed = frozenset(k for k, v in mine.items() if v != rounds.get(k, 1))
    return tuple(
        (ln, mine.get(ln.filter_key, rounds.get(ln.filter_key, 1))) for ln in rows
    ), changed


def flip_zone(
    ns: NightSetup, transit: dt.datetime | None
) -> tuple[dt.datetime, dt.datetime] | None:
    """From the pause before the meridian to the latest flip after it (PN, "Meridian flip"); a
    number nobody wrote is zero: the meridian alone."""
    if transit is None:
        return None
    return (
        transit - dt.timedelta(minutes=ns.flip_pause_min or 0),
        transit + dt.timedelta(minutes=ns.flip_max_min or 0),
    )


def flip_lost_s(ns: NightSetup) -> float | None:
    """Seconds a flip takes from the frames: itself, and with a pause the wait from it to the flip
    [C N.I.N.A. docs, Automated Meridian Flip: no imaging from the pause to 'Minutes after']."""
    pause = ns.flip_pause_min or 0.0
    wait = pause + (ns.flip_after_min or 0.0) if pause else 0.0
    return None if ns.flip_s is None and not wait else (ns.flip_s or 0.0) + wait * 60


def count(
    b: Block,
    parts: Sequence[Band],
    c: Candidate,
    rules: Rules,
    wheel: bool,
) -> Count:
    """The block's frames, round by round in each band until its end, with the round's own
    overheads; an autofocus every N hours; the flip when the transit falls inside."""
    ns, prefs = rules.setup, rules.prefs
    out = Count()
    flip = flip_lost_s(ns)
    out.flip = c.transits_in(b.start, b.end) and flip is not None
    lost = flip or 0.0 if out.flip else 0.0
    every, dither_s, m = max(1, prefs.nina_dither_every), ns.dither_s or 0.0, c.moving
    if m is not None:  # its own dithers, and the changes between its parts
        every, dither_s = max(1, m.dither_every), m.dither_s
        lost += (m.parts - 1) * rules.timing.change_s
    for part in parts:
        length = (part.end - part.start).total_seconds() - lost
        lost = max(0.0, -length)  # what a short band cannot pay, the next one does
        lap = _round_s(part, ns, dither_s / every, wheel)
        laps = int(max(0.0, length) // lap) if lap > 0 else 0
        for ln, n in part.rows:
            out.frames[ln.filter_key] = out.frames.get(ln.filter_key, 0) + laps * n
        frames = laps * sum(n for _, n in part.rows)
        out.downloads += frames
        out.dithers += frames // every
        out.filter_changes += laps * len(part.rows) if wheel and len(part.rows) > 1 else 0
    if ns.focus_every_h and ns.focus_s:
        hours = (b.end - b.start).total_seconds() / SECONDS_PER_HOUR
        out.focuses = int(hours // ns.focus_every_h)
    return out


def _round_s(part: Band, ns: NightSetup, dither_s: float, wheel: bool) -> float:
    """One round's seconds: frames with their download and `dither_s`, filter changes."""
    frames = sum(n for _, n in part.rows)
    s = sum(n * (ln.exposure_s + (ns.download_s or 0.0)) for ln, n in part.rows)
    s += frames * dither_s
    if wheel and len(part.rows) > 1:
        s += len(part.rows) * (ns.filter_s or 0.0)
    return s


@dataclass(frozen=True, slots=True)
class Why:
    """One reason of a block's hour (PN, "Il perche' dell'ora"): the page words it."""

    kind: str  # transit | setting | horizon | ceiling | twilight | moon_first | moon_after
    at: dt.datetime
    first: tuple[str, ...] = ()  # filter names shot first
    then: tuple[str, ...] = ()  # filter names from `at` on
    altitude_deg: int | None = None


def why(
    b: Block, parts: Sequence[Band], c: Candidate, sky: NightSky, prefs: config.Preferences
) -> list[Why]:
    """Only for a block the plan put: moved by hand it loses the line (PN 114)."""
    if b.by_hand or b.kind != "oggetto" or not parts:
        return []
    out = []
    s = sky.index(b.start)
    if sky.sky[s].value != "dark":
        out.append(Why("twilight", b.start, first=_names(parts[0])))
    out += _moon_why(parts)
    if c.transit is not None and c.transits_in(b.start, b.end):
        out.append(Why("transit", c.transit))
    else:
        out += _leaving(b, c, sky, prefs)
    return out


def _names(part: Band) -> tuple[str, ...]:
    """The band's filter names, as the wheel carries them."""
    return tuple(ln.filter_name or ln.filter_key for ln, _ in part.rows)


def _moon_why(parts: Sequence[Band]) -> list[Why]:
    """'Ha con la Luna, RGB dopo le 01:30' / "LRGB prima della Luna, Ha dalle 23:40": the first
    change between broad and narrow rows."""
    for a, z in zip(parts, parts[1:], strict=False):
        broad_a = any(ln.band == MoonBand.BROAD for ln, _ in a.rows)
        broad_z = any(ln.band == MoonBand.BROAD for ln, _ in z.rows)
        if broad_a != broad_z:
            kind = "moon_first" if broad_a else "moon_after"
            return [Why(kind, z.start, first=_names(a), then=_names(z))]
    return []


def _leaving(b: Block, c: Candidate, sky: NightSky, prefs: config.Preferences) -> list[Why]:
    """'prima che scenda: sotto 30 deg alle 23:10', behind the horizon or over the high edge: the
    block ends where the object leaves the open sky."""
    e = sky.index(b.end)
    if e < len(c.up) and not c.up[e] and c.up[max(0, e - 1)]:
        kind = _left_by(c, e) or "setting"
        return [Why(kind, b.end, altitude_deg=prefs.planner_alt_deg)]
    return []


def _left_by(c: Candidate, i: int) -> str | None:
    """The site's edge that hides the object at a cell; None: only the minimum altitude."""
    if c.roofed[i]:
        return "ceiling"
    return "horizon" if c.walled[i] else None


@dataclass(frozen=True, slots=True)
class Conflict:
    """A broken rule on a block (PN, "Conflitti in rosso"): the page words it."""

    kind: str  # overlap | below | horizon | ceiling | moon | flip_pause
    at: dt.datetime | None = None
    other: str | None = None  # the other block's name
    moon_deg: int | None = None
    need_deg: int | None = None
    altitude_deg: int | None = None


def conflicts(
    b: Block,
    c: Candidate,
    others: Sequence[tuple[Block, str]],
    sky: NightSky,
    rules: Rules,
) -> list[Conflict]:
    """Only decided rules: overlap, under the floor, the flip in the pause before the meridian
    (tavola 506); the Moon is `moon_conflict`, on the bands. The weather is never a conflict."""
    ns, prefs = rules.setup, rules.prefs
    out = [
        Conflict("overlap", other=name)
        for o, name in others
        if o.id != b.id and o.start < b.end and b.start < o.end
    ]
    s, e = sky.index(b.start), sky.index(b.end)
    down = [i for i in range(s, e) if not c.up[i]]
    if down:
        kind = _left_by(c, down[0]) or "below"
        out.append(Conflict(kind, at=sky.at(down[0]), altitude_deg=prefs.planner_alt_deg))
    if _flip_in_pause(b, c, ns):
        out.append(Conflict("flip_pause"))
    return out


def moon_conflict(
    c: Candidate, parts: Sequence[Band], sky: NightSky, prefs: config.Preferences
) -> list[Conflict]:
    """'Luna a 38 deg: in banda larga servono 45 deg.': a band shooting a broadband row with the
    Moon up and nearer than its rule (PN par. 5: each band only the rows its Moon allows)."""
    near = [
        moon_nearest_deg(c, sky.index(x.start), sky.index(x.end), sky, prefs)
        for x in parts
        if any(ln.band == MoonBand.BROAD for ln, _ in x.rows)
    ]
    seen = [d for d in near if d is not None]
    nearest = min(seen) if seen else None
    need = moon.avoidance_deg(*config.moon_avoidance(prefs, MoonBand.BROAD), sky.moon_age)
    if nearest is None or nearest >= need:
        return []
    return [Conflict("moon", moon_deg=round(nearest), need_deg=round(need))]


def moon_nearest_deg(
    c: Candidate, s: int, e: int, sky: NightSky, prefs: config.Preferences
) -> float | None:
    """The nearest the Moon comes to the object in grid cells [s, e) while it counts (above the
    Moon rule's floor); None if it never does."""
    if e <= s:
        return None
    up = sky.moon_alt[s:e] > config.moon_rule(prefs).floor_deg
    if not up.any():
        return None
    sep = angular_separations_deg(sky.moon_ra[s:e], sky.moon_dec[s:e], c.ra_deg, c.dec_deg)
    return float(sep[up].min())


def _flip_in_pause(b: Block, c: Candidate, ns: NightSetup) -> bool:
    """The block crosses the meridian and starts or ends between the pause before it and the
    flip's end (tavola 506)."""
    t = c.transit
    if not ns.flip_pause_min or not c.transits_in(b.start, b.end):
        return False
    assert t is not None  # transits_in holds only with a transit
    lo = t - dt.timedelta(minutes=ns.flip_pause_min)
    hi = lo + dt.timedelta(seconds=flip_lost_s(ns) or 0.0)
    return any(lo < m < hi for m in (b.start, b.end))


@dataclass(frozen=True, slots=True)
class Totals:
    """'Buio 7 h 40 / pianificato 6 h 10 / avvio, cambi, chiusura e flat 1 h 05 / libero 25 min'."""

    dark_s: int
    planned_s: int
    overhead_s: int
    free_s: int
    flat: bool


def end_flats_s(ns: NightSetup, f: NightFrame, filters: int) -> float:
    """'Flat a fine notte': seconds per filter of the night, unless the dawn sky takes them
    (after the end, not inside it)."""
    sky_flats = f.flats is not None and f.flats.start is not None
    return (ns.flat_s or 0.0) * filters if ns.flat_on and not sky_flats else 0.0


def totals(
    blocks: Sequence[Block], sky: NightSky, t: Timing, ns: NightSetup, filters_used: int
) -> Totals:
    """Seconds of each part of the night: start, a change per block, closing and flats when the
    setup takes them, none for an empty plan; free is the dark left (PN, "Totali ed export")."""
    f = sky.frame
    flat = bool(ns.flat_on)
    if f.start is None or f.end is None:
        return Totals(0, 0, 0, 0, flat)
    lo, hi = f.start.at, f.end.at
    dark = sum(
        overlap_s((x.starts_at, x.ends_at), lo, hi) for x in f.bands if x.kind.value == "dark"
    )
    planned = sum((b.end - b.start).total_seconds() for b in blocks)
    flats = end_flats_s(ns, f, filters_used)
    over = t.start_s + t.change_s * len(blocks) + t.close_s + flats if blocks else 0
    free = dark - planned - over
    return Totals(round(dark), round(planned), round(over), max(0, round(free)), flat)
