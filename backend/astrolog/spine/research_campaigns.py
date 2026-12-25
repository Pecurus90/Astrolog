"""The AAVSO's campaigns due tonight (ricerca.md): a few frames in every filter asked that the setup
has, at any hour the star is up; first those wanted first, then who waits the most."""

import datetime as dt
import math
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import groupby

import numpy as np

from ..clock import parse_iso
from ..db import config
from ..site_of import Site
from . import research_exposure, research_visits
from .night_compose import Rules
from .night_sky import Campaign, Candidate, NightSky
from .planner_create import Filter
from .research_events import (
    BANDS,
    Gap,
    Rig,
    missing_filter,
    night_of,
    one_row,
    series_filter,
)
from .research_exposure import START_S, Reach
from .research_visits import CELL, FRAMES, TYPICAL

KIND = "campagna"  # the blocks' kind, the plugin's word for it
# A campaign nobody has observed for so long, in any filter, is over whatever its page says.
ALIVE = dt.timedelta(days=365)  # [T] 221 of 409 have an observation in the last year
# Over so many cadences without an observation, who waits more is not wanted more.
LATEST = 10.0  # [T] a month, at the usual three days
# Every campaign with its filters, by name.
_ALL = (
    "SELECT c.*, f.band, f.last_at FROM campaigns c JOIN campaign_filters f"
    " ON f.campaign_id = c.id ORDER BY c.id, f.band"
)
# Whether the list was ever downloaded.
_ASKED = "SELECT 1 FROM research_lists WHERE key = 'campaigns' AND succeeded_at IS NOT NULL"


@dataclass(frozen=True, slots=True)
class _Asked:
    """A campaign as read: its row, and anybody's last observation in each filter."""

    row: sqlite3.Row
    last: Mapping[str, str | None]


def candidates(
    conn: sqlite3.Connection, sky: NightSky, site: Site, rig: Rig, rules: Rules
) -> tuple[tuple[Candidate, ...], Gap | None]:
    """The campaigns alive, due for the user and within the setup's reach, in order."""
    if not config.read(conn).campaigns_key:
        return (), Gap.NO_KEY
    if conn.execute(_ASKED).fetchone() is None:
        return (), Gap.NO_LIST
    glasses = {b: g for b, order in BANDS.items() if (g := series_filter(conn, *rig, order=order))}
    if not glasses:
        return (), missing_filter(conn, rig)
    night = night_of(sky, site, rules)
    if night is None:
        return (), None
    mine = research_visits.lasts(conn, sky.frame.day, KIND)
    due = [
        a
        for a in _asked(conn)
        if a.last.keys() & glasses.keys()
        and _alive(a.last, sky.frame.window_start)
        and _due(a.row, mine.get(a.row["name"]), sky.frame.day)
    ]
    reaches = {b: research_exposure.reach(conn, rig[0], g.name) for b, g in glasses.items()}
    out = []
    for s in research_visits.over(night, [a.row for a in due]):
        a = due[s.index]
        found = _campaign(a, glasses, reaches, mine.get(a.row["name"]), sky, rules)
        if found is None or int(np.count_nonzero(s.ok)) * CELL <= found.length:
            continue
        lines = tuple(
            one_row(
                glasses[b],
                found.exposure_s,
                FRAMES * dt.timedelta(seconds=found.exposure_s),
                research_exposure.binning(reaches[b]),
            )
            for b in found.bands
        )
        r = a.row
        out.append(
            Candidate(
                r["id"], 0, 1, r["name"], r["ra_deg"], r["dec_deg"], lines, (), s.up, s.walled,
                s.roofed, np.repeat(s.ok[:, None], len(lines), axis=1), s.transit, closes=False,
                alt=s.alt, kind=KIND, campaign=found,
            )
        )  # fmt: skip
    return tuple(sorted(out, key=_order)), None


def _asked(conn: sqlite3.Connection) -> list[_Asked]:
    """Every campaign with its filters."""
    out = []
    for _, group in groupby(conn.execute(_ALL).fetchall(), key=lambda r: r["id"]):
        rows = list(group)
        out.append(_Asked(rows[0], {r["band"]: r["last_at"] for r in rows}))
    return out


def _days(at: str | None, now: dt.datetime) -> float:
    """Days since an instant; without end when there is none."""
    then = parse_iso(at)
    return math.inf if then is None else (now - then).total_seconds() / _DAY_S


def _alive(last: Mapping[str, str | None], now: dt.datetime) -> bool:
    """Whether anybody still observes it, in whatever filter."""
    return min(_days(at, now) for at in last.values()) <= ALIVE.days


def _due(r: sqlite3.Row, mine: str | None, day: str) -> bool:
    """Whether the user has let its cadence pass; one never shot is due."""
    if mine is None:
        return True
    passed = dt.date.fromisoformat(day) - dt.date.fromisoformat(mine)
    return passed.days >= r["cadence_d"]


def _campaign(  # noqa: PLR0913
    a: _Asked,
    glasses: Mapping[str, Filter],
    reaches: Mapping[str, Reach | None],
    mine: str | None,
    sky: NightSky,
    rules: Rules,
) -> Campaign | None:
    """What it asks tonight; None: too bright or too faint for the setup in every filter."""
    r = a.row
    faint = r["mag_max"] if r["mag_min"] is None else r["mag_min"]
    middle = (r["mag_max"] + faint) / 2  # nobody says where it is tonight
    exposures = {
        b: e for b in glasses if b in a.last and (e := _exposure(reaches[b], middle)) is not None
    }
    if not exposures:
        return None
    exposure = float(min(exposures.values()))  # one for all: no filter fills its pixels
    download, change = rules.setup.download_s or 0.0, rules.setup.filter_s or 0.0
    around = download + (change if len(exposures) > 1 else 0.0)  # what each frame takes besides
    lap = len(exposures) * (exposure + around)
    length = CELL * math.ceil(FRAMES * lap / CELL.total_seconds())
    most = length.total_seconds() / (FRAMES * len(exposures)) - around
    now = sky.frame.window_start
    late = max(min(LATEST, _days(a.last[b], now) / r["cadence_d"]) for b in exposures)
    lately = max((at for at in a.last.values() if at), default=None)
    return Campaign(
        r["type"], (r["mag_max"], r["mag_min"]), r["cadence_d"], bool(r["priority"]), late, lately,
        mine, tuple(exposures), exposure, float(int(min(most, research_exposure.LONGEST_S))),
        length, all(reaches[b] is not None for b in exposures), r["note"], r["notice"],
        r["notice_url"],
    )  # fmt: skip


def _exposure(reach: Reach | None, mag: float) -> int | None:
    """Seconds of a frame for a star about that bright; None: out of the setup's reach."""
    longest = START_S if reach is None else research_exposure.LONGEST_S
    series_s = longest * research_exposure.FRAMES_LEAST  # a visit has no curve to sample
    return research_exposure.start_exposure(reach or TYPICAL, mag, mag, series_s)


def _order(c: Candidate) -> tuple[bool, float, float, int]:
    """Wanted first, then the latest, then the brightest."""
    x = c.campaign
    assert x is not None  # `candidates` gives one to each
    return not x.priority, -x.late, x.magnitudes[0], c.project_id


def back(conn: sqlite3.Connection, r: sqlite3.Row, day: str) -> str | None:
    """The night after `day` one already shot asks for more; None: it asks now."""
    mine = research_visits.lasts(conn, day, KIND).get(r["name"])
    if mine is None or _due(r, mine, day):
        return None
    return (dt.date.fromisoformat(mine) + dt.timedelta(math.ceil(r["cadence_d"]))).isoformat()


def named(conn: sqlite3.Connection) -> Sequence[sqlite3.Row]:
    """Every campaign, for a search by name."""
    return conn.execute("SELECT * FROM campaigns ORDER BY id").fetchall()


# A day in seconds.
_DAY_S = dt.timedelta(days=1).total_seconds()
