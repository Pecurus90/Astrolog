"""The control tower's charts, placed: the object's altitude all night and the frames' measures one
by one, every point from 0 to 1 on the night's axis. The page only draws."""

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass, fields
from statistics import fmean

from ..clock import iso_z, local_iso, night_window, parse_iso
from .tower import Card, Frame

# A measure of the frames, instant by instant.
type Values = Sequence[tuple[str, float | None]]
# The altitude chart goes from the horizon to the zenith.
_ZENITH_DEG = 90.0  # [C the zenith's altitude]
# Room over and under the values, as a part of their range.
_ROOM = 0.15  # [D tavola Torre di controllo v92: `Math.max(...vs) * 1.15`]
# An hour of the axis every so many.
_HOURS = 2  # [D tavola Torre di controllo v92: `asse`, 19 21 23 ...]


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
class TowerHour:
    """A whole hour of the axis, in the card's zone."""

    at: str
    x: float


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


def _axis(c: Card, zone: str | None) -> _Axis | None:
    """The plan's night; without it from the first frame's hour to the one after the last, inside
    the card's night: a clock gone wrong does not stretch it."""
    ends = c.plan.axis if c.plan else None
    if ends is not None:
        start, end = parse_iso(ends[0]), parse_iso(ends[1])
        return _Axis(start, end) if start and end else None
    noon, hours = night_window(c.night, zone)
    end_noon = noon + dt.timedelta(hours=hours)
    seen = [t for f in c.frames if (t := parse_iso(f.at)) and noon <= t < end_noon]
    if not seen:
        return None
    first = min(seen).replace(minute=0, second=0, microsecond=0)
    last = max(seen).replace(minute=0, second=0, microsecond=0)
    return _Axis(first, last + dt.timedelta(hours=1))


def _chart(axis: _Axis, values: Values, *, zero: bool, beside: Values = ()) -> TowerChart | None:
    """A measure on its own scale, or on one with `beside`, from zero when asked; None without a
    value on the axis."""
    placed = [(at, axis.inside(parse_iso(at)), v) for at, v in values]
    known = [v for _, x, v in placed if x is not None and v is not None]
    if not known:
        return None
    all_known = [*known, *(v for _, v in beside if v is not None)]
    low, high = min(all_known), max(all_known)
    room = _ROOM * ((high if zero else high - low) or abs(high) or 1)
    top, bottom = high + room, 0.0 if zero else low - room
    return _scaled(placed, top, bottom, last=known[-1], mean=fmean(known))


def _scaled(
    placed: Sequence[tuple[str, float | None, float | None]],
    top: float,
    bottom: float,
    *,
    last: float | None = None,
    mean: float | None = None,
) -> TowerChart:
    """The points between the scale's ends."""
    points = tuple(
        TowerPoint(at, x, None if v is None else (top - v) / (top - bottom), v)
        for at, x, v in placed
        if x is not None
    )
    return TowerChart(points, top, bottom, last, mean)


def _altitude(axis: _Axis, c: Card) -> TowerChart | None:
    """The block's object all night, under the horizon at the floor."""
    if c.block is None or not c.block.curve:
        return None
    placed = [(at, axis.inside(parse_iso(at)), max(0.0, deg)) for at, deg in c.block.curve]
    return _scaled(placed, _ZENITH_DEG, 0.0)


def _shot(axis: _Axis, c: Card) -> tuple[float | None, float | None]:
    """From the block's start to now."""
    if c.block is None:
        return None, None
    start = parse_iso(c.block.start)
    lo, hi = None if start is None else axis.x(start), axis.x(c.now)
    return (None, None) if lo is None or hi <= lo else (max(0.0, lo), min(1.0, hi))


def _hours(axis: _Axis, zone: str | None) -> tuple[TowerHour, ...]:
    """Every other whole hour of the clock inside the axis, each read in the zone: its offset may
    change overnight."""
    first = parse_iso(local_iso(iso_z(axis.start), zone))
    if first is None:
        return ()
    first = first.replace(minute=0, second=0, microsecond=0)
    out = []
    for k in range(int(axis.span / dt.timedelta(hours=1)) + 2):
        moment = first + dt.timedelta(hours=k)
        said, x = local_iso(iso_z(moment), zone), axis.inside(moment)
        shown = parse_iso(said)
        if said is not None and shown is not None and x is not None and shown.hour % _HOURS == 1:
            out.append(TowerHour(said, x))
    return tuple(out)


def charts(c: Card, zone: str | None) -> TowerCharts:
    """A card's charts, the hours in its zone."""
    axis = _axis(c, zone)
    if axis is None:
        return TowerCharts(
            **dict.fromkeys(f.name for f in fields(TowerCharts) if f.name != "hours"), hours=()
        )

    def said(name: str) -> Values:
        """A frame measure by its field, instant by instant."""
        return [(f.at, _number(f, name)) for f in c.frames]

    ra_said, dec_said = said("guide_ra_arcsec"), said("guide_dec_arcsec")
    ra = _chart(axis, ra_said, zero=True, beside=dec_said)
    dec = _chart(axis, dec_said, zero=True, beside=ra_said)
    altitude = _altitude(axis, c)
    shot = _shot(axis, c)
    floor = c.plan.min_altitude_deg if c.plan else None
    flip = c.block.flip_at if c.block else None
    return TowerCharts(
        altitude=altitude,
        limit_y=None if altitude is None or floor is None else 1 - floor / _ZENITH_DEG,
        limit_deg=None if altitude is None else floor,
        shot_from=shot[0],
        shot_to=shot[1],
        guide=None if ra or dec else _chart(axis, said("guide_rms_arcsec"), zero=True),
        guide_ra=ra,
        guide_dec=dec,
        hfr=_chart(axis, said("hfr_px"), zero=False),
        stars=_chart(axis, said("star_count"), zero=True),
        now_x=axis.inside(c.now) if c.going else None,
        flip_x=axis.inside(parse_iso(flip)),
        hours=_hours(axis, zone),
    )


def _number(f: Frame, name: str) -> float | None:
    """A measure of the frame as a number."""
    value = getattr(f, name)
    return None if value is None else float(value)
