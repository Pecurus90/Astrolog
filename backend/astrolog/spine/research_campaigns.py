"""The AAVSO's campaigns due tonight (ricerca.md): a few frames in every filter asked that the setup
has, at any hour the star is up; first those wanted first, then who waits the most."""

import datetime as dt
import math
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from itertools import groupby

from ..clock import parse_iso
from ..db import config
from ..site_of import Site
from . import research_rounds, research_visits
from .night_compose import Rules
from .night_sky import Campaign, Candidate, NightSky
from .research_events import Gap, Rig, missing_filter, night_of
from .research_rounds import Rounds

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
    glasses = research_rounds.glasses(conn, rig)
    if not glasses.by_band:
        return (), missing_filter(conn, rig)
    night = night_of(sky, site, rules)
    if night is None:
        return (), None
    mine = research_visits.lasts(conn, sky.frame.day, KIND)
    due = [
        a
        for a in _asked(conn)
        if _alive(a.last, sky.frame.window_start)
        and _again(a.row, mine.get(a.row["name"]), sky.frame.day) is None
    ]
    out = []
    for s in research_visits.over(night, [a.row for a in due]):
        a = due[s.index]
        r = a.row
        faint = r["mag_max"] if r["mag_min"] is None else r["mag_min"]
        middle = (r["mag_max"] + faint) / 2  # nobody says where it is tonight
        found = research_rounds.rounds(glasses, a.last, (middle, middle), rules)
        if found is None or not research_rounds.fits(s, found):
            continue
        one = research_rounds.candidate(r, s, glasses, found, KIND)
        out.append(
            replace(one, campaign=_campaign(a, found, mine.get(r["name"]), sky.frame.window_start))
        )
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


def _again(r: sqlite3.Row, mine: str | None, day: str) -> str | None:
    """The night after `day` one the user shot on `mine` asks for more; None: it asks now."""
    return research_rounds.again(mine, r["cadence_d"], day)


def _campaign(a: _Asked, found: Rounds, mine: str | None, now: dt.datetime) -> Campaign:
    """What it asks tonight, with its block."""
    r = a.row
    late = max(min(LATEST, _days(a.last[b], now) / r["cadence_d"]) for b in found.bands)
    lately = max((at for at in a.last.values() if at), default=None)
    return Campaign(
        r["type"], (r["mag_max"], r["mag_min"]), r["cadence_d"], bool(r["priority"]), late, lately,
        mine, found.bands, found.exposure_s, found.most_s, found.length, found.computed, r["note"],
        r["notice"], r["notice_url"],
    )  # fmt: skip


def _order(c: Candidate) -> tuple[bool, float, float, int]:
    """Wanted first, then the latest, then the brightest."""
    x = c.campaign
    assert x is not None  # `candidates` gives one to each
    return not x.priority, -x.late, x.magnitudes[0], c.project_id


def back(conn: sqlite3.Connection, r: sqlite3.Row, day: str) -> str | None:
    """The night after `day` one already shot asks for more; None: it asks now."""
    return _again(r, research_visits.lasts(conn, day, KIND).get(r["name"]), day)


def named(conn: sqlite3.Connection) -> Sequence[sqlite3.Row]:
    """Every campaign, for a search by name."""
    return conn.execute("SELECT * FROM campaigns ORDER BY id").fetchall()


# A day in seconds.
_DAY_S = dt.timedelta(days=1).total_seconds()
