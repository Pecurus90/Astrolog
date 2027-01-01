"""The supernovae due tonight (ricerca.md): a few frames in every filter the setup has, more often
near the maximum; first those followed, then the classified, near their maximum, bright."""

import datetime as dt
import sqlite3
from collections.abc import Sequence
from dataclasses import replace

from ..site_of import Site
from . import research_rounds, research_visits
from .night_compose import Rules
from .night_sky import Candidate, NightSky, Supernova
from .research_events import Gap, Rig, missing_filter, night_of
from .research_rounds import Star

KIND = "supernova"  # the blocks' kind, the plugin's word for it
# The filters of a supernova's light curve. [C Stahl et al. 2019, the Lick follow-up: BVRI]
FILTERS = ("V", "B", "R", "I")
# Over so many days since anybody measured it, how bright it is now is not known.
FRESH = dt.timedelta(days=30)  # [C Bright Supernova: "*", more than a month old]
# A light curve wants more points near the maximum than after it.
NEAR_EVERY_D, LATER_EVERY_D = 2, 4  # [C Stahl et al. 2019: 1-2 days near it, 2-4 thereafter]
# How long after its brightest day it is still near the maximum.
NEAR_DAYS = 15  # [C Phillips 1993: dm15, the decline of a type Ia in its first 15 days]
# How much fainter it gets a day: in the first month after its maximum, then with its cobalt.
FADE_FIRST_MAG, FADE_LATER_MAG = 1.1 / NEAR_DAYS, 0.0098  # [C Phillips 1993; Co-56, 77.2 days]
# How long it fades at the first pace.
FADE_FIRST = 2 * dt.timedelta(NEAR_DAYS)  # [C Phillips 1993, fig. 1: a type Ia's break at 30]
# Those measured lately, by the night's own day.
_FRESH = "SELECT * FROM supernovae WHERE seen >= date(?, ?) ORDER BY id"
# The name of one by its designation, whatever is before it.
_LISTED = "SELECT name FROM supernovae WHERE designation = substr(?, 4)"
# Whether the list was ever downloaded.
_ASKED = "SELECT 1 FROM research_lists WHERE key = 'supernovae' AND succeeded_at IS NOT NULL"


def candidates(
    conn: sqlite3.Connection, sky: NightSky, site: Site, rig: Rig, rules: Rules
) -> tuple[tuple[Candidate, ...], Gap | None]:
    """The supernovae measured lately, due for the user and within the setup's reach, in order."""
    if conn.execute(_ASKED).fetchone() is None:
        return (), Gap.NO_LIST
    glasses = research_rounds.glasses(conn, rig, FILTERS)
    if not glasses.by_band:
        return (), missing_filter(conn, rig)
    night = night_of(sky, site, rules)
    if night is None:
        return (), None
    day, last = sky.frame.day, research_visits.lasts(conn, sky.frame.day, KIND)
    due = [
        r
        for r in conn.execute(_FRESH, (day, f"-{FRESH.days} days"))
        if research_rounds.again(last.get(r["name"]), every_d(r, day), day) is None
    ]
    out = []
    for s in research_visits.over(night, due):
        r = due[s.index]
        found = research_rounds.rounds(glasses, FILTERS, Star(r["mag"], _faded(r, day)), rules)
        if found is None or not research_rounds.fits(s, found):
            continue
        asked = Supernova(
            r["designation"], r["type"], r["host"], r["mag"], r["seen"], r["peak_mag"],
            r["peak_day"], every_d(r, day), last.get(r["name"]), found.bands, found.exposure_s,
            found.most_s, found.length, found.computed,
        )  # fmt: skip
        one = research_rounds.candidate(r, s, glasses, found, KIND)
        out.append(replace(one, supernova=asked))
    return tuple(sorted(out, key=_order)), None


def too_bright(conn: sqlite3.Connection, rig: Rig, r: sqlite3.Row) -> bool:
    """Whether the setup cannot shoot it without filling its pixel, in any filter."""
    glasses = research_rounds.glasses(conn, rig, FILTERS)
    return research_rounds.too_bright(glasses, FILTERS, Star(r["mag"], r["mag"]))


def every_d(r: sqlite3.Row, day: str) -> int:
    """How often it asks to be shot, days: more near its maximum, or while it still rises."""
    since = dt.date.fromisoformat(day) - dt.date.fromisoformat(r["peak_day"])
    return NEAR_EVERY_D if since.days <= NEAR_DAYS else LATER_EVERY_D


def _faded(r: sqlite3.Row, day: str) -> float:
    """How faint it may be by now: nobody has measured it since."""
    peak, seen, now = (dt.date.fromisoformat(d) for d in (r["peak_day"], r["seen"], day))
    since, quick = (now - seen).days, max(0, (FADE_FIRST - (seen - peak)).days)
    first = min(max(since, 0), quick)
    return r["mag"] + first * FADE_FIRST_MAG + (max(since, 0) - first) * FADE_LATER_MAG


def _order(c: Candidate) -> tuple[bool, bool, int, float, int]:
    """Those the user follows, those surely supernovae, near the maximum, then the brightest."""
    x = c.supernova
    assert x is not None  # `candidates` gives one to each
    return x.last is None, not x.type, x.cadence_days, x.mag, c.project_id


def back(conn: sqlite3.Connection, r: sqlite3.Row, day: str) -> str | None:
    """The night after `day` one already shot asks for more; None: it asks now."""
    last = research_visits.lasts(conn, day, KIND).get(r["name"])
    return research_rounds.again(last, every_d(r, day), day)


def listed_as(conn: sqlite3.Connection, name: str) -> str:
    """The name the list gives it now: a plan read before it was classified still says AT."""
    row = conn.execute(_LISTED, (name,)).fetchone()
    return row[0] if row else name


def named(conn: sqlite3.Connection) -> Sequence[sqlite3.Row]:
    """Every supernova, for a search by name."""
    return conn.execute("SELECT * FROM supernovae ORDER BY id").fetchall()
