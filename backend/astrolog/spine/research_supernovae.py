"""The supernovae due tonight (ricerca.md): a few frames in every filter the setup has, more often
near the maximum; first those followed, then the classified, near their maximum, bright."""

import datetime as dt
import json
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import replace

import numpy as np

from ..site_of import Site
from ..units import angular_separations_deg
from . import research_exposure, research_rounds, research_visits
from .night_compose import Rules
from .night_sky import Candidate, NightSky, Supernova
from .research_events import Gap, Rig, missing_filter, night_of
from .research_rounds import Glasses, Rounds, Star

KIND = "supernova"  # the blocks' kind, the plugin's word for it
# The filters of a supernova's light curve. [C Stahl et al. 2019, the Lick follow-up: BVRI]
FILTERS = ("V", "B", "R", "I")
# Over so many days since anybody measured it, how bright it is now is not known.
FRESH = dt.timedelta(days=30)  # [C Bright Supernova: "*", more than a month old]
# A light curve wants more points near the maximum than after it.
NEAR_EVERY_D, LATER_EVERY_D = 2, 4  # [T] the Lick's median is 5.4 days (Stahl et al. 2019)
# How long after its brightest day it is still near the maximum.
NEAR_DAYS = 15  # [C Phillips 1993: dm15, the decline of a type Ia in its first 15 days]
# How much fainter it gets a day: in the first month after its maximum, then with its cobalt.
FADE_FIRST_MAG, FADE_LATER_MAG = 1.1 / NEAR_DAYS, 0.0098  # [C Phillips 1993; Co-56, 77.2 days]
# How long it fades at the first pace.
FADE_FIRST = 2 * dt.timedelta(NEAR_DAYS)  # [C Phillips 1993, fig. 1: a type Ia's break at 30]
# How much redder it gets in that month: its B fades before its V.
REDDENS_MAG = 1.1  # [C Phillips et al. 1999, eq. 1: B-V 1.08 thirty days after the maximum]
# When it is gone, and its galaxy alone can be shot to take away from its frames.
GONE = dt.timedelta(days=365)  # [C Stahl et al. 2019 3.3: once faded beyond detection; T the year]
# Frames a filter of that galaxy.
GALAXY_FRAMES = 5  # [C Richmond and Vietje, JAAVSO 45 (2017): 5 in each passband]
# A frame so long before the brightest day has no supernova in it.
BEFORE = dt.timedelta(days=60)  # [T] three times a type Ia's rise of 18 days
# What its galaxy's block adds to the supernova's name.
GALAXY = " template"
# The supernovae the user followed.
_FOLLOWED = (
    "SELECT * FROM supernovae WHERE name IN (SELECT name FROM research_done WHERE kind = ?)"
    " ORDER BY id"
)
# The setup's solved frames through these filters: where they look, how wide, and when.
_FRAMES = (
    "SELECT s.ra_deg, s.dec_deg, MIN(s.width_deg, s.height_deg) AS side_deg, f.local_night"
    " FROM frames f JOIN frame_sky s ON s.frame_id = f.id JOIN filters x ON x.id = f.filter_id"
    " WHERE f.rig_id = ? AND x.name IN (SELECT value FROM json_each(?)) AND s.ra_deg IS NOT NULL"
    " AND f.local_night IS NOT NULL ORDER BY f.local_night DESC"
)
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
    gone = [r for r in conn.execute(_FOLLOWED, (KIND,)) if _is_gone(r, last, day)]
    before = _before(conn, rig, glasses, [*due, *gone])
    gone = [r for r in gone if r["name"] not in before]
    out = []
    for s in research_visits.over(night, [*due, *gone]):
        alone = s.index >= len(due)  # its galaxy, without it
        r = gone[s.index - len(due)] if alone else due[s.index]
        found = _galaxy(glasses, rules) if alone else _rounds(glasses, r, day, rules)
        if found is None or not research_rounds.fits(s, found):
            continue
        asked = Supernova(
            r["designation"], r["type"], r["host"], r["mag"], r["seen"], r["peak_mag"],
            r["peak_day"], every_d(r, day), last.get(r["name"]), found.bands, found.exposure_s,
            found.most_s, found.length, found.computed, alone, before.get(r["name"]),
        )  # fmt: skip
        one = research_rounds.candidate(r, s, glasses, found, KIND)
        out.append(replace(one, name=one.name + GALAXY * alone, supernova=asked))
    return tuple(sorted(out, key=_order)), None


def _rounds(g: Glasses, r: sqlite3.Row, day: str, rules: Rules) -> Rounds | None:
    """A supernova's block, each filter for how bright it may be there, over its galaxy."""
    since = (dt.date.fromisoformat(day) - dt.date.fromisoformat(r["peak_day"])) / FADE_FIRST
    redder = {"B": REDDENS_MAG * min(1.0, max(0.0, since))}
    star = Star(r["mag"], _faded(r, day), fainter=redder, on_galaxy=True)
    return research_rounds.rounds(g, FILTERS, star, rules)


def _galaxy(g: Glasses, rules: Rules) -> Rounds | None:
    """The block of a galaxy alone, at the longest frame the sky lets; None: not one."""
    longest = {}
    for b, x in g.reaches.items():
        fit = [s for s in research_exposure.STEPS_S if s <= min(x.longest_s, x.sky_s)]
        if fit:
            longest[b] = float(fit[-1])
    return research_rounds.in_turn(g, longest, GALAXY_FRAMES, rules) if longest else None


def _is_gone(r: sqlite3.Row, last: Mapping[str, str], day: str) -> bool:
    """Whether nobody, the user neither, has seen it for so long that its galaxy is alone; once
    shot, no more."""
    name = r["name"]
    visit = last.get(name)
    if visit is None or name + GALAXY in last:
        return False
    return dt.date.fromisoformat(day) - dt.date.fromisoformat(max(visit, r["seen"])) >= GONE


def _before(
    conn: sqlite3.Connection, rig: Rig, g: Glasses, rows: Sequence[sqlite3.Row]
) -> dict[str, str]:
    """By name, the last night the setup's archive has of its galaxy before it blew up."""
    if not rows:
        return {}
    names = json.dumps([f.name for f in g.by_band.values()])
    frames = conn.execute(_FRAMES, (rig.id, names)).fetchall()
    if not frames:
        return {}
    ra, dec, side = (np.array([f[k] for f in frames]) for k in range(3))
    nights = np.array([f["local_night"] for f in frames])
    out = {}
    for r in rows:
        until = (dt.date.fromisoformat(r["peak_day"]) - BEFORE).isoformat()
        inside = angular_separations_deg(ra, dec, r["ra_deg"], r["dec_deg"]) <= side / 2
        mine = nights[inside & (nights <= until)]
        if len(mine):
            out[r["name"]] = str(mine[0])
    return out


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
    return x.last is None or x.alone, not x.type, x.cadence_days, x.mag, c.project_id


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
