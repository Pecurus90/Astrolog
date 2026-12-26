"""The user's places beside those of the other observatories (ricerca-registro.md, "Il confronto con
gli altri"): an orbit that is off puts everybody off the same way; a bad measure, only itself."""

import logging
import sqlite3
import urllib.error
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import batched
from statistics import median

import numpy as np

from .. import net
from ..clock import iso_z, parse_iso
from ..db.transaction import transaction
from ..ephemeris.stations import Observatory, seen_from
from ..orbits.fetch import Outcome
from . import checks, reports, residuals
from .checks import Round
from .register import PLACE

log = logging.getLogger(__name__)

# Everybody's observations of an object, and where every observatory is.
OBSERVED_URL = "https://data.minorplanetcenter.net/api/get-obs"  # [C MPC, Observations API]
# The latter.
PLACES_URL = "https://data.minorplanetcenter.net/api/obscodes"  # [C MPC, Observatory Codes API]
# The round's row among the checks.
AGENCY = "others"
# How far in time from a measure the others' may be: the orbit's error has not changed much by then.
WINDOW = timedelta(days=2)  # [T] the same nights, and those beside them
# From how many other observatories, and measures, they say where the orbit is off.
STATIONS_LEAST, MEASURES_LEAST = 2, 3  # [T] one alone may be the wrong one
# How many objects a round asks for, and how many questions on the orbit of each.
ROUND_MOST, QUESTIONS_MOST = residuals.ROUND_MOST // 4, 4  # [T] as many questions as its own
# Two measures of a night are no farther apart.
APART = timedelta(hours=6)  # [T] the days are longer, but near the poles
# From each of the other observatories near a night, how many measures; and from how many of them.
OF_EACH, STATIONS_MOST = 3, 12  # [T] one that measures all night counts as the others do
# The user's instants and the others' that a question about an orbit carries.
MINE_MOST, OTHERS_MOST = 60, residuals.AT_A_TIME - 60  # [T] a few nights, with who was near
# The others' measures reach the Center for weeks: read again so often, until so long after.
WEEKLY, SETTLED = timedelta(days=7), residuals.SETTLED  # [T]
# The list of the observatories is long, and grows slowly.
PLACES_EVERY = timedelta(days=30)  # [T]
# Over the internet's usual: Eros' answer is two megabytes.
_TIMEOUT_S = 60  # [P 26/12: 9 s for Eros]
# What it answers of an object it does not know.
_UNKNOWN = 500  # [P 26/12: a name made up]
# The Earth's centre, for Horizons.
_CENTRE = "500"  # [C JPL Horizons: geocentric]
# Right ascension and declination, distance.
_WANTED = "1,20"  # [C JPL Horizons: observer table quantities]

# The places of the user's stations with their orbit's, never compared, corrected since, or not
# compared lately, the newest first; not of an object just asked for.
_DUE = f"""
SELECT m.id, m.object_id, m.at_utc, m.station, s.ra_deg, s.dec_deg
FROM register_measures m
JOIN register_orbits p ON p.measure_id = m.id AND p.at_utc = m.at_utc
JOIN register_sources s ON s.measure_id = m.id
  AND s.file_id = (SELECT MAX(file_id) FROM register_sources WHERE measure_id = m.id)
LEFT JOIN register_others c ON c.measure_id = m.id AND c.instant_utc = m.at_utc
  AND c.place_ra = s.ra_deg AND c.place_dec = s.dec_deg
LEFT JOIN register_other_asks a ON a.object_id = m.object_id
WHERE {PLACE} AND m.station IN (SELECT mpc_code FROM sites)
  AND (a.last_ask IS NULL OR a.last_ask <= :lately)
  AND (c.measure_id IS NULL OR (c.compared_at <= :weekly
       AND julianday(c.compared_at) - julianday(m.at_utc) < :settled))
ORDER BY m.at_utc DESC, m.id
"""  # noqa: S608 - constant text
# How far a measure still there is from the others.
_KEEP = """
INSERT OR REPLACE INTO register_others
  (measure_id, instant_utc, place_ra, place_dec, ra_arcsec, dec_arcsec, measures, stations,
   compared_at)
SELECT :id, :at, :place_ra, :place_dec, :ra, :dec, :measures, :stations, :now
WHERE EXISTS (SELECT 1 FROM register_measures WHERE id = :id)
"""
# When an object was last asked for.
_ASKED = """
INSERT OR REPLACE INTO register_other_asks (object_id, last_ask)
SELECT :object, :now WHERE EXISTS (SELECT 1 FROM register_objects WHERE id = :object)
"""
# Where the observatories are.
_PLACES = "SELECT code, longitude_deg, from_axis, from_equator FROM observatories"
# How old the list is.
_READ_AT = "SELECT MIN(read_at) FROM observatories"

_fetch = net.fetch


@dataclass(frozen=True, slots=True)
class Seen:
    """A place measured by somebody."""

    station: str
    at: datetime
    ra_deg: float
    dec_deg: float
    id: int | None = None  # the user's measure; None: somebody else's


@dataclass(frozen=True, slots=True)
class Compared:
    """How far a measure is from what the others see, arcseconds along the sky."""

    ra: float
    dec: float
    measures: int  # the others'
    stations: int


class _FailedError(Exception):
    """A service did not answer; its word for the round."""


def observatories(answer: object) -> dict[str, Observatory]:
    """The observatories on the ground. ValueError: not the list."""
    if not isinstance(answer, Mapping):
        raise ValueError
    out = {}
    for code, said in answer.items():
        try:
            out[code] = Observatory(
                *(float(said[k]) for k in ("longitude", "rhocosphi", "rhosinphi"))
            )
        except (KeyError, TypeError, ValueError):
            continue  # in space, or roving: it has no place of its own
    if not out:
        raise ValueError
    return out


def observed(answer: object) -> list[Seen]:
    """Everybody's places of an answer. ValueError: it does not read."""
    text = answer[0].get("OBS80") if isinstance(answer, list) and answer else None
    if not isinstance(text, str):
        raise ValueError
    return [
        Seen(m.station, m.at, m.ra_deg, m.dec_deg)
        for m in reports.read(text).measures
        if m.ra_deg is not None and m.dec_deg is not None
    ]


def compared(
    mine: Seen, off: tuple[float, float], others: Sequence[tuple[Seen, tuple[float, float]]]
) -> Compared | None:
    """How far a measure is from the others' near it, each given with how far from the same orbit
    it is: the middle of the observatories' own middles. None: too few."""
    near: dict[str, list[tuple[float, float]]] = defaultdict(list)
    for seen, its in others:
        if abs(seen.at - mine.at) <= WINDOW:
            near[seen.station].append(its)
    count = sum(map(len, near.values()))
    if len(near) < STATIONS_LEAST or count < MEASURES_LEAST:
        return None
    ra, dec = (median(median(x[k] for x in its) for its in near.values()) for k in (0, 1))
    return Compared(off[0] - ra, off[1] - dec, count, len(near))


def step(conn: sqlite3.Connection, now: datetime) -> str | None:
    """A round when it is due and a station is the user's: 'ok', or why it stopped; None: no."""
    if not checks.due(conn, AGENCY, now):
        return None
    due = _due(conn, now)
    turn = list(due.items())[:ROUND_MOST]
    names = residuals.official_names(conn)
    changed, unread, more, status = 0, 0, len(due) > len(turn), str(Outcome.OK)
    try:
        places = _places(conn, now) if turn else {}
        for object_id, mine in turn:
            try:
                done, left = _object(conn, now, (object_id, names[object_id]), mine, places)
                changed, more = changed + done, more or left
                unread = 0
            except ValueError:  # maybe that object's alone: the others are asked all the same
                log.warning("ricerca: le misure degli altri non si leggono")
                unread += 1
                _asked(conn, object_id, now)
                if unread > residuals.UNREAD_MOST:
                    raise _FailedError(Outcome.BAD_ANSWER) from None
    except _FailedError as why:
        status = str(why)
    again = (
        residuals.BACK_OFF if status != Outcome.OK else residuals.MORE if more else residuals.AGAIN
    )
    with transaction(conn):
        checks.record(conn, AGENCY, now, Round(status, changed, again))
    return status


def _due(conn: sqlite3.Connection, now: datetime) -> dict[int, list[Seen]]:
    """What to compare, by object, the newest first."""
    asked = {
        "lately": iso_z(now - residuals.AGAIN), "weekly": iso_z(now - WEEKLY),
        "settled": SETTLED.days,
    }  # fmt: skip
    out: dict[int, list[Seen]] = defaultdict(list)
    for r in conn.execute(_DUE, asked):
        at = parse_iso(r["at_utc"])
        assert at is not None  # the register writes it
        out[r["object_id"]].append(Seen(r["station"], at, r["ra_deg"], r["dec_deg"], r["id"]))
    return out


def _places(conn: sqlite3.Connection, now: datetime) -> dict[str, Observatory]:
    """Where every observatory is, the list read again when old; the old one while it does not
    come."""
    (read_at,) = conn.execute(_READ_AT).fetchone()
    if read_at is None or read_at <= iso_z(now - PLACES_EVERY):
        answer, failure = net.ask_why(_ask_places, PLACES_URL)
        try:
            found = observatories(answer)
        except ValueError:
            if read_at is None:
                raise _FailedError(failure or Outcome.BAD_ANSWER) from None
        else:
            rows = [
                (code, p.longitude_deg, p.from_axis, p.from_equator, iso_z(now))
                for code, p in found.items()
            ]
            with transaction(conn):
                conn.execute("DELETE FROM observatories")
                conn.executemany("INSERT INTO observatories VALUES (?, ?, ?, ?, ?)", rows)
    return {code: Observatory(*where) for code, *where in conn.execute(_PLACES)}


def _ask_places(url: str) -> object:
    """The list of the observatories."""
    return _fetch(url, payload={}, timeout_s=_TIMEOUT_S)


def _object(
    conn: sqlite3.Connection, now: datetime, whose: tuple[int, Sequence[str]], mine: Sequence[Seen],
    places: Mapping[str, Observatory],
) -> tuple[int, bool]:  # fmt: skip
    """Compares an object's measures, the newest first; how many now have the others', and whether
    some are left for the next round. ValueError: an answer does not read."""
    object_id, names = whose
    name, asked_as = residuals.official(names), residuals.asked_as(names)
    left, changed = [m for m in mine if m.station in places], 0
    theirs = _everybody(conn, name, places) if name is not None and left else []
    for _ in range(QUESTIONS_MOST):
        turn, near = batch(left, theirs)
        found: list[Compared | None] = [None] * len(turn)
        if near and asked_as is not None:
            found = _against(turn, near, asked_as, places)
        _keep(conn, turn, found, now)
        left = left[len(turn) :]
        changed += sum(c is not None for c in found)
    if not left:
        _asked(conn, object_id, now)
    return changed, bool(left)


def batch(mine: Sequence[Seen], theirs: Sequence[Seen]) -> tuple[list[Seen], list[Seen]]:
    """The first of the user's measures that go in one question about the orbit, night by night,
    with the others' near them."""
    turn: list[Seen] = []
    near: dict[Seen, None] = {}
    for night in _nights(mine):
        for its in batched(night, MINE_MOST):
            more = near | dict.fromkeys(_near(its, theirs))
            if turn and (len(turn) + len(its) > MINE_MOST or len(more) > OTHERS_MOST):
                return turn, list(near)
            turn += its
            near = more
    return turn, list(near)


def _nights(mine: Sequence[Seen]) -> list[list[Seen]]:
    """Measures, the newest first, broken where hours go by without one: wherever the station is, by
    day it does not measure."""
    out: list[list[Seen]] = []
    for m in mine:
        if out and out[-1][-1].at - m.at <= APART:
            out[-1].append(m)
        else:
            out.append([m])
    return out


def _near(night: Sequence[Seen], theirs: Sequence[Seen]) -> list[Seen]:
    """The others' measures nearest in time to a night's, the newest of these first: a few of each
    observatory, of the observatories nearest."""
    last, first = night[0].at, night[-1].at
    away: dict[str, list[tuple[timedelta, int, Seen]]] = defaultdict(list)
    for k, o in enumerate(theirs):
        gap = max(first - o.at, o.at - last, timedelta())
        if gap <= WINDOW:
            away[o.station].append((gap, k, o))
    of_each = sorted(sorted(its)[:OF_EACH] for its in away.values())
    return [o for its in of_each[:STATIONS_MOST] for *_, o in its]


def _keep(
    conn: sqlite3.Connection, turn: Sequence[Seen], found: Sequence[Compared | None], now: datetime
) -> None:
    """Writes how far each measure is from the others, or that they are too few."""
    rows = [
        {
            "id": m.id, "at": iso_z(m.at), "place_ra": m.ra_deg, "place_dec": m.dec_deg,
            "ra": c and c.ra, "dec": c and c.dec, "measures": c.measures if c else 0,
            "stations": c.stations if c else 0, "now": iso_z(now),
        }
        for m, c in zip(turn, found, strict=True)
    ]  # fmt: skip
    with transaction(conn):
        conn.executemany(_KEEP, rows)


def _asked(conn: sqlite3.Connection, object_id: int, now: datetime) -> None:
    """Writes that an object was asked for."""
    with transaction(conn):
        conn.execute(_ASKED, {"object": object_id, "now": iso_z(now)})


def _everybody(
    conn: sqlite3.Connection, name: str, places: Mapping[str, Observatory]
) -> list[Seen]:
    """The places of an object by every observatory on the ground, the user's own aside."""
    wanted = {"desigs": [name], "output_format": ["OBS80"]}

    def ask(url: str) -> object:
        try:
            return _fetch(url, payload=wanted, timeout_s=_TIMEOUT_S)
        except urllib.error.HTTPError as err:
            if err.code != _UNKNOWN:
                raise
            return None

    answer, failure = net.ask_why(ask, OBSERVED_URL)
    if failure is not None:
        raise _FailedError(failure)
    own = {r[0] for r in conn.execute("SELECT mpc_code FROM sites WHERE mpc_code IS NOT NULL")}
    return [o for o in observed(answer) if o.station not in own and o.station in places]


def _against(
    mine: Sequence[Seen], others: Sequence[Seen], asked_as: str, places: Mapping[str, Observatory]
) -> list[Compared | None]:
    """Each of the user's beside the others', all from the same orbit."""
    every = [*mine, *others]
    instants = sorted({s.at for s in every})
    with residuals.ASKING:
        url = residuals.address(asked_as, _CENTRE, instants, _WANTED)
        answer, failure = net.ask_why(_fetch, url)
    if failure is not None:
        raise _FailedError(failure)
    rows = residuals.table(answer, len(instants))
    if not rows:
        return [None] * len(mine)
    at = {t: [float(x) for x in r[3:6]] for t, r in zip(instants, rows, strict=True)}
    orbit = seen_from(
        np.array([at[s.at] for s in every]), [s.at for s in every],
        [places[s.station] for s in every],
    )  # fmt: skip
    off = [
        residuals.along_sky((s.ra_deg, s.dec_deg), (float(ra), float(dec)))
        for s, (ra, dec) in zip(every, orbit, strict=True)
    ]
    theirs = list(zip(others, off[len(mine) :], strict=True))
    return [compared(m, x, theirs) for m, x in zip(mine, off, strict=False)]
