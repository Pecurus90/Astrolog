"""How far the user's places are from the orbit of what they measured (ricerca-registro.md,
"Misure"): the place JPL Horizons gives for that station and instant, kept beside each measure."""

import logging
import math
import re
import sqlite3
import threading
import urllib.parse
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any

from .. import net
from ..clock import iso_z, parse_iso, to_jd
from ..db.transaction import transaction
from ..orbits.fetch import Outcome
from ..units import ARCSEC_PER_DEG, SECONDS_PER_HOUR
from . import checks
from .checks import Round
from .register import PLACE

log = logging.getLogger(__name__)

# Where an orbit puts an object at given instants, seen from an observatory.
URL = "https://ssd.jpl.nasa.gov/api/horizons.api"  # [C JPL, Horizons API 1.2]
# The agency's row among the checks.
AGENCY = "jpl"
# How many instants a request carries: they travel in the address.
AT_A_TIME = 200  # [T] four thousand characters, half of what servers commonly take
# How many requests a round makes, one after the other.
ROUND_MOST = 40  # [C JPL Fair Use: one at a time, only those necessary] a minute or two
# What is not found, or not new, is not asked again before.
AGAIN = timedelta(days=1)  # [C JPL Fair Use: no repetitive requests]
# With more to ask, the next hourly round goes on.
MORE = timedelta(0)
# After a refusal it is left alone.
BACK_OFF = timedelta(hours=6)  # [C JPL Fair Use: back off]
# How many answers in a row may not read before Horizons itself is taken as out of order.
UNREAD_MOST = 1  # [T] one may be an object's own
# A young orbit still moves: its places are read again so often, until so long after the measure.
YOUNG, SETTLED = timedelta(days=30), timedelta(days=90)  # [T] a month, one season
# "(3202)". Horizons is given these forms of a name, nothing else.
_NUMBER = re.compile(r"\((\d+)\)")
# "2026 XA91", "2040 P-L".
_PROVISIONAL = re.compile(r"\d{4} [A-Z]{2}\d*|\d{4} (?:P-L|T-[123])")
# "12P", "C/2024 S1", "73P-B".
_COMET = re.compile(r"(?:\d+[PDI]|[CPDXAI]/\d{4} [A-Z]{1,2}\d*)(?:-[A-Z]{1,2}\d*)?")
# Between what the answer says before and after its rows.
_ROWS = re.compile(r"\$\$SOE\n(.*?)\$\$EOE", re.DOTALL)

# The places of the user's stations with no orbit's place at that instant yet, or a young one to
# read again, whose object was not asked of from there lately.
_DUE = f"""
SELECT m.id, m.object_id, m.station, m.at_utc
FROM register_measures m
LEFT JOIN register_orbits p ON p.measure_id = m.id AND p.at_utc = m.at_utc
LEFT JOIN register_orbit_asks a ON a.object_id = m.object_id AND a.station = m.station
WHERE {PLACE} AND m.station IN (SELECT mpc_code FROM sites)
  AND (a.asked_at IS NULL OR a.asked_at <= :lately)
  AND (p.measure_id IS NULL OR (p.read_at <= :young
       AND julianday(p.read_at) - julianday(m.at_utc) < :settled))
ORDER BY m.at_utc DESC, m.id
"""  # noqa: S608 - constant text
# The official names of the objects.
_NAMES = "SELECT object_id, written FROM register_names WHERE official = 1 ORDER BY key"
# The orbit's place for a measure still there.
_PLACE = """
INSERT OR REPLACE INTO register_orbits
  (measure_id, at_utc, ra_deg, dec_deg, ra_rate, dec_rate, ra_unsure, dec_unsure, altitude_deg,
   read_at)
SELECT :id, :at, :ra, :dec, :ra_rate, :dec_rate, :ra_unsure, :dec_unsure, :altitude, :now
WHERE EXISTS (SELECT 1 FROM register_measures WHERE id = :id)
"""
# When an object was last asked of from a station.
_ASKED = """
INSERT OR REPLACE INTO register_orbit_asks (object_id, station, asked_at)
SELECT :object, :station, :now WHERE EXISTS (SELECT 1 FROM register_objects WHERE id = :object)
"""

_fetch = net.fetch
# One round at a time: the hourly one, and each page's own.
ASKING = threading.Lock()  # [C JPL Fair Use: no simultaneous requests]


@dataclass(frozen=True, slots=True)
class Place:
    """Where the orbit puts an object at an instant, how it moves and how sure that is."""

    ra_deg: float
    dec_deg: float
    ra_rate: float  # arcseconds an hour, along the sky
    dec_rate: float
    altitude_deg: float | None  # over the station's horizon, no refraction; None: it has none
    ra_unsure: float | None  # arcseconds, three sigma; None: not said
    dec_unsure: float | None


class _NoStationError(ValueError):
    """Horizons does not know the station."""


def official_names(conn: sqlite3.Connection) -> dict[int, list[str]]:
    """The names the Center gave each object; none, an empty list."""
    names: dict[int, list[str]] = defaultdict(list)
    for r in conn.execute(_NAMES):
        names[r["object_id"]].append(r["written"])
    return names


def official(names: Sequence[str]) -> str | None:
    """The one of an object's names the JPL knows it by: "433", "12P", "2026 XA91"; None: none."""
    for n in names:
        if m := _NUMBER.fullmatch(n):
            return m[1]
    comets = [n for n in names if _COMET.fullmatch(n)]
    if comets:
        return min(comets)  # "12P" before "P/1812 O1": figures come first
    return next((n for n in names if _PROVISIONAL.fullmatch(n)), None)


def asked_as(names: Sequence[str]) -> str | None:
    """How Horizons is asked for an object; None: by no name."""
    name = official(names)
    if name is None:
        return None
    if name.isdigit():
        return f"{name};"  # "DES=433;" would be the comet 433P
    if _COMET.fullmatch(name):
        return f"DES={name};CAP;" + ("" if "-" in name else "NOFRAG;")
    return f"DES={name};"


def address(
    name: str, station: str, instants: Sequence[datetime], quantities: str = "1,3,4,36"
) -> str:
    """The question for some instants."""
    asked = {
        "COMMAND": name, "CENTER": f"{station}@399", "EPHEM_TYPE": "OBSERVER",
        "TLIST": " ".join(f"{to_jd(t):.8f}" for t in instants), "TLIST_TYPE": "JD",
        "TIME_TYPE": "UT", "QUANTITIES": quantities, "ANG_FORMAT": "DEG", "EXTRA_PREC": "YES",
        "CSV_FORMAT": "YES", "OBJ_DATA": "NO",
    }  # fmt: skip
    quoted = {k: f"'{v}'" for k, v in asked.items()}
    return f"{URL}?{urllib.parse.urlencode({'format': 'json'} | quoted)}"


def _number(field: str) -> float | None:
    """A field of a row; None: 'n.a.'."""
    try:
        return float(field)
    except ValueError:
        return None


def table(answer: object, count: int) -> list[list[str]]:
    """The rows of an answer, in time order; none: it does not know the object, or finds more than
    one. ValueError: not its answer, or not of so many instants."""
    text = answer.get("result") if isinstance(answer, Mapping) else None
    if not isinstance(text, str):
        raise ValueError
    if "No site matches" in text:
        raise _NoStationError
    rows = _ROWS.search(text)
    if rows is None:
        if "Matching small-bodies" in text:
            return []
        raise ValueError
    out = [line.split(",") for line in rows[1].splitlines()]
    if len(out) != count:
        raise ValueError
    return out


def read(answer: object, count: int) -> list[Place]:
    """The places of an answer; see `table`."""
    out = []
    for row in table(answer, count):
        _, _, _, ra, dec, ra_rate, dec_rate, _, up, ra_unsure, dec_unsure, *_ = row
        out.append(
            Place(
                float(ra), float(dec), float(ra_rate), float(dec_rate), _number(up),
                _number(ra_unsure), _number(dec_unsure),
            )
        )  # fmt: skip
    return out


def _due(
    conn: sqlite3.Connection, now: datetime
) -> dict[tuple[int, str], dict[datetime, list[int]]]:
    """What to ask: by object and station, the measures of each instant; the newest first."""
    asked = {
        "lately": iso_z(now - AGAIN), "young": iso_z(now - YOUNG), "settled": SETTLED.days,
    }  # fmt: skip
    out: dict[tuple[int, str], dict[datetime, list[int]]] = defaultdict(lambda: defaultdict(list))
    for r in conn.execute(_DUE, asked):
        at = parse_iso(r["at_utc"])
        assert at is not None  # the register writes it
        out[r["object_id"], r["station"]][at].append(r["id"])
    return out


def _keep(
    conn: sqlite3.Connection, ids: Mapping[datetime, Sequence[int]], places: Sequence[Place],
    now: datetime,
) -> None:  # fmt: skip
    """Writes the orbit's places of the measures of some instants, in time order."""
    rows = [
        {
            "id": i, "at": iso_z(at), "ra": p.ra_deg, "dec": p.dec_deg, "ra_rate": p.ra_rate,
            "dec_rate": p.dec_rate, "ra_unsure": p.ra_unsure, "dec_unsure": p.dec_unsure,
            "altitude": p.altitude_deg, "now": iso_z(now),
        }
        for (at, its), p in zip(sorted(ids.items()), places, strict=True)
        for i in its
    ]  # fmt: skip
    conn.executemany(_PLACE, rows)


def _requests(
    name: str, station: str, instants: Mapping[datetime, list[int]]
) -> list[tuple[str, dict[datetime, list[int]]]]:
    """The questions for an object from a station, each with the measures it is for."""
    times = sorted(instants)
    parts = [times[i : i + AT_A_TIME] for i in range(0, len(times), AT_A_TIME)]
    return [(address(name, station, p), {t: instants[t] for t in p}) for p in parts]


def _ask(url: str, count: int) -> tuple[list[Place], str | None]:
    """The places, and why there are none: a failure, or None when the object is not known."""
    answer, failure = net.ask_why(_fetch, url)
    if failure is not None:
        return [], str(failure)
    try:
        return read(answer, count), None
    except _NoStationError:
        raise
    except ValueError:
        log.warning("ricerca: la risposta di Horizons non si legge")
        return [], str(Outcome.BAD_ANSWER)


@dataclass(slots=True)
class _Round:
    """A round as it goes."""

    now: datetime
    left: int  # requests
    changed: int = 0
    status: str = str(Outcome.OK)
    more: bool = False  # something is left for the next one
    unknown: set[str] = field(default_factory=set)  # stations
    unread: int = 0  # answers in a row


def check(conn: sqlite3.Connection, now: datetime) -> str | None:
    """One round, a request at a time: 'ok', or why it stopped; what it learned before stays. None:
    another is going on."""
    if not ASKING.acquire(blocking=False):
        return None
    try:
        return _check(conn, now)
    finally:
        ASKING.release()


def _check(conn: sqlite3.Connection, now: datetime) -> str:
    """`check`, alone."""
    names = official_names(conn)
    going = _Round(now, ROUND_MOST)
    for (object_id, station), instants in _due(conn, now).items():
        name = asked_as(names[object_id])
        if name is None or station in going.unknown:
            continue
        if going.left == 0:
            going.more = True
        else:
            _object(conn, going, (object_id, station), _requests(name, station, instants))
        if going.more or going.status != Outcome.OK:
            break
    failed = going.status != Outcome.OK
    again = BACK_OFF if failed else MORE if going.more else AGAIN
    with transaction(conn):
        checks.record(conn, AGENCY, now, Round(going.status, going.changed, again))
    return going.status


def _object(
    conn: sqlite3.Connection, going: _Round, target: tuple[int, str],
    requests: Sequence[tuple[str, dict[datetime, list[int]]]],
) -> None:  # fmt: skip
    """The requests for an object from a station, as many as the round has left."""
    turn = requests[: going.left]
    failure = None
    for url, ids in turn:
        going.left -= 1
        try:
            places, failure = _ask(url, len(ids))
        except _NoStationError:
            going.unknown.add(target[1])
            break
        if not places:
            break
        with transaction(conn):
            _keep(conn, ids, places, going.now)
        going.changed += sum(map(len, ids.values()))
    else:  # all answered: only then what did not fit is worth going on with
        going.more = len(turn) < len(requests)
    # one that does not read may be that object's alone: the others are asked all the same
    going.unread = going.unread + 1 if failure == Outcome.BAD_ANSWER else 0
    if failure is not None and (going.unread == 0 or going.unread > UNREAD_MOST):
        going.status = failure
    if not going.more and going.status in (Outcome.OK, Outcome.BAD_ANSWER):
        asked = {"object": target[0], "station": target[1], "now": iso_z(going.now)}
        with transaction(conn):
            conn.execute(_ASKED, asked)


def step(conn: sqlite3.Connection, now: datetime) -> str | None:
    """The round when it is due and a station is the user's; None: not now."""
    return check(conn, now) if checks.due(conn, AGENCY, now) else None


def ask_now(conn: sqlite3.Connection, now: datetime) -> str | None:
    """The round before its time, for who asks; not while Horizons is left alone after a refusal."""
    if checks.state(conn, AGENCY)["status"] not in (None, Outcome.OK):
        return step(conn, now)
    return check(conn, now)


@dataclass(frozen=True, slots=True)
class Residual:
    """A measured place less the orbit's, in arcseconds along the sky."""

    ra: float
    dec: float
    speed: float  # of the object, arcseconds a second
    along: float  # the part ahead along its motion
    unsure: float  # how sure the orbit is there, three sigma; not said: zero
    others: int = 0  # how many of the other observatories' measures it is from; none: the orbit's

    @property
    def size(self) -> float:
        """How far."""
        return math.hypot(self.ra, self.dec)


def of(measured: tuple[float, float], place: Mapping[str, Any] | sqlite3.Row) -> Residual:
    """The residual of a measured place from the orbit's row."""
    ra, dec = along_sky(measured, (place["ra_deg"], place["dec_deg"]))
    unsure = math.hypot(place["ra_unsure"] or 0, place["dec_unsure"] or 0)
    return _moving(ra, dec, place, unsure)


def along_sky(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    """A place less another near it, arcseconds along the sky."""
    turn = (a[0] - b[0] + 180) % 360 - 180  # 359.99 and 0 are near
    return turn * ARCSEC_PER_DEG * math.cos(math.radians(b[1])), (a[1] - b[1]) * ARCSEC_PER_DEG


def _moving(
    ra: float, dec: float, place: Mapping[str, Any] | sqlite3.Row, unsure: float
) -> Residual:
    """A residual with the motion the orbit gives there."""
    rate = math.hypot(place["ra_rate"], place["dec_rate"])
    along = (ra * place["ra_rate"] + dec * place["dec_rate"]) / rate if rate else 0.0
    return Residual(ra, dec, rate / SECONDS_PER_HOUR, along, unsure)


def judged(orbit: Residual, row: Mapping[str, Any] | sqlite3.Row) -> Residual:
    """What tells how good a measure is: how far it is from the other observatories', that are off
    as much as the orbit is; from the orbit where nobody else measured."""
    if row["their_ra"] is None:
        return orbit
    far = _moving(row["their_ra"], row["their_dec"], row, 0.0)
    return replace(far, others=row["their_measures"])


# An orbit less sure than this says nothing of a measure.
UNSURE = 1.0  # [T] arcseconds, three sigma: as much as the widest ring of the drawing
# How many measures an average wants.
FEWEST = 3  # [T] two give no spread
# A clock is not judged when its error could be this much or more.
CLOCK_UNSURE_S = 1.0  # [T] seconds: what a clock set by hand is off
# From how late a clock is told to be off, when it is so beyond two sigmas.
CLOCK_OFF_S = 0.5  # [T] seconds: half of the above
# How many times its own error a clock must be late.
CLOCK_SIGMAS = 2  # [C 95 in a hundred, of a normal scatter]


class Grade(StrEnum):
    """How good some places are."""

    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"


# Up to how much their root mean square is good, and fair: the two rings of the target.
GOOD_TO, FAIR_TO = 0.5, 1.0  # [T] arcseconds


@dataclass(frozen=True, slots=True)
class ResidualsSummary:
    """What some residuals say together."""

    count: int
    others: int  # of these, those told by the other observatories; the rest by the orbit
    rms: float  # of the distances
    ra: float  # the averages
    dec: float
    clock_s: float | None  # how late the times written are; None: too slow to tell
    clock_unsure_s: float | None
    clock_off: bool  # surely, and by enough to matter
    grade: Grade


def rms(some: Sequence[Residual]) -> float:
    """The root mean square of some residuals."""
    return math.sqrt(sum(x.size**2 for x in some) / len(some))


def summary(residuals: Sequence[Residual]) -> ResidualsSummary | None:
    """The averages of those whose orbit is sure; None: too few."""
    good = [r for r in residuals if r.unsure <= UNSURE]
    n = len(good)
    if n < FEWEST:
        return None
    spread = rms(good)
    late, unsure = _clock(good)
    return ResidualsSummary(
        n, sum(r.others > 0 for r in good), spread, sum(r.ra for r in good) / n,
        sum(r.dec for r in good) / n, late, unsure, _is_off(late, unsure),
        Grade.GOOD if spread <= GOOD_TO else Grade.FAIR if spread <= FAIR_TO else Grade.POOR,
    )  # fmt: skip


def _is_off(late: float | None, unsure: float | None) -> bool:
    """Whether a clock is surely late, or early, by enough to matter."""
    if late is None or unsure is None:
        return False
    return abs(late) >= CLOCK_OFF_S and abs(late) > CLOCK_SIGMAS * unsure


def _clock(good: Sequence[Residual]) -> tuple[float | None, float | None]:
    """How many seconds after the time written the places are, and one sigma: least squares of the
    residual along the motion on the speed, so the slow ones weigh nothing."""
    weight = sum(r.speed**2 for r in good)
    if weight == 0:
        return None, None
    late = sum(r.along * r.speed for r in good) / weight
    left = sum((r.along - late * r.speed) ** 2 for r in good) / (len(good) - 1)
    unsure = math.sqrt(left / weight)
    return (late, unsure) if unsure < CLOCK_UNSURE_S else (None, None)
