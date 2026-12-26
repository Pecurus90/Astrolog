"""The plan N.I.N.A. is running: the one of its last ask, kept as it was (notte-col-plugin.md
par. 1), for the control tower to read without computing the night again."""

import datetime as dt
import json
import sqlite3
from collections.abc import Mapping
from dataclasses import asdict, dataclass

from ..clock import iso_z
from . import night_block, night_timeline
from .night_answer import on_wheel
from .night_plan import Night, Saved
from .night_view import Planned, planned
from .research_events import TRANSIT

# The plan of a setup's last ask for a night, over the one before; another night's stays.
_WRITE = (
    "INSERT OR REPLACE INTO asked_plans (setup_id, site_id, night_date, ends_at, axis_start,"
    " axis_end, min_altitude_deg, blocks_json, asked_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
)
# A setup's kept plan of a night with its site.
_OF = (
    "SELECT p.*, s.name AS site, s.timezone, s.elevation_m FROM asked_plans AS p JOIN sites AS s"
    " ON s.id = p.site_id WHERE p.setup_id = ? AND p.night_date = ?"
)


@dataclass(frozen=True, slots=True)
class AskedRow:
    """A filter of a block, by its name in N.I.N.A.'s wheel, and the frames it should take."""

    filter: str | None  # None: no wheel, or a row without its filter
    passband: str | None
    exposure_s: float
    frames: int


@dataclass(frozen=True, slots=True)
class AskedBlock:
    """A block as asked: instants in UTC, `start` with its change in; the object's altitude all
    night, as (instant, degrees)."""

    kind: str
    name: str
    start: str
    end: str
    flip_at: str | None  # when N.I.N.A. flips inside it; None: no flip
    rows: tuple[AskedRow, ...]
    curve: tuple[tuple[str, float], ...]


@dataclass(frozen=True, slots=True)
class AskedPlan:
    """A setup's plan of a night, as last asked."""

    setup_id: int
    site: str
    timezone: str | None
    night_date: str
    ends_at: str | None
    axis: tuple[str, str] | None
    min_altitude_deg: float
    blocks: tuple[AskedBlock, ...]
    asked_at: str
    elevation_m: float | None = None  # the site's


def write(  # noqa: PLR0913
    conn: sqlite3.Connection,
    setup_id: int,
    n: Night,
    saved: Saved,
    wheel: Mapping[str, str] | None,
    has_wheel: bool,
    now: str,
) -> None:
    """Caller's transaction. The plan just answered to the plugin, over that night's last one."""
    axis = night_timeline.axis(n)
    blocks = [_block(n, on_wheel(p, wheel or {}), axis, has_wheel) for p in planned(n, saved)[0]]
    end = n.sky.frame.end
    ends = (iso_z(axis[0]), iso_z(axis[1])) if axis else (None, None)
    conn.execute(
        _WRITE,
        (
            setup_id,
            n.site.id,
            n.sky.frame.day,
            None if end is None else iso_z(end.at),
            *ends,
            n.prefs.planner_alt_deg,
            json.dumps([asdict(b) for b in blocks]),
            now,
        ),
    )


def _block(
    n: Night, p: Planned, axis: tuple[dt.datetime, dt.datetime] | None, has_wheel: bool
) -> AskedBlock:
    """A planned block with its count of frames, its flip and its object's night."""
    b, c = p.block, p.cand
    curve = []
    if c.alt is not None and axis is not None:
        curve = [
            (iso_z(t), round(float(c.alt[i]), 1))
            for i, t in enumerate(n.sky.instants)
            if axis[0] <= t <= axis[1]
        ]
    flip = None
    if c.transits_in(b.start, b.end):
        assert c.transit is not None  # it crosses the meridian
        flip = iso_z(c.transit + dt.timedelta(minutes=n.setup.flip_after_min or 0))
    # as the plugin is told: a transit's change is before its `inizio`
    change = 0.0 if b.kind == TRANSIT else n.timing.change_s
    return AskedBlock(
        kind=b.kind,
        name=c.name,
        start=iso_z(b.start - dt.timedelta(seconds=change)),
        end=iso_z(b.end),
        flip_at=flip,
        rows=_rows(n, p, has_wheel),
        curve=tuple(curve),
    )


def _rows(n: Night, p: Planned, has_wheel: bool) -> tuple[AskedRow, ...]:
    """The block's filters with the frames that fit; without a wheel one row per exposure, as the
    plugin shoots them."""
    lines = {ln.filter_key: ln for band in p.bands for ln, _ in band.rows}
    frames = night_block.count(p.block, p.bands, p.cand, n.rules, has_wheel).frames
    if has_wheel:
        return tuple(
            AskedRow(ln.filter_name or key or None, ln.passband, ln.exposure_s, frames[key])
            for key, ln in lines.items()
        )
    bare: dict[float, int] = {}
    for key, ln in lines.items():
        bare[ln.exposure_s] = bare.get(ln.exposure_s, 0) + frames[key]
    return tuple(AskedRow(None, None, s, k) for s, k in bare.items())


def of(conn: sqlite3.Connection, setup_id: int, night: str) -> AskedPlan | None:
    """The plan the setup last asked for that night; None: never asked."""
    row = conn.execute(_OF, (setup_id, night)).fetchone()
    return None if row is None else _read(row)


def _read(r: sqlite3.Row) -> AskedPlan:
    """A kept plan from its row."""
    blocks = tuple(
        AskedBlock(
            **{
                **b,
                "rows": tuple(AskedRow(**x) for x in b["rows"]),
                "curve": tuple((at, deg) for at, deg in b["curve"]),
            }
        )
        for b in json.loads(r["blocks_json"])
    )
    axis = None if r["axis_start"] is None else (r["axis_start"], r["axis_end"])
    return AskedPlan(
        setup_id=r["setup_id"],
        site=r["site"],
        timezone=r["timezone"],
        night_date=r["night_date"],
        ends_at=r["ends_at"],
        axis=axis,
        min_altitude_deg=r["min_altitude_deg"],
        blocks=blocks,
        asked_at=r["asked_at"],
        elevation_m=r["elevation_m"],
    )
