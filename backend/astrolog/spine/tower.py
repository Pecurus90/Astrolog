"""The control tower: how each setup's night goes, from what the N.I.N.A. plugin sends back, frames
and events, and from the plan it asked (notte-col-plugin.md par. 8). It only reads."""

import datetime as dt
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from itertools import groupby, pairwise

from ..clock import parse_iso, seconds_between
from . import asked_plan, rigs
from .asked_plan import AskedBlock, AskedPlan, AskedRow

# No news for this many exposures is a silence.
_MISSED = 3  # [D tavola Torre di controllo v92: offline after three missed sends]
# Never a silence sooner: a flip, a centring and an autofocus say nothing while they last.
_QUIET_S = 15 * 60  # [T] a guard, not a rule
# The kinds of event the state is read from, as the plugin writes them.
_STARTED, _ENDED, _UNSAFE, _SAFE = "sequenza_avviata", "sequenza_finita", "non_sicuro", "sicuro"
# The outcome of a sequence that got to its end.
_COMPLETE = "completata"
# The plugin's levels a card keeps the last of.
_ERROR, _WARNING = "errore", "avviso"
# A diary entry of the app's own: the first frame on an object.
OBJECT = "object"

# Each setup's last night with news.
_NIGHTS = (
    "SELECT setup_id, MAX(night_date) AS night FROM (SELECT setup_id, night_date FROM"
    " announced_frames UNION ALL SELECT setup_id, night_date FROM night_events)"
    " WHERE setup_id IS NOT NULL AND night_date IS NOT NULL GROUP BY setup_id"
)
# A setup's frames of a night, in order; one without its start is where it arrived.
_FRAMES = (
    "SELECT COALESCE(a.start_utc, a.arrived_at) AS at, a.arrived_at, a.block, a.object_name,"
    " a.filter_name, f.passband, a.exposure_s, a.hfr_px, a.star_count, a.guide_rms_arcsec,"
    " a.guide_ra_arcsec, a.guide_dec_arcsec,"
    " a.sensor_temp_c FROM announced_frames AS a"
    " LEFT JOIN filters AS f ON f.name = a.filter_name"
    " WHERE a.setup_id = ? AND a.night_date = ? ORDER BY at, a.id"
)
# A setup's events of a night, in order.
_EVENTS = (
    "SELECT COALESCE(happened_at, arrived_at) AS at, arrived_at, kind, level, object_name,"
    " instruction, reason, device, outcome FROM night_events"
    " WHERE setup_id = ? AND night_date = ? ORDER BY at, id"
)
# Whether a computer with the plugin may call, or one without a key (the NAS) asked a plan.
_COMPUTERS = (
    "SELECT EXISTS (SELECT 1 FROM nina_computers WHERE off_at IS NULL)"
    " OR EXISTS (SELECT 1 FROM asked_plans)"
)


class State(StrEnum):
    """How a setup's night goes, as far as what arrived can say."""

    READY = "ready"  # its plan was asked, nothing started
    WAITING = "waiting"  # started, before its next object
    SHOOTING = "shooting"
    PAUSED = "paused"  # not safe
    SILENT = "silent"  # it should be shooting and says nothing
    CLOSING = "closing"  # past its last block, before its end: flats, warming, unsaid
    FINISHED = "finished"
    STOPPED = "stopped"  # ended before its end
    UNCLOSED = "unclosed"  # a past night whose end never arrived


# The states of a night over, its plan with it.
_OVER = frozenset({State.FINISHED, State.STOPPED, State.UNCLOSED})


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

    @property
    def going(self) -> bool:
        """The night is still open: started or about to."""
        return self.state not in _OVER

    @property
    def heard_at(self) -> str | None:
        """The last thing the setup said tonight, frames, events and the plan's ask."""
        said = [x.arrived_at for x in (*self.frames, *self.events)]
        return max([*said, *([self.plan.asked_at] if self.plan else [])], default=None)

    @property
    def block(self) -> AskedBlock | None:
        """The planned block going on now; None while its hours go to another object."""
        blocks = self.plan.blocks if self.plan and self.going else ()
        b = next((b for b in blocks if _in(b, self.now)), None)
        return None if b is None or (self.frames and _other(b, self.frames[-1])) else b

    @property
    def object_name(self) -> str | None:
        """What it is shooting: the block's object, or the last frame's out of a block."""
        if self.state in (State.WAITING, State.READY, State.CLOSING):
            return None
        if self.block is not None:
            return self.block.name
        return self.frames[-1].object_name if self.frames else None

    def last(self, level: str) -> Entry | None:
        """The last event of a level."""
        return next((e for e in reversed(self.events) if e.level == level), None)

    @property
    def last_error(self) -> Entry | None:
        """The night's last error."""
        return self.last(_ERROR)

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


def _at(iso: str) -> dt.datetime:
    """An instant the database holds."""
    moment = parse_iso(iso)
    assert moment is not None  # written by `iso_z`
    return moment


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
    return [RowDone(r, k) for r, k in zip(rows, done, strict=True)]


def _altitude(curve: Sequence[tuple[str, float]], moment: dt.datetime) -> float | None:
    """The curve at an instant, straight between its points; None outside it."""
    for (a, low), (z, high) in pairwise(curve):
        start, end = _at(a), _at(z)
        if start <= moment <= end:
            return low + (high - low) * ((moment - start) / (end - start))
    return None


def _state(
    frames: Sequence[Frame],
    events: Sequence[Entry],
    plan: AskedPlan | None,
    now: dt.datetime,
    tonight: bool,
) -> tuple[State, str | None]:
    """The state, and since when for a pause or an end. A frame after the end is another start."""
    ends = [e for e in events if e.kind in (_STARTED, _ENDED)]
    ended = ends[-1] if ends and ends[-1].kind == _ENDED else None
    if ended is not None and not (frames and frames[-1].at > ended.at):
        return State.FINISHED if ended.outcome == _COMPLETE else State.STOPPED, ended.at
    if not tonight:
        return State.UNCLOSED, None
    if not ends and not frames:
        return State.READY, None
    # a pause ends with its sequence: stopped, the plugin never says `sicuro`
    since = events.index(ends[-1]) if ends else 0
    safety = [e for e in events[since:] if e.kind in (_UNSAFE, _SAFE)]
    if safety and safety[-1].kind == _UNSAFE:
        return State.PAUSED, safety[-1].at
    blocks = plan.blocks if plan else ()
    if blocks and not any(_in(b, now) for b in blocks):
        to_come = any(_at(b.start) > now for b in blocks)
        return State.WAITING if to_come else State.CLOSING, None
    return State.SILENT if _silent(frames, events, now) else State.SHOOTING, None


def _silent(frames: Sequence[Frame], events: Sequence[Entry], now: dt.datetime) -> bool:
    """Nothing for `_MISSED` exposures, and never less than `_QUIET_S`."""
    heard = max(x.arrived_at for x in (*frames, *events))
    exposure = frames[-1].exposure_s or 0 if frames else 0
    return seconds_between(_at(heard), now) > max(_QUIET_S, _MISSED * exposure)


def _diary(frames: Sequence[Frame], events: Sequence[Entry]) -> list[Entry]:
    """Events and objects begun, the latest first."""
    begun = [next(run) for _, run in groupby(frames, key=lambda f: f.object_name)]
    objects = [
        Entry(f.at, f.arrived_at, OBJECT, object_name=f.object_name) for f in begun if f.object_name
    ]
    return sorted([*events, *objects], key=lambda e: e.at, reverse=True)


def cards(conn: sqlite3.Connection, now: dt.datetime, tonight: str) -> list[Card]:
    """Every living setup the plugin named, by name, each with its last night; a plan alone makes
    one only tonight, or it would hide the last night shot."""
    plans = asked_plan.every(conn)
    nights = {setup: tonight for setup, p in plans.items() if p.night_date == tonight}
    for r in conn.execute(_NIGHTS):
        nights[r["setup_id"]] = max(r["night"], nights.get(r["setup_id"], ""))
    names = rigs.titles(conn)
    out = [
        _card(conn, setup, names[setup], night, plans.get(setup), now, tonight)
        for setup, night in nights.items()
        if setup in names
    ]
    return sorted(out, key=lambda c: (c.name, c.setup_id))


def _card(  # noqa: PLR0913
    conn: sqlite3.Connection,
    setup_id: int,
    name: str,
    night: str,
    plan: AskedPlan | None,
    now: dt.datetime,
    tonight: str,
) -> Card:
    """A setup's card for one night, with the plan only if it is that night's."""
    frames = [Frame(**dict(r)) for r in conn.execute(_FRAMES, (setup_id, night))]
    events = [Entry(**dict(r)) for r in conn.execute(_EVENTS, (setup_id, night))]
    mine = plan if plan is not None and plan.night_date == night else None
    is_tonight = night == tonight
    state, since = _state(frames, events, mine, now, is_tonight)
    return Card(
        setup_id=setup_id,
        name=name,
        night=night,
        tonight=is_tonight,
        plan=mine,
        frames=frames,
        events=events,
        state=state,
        since=since,
        now=now,
        diary=_diary(frames, events),
    )


def shooting(found: Sequence[Card]) -> int:
    """How many setups are shooting."""
    return sum(c.state == State.SHOOTING for c in found)


def connected(conn: sqlite3.Connection, found: Sequence[Card]) -> bool:
    """A computer with the plugin has its key, or one without a key (the NAS) has called."""
    return bool(found) or bool(conn.execute(_COMPUTERS).fetchone()[0])
