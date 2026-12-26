"""The control tower's charts, placed: the object's altitude all night and the frames' measures one
by one, every point from 0 to 1 on the night's axis. The page only draws."""

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass
from statistics import fmean

from ..clock import iso_z, local_iso, night_window, parse_iso
from .asked_plan import AskedBlock
from .tower import Card

# A measure, point by point: the instant, its place on the axis, the value.
type Values = Sequence[tuple[str, float, float | None]]
# The altitude chart goes from the horizon to the zenith.
_ZENITH_DEG = 90.0  # [C the zenith's altitude]
# Room over and under the values, as a part of their range.
_ROOM = 0.15  # [D tavola Torre di controllo v92: `Math.max(...vs) * 1.15`]
# Positions a curve needs.
_LINE = 2  # [C a line has two ends]
# An hour of the axis every so many.
_HOURS = 2  # [D tavola Torre di controllo v92: `asse`, 19 21 23 ...]
# Hours to look at from the axis' first: noon to noon, a clock change and both ends.
_LONGEST_H = 27  # [T] past the longest night, 25 h


@dataclass(frozen=True, slots=True)
class TowerPoint:
    """A value at an instant; `y` from the top, None with no value: the line breaks."""

    at: str
    x: float
    y: float | None
    value: float | None


@dataclass(frozen=True, slots=True)
class TowerChart:
    """A measure over the night, with its scale's ends."""

    points: tuple[TowerPoint, ...]
    top: float
    bottom: float
    last: float | None
    mean: float | None


@dataclass(frozen=True, slots=True)
class TowerFocusPoint:
    """A position tried, placed."""

    x: float
    y: float
    position: float
    hfr: float


@dataclass(frozen=True, slots=True)
class TowerHour:
    """A whole hour of the axis, in the card's zone."""

    at: str
    x: float


@dataclass(frozen=True, slots=True)
class FocusChart:
    """The last autofocus: the HFR at each position, `x` from the lowest to the highest."""

    at: str
    points: tuple[TowerFocusPoint, ...]
    top: float
    bottom: float
    chosen: float | None
    chosen_x: float | None
    r2: float | None


@dataclass(frozen=True, slots=True)
class TowerCharts:
    """All of a card's; a chart with nothing to draw is None."""

    altitude: TowerChart | None
    limit_y: float | None  # the minimum altitude's line
    limit_deg: float | None
    shot_from: float | None  # the stretch of the block already shot
    shot_to: float | None
    guide: TowerChart | None  # the total, when no axis is told
    guide_ra: TowerChart | None
    guide_dec: TowerChart | None
    hfr: TowerChart | None
    stars: TowerChart | None
    background: TowerChart | None
    focus: FocusChart | None
    focus_x: tuple[float, ...]  # every autofocus of the night
    now_x: float | None
    flip_x: float | None
    hours: tuple[TowerHour, ...]


class _Axis:
    """The night from left to right."""

    def __init__(self, start: dt.datetime, end: dt.datetime) -> None:
        """Its two ends."""
        self.start, self.span = start, end - start

    def x(self, moment: dt.datetime) -> float:
        """The instant's place, 0 the start and 1 the end; past them outside."""
        return (moment - self.start) / self.span

    def inside(self, moment: dt.datetime | None) -> float | None:
        """The same, None when it falls outside."""
        x = None if moment is None else self.x(moment)
        return x if x is not None and 0 <= x <= 1 else None

    def clipped(self, moment: dt.datetime) -> float:
        """The same, the nearest end when it falls outside."""
        return min(1.0, max(0.0, self.x(moment)))


def _on_the_hour(moment: dt.datetime) -> dt.datetime:
    """The whole hour an instant is in."""
    return moment.replace(minute=0, second=0, microsecond=0)


def _axis(c: Card, zone: str | None) -> _Axis:
    """The plan's night; without it from the first frame's hour to the one after the last, inside
    the card's night: a clock gone wrong does not stretch it."""
    if c.plan and c.plan.axis:
        start, end = c.plan.axis
        return _Axis(dt.datetime.fromisoformat(start), dt.datetime.fromisoformat(end))
    noon, hours = night_window(c.night, zone)
    end_noon = noon + dt.timedelta(hours=hours)
    seen = [t for f in c.frames if (t := parse_iso(f.at)) and noon <= t < end_noon]
    if not seen:
        return _Axis(noon, end_noon)
    return _Axis(_on_the_hour(min(seen)), _on_the_hour(max(seen)) + dt.timedelta(hours=1))


def _chart(values: Values, *, zero: bool = False, beside: Values = ()) -> TowerChart | None:
    """A measure on its own scale, or on one with `beside`, from zero when asked; None without a
    value."""
    known = [v for _, _, v in values if v is not None]
    if not known:
        return None
    all_known = [*known, *(v for _, _, v in beside if v is not None)]
    low, high = min(all_known), max(all_known)
    room = _ROOM * ((high if zero else high - low) or high or 1)  # never a scale of no height
    top, bottom = high + room, 0.0 if zero else low - room
    return _scaled(values, top, bottom, last=known[-1], mean=fmean(known))


def _scaled(
    values: Values,
    top: float,
    bottom: float,
    *,
    last: float | None = None,
    mean: float | None = None,
) -> TowerChart:
    """The points between the scale's ends."""
    points = tuple(
        TowerPoint(at, x, None if v is None else (top - v) / (top - bottom), v)
        for at, x, v in values
    )
    return TowerChart(points, top, bottom, last, mean)


def _altitude(axis: _Axis, b: AskedBlock) -> TowerChart:
    """The block's object all night, under the horizon at the floor."""
    placed = [(at, axis.x(dt.datetime.fromisoformat(at)), max(0.0, deg)) for at, deg in b.curve]
    return _scaled(placed, _ZENITH_DEG, 0.0)


def _focus(c: Card, zone: str | None) -> FocusChart | None:
    """The night's last autofocus; None without two positions measured."""
    entry = c.focus
    run = entry.focus if entry else None
    if entry is None or run is None:
        return None
    seen = [(p.position, p.hfr_px) for p in run.points if p.hfr_px is not None]
    if len({x for x, _ in seen}) < _LINE:
        return None
    left, right = min(x for x, _ in seen), max(x for x, _ in seen)
    low, high = min(v for _, v in seen), max(v for _, v in seen)
    room = _ROOM * ((high - low) or high or 1)  # never a scale of no height
    top, bottom = high + room, low - room
    spot = None if run.position is None else (run.position - left) / (right - left)
    return FocusChart(
        at=local_iso(entry.at, zone) or entry.at,
        points=tuple(
            TowerFocusPoint((x - left) / (right - left), (top - v) / (top - bottom), x, v)
            for x, v in seen
        ),
        top=top,
        bottom=bottom,
        chosen=run.position,
        chosen_x=spot if spot is not None and 0 <= spot <= 1 else None,
        r2=run.r2,
    )


def _shown(moment: dt.datetime, zone: str | None) -> dt.datetime:
    """The instant with the zone's clock at that hour."""
    return dt.datetime.fromisoformat(str(local_iso(iso_z(moment), zone)))


def _hours(axis: _Axis, zone: str | None) -> tuple[TowerHour, ...]:
    """Every other whole hour of the clock inside the axis, each read in the zone: its offset may
    change overnight."""
    first = _on_the_hour(_shown(axis.start, zone))
    out = []
    for k in range(_LONGEST_H):
        moment = _shown(first + dt.timedelta(hours=k), zone)
        x = axis.inside(moment)
        if x is not None and moment.hour % _HOURS == 1:
            out.append(TowerHour(moment.isoformat(), x))
    return tuple(out)


def charts(c: Card, zone: str | None) -> TowerCharts:
    """A card's charts, the hours in its zone."""
    axis = _axis(c, zone)
    placed = [(f, x) for f in c.frames if (x := axis.inside(parse_iso(f.at))) is not None]

    def said(name: str) -> Values:
        """A frame measure by its field, frame by frame."""
        return [(f.at, x, getattr(f, name)) for f, x in placed]

    ra_said, dec_said = said("guide_ra_arcsec"), said("guide_dec_arcsec")
    ra = _chart(ra_said, zero=True, beside=dec_said)
    dec = _chart(dec_said, zero=True, beside=ra_said)
    b, floor = c.block, c.plan.min_altitude_deg if c.plan and c.block else None
    return TowerCharts(
        altitude=_altitude(axis, b) if b else None,
        limit_y=None if floor is None else 1 - floor / _ZENITH_DEG,
        limit_deg=floor,
        shot_from=axis.clipped(dt.datetime.fromisoformat(b.start)) if b else None,
        shot_to=axis.clipped(c.now) if b else None,
        guide=None if ra or dec else _chart(said("guide_rms_arcsec"), zero=True),
        guide_ra=ra,
        guide_dec=dec,
        hfr=_chart(said("hfr_px")),
        stars=_chart(said("star_count"), zero=True),
        background=_chart(said("median_adu"), zero=True),
        focus=_focus(c, zone),
        focus_x=tuple(x for at in c.focused_at if (x := axis.inside(parse_iso(at))) is not None),
        now_x=axis.inside(c.now) if c.going else None,
        flip_x=axis.inside(parse_iso(b.flip_at)) if b else None,
        hours=_hours(axis, zone),
    )
