"""The automatic plan of a Deep sky night as the board does it (tavola v97 `riempi`, 360-392;
piano-della-notte.md): who leaves first, never under the minimum, then toward the transit."""

import datetime as dt
import math
from collections.abc import Sequence
from dataclasses import dataclass, field, replace

import numpy as np

from ..db import config
from ..units import SECONDS_PER_HOUR
from .night_setup import NightSetup
from .night_sky import STEP_MIN, Candidate, Line, NightSky

# The last block ends early: the last frame is saved before the end.
LAST_FRAME_MIN = 2  # [D notte-col-plugin.md par. 5: the last block ends 2 min early, last save]


@dataclass(frozen=True, slots=True)
class Timing:
    """The setup's written times in minutes, unwritten as zero (and listed as missing)."""

    start_min: float  # cooling, unpark, opening
    change_min: float  # slew and centring, autofocus: before every block
    close_min: float  # park, closing, warming; flats apart
    missing: tuple[str, ...]  # the names of the unwritten ones, NightSetup fields


# Before the first block, each step with the setup's field, in the order they happen (board
# v100 `passi`: 'raffreddamento, apre il tetto, unpark').
START_STEPS = (("cool", "cool_min"), ("open", "open_min"), ("unpark", "unpark_min"))
# Before each block: slew and centring, then autofocus.
CHANGE_STEPS = (("slew", "slew_min"), ("focus", "focus_min"))
# After the last block: park, roof or cover, and warming last (after the flats, shot cold).
CLOSE_STEPS = (("park", "park_min"), ("close", "close_min"), ("warm", "warm_min"))
# Costs inside a block, counted with its frames.
_DURING = ("filter_s", "dither_s", "download_s", "focus_every_h", "flip_min")
# The times a plan needs, in Impostazioni's order (board v100 `tempi`).
_SETTINGS = (
    "cool_min", "unpark_min", "open_min", "park_min", "close_min", "warm_min",
    *(f for _, f in CHANGE_STEPS), *_DURING,
)  # fmt: skip


def timing(ns: NightSetup) -> Timing:
    """Sums of the written times; what is missing is said, never guessed."""

    def total(steps: Sequence[tuple[str, str]]) -> float:
        return sum(getattr(ns, f) or 0.0 for _, f in steps)

    missing = tuple(n for n in _SETTINGS if getattr(ns, n) is None)
    if ns.flat_min is None and ns.flat_on is not False:
        missing += ("flat_min",)
    return Timing(total(START_STEPS), total(CHANGE_STEPS), total(CLOSE_STEPS), missing)


@dataclass(frozen=True, slots=True)
class Rules:
    """What a setup's night is computed with: its written times, their sums, the preferences."""

    setup: NightSetup
    timing: Timing
    prefs: config.Preferences

    @classmethod
    def of(cls, ns: NightSetup, prefs: config.Preferences) -> "Rules":
        """The rules of a setup's written night."""
        return cls(ns, timing(ns), prefs)


@dataclass(frozen=True, slots=True)
class Block:
    """One block of the plan: an object (a project or a mosaic panel) or its stars (D4)."""

    id: str
    kind: str  # "oggetto" | "stelle"
    project_id: int
    panel: int
    start: dt.datetime
    end: dt.datetime
    by_hand: bool = False
    per_round: tuple[tuple[str, int], ...] = ()  # the user's frames per round for this night
    exposure_s: float | None = None  # Ricerca: the user's exposure for this night

    @property
    def key(self) -> tuple[int, int]:
        """The candidate the block shoots."""
        return self.project_id, self.panel


def per_round(lines: Sequence[Line]) -> dict[str, int]:
    """Frames per round (D11): frames still to shoot as smallest whole numbers, at least one;
    nothing left anywhere, the goals' ratio. A row with nothing to shoot sits out."""
    frames = {ln.filter_key: ln.to_shoot_s / ln.exposure_s for ln in lines if ln.to_shoot_s > 0}
    if not frames:
        frames = {ln.filter_key: ln.goal_s / ln.exposure_s for ln in lines if ln.goal_s > 0}
    if not frames:
        return {}
    least = min(frames.values())
    return {k: max(1, round(v / least)) for k, v in frames.items()}


def need_min(c: Candidate, rules: Rules) -> float:
    """Minutes to shoot what is left, with the round's own overheads: frames, download, dither
    every N, filter changes with a wheel, an autofocus every N hours."""
    ns = rules.setup
    rounds = per_round(c.lines)
    shoot = {ln.filter_key: ln for ln in c.lines if ln.filter_key in rounds}
    shot_s = sum(rounds[k] * ln.exposure_s for k, ln in shoot.items())
    if shot_s <= 0:
        return 0.0
    frames = sum(rounds.values())
    extra = frames * (ns.download_s or 0.0)
    extra += (frames // max(1, rules.prefs.nina_dither_every)) * (ns.dither_s or 0.0)
    extra += len(shoot) * (ns.filter_s or 0.0) if len(shoot) > 1 else 0.0
    total_s = c.to_shoot_s * (shot_s + extra) / shot_s
    if ns.focus_every_h and ns.focus_min:
        total_s += total_s / SECONDS_PER_HOUR / ns.focus_every_h * ns.focus_min * 60
    return total_s / 60


def weighed_s(ok: np.ndarray, sky: NightSky) -> tuple[int, bool]:
    """Seconds of the night's cells in `ok`, each by its forecast light (ADR 0034, Ore di posa),
    an unknown light by 1; and whether every light was known (False without a forecast)."""
    f = sky.frame
    if f.start is None or f.end is None:
        return 0, sky.weather is not None
    lo, hi = sky.index(f.start.at), sky.index(f.end.at)
    cells = ok[lo:hi]
    if sky.weather is None:
        return int(cells.sum()) * STEP_MIN * 60, False
    light = sky.weather.light[lo:hi][cells]
    known = not np.isnan(light).any()
    return round(float(np.nan_to_num(light, nan=1.0).sum()) * STEP_MIN * 60), known


def exposure_s(c: Candidate, sky: NightSky) -> int | None:
    """The proposal's "ore di posa": its usable seconds by the forecast's light; None where a
    usable second has no light, or without a forecast."""
    s, known = weighed_s(c.allowed.any(axis=1), sky)
    return s if known else None


def ordered(cands: Sequence[Candidate], sky: NightSky) -> list[Candidate]:
    """Proposals' order (par. 3; Target Scheduler): closes tonight, Ore di posa (unknown light
    weighs 1), fewest hours left; a mosaic's panels together, the furthest behind first."""
    by_project: dict[int, list[Candidate]] = {}
    for c in cands:
        by_project.setdefault(c.project_id, []).append(c)

    def rank(group: list[Candidate]) -> tuple:
        exposure = max(weighed_s(c.allowed.any(axis=1), sky)[0] for c in group)
        return (
            not group[0].closes,
            -exposure,
            sum(c.to_shoot_s for c in group),
            group[0].project_id,
        )

    out: list[Candidate] = []
    for group in sorted(by_project.values(), key=rank):
        out += sorted(group, key=lambda c: (-c.to_shoot_s, c.panel))
    return out


@dataclass
class _Run:
    """The composition's state: the grid bounds, the taken spans (indices), the change gap, and
    per candidate its usable sky and the slots it still needs."""

    sky: NightSky
    t0: int
    t1: int
    gap: int  # slots of change between two blocks
    taken: list[tuple[int, int]]
    minimum: int  # slots of the minimum time
    usable: dict[tuple[int, int], np.ndarray] = field(default_factory=dict)
    need: dict[tuple[int, int], int] = field(default_factory=dict)
    whole: set[tuple[int, int]] = field(default_factory=set)  # panels shot only whole (D9)
    placed: list[Block] = field(default_factory=list)
    ahead: dict[tuple[int, int], list[tuple[int, int]]] = field(default_factory=dict)  # stretches
    cut: list[Candidate] = field(default_factory=list)  # out of the sweep before setting

    def free(self, s: int, e: int) -> bool:
        """[s, e) inside the night and clear of every taken span by the change gap."""
        if s < self.t0 or e > self.t1:
            return False
        return all(e + self.gap <= a or s >= b + self.gap for a, b in self.taken)

    def leaves(self, c: Candidate, t: int, *, sky: bool = False) -> int:
        """The first slot from `t` on where the candidate can no longer shoot; with `sky`, on
        its real sky, poor hours ignored (who sets first, rule 2)."""
        u = c.allowed.any(axis=1) if sky else self.usable[c.project_id, c.panel]
        m = t
        while m + 1 < len(u) and u[m + 1]:
            m += 1
        return m + 1

    def least(self, c: Candidate) -> int:
        """Slots under which its block does not start: the minimum time, or all it needs."""
        need = self.need[c.project_id, c.panel]
        return need if (c.project_id, c.panel) in self.whole else min(self.minimum, need)

    def look_ahead(self, rest: Sequence[Candidate]) -> None:
        """Writes each candidate's stretches of usable sky in the room free now."""
        room = np.array([self.free(i, i + 1) for i in range(len(self.sky.instants))])
        for c in rest:
            key = (c.project_id, c.panel)
            edges = np.flatnonzero(np.diff(np.concatenate(([0], self.usable[key] & room, [0]))))
            self.ahead[key] = [(int(a), int(b)) for a, b in edges.reshape(len(edges) // 2, 2)]

    def comes_up(self, c: Candidate, t: int) -> int | None:
        """The first slot from `t` on with at least its shortest block ahead."""
        spans = ((max(a, t), b) for a, b in self.ahead[c.project_id, c.panel])
        return next((a for a, b in spans if b - a >= self.least(c)), None)

    def gives_way(self, c: Candidate, rest: Sequence[Candidate], t: int) -> int:
        """Where a block started at `t` ends for another project that comes up later and sets
        before it, a change earlier; a last good month gives way only to another one."""
        sets = self.leaves(c, t, sky=True)
        end = self.t1
        for o in rest:
            if o.project_id == c.project_id or (c.closes and not o.closes):
                continue
            up = self.comes_up(o, t)
            if up is not None and up > t and self.leaves(o, up, sky=True) < sets:
                end = min(end, up - self.gap)
        return end


def _longest(ok: np.ndarray) -> int:
    """Slots of the longest stretch without a break."""
    best = now = 0
    for x in ok:
        now = now + 1 if x else 0
        best = max(best, now)
    return best


def _slots(minutes: float) -> int:
    """Minutes as grid slots, rounded up: a block never ends before its frames."""
    return math.ceil(round(minutes, 6) / STEP_MIN)


def bounds(sky: NightSky, t: Timing) -> tuple[int, int] | None:
    """First and past-last slot a block may use: after the start's steps and a change, until the
    end minus the last frame's save. None: the night has no start or end."""
    f = sky.frame
    if f.start is None or f.end is None:
        return None
    first = f.start.at + dt.timedelta(minutes=t.start_min + t.change_min)
    last = f.end.at - dt.timedelta(minutes=LAST_FRAME_MIN)
    return sky.index_from(first), sky.index(last)  # steps longer than the day: no slot


# Slots a block needs free and usable ahead to start.
START_SLOTS = 3  # [D tavola v97 368: a block may start where 15 free, usable minutes follow]


def fill(
    sky: NightSky, cands: Sequence[Candidate], kept: Sequence[Block], rules: Rules
) -> list[Block]:
    """'Completa' around `kept`, 'Rifai' from none, candidates in the proposals' order. Rule 6:
    first outside the poor hours, then who has no block takes them where room is left."""
    edges = bounds(sky, rules.timing)
    if edges is None:
        return list(kept)
    taken = [(sky.index(b.start), sky.index(b.end)) for b in kept]
    run = _Run(
        sky, *edges, _slots(rules.timing.change_min), taken, _slots(rules.prefs.planner_min_min)
    )
    inside = {b.key for b in kept}
    rest = [c for c in cands if (c.project_id, c.panel) not in inside]
    for c in rest:
        key = (c.project_id, c.panel)
        run.need[key] = _slots(need_min(c, rules))
        tonight = c.allowed[run.t0 : run.t1].any(axis=1)  # its real sky, the other blocks aside
        if c.panel_count > 1 and run.need[key] <= _longest(tonight):
            run.whole.add(key)  # a longer one takes more nights, as a single field
    poor = sky.weather.poor if sky.weather is not None and sky.weather.poor.any() else None
    placed: list[Block] = []
    for avoid in (poor, None) if poor is not None else (None,):
        rest = [c for c in rest if (c.project_id, c.panel) not in {b.key for b in placed}]
        placed += _pass(run, rest, cands, avoid)
    objects = [*kept, *placed]
    stars = _stars(run, cands, objects, rules.setup)
    return sorted([*objects, *stars], key=lambda b: b.start)


def _pass(
    run: _Run, rest: list[Candidate], cands: Sequence[Candidate], avoid: np.ndarray | None
) -> list[Block]:
    """One sweep of the night for `rest`, its usable sky without the `avoid` cells, then more for
    who was cut, while they place; its blocks moved toward the transit inside that same sky."""
    for c in rest:
        u = c.allowed.any(axis=1)
        run.usable[c.project_id, c.panel] = u if avoid is None else u & ~avoid
    first = len(run.placed)
    _sweep(run, rest)
    while run.cut:
        again, run.cut = run.cut, []
        for c in again:
            _lengthen(run, c)
        _sweep(run, [c for c in again if run.need[c.project_id, c.panel] >= run.minimum])
    return [_toward_transit(run, b, cands) for b in run.placed[first:]]


def _sweep(run: _Run, rest: list[Candidate]) -> None:
    """The night from its first slot to its last, a block at a time."""
    run.look_ahead(rest)
    tick = run.t0
    while tick + START_SLOTS <= run.t1 and rest:
        tick = _place(run, rest, tick)


def _lengthen(run: _Run, c: Candidate) -> None:
    """A cut block goes on where nobody took the room it left: who it gave way to had to wait."""
    n = max(i for i, b in enumerate(run.placed) if b.key == (c.project_id, c.panel))
    b = run.placed[n]
    s, e = run.sky.index(b.start), run.sky.index(b.end)
    run.taken.remove((s, e))
    last = min(run.leaves(c, s), e + run.need[b.key])
    end = e
    while end < last and run.free(s, end + 1):
        end += 1
    run.taken.append((s, end))
    run.need[b.key] -= end - e
    run.placed[n] = replace(b, end=run.sky.at(end))


def stars_min(lines: Sequence[Line], ns: NightSetup) -> float:
    """A star block's minutes (D4): each row's frames with their download."""
    shoot = sum(
        ln.to_shoot_s + ln.to_shoot_s / ln.exposure_s * (ns.download_s or 0.0) for ln in lines
    )
    return shoot / 60


def _stars(
    run: _Run, cands: Sequence[Candidate], objects: Sequence[Block], ns: NightSetup
) -> list[Block]:
    """A "stelle" block for each planned project that asks for stars, in the evening twilight
    where it is up, else the morning's (D4); outside the minimum time. No room: no block."""
    sky = run.sky
    planned = {b.project_id for b in objects if b.kind == "oggetto"}
    have = {b.project_id for b in objects if b.kind == "stelle"}
    out = []
    for c in cands:
        if c.project_id not in planned or c.project_id in have or not c.stars or c.panel > 1:
            continue
        span = _slots(stars_min(c.stars, ns))
        twilight = {i for i, k in enumerate(sky.sky) if k.value != "dark" and c.up[i]}
        s = next(
            (
                s
                for s in sorted(twilight)
                if run.free(s, s + span) and twilight >= set(range(s, s + span))
            ),
            None,
        )
        if s is not None:
            out.append(
                Block(f"s{c.project_id}", "stelle", c.project_id, 0, sky.at(s), sky.at(s + span))
            )
            run.taken.append((s, s + span))
            have.add(c.project_id)
    return out


def _place(run: _Run, rest: list[Candidate], t: int) -> int:
    """One step of the board's loop: a block at `t` and the next free slot, or `t` + 1. Who leaves
    first goes first, until its hours are shot, it leaves, gives way or meets the next block."""
    if not run.free(t, t + START_SLOTS):
        return t + 1
    up_now = [c for c in rest if _ok(run.usable[c.project_id, c.panel], t, START_SLOTS)]
    gap_end = t + START_SLOTS
    while gap_end + 1 <= run.t1 and run.free(t, gap_end + 1):
        gap_end += 1
    for c in sorted(up_now, key=lambda c: (run.leaves(c, t, sky=True), rest.index(c))):
        key = (c.project_id, c.panel)
        leaves = run.leaves(c, t)
        end = min(t + run.need[key], leaves, gap_end, run.gives_way(c, rest, t))
        if end > t and end - t >= run.least(c):
            block_id = f"{key[0]}.{key[1]}.{len(run.placed)}"
            sky = run.sky
            run.placed.append(Block(block_id, "oggetto", *key, sky.at(t), sky.at(end)))
            run.taken.append((t, end))
            run.need[key] -= end - t
            if run.need[key] <= 0 or end < leaves:
                rest.remove(c)
                run.cut.append(c)
            return end + run.gap
    return t + 1


def _ok(u: np.ndarray, t: int, span: int) -> bool:
    """Usable for `span` slots from `t`."""
    return t + span <= len(u) and bool(u[t : t + span].all())


def _toward_transit(run: _Run, b: Block, cands: Sequence[Candidate]) -> Block:
    """The block as near its transit as the free room and its usable sky allow (rule 3)."""
    c = next(x for x in cands if (x.project_id, x.panel) == b.key)
    if c.transit is None:
        return b
    sky = run.sky
    s0, e0 = sky.index(b.start), sky.index(b.end)
    d = e0 - s0
    others = [span for span in run.taken if span != (s0, e0)]
    lo = max([run.t0, *[z + run.gap for _, z in others if z <= s0]])
    hi = min([run.t1, *[a - run.gap for a, _ in others if a >= e0]])
    ideal = sky.index(c.transit) - d // 2
    u = run.usable[b.key]
    fits = [s for s in range(lo, hi - d + 1) if _ok(u, s, d)]
    best = min(fits, key=lambda s: (abs(s - ideal), s != s0), default=s0)
    if abs(best - ideal) >= abs(s0 - ideal):
        return b
    run.taken[run.taken.index((s0, e0))] = (best, best + d)
    return replace(b, start=sky.at(best), end=sky.at(best + d))
