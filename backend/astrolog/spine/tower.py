"""The control tower: how each setup's night goes, from what the N.I.N.A. plugin sends back, frames
and events, and from the plan it asked (notte-col-plugin.md par. 8). It only reads."""

import datetime as dt
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from enum import StrEnum
from itertools import groupby, pairwise

from ..clock import iso_z, night_date, seconds_between
from ..clock import kept as _at
from ..site_of import Site, tonight_at
from . import asked_plan, focus_run, live_picture, live_status, night_clock, rigs, tower_live
from .asked_plan import AskedBlock, AskedPlan, AskedRow
from .focus_run import FocusRun
from .live_picture import Picture
from .live_status import OBJECT, STAR_LOST, Guide, LiveStatus, Phase
from .tower_live import Gear, TowerExposure, TowerGuide

# No news for this many exposures is a silence.
_MISSED = 3  # [D tavola Torre di controllo v92: offline after three missed sends]
# Never a silence sooner: a flip, a centring and an autofocus say nothing while they last.
_QUIET_S = 15 * 60  # [T] a guard, not a rule
# The kinds of event the state is read from, as the plugin writes them.
STARTED, ENDED, UNSAFE, SAFE = "sequenza_avviata", "sequenza_finita", "non_sicuro", "sicuro"
# N.I.N.A. closed by its user, not a fault; an autofocus that worked.
CLOSED, FOCUS = "nina_chiuso", "messa_a_fuoco"
# The copy of the frames to another disk failed: it runs after the sequence's end.
COPY_FAILED = "copia_fallita"
# The outcome of a sequence that got to its end.
COMPLETE = "completata"
# The plugin's levels a card keeps the last of.
ERROR, _WARNING = "errore", "avviso"

# Each setup's last night with news, never one to come: a PC's clock may be ahead. N.I.N.A. closed
# in the afternoon is no news of the night to come.
_NIGHTS = (
    "SELECT setup_id, MAX(night_date) AS night FROM (SELECT setup_id, night_date FROM"
    " announced_frames UNION ALL SELECT setup_id, night_date FROM night_events"
    " WHERE kind IS NOT :closed UNION ALL"
    " SELECT setup_id, night_date FROM asked_plans WHERE night_date = :tonight)"
    " WHERE setup_id IS NOT NULL AND night_date <= :tonight GROUP BY setup_id"
)
# The setups whose plugin sent a status.
_LIVE = "SELECT setup_id FROM live_status"
# A setup's frames of a night, in order; one without its start is where it arrived.
_FRAMES = (
    "SELECT COALESCE(a.start_utc, a.arrived_at) AS at, a.arrived_at, a.block, a.object_name,"
    " a.filter_name, f.passband, a.exposure_s, a.hfr_px, a.star_count, a.guide_rms_arcsec,"
    " a.guide_ra_arcsec, a.guide_dec_arcsec, a.median_adu, a.width_px, a.height_px,"
    " a.sensor_temp_c FROM announced_frames AS a"
    " LEFT JOIN filters AS f ON f.name = a.filter_name"
    " WHERE a.setup_id = ? AND a.night_date = ? ORDER BY at, a.id"
)
# A setup's events of a night, in order.
_EVENTS = (
    "SELECT COALESCE(happened_at, arrived_at) AS at, arrived_at, kind, level, object_name,"
    " instruction, reason, device, outcome, focus_json, clock_error_s,"
    " clock_precision_s, clock_vote FROM night_events"
    " WHERE setup_id = ? AND night_date = ? ORDER BY at, id"
)
# The nights with a copy failed from an instant on.
_COPIES = (
    "SELECT DISTINCT setup_id, night_date FROM night_events WHERE kind = ?"
    " AND COALESCE(happened_at, arrived_at) >= ? AND night_date <= ?"
)
# Whether a computer with the plugin may call, or one without a key (the NAS) asked a plan.
_COMPUTERS = (
    "SELECT EXISTS (SELECT 1 FROM nina_computers WHERE off_at IS NULL)"
    " OR EXISTS (SELECT 1 FROM asked_plans)"
)


class State(StrEnum):
    """How a setup's night goes, as far as what arrived can say."""

    IDLE = "idle"  # nothing asked nor started
    READY = "ready"  # its plan was asked, nothing started
    WAITING = "waiting"  # started, before its next object
    SHOOTING = "shooting"
    PAUSED = "paused"  # not safe
    SILENT = "silent"  # it should be shooting and says nothing; a plugin without a live status
    OFFLINE = "offline"  # its live status stopped coming
    CLOSING = "closing"  # past its last block, before its end: flats, warming, unsaid
    FINISHED = "finished"
    STOPPED = "stopped"  # ended before its end
    CLOSED = "closed"  # N.I.N.A. closed before the sequence's end
    UNCLOSED = "unclosed"  # a past night whose end never arrived


# One setup offline is its own trouble, two at once are the network's.
_SEVERAL = 2  # [D tavola Torre di controllo v93]

# The states of a night over, its plan with it.
_OVER = frozenset({State.FINISHED, State.STOPPED, State.CLOSED, State.UNCLOSED})


@dataclass(frozen=True, slots=True)
class Frame:
    """A frame as N.I.N.A. announced it; None: not said."""

    at: str
    arrived_at: str
    block: str | None
    object_name: str | None
    filter_name: str | None
    passband: str | None
    exposure_s: float | None
    hfr_px: float | None
    star_count: int | None
    guide_rms_arcsec: float | None
    guide_ra_arcsec: float | None
    guide_dec_arcsec: float | None
    sensor_temp_c: float | None
    median_adu: float | None = None
    width_px: int | None = None
    height_px: int | None = None


@dataclass(frozen=True, slots=True)
class Entry:
    """A line of the diary: the plugin's event with its words as they came, or an object begun."""

    at: str
    arrived_at: str
    kind: str | None
    level: str | None = None
    object_name: str | None = None
    instruction: str | None = None
    reason: str | None = None
    device: str | None = None
    outcome: str | None = None
    focus_json: str | None = None
    clock_error_s: float | None = None
    clock_precision_s: float | None = None
    clock_vote: str | None = None
    unreliable: tuple[str, ...] = ()  # the objects whose hour this clock makes unreliable

    @property
    def focus(self) -> FocusRun | None:
        """The autofocus this event tells."""
        return None if self.focus_json is None else focus_run.read(self.focus_json)


@dataclass(frozen=True, slots=True)
class TowerObject:
    """An object of the night with its frames so far."""

    name: str | None
    frames: int
    exposure_s: float


@dataclass(frozen=True, slots=True)
class RowDone:
    """A filter of the block going on: the frames asked and those announced."""

    row: AskedRow
    done: int

    @property
    def percent(self) -> float:
        """Done of asked, 100 at most: a changed exposure may fit more frames."""
        return min(100.0, 100 * self.done / self.row.frames) if self.row.frames else 0.0


@dataclass(frozen=True, slots=True)
class Next:
    """What comes: a flip, a block (`object_name`), the night's end."""

    at: str
    kind: str  # flip | block | end
    object_name: str | None = None


@dataclass(frozen=True)
class Card:
    """A setup's night."""

    setup_id: int
    name: str
    night: str
    tonight: bool
    plan: AskedPlan | None  # its night's; None: a sequence of another making
    frames: Sequence[Frame]
    events: Sequence[Entry]
    state: State
    since: str | None  # when it paused or ended
    now: dt.datetime
    diary: Sequence[Entry] = field(default=())
    live: LiveStatus | None = None  # the setup's last, whatever its night
    picture: Picture | None = None  # of a frame of this night

    @property
    def going(self) -> bool:
        """The night is still open: started or about to."""
        return self.state not in _OVER

    @property
    def heard_at(self) -> str | None:
        """The last thing the setup said tonight, frames, events and the plan's ask."""
        live = [self.live.arrived_at] if self.live and self.live.night_date == self.night else []
        return max([*live, *_heard(self.frames, self.events, self.plan)], default=None)

    @property
    def current(self) -> LiveStatus | None:
        """The live status, while it is one; N.I.N.A. just closed leaves none."""
        live, closed = self.live, self.closed_at
        if live is None or (closed is not None and live.said_at <= closed):
            return None
        return live if tower_live.fresh(live, self.now) else None

    @property
    def closed_at(self) -> str | None:
        """When N.I.N.A. was closed, if nothing came after."""
        closing = _closing(
            self.frames, self.events, self.plan, _of_night(self.live, self.night, self.tonight)
        )
        return None if closing is None else closing.at

    @property
    def star_lost_at(self) -> str | None:
        """When the guide star was lost, if it still is."""
        if self.current is None or self.current.guide_phase != Guide.LOST:
            return None
        return next((e.at for e in reversed(self.events) if e.kind == STAR_LOST), None)

    @property
    def focus(self) -> Entry | None:
        """The night's last autofocus with its report."""
        return next((e for e in reversed(self.events) if e.kind == FOCUS and e.focus_json), None)

    @property
    def focused_at(self) -> list[str]:
        """Every autofocus of the night."""
        return [e.at for e in self.events if e.kind == FOCUS]

    @property
    def exposure(self) -> TowerExposure | None:
        """The exposure going on."""
        return tower_live.exposure(self.current, self.now) if self.current else None

    @property
    def guide(self) -> TowerGuide | None:
        """The guiding now."""
        return tower_live.guide(self.current) if self.current else None

    @property
    def gear(self) -> Gear | None:
        """The equipment now, or as this night left it."""
        live = self.live
        if live is None or (self.current is None and live.night_date != self.night):
            return None
        return tower_live.gear(live, self._to_come_px)

    @property
    def _to_come_px(self) -> float | None:
        """The pixels of the frames still planned tonight, at the last frame's size."""
        f = self.frames[-1] if self.frames else None
        if self.plan is None or not self.going or f is None or not f.width_px or not f.height_px:
            return None
        later = [r.frames for b in self.plan.blocks if _at(b.start) > self.now for r in b.rows]
        left = [max(0, r.row.frames - r.done) for r in self.rows]
        return float(sum(later) + sum(left)) * f.width_px * f.height_px

    @property
    def block(self) -> AskedBlock | None:
        """The planned block going on now; None while its hours go to another object."""
        blocks = self.plan.blocks if self.plan and self.going else ()
        b = next((b for b in blocks if _in(b, self.now)), None)
        if b is None:
            return None
        if self.current is not None and self.current.object_name is not None:
            return b if self.current.object_name == b.name else None
        return None if self.frames and _other(b, self.frames[-1]) else b

    @property
    def object_name(self) -> str | None:
        """What it is shooting: the block's object, or the last frame's out of a block."""
        if self.state in (State.WAITING, State.IDLE, State.READY, State.CLOSING):
            return None
        if self.going and self.current is not None and self.current.object_name is not None:
            return self.current.object_name
        if self.block is not None:
            return self.block.name
        return self.frames[-1].object_name if self.frames else None

    def last(self, level: str) -> Entry | None:
        """The last event of a level."""
        return next((e for e in reversed(self.events) if e.level == level), None)

    @property
    def last_error(self) -> Entry | None:
        """The night's last error."""
        return self.last(ERROR)

    @property
    def last_warning(self) -> Entry | None:
        """The night's last warning."""
        return self.last(_WARNING)

    @property
    def rows(self) -> list[RowDone]:
        """The block's filters with their frames announced since it began."""
        b = self.block
        if b is None:
            return []
        return _tally(b.rows, [f for f in self.frames if _of(b, f)])

    @property
    def altitude_deg(self) -> float | None:
        """The object's altitude now, on the curve written with the plan."""
        b = self.block
        return None if b is None else _altitude(b.curve, self.now)

    @property
    def objects(self) -> list[TowerObject]:
        """The night's objects in the order they began."""
        names = dict.fromkeys(f.object_name for f in self.frames)
        out = []
        for name in names:
            mine = [f for f in self.frames if f.object_name == name]
            out.append(TowerObject(name, len(mine), sum(f.exposure_s or 0 for f in mine)))
        return out

    @property
    def next(self) -> list[Next]:
        """The flip of the block going on, the blocks to come, the night's end."""
        if self.plan is None or not self.going:
            return []
        out = [Next(b.start, "block", b.name) for b in self.plan.blocks if _at(b.start) > self.now]
        flip = self.block.flip_at if self.block else None
        if flip is not None and _at(flip) > self.now:
            out.insert(0, Next(flip, "flip"))
        if self.plan.ends_at is not None and _at(self.plan.ends_at) > self.now:
            out.append(Next(self.plan.ends_at, "end"))
        return out


def _in(b: AskedBlock, moment: dt.datetime) -> bool:
    """The block holds the instant."""
    return _at(b.start) <= moment < _at(b.end)


def _of(b: AskedBlock, f: Frame) -> bool:
    """The frame was shot in that block."""
    return f.object_name == b.name and f.block == b.kind and _in(b, _at(f.at))


def _other(b: AskedBlock, f: Frame) -> bool:
    """The frame was shot in the block's hours on another object."""
    return f.object_name not in (None, b.name) and _in(b, _at(f.at))


def _tally(rows: Sequence[AskedRow], frames: Sequence[Frame]) -> list[RowDone]:
    """Each frame in one row: by filter, by exposure if the row has none; a lone row takes all (a
    transit's exposure is measured on the spot)."""
    if len(rows) == 1:
        return [RowDone(rows[0], len(frames))]
    done = [0] * len(rows)
    for f in frames:
        # a row without filter shoots the mounted one, maybe another row's: room, then exposure
        fits = [
            (done[i] >= r.frames, f.exposure_s != r.exposure_s, r.filter is None, i)
            for i, r in enumerate(rows)
            if (f.exposure_s == r.exposure_s if r.filter is None else f.filter_name == r.filter)
        ]
        if fits:
            done[min(fits)[-1]] += 1
    return [RowDone(r, done[i]) for i, r in enumerate(rows)]


def _altitude(curve: Sequence[tuple[str, float]], moment: dt.datetime) -> float | None:
    """The curve at an instant, straight between its points; None outside it."""
    for (a, low), (z, high) in pairwise(curve):
        start, end = _at(a), _at(z)
        if start <= moment <= end:
            return low + (high - low) * ((moment - start) / (end - start))
    return None


def _heard(frames: Sequence[Frame], events: Sequence[Entry], plan: AskedPlan | None) -> list[str]:
    """When each frame, event and the plan's ask arrived."""
    return [*(x.arrived_at for x in (*frames, *events)), *([plan.asked_at] if plan else [])]


def _of_night(live: LiveStatus | None, night: str, tonight: bool) -> LiveStatus | None:
    """The status, unless it is of a night after this one: N.I.N.A. opened the next day."""
    return live if live is not None and (tonight or live.night_date == night) else None


def _begun(frames: Sequence[Frame], events: Sequence[Entry]) -> list[str]:
    """The sequence's starts and its frames: whether it went, and until when."""
    return [*(f.at for f in frames), *(e.at for e in events if e.kind == STARTED)]


def _closing(
    frames: Sequence[Frame],
    events: Sequence[Entry],
    plan: AskedPlan | None,
    live: LiveStatus | None,
) -> Entry | None:
    """N.I.N.A. closed and not opened again: nothing said after it."""
    last = next((e for e in reversed(events) if e.kind == CLOSED), None)
    if last is None:
        return None
    after = [*_begun(frames, events), *([plan.asked_at] if plan else [])]
    after += [live.said_at] if live else []
    return None if any(at > last.at for at in after) else last


def _live_state(
    frames: Sequence[Frame], events: Sequence[Entry], plan: AskedPlan | None, live: LiveStatus
) -> State | None:
    """What a status just heard says by itself; None: the plan's hours say it."""
    if live.phase == Phase.WAITING:
        return State.WAITING
    if live.phase == Phase.RUNNING:
        return State.SHOOTING if live.object_name is not None else None
    begun = _begun(frames, events)
    if not begun:
        return State.READY if plan else State.IDLE
    # still, or on a trial, its end never told: N.I.N.A. fell and was opened again
    still = live.phase in (Phase.STILL, Phase.TRIAL)
    return State.STOPPED if still and live.said_at > max(begun) else None


def _state(  # noqa: PLR0913
    frames: Sequence[Frame],
    events: Sequence[Entry],
    plan: AskedPlan | None,
    now: dt.datetime,
    tonight: bool,
    live: LiveStatus | None = None,
) -> tuple[State, str | None]:
    """The state, and since when for a pause or an end. A frame after the end is another start."""
    ends = [e for e in events if e.kind in (STARTED, ENDED)]
    ended = ends[-1] if ends and ends[-1].kind == ENDED else None
    if ended is not None and not (frames and frames[-1].at > ended.at):
        return State.FINISHED if ended.outcome == COMPLETE else State.STOPPED, ended.at
    if (closing := _closing(frames, events, plan, live)) is not None:
        return State.CLOSED, closing.at
    if not tonight:
        return State.UNCLOSED, None
    if tower_live.offline(live, max(_heard(frames, events, plan), default=None), now):
        return State.OFFLINE, live.arrived_at if live else None
    heard = live if tower_live.fresh(live, now) else None
    said = _live_state(frames, events, plan, heard) if heard else None
    if said is not None and said not in (State.WAITING, State.SHOOTING):
        return said, None
    if heard is None and not ends and not frames:
        return State.READY if plan else State.IDLE, None
    # a pause ends with its sequence: stopped, the plugin never says `sicuro`
    since = events.index(ends[-1]) if ends else 0
    safety = [e for e in events[since:] if e.kind in (UNSAFE, SAFE)]
    if safety and safety[-1].kind == UNSAFE:
        return State.PAUSED, safety[-1].at
    if said is not None:
        return said, None
    blocks = plan.blocks if plan else ()
    if blocks and not any(_in(b, now) for b in blocks):
        to_come = now < max(_at(b.end) for b in blocks)
        return State.WAITING if to_come else State.CLOSING, None
    return State.SILENT if heard is None and _silent(frames, events, now) else State.SHOOTING, None


def _silent(frames: Sequence[Frame], events: Sequence[Entry], now: dt.datetime) -> bool:
    """Nothing for `_MISSED` exposures, and never less than `_QUIET_S`."""
    heard = max(x.arrived_at for x in (*frames, *events))
    missed = [_MISSED * f.exposure_s for f in frames[-1:] if f.exposure_s]
    return seconds_between(_at(heard), now) > max([_QUIET_S, *missed])


def _diary(frames: Sequence[Frame], events: Sequence[Entry]) -> list[Entry]:
    """Events and objects begun; the page puts every setup's in order."""
    named = [x for x in (*frames, *(e for e in events if e.kind == OBJECT)) if x.object_name]
    named.sort(key=lambda x: x.at)
    objects = [
        Entry(x.at, x.arrived_at, OBJECT, object_name=x.object_name)
        for x in (next(run) for _, run in groupby(named, key=lambda x: x.object_name))
    ]
    return [*(e for e in events if e.kind != OBJECT), *objects]


def night_of(
    conn: sqlite3.Connection, setup_id: int, night: str
) -> tuple[list[Frame], list[Entry]]:
    """A setup's frames and events of a night, in order."""
    frames = [Frame(**dict(r)) for r in conn.execute(_FRAMES, (setup_id, night))]
    events = [Entry(**dict(r)) for r in conn.execute(_EVENTS, (setup_id, night))]
    return frames, _with_clock(conn, setup_id, night, events)


def _with_clock(
    conn: sqlite3.Connection, setup_id: int, night: str, events: list[Entry]
) -> list[Entry]:
    """The events, each measure of the clock with the objects whose hour it makes unreliable."""
    measures = {
        i: night_clock.Measure(e.at, e.clock_error_s, e.clock_precision_s or 0.0)
        for i, e in enumerate(events)
        if e.kind == night_clock.CLOCK and e.clock_error_s is not None
    }
    plan = asked_plan.of(conn, setup_id, night) if measures else None
    if plan is None:
        return events
    scale = rigs.written_scale(conn, setup_id)
    late = night_clock.unreliable(list(measures.values()), plan.blocks, scale)
    return [
        replace(e, unreliable=tuple(late.get(measures[i], ()))) if i in measures else e
        for i, e in enumerate(events)
    ]


def diary_of(conn: sqlite3.Connection, setup_id: int, night: str) -> list[Entry]:
    """A setup's diary of a night."""
    return _diary(*night_of(conn, setup_id, night))


@dataclass(frozen=True, slots=True)
class When:
    """Now, tonight (from sunrise the evening that comes) and the night still followed: until noon
    last night's, whose flats, end and copy come after sunrise."""

    now: dt.datetime
    tonight: str
    followed: str


def when(home: Site | None, now: dt.datetime) -> When:
    """At home; without one its nights are UTC's, noon to noon."""
    said = iso_z(now)
    followed = str(night_date(said, home.timezone if home else None))
    return When(now, (tonight_at(home, said) if home else None) or followed, followed)


def cards(conn: sqlite3.Connection, when: When) -> list[Card]:
    """Every living setup the plugin named, by name, each with its last night; a plan alone makes
    one only tonight, or it would hide the last night shot. N.I.N.A. open is one without nights."""
    said = conn.execute(_NIGHTS, {"tonight": when.tonight, "closed": CLOSED})
    nights = [tuple(r) for r in said]
    for (setup,) in conn.execute(_LIVE).fetchall():
        live = live_status.of(conn, setup)
        open_now = live is not None and live.night_date in (when.tonight, when.followed)
        if setup not in dict(nights) and open_now:
            nights.append((setup, when.tonight))
    names = rigs.titles(conn)
    out = [_latest(conn, setup, names[setup], night, when) for setup, night in nights
           if setup in names]  # fmt: skip
    return sorted(out, key=lambda c: (c.name, c.setup_id))


def _latest(conn: sqlite3.Connection, setup_id: int, name: str, night: str, when: When) -> Card:
    """The setup's card of `night`; the evening's, not begun, waits for a sequence still going."""
    card = _card(conn, setup_id, name, night, when)
    if when.followed == when.tonight or _begun(card.frames, card.events):
        return card
    before = _card(conn, setup_id, name, when.followed, when)
    return before if before.tonight else card


def copies_failed(conn: sqlite3.Connection, when: When, since: dt.datetime) -> list[Card]:
    """The nights whose copy failed since then: after noon the setup's card may be of the next."""
    names = rigs.titles(conn)
    nights = conn.execute(_COPIES, (COPY_FAILED, iso_z(since), when.tonight)).fetchall()
    return [_card(conn, s, names[s], night, when) for s, night in nights if s in names]


def _card(conn: sqlite3.Connection, setup_id: int, name: str, night: str, when: When) -> Card:
    """A setup's card for one night, with the plan it asked for it."""
    frames, events = night_of(conn, setup_id, night)
    plan, live = asked_plan.of(conn, setup_id, night), live_status.of(conn, setup_id)
    is_tonight = night == when.tonight
    if is_tonight:  # a closing of the morning comes named after the night before
        eve = (dt.date.fromisoformat(night) - dt.timedelta(days=1)).isoformat()
        shut = [e for e in night_of(conn, setup_id, eve)[1] if e.kind == CLOSED]
        events = [*shut[-1:], *events]
    heard = _of_night(live, night, is_tonight)
    # last night's, past sunrise: as it goes on if it began, else it never will
    follows = is_tonight or (night == when.followed and bool(_begun(frames, events)))
    state, since = _state(frames, events, plan, when.now, follows, heard)
    picture = live_picture.about(conn, setup_id)
    return Card(
        setup_id=setup_id,
        name=name,
        night=night,
        tonight=is_tonight or state not in _OVER,
        plan=plan,
        frames=frames,
        events=events,
        state=state,
        since=since,
        now=when.now,
        diary=_diary(frames, events),
        live=live,
        picture=picture if picture is not None and picture.night_date == night else None,
    )


def all_offline(found: Sequence[Card]) -> dt.timedelta | None:
    """How long since the last of several setups went silent, when none answers: the network."""
    open_now = [c for c in found if c.tonight and c.going]
    if len(open_now) < _SEVERAL or any(c.state != State.OFFLINE for c in open_now):
        return None
    return min(c.now - _at(c.since) for c in open_now if c.since)


def shooting(found: Sequence[Card]) -> int:
    """How many setups are shooting."""
    return sum(c.state == State.SHOOTING for c in found)


def connected(conn: sqlite3.Connection, found: Sequence[Card]) -> bool:
    """A computer with the plugin has its key, or one without a key (the NAS) has called."""
    return bool(found) or bool(conn.execute(_COMPUTERS).fetchone()[0])
