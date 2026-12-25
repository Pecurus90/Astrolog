"""'Aggiungi oggetto' of the Ricerca page: a star of the list by its name, whether tonight has its
minimum, why not, and the next one the setup can shoot whole (ricerca.md, "Stanotte")."""

import datetime as dt
import re
import sqlite3
import unicodedata
from collections.abc import Sequence

import numpy as np

from ..clock import iso_z, night_date
from ..db import config
from ..ephemeris import many, sun
from ..vocab.filters import MoonBand
from . import (
    night_plan,
    project_seasons,
    research_campaigns,
    research_events,
    research_visits,
)
from .night_plan import Night, Saved
from .night_sky import STEP_MIN, Candidate, open_sky
from .night_view import at, planned
from .research_view import proposal

# How far ahead the next minimum is looked for, days, a stretch at a time.
_AHEAD_DAYS, _STRETCH_DAYS = 366, 10  # [T] a year of seasons; the light time moves 2 min in ten
# How far the sieve's prediction may be from the night's own.
_DRIFT = dt.timedelta(minutes=2)  # [T] the light time's change over `_STRETCH_DAYS`
# The kinds of the lists a name is looked for in.
_KINDS = (*research_events.KINDS, research_visits.KIND)
# Proper names of the list's stars. [C IAU Working Group on Star Names, catalog of names]
_PROPER = {
    "ALGOL": "bet Per",
    "SHELIAK": "bet Lyr",
    "MENKALINAN": "bet Aur",
    "ALPHECCA": "alf CrB",
    "MINTAKA": "del Ori",
    "DENEB ALGEDI": "del Cap",
    "SACLATENI": "zet Aur",
    "WURREN": "zet Phe",
    "ZUBENELAKRIBI": "del Lib",
    "MIRA": "omi Cet",
}
# Greek letters the GCVS does not write as their first three. [C GCVS: alf, tet, khi, ksi]
_GCVS = {"ALPHA": "ALF", "THETA": "TET", "CHI": "KHI", "XI": "KSI"}
# Each Greek letter as the GCVS writes it. [C GCVS: three letters]
_GREEK = {
    ch: _GCVS.get(name, name[:3])
    for ch in map(chr, range(0x3B1, 0x3CA))
    if (name := unicodedata.name(ch).rpartition(" ")[2])
}
# Greek letters written whole at the start of a name; not XI, as XI Cyg is a star of its own.
_LETTERS = re.compile(
    r"^(?:ALPHA|BETA|GAMMA|DELTA|EPSILON|ZETA|THETA|IOTA|KAPPA|LAMBDA|OMICRON|SIGMA|UPSILON|CHI"
    r"|OMEGA)\b"
)


# What people write or leave out of a name: 'HAT-P-32 b', 'HATP32b'.
_SKIPPED = str.maketrans("", "", " .-")


def key_of(written: str) -> str:
    """One key for a star however written: 'beta per', 'bet Per', 'Algol', 'V0367 cyg'."""
    text = "".join(f"{_GREEK[ch]} " if ch in _GREEK else ch for ch in written.strip())
    text = " ".join(text.upper().split())
    text = _PROPER.get(text, text).upper()
    text = _LETTERS.sub(lambda m: _GCVS.get(m[0], m[0][:3]), text)
    return re.sub(r"^V0+(?=\d)", "V", text).translate(_SKIPPED)


def star_named(conn: sqlite3.Connection, written: str) -> sqlite3.Row | None:
    """The star or the planet the user wrote; None: in no list."""
    key = key_of(written)
    every = (r for kind in _KINDS for r in research_events.stars(conn, kind))
    return next((r for r in every if key_of(r["name"]) == key), None)


def search(conn: sqlite3.Connection, n: Night, saved: Saved, written: str) -> dict:
    """The answer to a name: tonight's minimum as a proposal, or why there is none; the last night
    it was done; the next minimum when tonight's cannot be shot."""
    campaign = _campaign_named(conn, written)
    out: dict = {
        "kind": None,
        "name": None,
        "done": None,
        "tonight": None,
        "miss": None,
        "minimum": None,
        "next": None,
        "due": None,
        "back": None,
    }
    if campaign is not None:  # the AAVSO asks for it: that says more than its variable
        return out | _of_campaign(conn, n, campaign)
    row = star_named(conn, written)
    if row is None:
        return out
    out |= {
        "kind": row["kind"],
        "name": row["name"],
        "done": research_events.done(conn, row["kind"]).get(row["name"]),
    }
    if row["kind"] == research_visits.KIND:
        return out | _of_visit(conn, n, row)
    transit = row["kind"] == research_events.TRANSIT
    if (n.transit_gap if transit else n.gap) is not None:
        return out  # the page already says what the setup lacks
    blocks, _ = planned(n, saved)
    mine = [
        proposal(n, c, blocks)
        for c in n.candidates
        if (c.kind, c.project_id) == (row["kind"], row["id"])
    ]
    if mine:
        best = min(mine, key=lambda p: (not p["planned"], p["clash"] is not None))
        out["tonight"] = best
        if best["clash"] is None:
            return out
    elif (rig := night_plan.rig_of(conn, n.rig_key)) is not None:
        miss, minimum = research_events.why_not(conn, n.sky, n.site, rig, n.rules, row)
        out |= {"miss": miss, "minimum": at(n, minimum)}
    if (ahead := next_whole(conn, n, row)) is not None and ahead.event is not None:
        out["next"] = at(n, ahead.event.at)
    return out


def _campaign_named(conn: sqlite3.Connection, written: str) -> sqlite3.Row | None:
    """The campaign the user wrote; None: the AAVSO does not ask for it."""
    key = key_of(written)
    return next((r for r in research_campaigns.named(conn) if key_of(r["name"]) == key), None)


def _of_campaign(conn: sqlite3.Connection, n: Night, row: sqlite3.Row) -> dict:
    """A campaign: whether it is due tonight, or the night it asks for more."""
    kind = research_campaigns.KIND
    due = any((c.kind, c.project_id) == (kind, row["id"]) for c in n.candidates)
    return {
        "kind": kind,
        "name": row["name"],
        "done": research_events.done(conn, kind).get(row["name"]),
        "due": row["id"] if due else None,
        "back": research_campaigns.back(conn, row, n.sky.frame.day),
    }


def _of_visit(conn: sqlite3.Connection, n: Night, row: sqlite3.Row) -> dict:
    """A pulsating variable: whether it is due tonight, or the night it asks for a visit again."""
    due = any((c.kind, c.project_id) == (row["kind"], row["id"]) for c in n.candidates)
    back = research_visits.back(conn, row, n.sky.frame.day)
    return {"due": row["id"] if due else None, "back": back}


def next_whole(conn: sqlite3.Connection, n: Night, row: sqlite3.Row) -> Candidate | None:
    """The star's first minimum after this night that the setup can shoot whole; None: none found
    in a year."""
    start, tried = n.sky.instants[-1], set()
    for k in range(0, _AHEAD_DAYS, _STRETCH_DAYS):
        lo = start + dt.timedelta(days=k)
        found = research_events.eclipses_between(row, lo, lo + dt.timedelta(days=_STRETCH_DAYS))
        coming = [(t, research_events.least_half(row, half)) for t, half in found]
        for moment in _dark_and_up(conn, n, row, coming):
            day = night_date(iso_z(moment), n.site.timezone)
            if day is None or day in tried:
                continue
            tried.add(day)
            shot = night_plan.research(conn, n.rig_key, n.site, day, stars=[row]).candidates
            whole = [c for c in shot if c.event is not None]
            if whole:
                return min(whole, key=lambda c: c.event.at if c.event else start)
    return None


def _dark_and_up(
    conn: sqlite3.Connection,
    n: Night,
    row: sqlite3.Row,
    eclipses: Sequence[tuple[dt.datetime, dt.timedelta]],
) -> list[dt.datetime]:
    """The eclipses (middle, half of the block) dark and in the open sky at both ends and in the
    middle: on the night's own grid, so none that a whole night would offer is lost."""
    if not eclipses:
        return []
    zero, step = n.sky.instants[0], dt.timedelta(minutes=STEP_MIN)
    moments = []
    for t, half in eclipses:
        first = (t - half + _DRIFT - zero) // step
        last = -((zero - (t + half - _DRIFT)) // step) - 1  # the step the block ends in
        moments += [zero + k * step for k in (first, (t - zero) // step, last)]
    prefs, place = config.read(conn), (n.site.latitude, n.site.longitude)
    darkest = project_seasons.darkest(frozenset({MoonBand.BROAD}), prefs)
    dark = np.array([sun.at_least(k, darkest) for k in sun.sky_at(moments, *place)])
    where = np.array([row["ra_deg"]]), np.array([row["dec_deg"]])
    path = many.fixed_altaz_many(*where, moments, *place)
    up, _, _ = open_sky(path.alt[:, 0], path.az[:, 0], n.site, prefs)
    fits = (dark & up).reshape(-1, 3).all(axis=1)
    return [t for (t, _), ok in zip(eclipses, fits, strict=True) if ok]
