"""The night plan saved per setup, site and night (notte-col-plugin.md par. 1, 5): blocks, the
plan before the last fill, two stamps; the rest is computed on every ask, never stale."""

import datetime as dt
import json
import sqlite3
from collections.abc import Collection, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum

import numpy as np

from ..clock import iso_z, now_iso, parse_iso
from ..db import config
from ..site_of import Site
from . import (
    night_compose,
    night_flats,
    night_frame,
    night_light,
    night_setup,
    night_sky,
    research_campaigns,
    research_events,
    research_formula,
    research_moving,
    research_plan,
    research_supernovae,
    research_visits,
    rigs,
)
from .night_compose import Block
from .night_sky import STEP_MIN, Candidate, NightSky

# The shortest block the page lets a hand leave.
HAND_MIN = 15  # [D tavola v97 389: a block dragged or stretched by hand keeps at least 15 min]
# The kinds with more objects than a night holds: a plan takes a few new ones of each.
_FEW = (research_supernovae.KIND, research_campaigns.KIND, research_visits.KIND)
# How near an edge snaps to a neighbour's change.
SNAP_MIN = 8  # [D tavola v97 389: an edge within 8 min of a neighbour's change snaps to it]
# The most frames per round the page's + reaches; more is refused (bad_rounds).
ROUND_FRAMES = range(1, 21)  # [D tavola Piano della notte v100: `giri` Math.min(20, nv)]
# A saved plan by setup, site, night and kind.
_READ = (
    "SELECT blocks_json, before_json, changed_at, requested_at FROM night_plans"
    " WHERE rig_key = ? AND site_id = ? AND night_date = ? AND kind = ?"
)
# The first plan of a night, written once: two first askers write one.
_FIRST = (
    "INSERT INTO night_plans (rig_key, site_id, night_date, kind, blocks_json, changed_at)"
    " VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING"
)
# A changed plan, whole.
_WRITE = (
    "INSERT INTO night_plans"
    " (rig_key, site_id, night_date, kind, blocks_json, before_json, changed_at)"
    " VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT (rig_key, site_id, night_date, kind) DO UPDATE SET"
    " blocks_json = excluded.blocks_json, before_json = excluded.before_json,"
    " changed_at = excluded.changed_at"
)
# Whether the setup has the other plan too that night, on any site: the telescope is one.
_OTHER = (
    "SELECT site_id FROM night_plans"
    " WHERE rig_key = ? AND night_date = ? AND kind <> ? AND json_array_length(blocks_json) > 0"
    " ORDER BY site_id <> ?, site_id"
)
# The plans of a kind saved for a night and the ones after.
_FROM = "SELECT rig_key, site_id, night_date FROM night_plans WHERE night_date >= ? AND kind = ?"
# The plugin's ask, stamped alone.
_ASKED = (
    "UPDATE night_plans SET requested_at = ?"
    " WHERE rig_key = ? AND site_id = ? AND night_date = ? AND kind = ?"
)


class NightKind(StrEnum):
    """The plugin's `notte`: the two plans always ready (notte-col-plugin.md par. 4), and the trial
    of the setup's times, never saved (`trial_plan`)."""

    DEEPSKY = "deepsky"
    RESEARCH = "ricerca"
    TRIAL = "prova"


# A saved plan's key: setup, site, evening, kind.
Key = tuple[str, int, str, NightKind]


class Action(StrEnum):
    """What the page asks: open, Completa, Rifai, Annulla, Aggiungi, put (drop, drag, stretch), take
    out; for the night alone, a row's frames per round or a Ricerca series' exposure."""

    OPEN = "open"
    COMPLETE = "complete"
    REDO = "redo"
    REVERT = "revert"
    ADD = "add"
    PUT = "put"
    REMOVE = "remove"
    ROUNDS = "rounds"
    EXPOSURE = "exposure"


@dataclass(frozen=True, slots=True)
class Saved:
    """A saved plan: its blocks, the blocks before the last fill, its two stamps."""

    blocks: tuple[Block, ...]
    before: tuple[Block, ...] | None  # the plan before the last fill, for "Annulla"
    changed_at: str
    requested_at: str | None


@dataclass(frozen=True)
class Night:
    """Everything one plan is computed from: setup, site, night, sky and candidates in order."""

    rig_key: str
    site: Site
    rules: night_compose.Rules
    sky: NightSky
    candidates: tuple[Candidate, ...]
    left_out: tuple[night_sky.LeftOut, ...] = ()  # its open projects no night can plan
    kind: NightKind = NightKind.DEEPSKY
    gap: research_events.Gap | None = None  # Ricerca: why no minimum was looked for
    transit_gap: research_events.Gap | None = None  # Ricerca: why no transit was
    visit_gap: research_events.Gap | None = None  # Ricerca: why no pulsating variable was
    campaign_gap: research_events.Gap | None = None  # Ricerca: why no campaign was
    supernova_gap: research_events.Gap | None = None  # Ricerca: why no supernova was
    moving_gap: research_moving.Gap | None = None  # Ricerca: why no NEO nor comet was
    unwritten: tuple[str, ...] = ()  # Ricerca: the setup's numbers its exposures had to guess
    gain: int | None = None  # the camera's, as N.I.N.A. last said
    field_deg: tuple[float, float] | None = None  # Ricerca: the setup's; None: a datum is missing

    @property
    def setup(self) -> night_setup.NightSetup:
        """The setup's night as it runs (`night_setup.for_the_night`)."""
        return self.rules.setup

    @property
    def timing(self) -> night_compose.Timing:
        """The sums of its written times."""
        return self.rules.timing

    @property
    def prefs(self) -> config.Preferences:
        """The Planner's preferences."""
        return self.rules.prefs

    @property
    def key(self) -> Key:
        """The saved plan's key."""
        return self.rig_key, self.site.id, self.sky.frame.day, self.kind

    @property
    def offered(self) -> tuple[Candidate, ...]:
        """The candidates the rules may place by themselves: not a minimum already shot."""
        return tuple(
            c
            for c in self.candidates
            if c.kind != research_events.MINIMUM or c.event is None or c.event.done is None
        )

    @property
    def automatic(self) -> tuple[Candidate, ...]:
        """Those of `offered` a plan takes without being asked: not a planet that may need a
        larger telescope than one of unknown size, nor every star of the kinds with many."""
        sure = [
            c
            for c in self.offered
            if c.event is None or c.event.planet is None or c.event.planet.known
        ]
        out = [c for c in sure if c.kind not in _FEW]
        for kind in _FEW:
            out += research_visits.automatic([c for c in sure if c.kind == kind])
        return tuple(out)

    def fill(self, cands: Sequence[Candidate], kept: Sequence[Block]) -> list[Block]:
        """The night's rules around `kept`: Deep sky's, or the Ricerca's."""
        rules = research_plan if self.kind == NightKind.RESEARCH else night_compose
        return rules.fill(self.sky, cands, kept, self.rules)

    def candidate(self, b: Block) -> Candidate | None:
        """The candidate a block shoots; None if its project is gone, finished or done. A star
        block is the project's whole field, its first panel for a mosaic."""
        if b.kind == "stelle":
            return next(
                (c for c in self.candidates if c.project_id == b.project_id and c.stars), None
            )
        mine = (c for c in self.candidates if (c.kind, c.project_id, c.panel) == (b.kind, *b.key))
        return next(mine, None)


def night(
    conn: sqlite3.Connection, rig_key: str, site: Site, day: str, sky_flats: bool = True
) -> Night:
    """The night's sky with its forecast, and the setup's candidates in the proposals' order;
    without `sky_flats` no flats and no end cut for them (they will not run)."""
    n = _bare(conn, rig_key, site, day, sky_flats)
    cands = night_compose.ordered(night_sky.candidates(conn, n.sky, site, rig_key), n.sky)
    out = tuple(night_sky.left_out(conn, rig_key))
    return replace(n, candidates=tuple(cands), left_out=out)


def _bare(conn: sqlite3.Connection, rig_key: str, site: Site, day: str, sky_flats: bool) -> Night:
    """The setup's night with nobody in it yet: its sky, forecast and rules."""
    ns = night_setup.for_the_night(conn, rig_key)
    flats_deg = (
        night_flats.sun_deg(ns.flat_on, ns.flat_panel, ns.sky_flat_sun_deg) if sky_flats else None
    )
    sky = night_sky.night_sky(site, night_frame.frame(site, day, ns, flats_deg))
    sky = replace(sky, weather=night_light.read(conn, site, day, sky.instants))
    return Night(rig_key, site, night_compose.Rules.of(ns, config.read(conn)), sky, ())


def rig_of(conn: sqlite3.Connection, rig_key: str) -> research_formula.Rig | None:
    """The setup as the minima ask it; None: no longer there."""
    rig_id = {key: r["id"] for key, r in rigs.rigs_with_keys(conn)}.get(rig_key)
    if rig_id is None:
        return None
    wheel = not rigs.says_no_wheel(conn, rig_key)
    return research_formula.Rig(
        rig_id, rig_key, wheel, *research_formula.read(conn, rig_id, rig_key)
    )


def research(  # noqa: PLR0913
    conn: sqlite3.Connection,
    rig_key: str,
    site: Site,
    day: str,
    sky_flats: bool = True,
    stars: Sequence[sqlite3.Row] | None = None,
    rig: research_formula.Rig | None = None,
) -> Night:
    """A Ricerca night: the same sky, no dither nor autofocus inside a series, the events, the NEOs
    and the comets as candidates (`stars`: only these, of one kind). `rig`: already read."""
    n = _bare(conn, rig_key, site, day, sky_flats)
    quiet = replace(n.setup, dither_s=None, focus_every_h=None)
    missing = tuple(m for m in n.timing.missing if m not in ("dither_s", "focus_every_h"))
    rules = replace(n.rules, setup=quiet, timing=replace(n.timing, missing=missing))
    rig = rig or rig_of(conn, rig_key)
    found = dict.fromkeys(research_events.KINDS, research_events.Eclipses())
    moving, moving_gap = (), None
    visits, visit_gap = (), None
    campaigns, campaign_gap = (), None
    supernovae, supernova_gap = (), None
    if rig is not None:
        for kind in research_events.KINDS if stars is None else {r["kind"] for r in stars}:
            found[kind] = research_events.candidates(conn, n.sky, site, rig, rules, kind, stars)
        if stars is None:
            dithers = replace(rules, setup=replace(quiet, dither_s=n.setup.dither_s))
            moving, moving_gap = research_moving.candidates(conn, n.sky, site, rig, dithers)
            moving = research_moving.second_nights(conn, moving, n.sky.frame.day)
            visits, visit_gap = research_visits.candidates(conn, n.sky, site, rig, rules)
            campaigns, campaign_gap = research_campaigns.candidates(conn, n.sky, site, rig, rules)
            supernovae, supernova_gap = research_supernovae.candidates(
                conn, n.sky, site, rig, rules
            )
    events = sorted((c for f in found.values() for c in f.found), key=research_events.order)
    return replace(
        n, rules=rules, candidates=(*events, *moving, *supernovae, *campaigns, *visits),
        kind=NightKind.RESEARCH,
        gap=found[research_events.MINIMUM].gap, transit_gap=found[research_events.TRANSIT].gap,
        moving_gap=moving_gap, visit_gap=visit_gap, campaign_gap=campaign_gap,
        supernova_gap=supernova_gap, unwritten=() if rig is None else rig.unwritten,
        gain=night_setup.read_profile(conn, rig_key).camera_gain,
        field_deg=None if rig is None else rigs.written_field(conn, rig.id),
    )  # fmt: skip


def _block_json(b: Block) -> dict:
    """A block as saved: instants in UTC."""
    return {
        "id": b.id,
        "kind": b.kind,
        "project_id": b.project_id,
        "panel": b.panel,
        "start": iso_z(b.start),
        "end": iso_z(b.end),
        "by_hand": b.by_hand,
        "per_round": [list(p) for p in b.per_round],
        "exposure_s": b.exposure_s,
    }


def _block_of(d: dict) -> Block:
    """A saved block back."""
    start, end = parse_iso(d["start"]), parse_iso(d["end"])
    assert start is not None and end is not None  # written by `_block_json`
    return Block(
        d["id"],
        d["kind"],
        d["project_id"],
        d["panel"],
        start,
        end,
        d["by_hand"],
        tuple((k, n) for k, n in d["per_round"]),
        d.get("exposure_s"),
    )


def _dump(blocks: tuple[Block, ...] | None) -> str | None:
    """Blocks as JSON, None stays None."""
    return None if blocks is None else json.dumps([_block_json(b) for b in blocks])


def load(conn: sqlite3.Connection, key: Key) -> Saved | None:
    """The saved plan, None if none was made for that setup, site, night and kind."""
    row = conn.execute(_READ, key).fetchone()
    if row is None:
        return None
    before = None if row[1] is None else tuple(_block_of(d) for d in json.loads(row[1]))
    return Saved(tuple(_block_of(d) for d in json.loads(row[0])), before, row[2], row[3])


def planned(
    conn: sqlite3.Connection,
    kind: str,
    ids: Collection[int],
    night: str,
    rig_keys: Collection[str] | None,
) -> list[Block]:
    """That night's Ricerca blocks for an object, by its id at each site; `rig_keys` None:
    on every setup."""
    rows = conn.execute(_FROM, (night, NightKind.RESEARCH)).fetchall()
    keys = [(r, s, d, NightKind.RESEARCH) for r, s, d in rows if d == night]
    saved = [load(conn, k) for k in keys if rig_keys is None or k[0] in rig_keys]
    return [b for s in saved if s for b in s.blocks if b.kind == kind and b.project_id in ids]


def take_out(
    conn: sqlite3.Connection, kind: str, star_id: int, night: str, shot_by: Collection[str] | None
) -> None:
    """A star just done leaves the Ricerca plans saved from `night` on, but where a hand put it and
    that night's of the setups that shot it (None: unknown, all). Caller's transaction."""

    def left(blocks: Sequence[Block]) -> tuple[Block, ...]:
        """The blocks without the star's automatic ones."""
        return tuple(b for b in blocks if (b.kind, b.project_id) != (kind, star_id) or b.by_hand)

    for rig_key, site_id, day in conn.execute(_FROM, (night, NightKind.RESEARCH)).fetchall():
        key: Key = (rig_key, site_id, day, NightKind.RESEARCH)
        left_alone = day == night and (shot_by is None or rig_key in shot_by)
        if left_alone or (saved := load(conn, key)) is None:
            continue
        blocks, before = left(saved.blocks), None if saved.before is None else left(saved.before)
        if (blocks, before) != (saved.blocks, saved.before):
            conn.execute(_WRITE, (*key, _dump(blocks), _dump(before), now_iso()))


def other_plan(conn: sqlite3.Connection, n: Night) -> int | None:
    """The site where the same setup and night have blocks in the other plan, Deep sky or Ricerca,
    this one first; None: nowhere."""
    row = conn.execute(_OTHER, (n.rig_key, n.sky.frame.day, n.kind, n.site.id)).fetchone()
    return row[0] if row else None


def _save(conn: sqlite3.Connection, n: Night, blocks: list[Block], before: tuple | None) -> None:
    """Writes the blocks and the plan before them, stamping the change."""
    conn.execute(_WRITE, (*n.key, _dump(tuple(blocks)), _dump(before), now_iso()))


def _in_shape(conn: sqlite3.Connection, n: Night, now: str) -> Saved | None:
    """The saved plan; a project saved with other panels than today's (its setup's field written
    or lost) is composed again around the other blocks, and saved."""
    saved = load(conn, n.key)
    if saved is None:
        return None
    mosaic = {c.project_id: c.panel_count > 1 for c in n.candidates}
    objects = [b for b in saved.blocks if b.kind == "oggetto" and b.project_id in mosaic]
    stale = {b.project_id for b in objects if mosaic[b.project_id] != (b.panel > 0)}
    if not stale:
        return saved
    kept = [b for b in saved.blocks if b.project_id not in stale]
    mine = [c for c in n.candidates if c.project_id in stale]
    blocks = tuple(night_compose.fill(n.sky, mine, kept, n.rules))
    conn.execute(_WRITE, (*n.key, _dump(blocks), _dump(saved.before), now))
    return load(conn, n.key)


def _made(n: Night, kinds: Collection[str]) -> list[Block]:
    """The automatic plan, the Ricerca `kinds` asked placed first and the others around them."""
    first = [c for c in n.automatic if c.kind in kinds]
    return n.fill(n.automatic, n.fill(first, []))


def for_plugin(conn: sqlite3.Connection, n: Night, kinds: Collection[str] = ()) -> Saved:
    """The saved plan, or the automatic one made first for `kinds`; an empty one untouched since its
    ask is made again, one emptied by hand stays. The ask is stamped alone, never over a change."""
    now = now_iso()
    before = _in_shape(conn, n, now)
    if before is None:
        blocks = _made(n, kinds)
        conn.execute(_FIRST, (*n.key, _dump(tuple(blocks)), now))
    elif not before.blocks and before.changed_at == before.requested_at:
        blocks = _made(n, kinds)
        conn.execute(_WRITE, (*n.key, _dump(tuple(blocks)), None, now))
    elif n.kind == NightKind.RESEARCH:
        _as_given(conn, n, before, now)
    conn.execute(_ASKED, (now, *n.key))
    saved = load(conn, n.key)
    assert saved is not None  # written just above
    return saved


def _as_given(conn: sqlite3.Connection, n: Night, saved: Saved, now: str) -> None:
    """Saves the NEO and comet blocks as long as the plugin gets them tonight: `research_done`
    measures the frames on them. Those dropped tonight stay as they are."""
    given = {b.id: b for b in live(n, saved)[0] if b.kind in research_moving.KINDS}
    blocks = tuple(given.get(b.id, b) for b in saved.blocks)
    if blocks != saved.blocks:
        conn.execute(_WRITE, (*n.key, _dump(blocks), _dump(saved.before), now))


@dataclass(frozen=True, slots=True)
class Ask:
    """The page's request beyond its action: which block, where, which row."""

    block_id: str | None = None
    project_id: int | None = None
    panel: int = 0
    start: dt.datetime | None = None
    end: dt.datetime | None = None
    filter_key: str | None = None
    frames: int | None = None
    exposure_s: float | None = None
    kind: str | None = None  # Ricerca: each kind numbers its own objects
    kinds: Collection[str] | None = None  # Ricerca: whom a fill may place; None: all


class PlanError(ValueError):
    """The page asked for something the plan cannot do: the code says what."""

    def __init__(self, code: str) -> None:
        """`code`: block_not_found, candidate_not_found, nothing_to_undo, bad_span, bad_rounds,
        bad_exposure, in_plan, not_up, no_room, fixed_hour."""
        super().__init__(code)
        self.code = code


def opened(conn: sqlite3.Connection, n: Night) -> Saved:
    """The saved plan, or the automatic one made and saved first (the page comes before
    N.I.N.A.); an empty one is not saved, so it is made again once there is something."""
    now = now_iso()
    saved = _in_shape(conn, n, now)
    if saved is not None:
        return saved
    blocks = n.fill(n.automatic, [])
    if not blocks:
        return Saved((), None, now, None)
    conn.execute(_FIRST, (*n.key, _dump(tuple(blocks)), now))
    out = load(conn, n.key)
    assert out is not None  # written just above
    return out


def act(conn: sqlite3.Connection, n: Night, action: Action, ask: Ask) -> Saved:
    """Applies the page's action and saves; "apri" saves only the first automatic plan."""
    if action == Action.OPEN:
        return opened(conn, n)
    saved = _in_shape(conn, n, now_iso())
    blocks = [] if saved is None else list(saved.blocks)
    if saved is not None and n.kind == NightKind.RESEARCH:
        blocks = live(n, saved)[0]  # the page names them as tonight's prediction has them
    if action == Action.REVERT:
        if saved is None or saved.before is None:
            raise PlanError("nothing_to_undo")
        _save(conn, n, list(saved.before), None)
    elif action in (Action.COMPLETE, Action.REDO):
        kept = [b for b in blocks if n.candidate(b)] if action == Action.COMPLETE else []
        wanted = [c for c in n.automatic if ask.kinds is None or c.kind in ask.kinds]
        filled = n.fill(wanted, kept)
        _save(conn, n, filled, tuple(blocks))
    elif action in (Action.ROUNDS, Action.EXPOSURE):
        change = _rounds if action == Action.ROUNDS else _exposure
        _save(conn, n, change(n, blocks, ask), saved.before if saved else None)
    else:
        _save(conn, n, _by_hand(n, blocks, action, ask), None)  # it ends what "Annulla" undid
    out = _in_shape(conn, n, now_iso())
    assert out is not None  # saved just above
    return out


def _by_hand(n: Night, blocks: list[Block], action: Action, ask: Ask) -> list[Block]:
    """A change by hand: add, put or remove."""
    if action == Action.ADD:
        return _add(n, blocks, ask)
    return _put(n, blocks, ask) if action == Action.PUT else _remove(blocks, ask)


def _add(n: Night, blocks: list[Block], ask: Ask) -> list[Block]:
    """'Aggiungi': the proposal where "Completa" would place it, the other blocks untouched."""
    mine = _asked(n, ask)
    if not mine:
        raise PlanError("candidate_not_found")
    out = n.fill(mine, blocks)
    keys = {(c.project_id, c.panel) for c in mine}
    if not any(b.key in keys and b.kind != "stelle" for b in out if b not in blocks):
        raise PlanError(_why_not(n, blocks, mine, keys))
    if n.kind == NightKind.RESEARCH:  # the user wants this one: it stays even once done
        return [b if b in blocks else replace(b, by_hand=True) for b in out]
    return out


def _why_not(n: Night, blocks: list[Block], mine: list[Candidate], keys: set) -> str:
    """Why 'Aggiungi' placed nothing: already planned, never allowed in the free time, or allowed
    there but the free stretches are too short."""
    if keys <= {b.key for b in blocks if b.kind in {c.kind for c in mine}}:
        return "in_plan"
    if n.kind == NightKind.RESEARCH:
        return "no_room"  # an event is a candidate only when whole: another block is in the way
    edges = night_compose.bounds(n.sky, n.rules.timing)
    free = np.zeros(len(n.sky.instants), dtype=bool)
    if edges is not None:
        free[edges[0] : edges[1]] = True
    for b in blocks:
        free[n.sky.index(b.start) : n.sky.index(b.end)] = False
    fits = any(
        (c.allowed.any(axis=1) & free).any() for c in mine if (c.project_id, c.panel) in keys
    )
    return "no_room" if fits else "not_up"


def _asked(n: Night, ask: Ask) -> list[Candidate]:
    """The candidates asked for; panel 0 of a mosaic is the whole project, all its panels: the
    page has one proposal per project."""
    pid, panel = ask.project_id or 0, ask.panel
    whole = panel == 0
    return [
        c
        for c in n.candidates
        if c.project_id == pid
        and ask.kind in (None, c.kind)
        and (c.panel == panel or (whole and c.panel_count > 1))
    ]


def _new_panel(n: Night, blocks: list[Block], ask: Ask) -> int:
    """The panel of a dropped block: on a mosaic asked whole, its first panel not yet planned."""
    mine = _asked(n, ask)
    planned = {b.key for b in blocks}
    free = [c.panel for c in mine if (c.project_id, c.panel) not in planned]
    return (free or [c.panel for c in mine] or [ask.panel])[0]


def _find(blocks: list[Block], block_id: str | None) -> int:
    """The index of the block asked for; PlanError if there is none."""
    for i, b in enumerate(blocks):
        if b.id == block_id:
            return i
    raise PlanError("block_not_found")


def _remove(blocks: list[Block], ask: Ask) -> list[Block]:
    """'Togli dal piano'."""
    i = _find(blocks, ask.block_id)
    return blocks[:i] + blocks[i + 1 :]


def _rounds(n: Night, blocks: list[Block], ask: Ask) -> list[Block]:
    """A row's frames per round for this night only (D11): the project is not touched; only a
    row the block shoots."""
    i = _find(blocks, ask.block_id)
    c = n.candidate(blocks[i])
    rows = {ln.filter_key for ln in (*c.lines, *c.stars)} if c else set()
    if ask.filter_key not in rows or (ask.frames or 0) not in ROUND_FRAMES:
        raise PlanError("bad_rounds")
    mine = {**dict(blocks[i].per_round), ask.filter_key: ask.frames}
    blocks[i] = replace(blocks[i], per_round=tuple(sorted(mine.items())))
    return blocks


def _exposure(n: Night, blocks: list[Block], ask: Ask) -> list[Block]:
    """A series' exposure for this night only; none, or the computed one, goes back to it."""
    i = _find(blocks, ask.block_id)
    c, s = n.candidate(blocks[i]), ask.exposure_s
    low, high = config.RANGES["planner_broad_s"]
    if c is not None and c.free is not None:
        high = c.free.most_s
    fits = s is None or low <= s <= high
    if c is None or not (c.event or c.free) or not fits:
        raise PlanError("bad_exposure")
    computed = all(ln.exposure_s == s for ln in c.lines)  # in every filter
    blocks[i] = replace(blocks[i], exposure_s=None if computed else s)
    return blocks


def _put(n: Night, blocks: list[Block], ask: Ask) -> list[Block]:
    """Add, drag or stretch: on the grid, at least `HAND_MIN`, a drag snapped to a neighbour's
    change within `SNAP_MIN`; a star block stays one; placed by hand, so it loses the why."""
    if n.kind == NightKind.RESEARCH:
        return _moved(n, blocks, ask)
    if ask.start is None or ask.end is None:
        raise PlanError("bad_span")
    start, end = _on_grid(ask.start), _on_grid(ask.end)
    old = blocks.pop(_find(blocks, ask.block_id)) if ask.block_id is not None else None
    panel = _new_panel(n, blocks, ask) if old is None else 0
    put = old or Block("", "oggetto", ask.project_id or 0, panel, start, end)
    if n.candidate(put) is None:
        raise PlanError("candidate_not_found")
    if old is not None and end - start == old.end - old.start:  # a drag (tavola v97 392)
        start, end = _snapped(n, blocks, start, end)
    if end - start < dt.timedelta(minutes=HAND_MIN):
        end = start + dt.timedelta(minutes=HAND_MIN)
    new_id = old.id if old else _new_id(blocks, put.key)
    blocks.append(replace(put, id=new_id, start=start, end=end, by_hand=True))
    return sorted(blocks, key=lambda b: b.start)


def _moved(n: Night, blocks: list[Block], ask: Ask) -> list[Block]:
    """A NEO or a comet dragged whole to another hour, where the sky and the others leave it; an
    event has its own hour, and "Aggiungi" puts it there."""
    old = blocks.pop(_find(blocks, ask.block_id))
    c = n.candidate(old)
    if c is None or c.free is None:
        raise PlanError("fixed_hour")
    if ask.start is None:
        raise PlanError("bad_span")
    length = old.end - old.start
    start, end = _snapped(n, blocks, (first := _on_grid(ask.start)), first + length)
    new = replace(old, start=start, end=end, by_hand=True)
    if research_moving.held(n.sky, c, new) is None:
        raise PlanError("not_up")
    if not research_moving.clear(start, end, c, blocks, n.rules):
        raise PlanError("no_room")
    return sorted([*blocks, new], key=lambda b: b.start)


def _on_grid(t: dt.datetime) -> dt.datetime:
    """To the nearest five minutes, as the page's arrows move."""
    step = STEP_MIN * 60
    epoch = t.timestamp()
    return dt.datetime.fromtimestamp(round(epoch / step) * step, tz=dt.UTC)


def _snapped(
    n: Night, others: list[Block], start: dt.datetime, end: dt.datetime
) -> tuple[dt.datetime, dt.datetime]:
    """A dragged block whose edge is within `SNAP_MIN` of a neighbour plus the change lands on
    it, whole (tavola v97 392)."""
    change = dt.timedelta(seconds=n.timing.change_s)
    near = dt.timedelta(minutes=SNAP_MIN)
    for o in others:
        if abs(start - (o.end + change)) <= near:
            start, end = o.end + change, end + (o.end + change - start)
        elif abs(end - (o.start - change)) <= near:
            start, end = start + (o.start - change - end), o.start - change
    return start, end


def _new_id(blocks: list[Block], key: tuple[int, int]) -> str:
    """A block id not taken: the candidate and a counter."""
    taken = {b.id for b in blocks}
    k = 0
    while f"{key[0]}.{key[1]}.m{k}" in taken:
        k += 1
    return f"{key[0]}.{key[1]}.m{k}"


def _after(b: Block, first: dt.datetime) -> Block:
    """The block once the start's steps are over at `first`: cut there; ending before it, moved
    whole (stars last minutes), or left where a hand put it."""
    if b.start >= first:
        return b
    if b.end > first:
        return replace(b, start=first)
    return b if b.by_hand else replace(b, start=first, end=first + (b.end - b.start))


def live(n: Night, saved: Saved) -> tuple[list[Block], list[Block]]:
    """Saved blocks still shot, cut to `fill`'s night (its edges may move), and those dropped:
    project gone, finished or done, or no room before the end. An event is never cut."""
    if n.kind == NightKind.RESEARCH:
        return research_plan.live(n.sky, n.candidates, saved.blocks, n.timing.change_s)
    edges = night_compose.bounds(n.sky, n.timing)
    first, last = (None, None) if edges is None else (n.sky.at(edges[0]), n.sky.at(edges[1]))
    kept, dropped = [], []
    change = dt.timedelta(seconds=n.timing.change_s)
    before: tuple[Block, dt.datetime] | None = None  # the last kept as saved, its end and change
    for b in saved.blocks:
        cut = b
        if first is not None and last is not None:
            cut = _after(b, first)
            if before is not None and not b.by_hand and before[0].end <= b.start < before[1]:
                # the change grew since: room for it; an overlap stays, and is said
                cut = _after(cut, n.sky.at(n.sky.index_from(before[1])))
            cut = replace(cut, end=min(cut.end, last))
        if not n.candidate(b) or cut.end <= cut.start:
            dropped.append(b)
            continue
        kept.append(cut)
        before = (b, cut.end + change)
        if cut.end > b.end:  # moved whole: the next one starts past it and its own change
            first = n.sky.at(n.sky.index_from(before[1]))
    return kept, dropped
