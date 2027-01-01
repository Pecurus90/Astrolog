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
    research_supernovae,
    research_visits,
)
from .night_plan import Night, Saved
from .night_sky import STEP_MIN, Candidate, open_sky
from .night_view import at, planned
from .research_events import NEVER, Miss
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
    it was done; the next minimum when tonight's cannot be shot, and the campaign due instead."""
    row, asked = star_named(conn, written), _campaign_named(conn, written)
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
    found = None if row or asked else _supernova_named(conn, written)
    if found is not None:
        back = research_supernovae.back(conn, found, n.sky.frame.day)
        return out | _of_free(conn, n, research_supernovae.KIND, found, back)
    few = [] if asked is None else [_of_campaign(conn, n, asked)]
    if row is not None:  # a campaign over, or out of reach, leaves the word to the star
        few = [a for a in few if a["due"] is not None or a["back"] is not None]
    if row is not None and row["kind"] == research_visits.KIND:
        few.append(_of_visit(conn, n, row))
    elif row is not None:
        gap = n.transit_gap if row["kind"] == research_events.TRANSIT else n.gap
        if gap is None:
            out |= _head(conn, row) | _of_event(conn, n, saved, row)
            shot = out["tonight"] is not None and out["tonight"]["clash"] is None
            return out if shot or not few else out | {"due": few[0]["due"]}
        few = few or [_head(conn, row)]  # the page already says what the setup lacks
    # who is due answers first; the campaign says more than its variable
    return out | min(few, key=lambda a: a.get("due") is None, default={})


def _head(conn: sqlite3.Connection, row: sqlite3.Row) -> dict:
    """A star of the lists: its kind, its name, the last night it was done."""
    done = research_events.done(conn, row["kind"]).get(row["name"])
    return {"kind": row["kind"], "name": row["name"], "done": done}


def _of_event(conn: sqlite3.Connection, n: Night, saved: Saved, row: sqlite3.Row) -> dict:
    """A binary or a planet: tonight's event, or why there is none and the next one."""
    out: dict = {}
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
        out = {"miss": miss, "minimum": at(n, minimum)}
        if miss in NEVER:
            return out
    if (ahead := next_whole(conn, n, row)) is not None and ahead.event is not None:
        out["next"] = at(n, ahead.event.at)
    return out


def _campaign_named(conn: sqlite3.Connection, written: str) -> sqlite3.Row | None:
    """The campaign the user wrote; None: the AAVSO does not ask for it."""
    key, every = key_of(written), research_campaigns.named(conn)
    mine = next((r for r in every if key_of(r["name"]) == key), None)
    return mine or next((r for r in every if key in _aliases(r["note"])), None)


def _aliases(note: str) -> set[str]:
    """The keys of a star's other names, as the AAVSO writes them: '= HD 189733 (host of ...)'."""
    whole, *rest = note.split("=")
    words = [p.split() for p in rest]
    starts = {key_of(" ".join(w[:i])) for w in words for i in range(min(2, len(w)), len(w) + 1)}
    return (starts | {key_of(whole)}) - {""}  # a note without names is nobody's


def _supernova_named(conn: sqlite3.Connection, written: str) -> sqlite3.Row | None:
    """The supernova the user wrote: with its prefix, without, or by another of its names."""
    key = key_of(written)
    for r in research_supernovae.named(conn) if key else ():
        own = r["designation"]
        if key in {
            key_of(x) for x in (own, f"SN {own}", f"AT {own}", *r["other_names"].split(","))
        }:
            return r
    return None


def _of_campaign(conn: sqlite3.Connection, n: Night, row: sqlite3.Row) -> dict:
    """A campaign: whether it is due tonight, or the night it asks for more."""
    back = research_campaigns.back(conn, row, n.sky.frame.day)
    return _of_free(conn, n, research_campaigns.KIND, row, back)


def _of_free(
    conn: sqlite3.Connection, n: Night, kind: str, row: sqlite3.Row, back: str | None
) -> dict:
    """One that may be shot at any hour: whether it is due tonight, when it was done, `back`, or
    that it is too bright for the setup."""
    due = any((c.kind, c.project_id) == (kind, row["id"]) for c in n.candidates)
    return {
        "kind": kind,
        "name": row["name"],
        "done": research_events.done(conn, kind).get(row["name"]),
        "due": row["id"] if due else None,
        "back": back,
        "miss": Miss.BRIGHT if not due and back is None and _bright(conn, n, kind, row) else None,
    }


def _bright(conn: sqlite3.Connection, n: Night, kind: str, row: sqlite3.Row) -> bool:
    """Whether the setup cannot shoot it, at any hour, without filling its pixel."""
    rig = night_plan.rig_of(conn, n.rig_key)
    if rig is None:
        return False
    if kind == research_visits.KIND:
        return research_visits.too_bright(conn, rig, row, n.sky)
    home = research_campaigns if kind == research_campaigns.KIND else research_supernovae
    return home.too_bright(conn, rig, row)


def _of_visit(conn: sqlite3.Connection, n: Night, row: sqlite3.Row) -> dict:
    """A pulsating variable: whether it is due tonight, or the night it asks for a visit again."""
    return _of_free(conn, n, row["kind"], row, research_visits.back(conn, row, n.sky.frame.day))


def next_whole(conn: sqlite3.Connection, n: Night, row: sqlite3.Row) -> Candidate | None:
    """The star's first minimum after this night that the setup can shoot whole; None: none found
    in a year."""
    start, tried = n.sky.instants[-1], set()
    rig = night_plan.rig_of(conn, n.rig_key)  # once: its numbers hold for every night
    for k in range(0, _AHEAD_DAYS, _STRETCH_DAYS):
        lo = start + dt.timedelta(days=k)
        found = research_events.eclipses_between(row, lo, lo + dt.timedelta(days=_STRETCH_DAYS))
        coming = [(t, research_events.least_half(row, half)) for t, half in found]
        for moment in _dark_and_up(conn, n, row, coming):
            day = night_date(iso_z(moment), n.site.timezone)
            if day is None or day in tried:
                continue
            tried.add(day)
            night = night_plan.research(conn, n.rig_key, n.site, day, stars=[row], rig=rig)
            shot = night.candidates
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
