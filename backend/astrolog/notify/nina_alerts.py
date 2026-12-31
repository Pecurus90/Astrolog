"""N.I.N.A.'s nights as alerts (notifiche.md par. 1), read from the control tower's cards: what
arrived, and what silence says. The register keeps what was already told."""

import datetime as dt
import sqlite3
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import Final

from ..clock import kept as _at
from ..clock import local_iso, seconds_between
from ..spine import tower
from ..spine.live_status import GUIDE_BACK, OBJECT, STAR_LOST, LiveStatus, Phase
from ..spine.tower import Card, Entry, State
from . import words
from .push import Message
from .register import BODY_MOST, TITLE_MOST, Notice, print_of

ALERT: Final = "nina"  # the one switch

_MINUTE_S, _HOUR_S = 60, 3600  # [T] units
# A sequence stopped and started again within this was never stopped.
_RESTART_S = 5 * _MINUTE_S  # [T notifiche.md par. 1]
# The guide star lost this long is worth a word: PHD2 often finds it sooner.
_LOST_S = _MINUTE_S  # [T notifiche.md par. 1]
# After guiding this long, or safe this long, the next time is another episode.
_REARM_S = 5 * _MINUTE_S  # [T notifiche.md par. 1]
# AstroLog just awake: the plugin sends its queue every 30 s, its status every 15. Until then,
# what is missing says nothing.
_SETTLE_S = 2 * _MINUTE_S  # [T]
# Not safe by the live status alone: its event may be on its way.
_UNSAFE_S = _MINUTE_S  # [T]
# A roof still open so long after the conditions turned is not closing.
_CLOSING_S = 3 * _MINUTE_S  # [T] an observatory's roof takes a minute or two
# A sequence that waits for the cooling, or for the dark, starts a little late.
_LATE_S = 10 * _MINUTE_S  # [T]
# Offline this long is no hiccup of the network.
_OFFLINE_S = 5 * _MINUTE_S  # [T notifiche.md par. 1]
# No frame for this many exposures, and never sooner than a flip, a centring and a focus take.
_MISSED, _QUIET_S = 3, 15 * _MINUTE_S  # [D tavola Torre di controllo v92, as `tower._silent`]
# Parking and closing at the night's end take their time: warming, flats.
_TIDY_S = 15 * _MINUTE_S  # [T]
# Several setups silent together are the network's fault.
_SEVERAL = 2  # [D tavola Torre di controllo v93]
# How long each is news: past it a phone turned on would tell an old fact.
_SOON_S, _LONG_S = 2 * _HOUR_S, 8 * _HOUR_S  # [T] a trouble; the night's summary, a copy

_OPEN, _SHUT, _BROKEN = "aperto", "chiuso", "errore"  # the roof, as the plugin writes it
_PARKED = "parcheggiata"  # the mount's


class Kind(StrEnum):
    """What an alert tells."""

    STARTED = "started"
    COMPLETE = "complete"
    STOPPED = "stopped"
    GUIDE = "guide"
    ERROR = "error"
    UNSAFE = "unsafe"
    SAFE = "safe"
    ROOF_BROKEN = "roof_broken"
    ROOF_SHUT = "roof_shut"
    ROOF_OPEN = "roof_open"
    NOT_STARTED = "not_started"
    OFFLINE = "offline"
    NETWORK = "network"
    NO_FRAMES = "no_frames"
    DISK = "disk"
    UNTIDY = "untidy"
    COPY_FAILED = "copy_failed"


# Events at the plugin's error level that have an alert of their own.
_TOLD_APART = frozenset(
    {STAR_LOST, tower.UNSAFE, tower.STARTED, tower.ENDED, tower.CLOSED, tower.COPY_FAILED}
)
# One trouble that lights several: the later takes the earlier's place on the device.
_ONE_PLACE = frozenset({Kind.UNSAFE, Kind.SAFE, Kind.STOPPED, Kind.ROOF_SHUT, Kind.ROOF_OPEN})
# Nobody is woken for these; a copy failed leaves the frames where they were.
_CALM = frozenset({Kind.STARTED, Kind.COMPLETE, Kind.SAFE, Kind.COPY_FAILED})
# News for longer than a trouble of the moment.
_LASTING = frozenset({Kind.COMPLETE, Kind.STOPPED, Kind.COPY_FAILED})


@dataclass(frozen=True, slots=True)
class _Teller:
    """Makes the notices of a card, in the app's language."""

    card: Card
    language: str

    def __call__(  # noqa: PLR0913
        self,
        kind: Kind,
        at: dt.datetime,
        episode: str = "",
        said: Mapping[str, object] = MappingProxyType({}),
        *,
        rest_s: int = 0,
        after: Kind | None = None,
        quiet: bool = False,
    ) -> Notice:
        """A notice of this setup's night; `episode` tells it from the night's others, `said` is
        what its words need."""
        c = self.card
        # the episode may be the plugin's own words, however long: its print tells it as well
        place = "state" if kind in _ONE_PLACE else f"{kind}-{print_of(episode)}"
        title, body = words.nina(self.language, kind, said)
        return Notice(
            alert=ALERT,
            subject=str(c.setup_id),
            kind=kind,
            episode=f"{c.night} {episode}",
            at=at,
            message=Message(
                title=words.short(f"{c.name}: {title}", TITLE_MOST),
                body=words.short(body, BODY_MOST),
                path="/torre-di-controllo",
                tag=f"nina-{c.setup_id}-{place}",
                lasts_s=_LONG_S if kind in _LASTING else _SOON_S,
                urgent=kind not in _CALM,
            ),
            rest_s=rest_s,
            after=after,
            quiet=quiet,
        )


def _gap_s(start: str, end: str) -> float:
    """Seconds between two of the database's instants."""
    return seconds_between(_at(start), _at(end))


def _since_s(c: Card, iso: str) -> float:
    """Seconds from an instant to now."""
    return seconds_between(_at(iso), c.now)


def found(
    conn: sqlite3.Connection, now: dt.datetime, tonight: str, up_since: dt.datetime, language: str
) -> list[Notice]:
    """Everything the cards say now that is worth telling, whether already told or not.
    `up_since`: AstroLog awake from then; before, the silence was its own."""
    if seconds_between(up_since, now) < _SETTLE_S:
        return []
    cards = [c for c in tower.cards(conn, now, tonight) if c.tonight]
    out = _silences(cards, up_since, language)
    for c in cards:
        tell = _Teller(c, language)
        for look in _LOOKS:
            out += look(c, tell)
    # copied after noon, the frames are of the night before
    for c in tower.copies_failed(conn, now, tonight, now - dt.timedelta(seconds=_LONG_S)):
        out += _copy(c, _Teller(c, language))
    return sorted(out, key=lambda n: n.at)


def _marks(c: Card) -> list[Entry]:
    """The sequence's starts and ends, in order."""
    return [e for e in c.events if e.kind in (tower.STARTED, tower.ENDED)]


def _begun(c: Card) -> bool:
    """Something was started or shot tonight."""
    return bool(c.frames or _marks(c))


def _running(c: Card) -> bool:
    """N.I.N.A. says now that a sequence runs, waiting included."""
    return c.current is not None and c.current.phase in (Phase.RUNNING, Phase.WAITING)


def _on_trial(c: Card) -> bool:
    """The setup is measuring its times now: nothing of the night."""
    return c.current is not None and c.current.phase == Phase.TRIAL


def _shooting(c: Card) -> bool:
    """On an object now with nothing that explains a stop: safe, the roof not shut."""
    live = c.current
    return (
        live is not None
        and live.phase == Phase.RUNNING
        and live.object_name is not None
        and live.safe is not False
        and live.roof != _SHUT
        and c.state != State.PAUSED
    )


def _starts(c: Card, tell: _Teller) -> Iterator[Notice]:
    """A start; one just after a stop or another start is the same sequence."""
    before = None
    for e in (e for e in c.events if e.kind in (tower.STARTED, tower.ENDED, tower.CLOSED)):
        if e.kind == tower.STARTED and (before is None or _gap_s(before, e.at) >= _RESTART_S):
            planned = c.plan.blocks if c.plan else ()
            names = list(dict.fromkeys(b.name for b in planned))
            yield tell(Kind.STARTED, _at(e.at), e.at, {"objects": names})
        before = e.at


def _ends(c: Card, tell: _Teller) -> Iterator[Notice]:
    """An end: at once when complete; stopped, only if it does not start again."""
    total = {
        "frames": len(c.frames),
        "exposure_s": sum(f.exposure_s for f in c.frames if f.exposure_s),
        "errors": len(_errors_of(c)),
    }
    marks = _marks(c)
    for i, e in enumerate(marks):
        if e.kind != tower.ENDED:
            continue
        if e.outcome == tower.COMPLETE:
            yield tell(Kind.COMPLETE, _at(e.at), e.at, total)
            continue
        again = [m.at for m in marks[i + 1 :]] + [f.at for f in c.frames if f.at > e.at]
        if _since_s(c, e.at) >= _RESTART_S and not any(_gap_s(e.at, a) < _RESTART_S for a in again):
            yield tell(Kind.STOPPED, _at(e.at), e.at, {**total, "how": None})
    if (cut := _cut(c)) is not None and _since_s(c, cut[1]) >= _RESTART_S:
        # known by the last thing that went: its `since` starts again after a hole in the network
        last = max(x.at for x in (*c.frames, *marks))
        yield tell(Kind.STOPPED, _at(cut[1]), f"cut {last}", {**total, "how": cut[0]})


def _cut(c: Card) -> tuple[str, str] | None:
    """A sequence that never said its end: N.I.N.A. closed, or fell and was opened again; since
    when. None: neither."""
    if not _begun(c):
        return None
    if c.state == State.CLOSED and c.since is not None:
        return "closed", c.since
    if c.state == State.STOPPED and c.since is None and c.current is not None:
        return "fell", c.current.phase_since or c.current.arrived_at
    return None


def _guide(c: Card, tell: _Teller) -> Iterator[Notice]:
    """The guide star lost and not found; lost again soon after is the same trouble."""
    if not _shooting(c) or c.star_lost_at is None:
        return
    first = lost = back = None  # the episode's first loss, the last one, and when it was found
    for e in c.events:
        if e.kind == STAR_LOST:
            if first is None or (back is not None and _gap_s(back, e.arrived_at) >= _REARM_S):
                first = e.arrived_at
            lost, back = e.arrived_at, None
        elif e.kind == GUIDE_BACK:
            back = e.arrived_at
    if first is not None and lost is not None and _since_s(c, lost) >= _LOST_S:
        yield tell(Kind.GUIDE, _at(lost), first)


def _errors_of(c: Card) -> dict[str, Entry]:
    """The night's troubles, the first event of each device or instruction: the plugin repeats a
    trouble after every good frame. What fails after the sequence's end is someone packing up."""
    ends = [e.at for e in _marks(c)[-1:] if e.kind == tower.ENDED]
    out: dict[str, Entry] = {}
    for e in c.events:
        told_apart = e.kind in _TOLD_APART
        if e.level == tower.ERROR and not told_apart and not any(e.at > end for end in ends):
            out.setdefault(e.device or e.instruction or e.kind or "", e)
    return out


def _errors(c: Card, tell: _Teller) -> Iterator[Notice]:
    """An instruction that failed, a device that left."""
    for what, e in _errors_of(c).items():
        said = {
            "device": e.device,
            "instruction": e.instruction,
            "reason": e.reason,
            "code": e.kind,
        }
        yield tell(Kind.ERROR, _at(e.at), what, said)


def _copy(c: Card, tell: _Teller) -> Iterator[Notice]:
    """The copy of the night's frames failed, once a night: it runs after the sequence's end."""
    e = next((e for e in c.events if e.kind == tower.COPY_FAILED), None)
    if e is not None:
        yield tell(Kind.COPY_FAILED, _at(e.at), said={"reason": e.reason})


def _news_from(live: LiveStatus, since: str) -> dt.datetime:
    """So since the afternoon, it is news from when the sequence went as it goes."""
    return _at(max(since, live.phase_since or since))


def _last_safety(c: Card) -> Entry | None:
    """What the plugin's events last said of the conditions."""
    said = (e for e in reversed(c.events) if e.kind in (tower.UNSAFE, tower.SAFE))
    return next(said, None)


def _unsafe(c: Card, tell: _Teller) -> Iterator[Notice]:
    """Not safe, by the plugin's events; or by the live status, that has no event when it was
    already so at the start."""
    for e in c.events:
        if e.kind == tower.UNSAFE:
            yield tell(Kind.UNSAFE, _at(e.at), e.at, rest_s=_REARM_S)
    live, last = c.current, _last_safety(c)
    if live is None or live.safe is not False or live.safe_since is None or not _running(c):
        return
    untold = last is None or last.kind == tower.SAFE
    if untold and _since_s(c, live.safe_since) >= _UNSAFE_S:
        at = _news_from(live, live.safe_since)
        yield tell(Kind.UNSAFE, at, live.safe_since, rest_s=_REARM_S)


def _safe(c: Card, tell: _Teller) -> Iterator[Notice]:
    """Safe again for a while, if the contrary was told: the live status says it, else the last
    event. Sooner, clouds that come back would leave the wrong word on the phone."""
    live, last = c.current, _last_safety(c)
    if live is not None and live.safe is not None:
        since = live.safe_since if live.safe else None
    else:
        since = last.at if last is not None and last.kind == tower.SAFE else None
    if since is not None and _since_s(c, since) >= _REARM_S:
        yield tell(Kind.SAFE, _at(since), after=Kind.UNSAFE)


def _roof(c: Card, tell: _Teller) -> Iterator[Notice]:
    """In error; shut while it shoots; open with conditions not safe. Shut at the night's end, or
    because it is not safe, is as it should be."""
    live = c.current
    if live is None or live.roof_since is None or not _begun(c):
        return
    since, at = live.roof_since, _news_from(live, live.roof_since)
    if live.roof == _BROKEN:
        yield tell(Kind.ROOF_BROKEN, at, since)
    if live.roof == _SHUT and live.safe is not False and live.phase == Phase.RUNNING:
        began = max((e.at for e in _marks(c)), default="")
        shot = any(began <= f.at < since for f in c.frames)
        if shot and live.object_name is not None and _since_s(c, since) >= _MINUTE_S:
            yield tell(Kind.ROOF_SHUT, at, since)
    if live.roof == _OPEN and live.safe is False and live.safe_since is not None:
        both = max(since, live.safe_since)
        if _since_s(c, both) >= _CLOSING_S:
            yield tell(Kind.ROOF_OPEN, _news_from(live, both), both)


def _not_started(c: Card, tell: _Teller) -> Iterator[Notice]:
    """The plan was asked, its first block's hour is past, and nothing started. Conditions not safe
    explain it, and are told on their own; N.I.N.A. closed is its user's choice, a trial too."""
    if c.plan is None or not c.plan.blocks or _begun(c) or _running(c) or c.closed_at is not None:
        return
    if _on_trial(c):
        return
    first, live = c.plan.blocks[0].start, c.current
    due = max(first, c.plan.asked_at)
    if _since_s(c, due) >= _LATE_S and not (live and live.safe is False):
        local = local_iso(first, c.plan.timezone) or first
        yield tell(Kind.NOT_STARTED, _at(due), said={"time": local[11:16]})


def _no_frames(c: Card, tell: _Teller) -> Iterator[Notice]:
    """N.I.N.A. answers, on an object, and no frame comes."""
    live = c.current
    news = (tower.STARTED, tower.SAFE, OBJECT, tower.FOCUS, GUIDE_BACK)
    said = [x.arrived_at for x in (*c.frames, *(e for e in c.events if e.kind in news))]
    if live is None or not _shooting(c) or c.star_lost_at is not None:
        return  # a guide star lost explains it, and is told
    if not said:
        return
    # a wait just over, the roof or the conditions just turned good are news too
    turned = (live.phase_since, live.roof_since, live.safe_since)
    quiet_s = _since_s(c, max([*said, *(x for x in turned if x)]))
    exposures = [live.exposure_s, *(f.exposure_s for f in c.frames[-1:])]
    if quiet_s > max([_QUIET_S, *(_MISSED * x for x in exposures if x)]):
        minutes = dt.timedelta(seconds=quiet_s) // dt.timedelta(minutes=1)
        yield tell(Kind.NO_FRAMES, c.now, max(said), {"minutes": minutes})


def _disk(c: Card, tell: _Teller) -> Iterator[Notice]:
    """The frames still planned do not fit."""
    gear = c.gear
    if gear is not None and gear.disk_short and c.current is not None:
        yield tell(Kind.DISK, c.now, said={"free_gb": gear.disk_free_gb})


def _untidy(c: Card, tell: _Teller) -> Iterator[Notice]:
    """The sequence over for a while, N.I.N.A. still open: the mount not parked, the roof open."""
    live = c.current
    if live is None or c.since is None or c.state not in (State.FINISHED, State.STOPPED):
        return
    if _on_trial(c):  # it opens and moves on purpose
        return
    mount = live.mount_phase is not None and live.mount_phase != _PARKED
    roof = live.roof == _OPEN
    if (mount or roof) and _since_s(c, c.since) >= _TIDY_S:
        yield tell(Kind.UNTIDY, c.now, c.since, {"mount": mount, "roof": roof})


# Every look at one card.
_LOOKS = (
    _starts, _ends, _guide, _errors, _unsafe, _safe, _roof, _not_started, _no_frames, _disk,
    _untidy,
)  # fmt: skip


def _silences(cards: Sequence[Card], up_since: dt.datetime, language: str) -> list[Notice]:
    """Setups gone offline in the middle of a sequence. Two or more together, and none that
    answers: one alert, the network's."""
    lost = [
        (c, c.since, max(_at(c.since), up_since))
        for c in cards
        if c.state == State.OFFLINE and _begun(c) and c.since
    ]
    if any(seconds_between(at, c.now) < _OFFLINE_S for c, _, at in lost):
        return []  # the network's fault may be showing one setup at a time: a moment more tells
    minutes = _OFFLINE_S // _MINUTE_S
    network = len(lost) >= _SEVERAL and all(c.current is None for c in cards)
    out = [
        _Teller(c, language)(Kind.OFFLINE, at, since, {"minutes": minutes}, quiet=network)
        for c, since, at in lost
    ]
    if network:
        title, body = words.nina(language, Kind.NETWORK, {"minutes": minutes})
        out.append(
            Notice(
                alert=ALERT,
                subject=Kind.NETWORK,
                kind=Kind.NETWORK,
                episode=max(since for _, since, _ in lost),
                at=max(at for _, _, at in lost),
                message=Message(
                    title, body, "/torre-di-controllo", f"nina-{Kind.NETWORK}", _SOON_S, urgent=True
                ),
            )
        )
    return out
