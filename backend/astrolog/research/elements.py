"""The orbits of the asteroids and comets of the register (ricerca-registro.md, "L'orbita"): the
elements the JPL's Small-Body Database gives, and the Solar system around each on a day."""

import logging
import math
import sqlite3
import urllib.parse
from collections.abc import Mapping
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any

from .. import net
from ..clock import instant, iso_z, parse_iso
from ..db.transaction import transaction
from ..ephemeris import bodies, from_above, kepler
from ..ephemeris.from_above import FromAbove
from ..ephemeris.mpc import Kind, Orbit
from ..orbits.fetch import Outcome
from . import checks, residuals
from .checks import Round

log = logging.getLogger(__name__)

AGENCY = "sbdb"  # its row in `register_checks`
# Who is asked.
URL = "https://ssd-api.jpl.nasa.gov/sbdb.api"  # [C JPL SBDB API 1.3]
# How often an orbit is read again, and one the JPL does not know is asked again.
KNOWN, UNKNOWN = timedelta(days=7), timedelta(days=1)  # [T] the JPL makes one again with new data
MORE = timedelta(hours=1)  # [T] the round of the app
# The albedos an asteroid never measured is thought to have, the lightest first.
ALBEDOS = (0.25, 0.05)  # [C JPL CNEOS, Asteroid Size Estimator]
# How wide a white asteroid of magnitude zero would be.
_SIZE_KM = 1329  # [C Harris & Harris 1997: D = 1329 / sqrt(p) 10^(-H/5), km]
# How it says it does not know a name.
_NOT_FOUND = "specified object was not found"  # [C SBDB API]
# A round is asking the JPL already: one question at a time.
BUSY = "busy"
_fetch = net.fetch

# Writes that an answer did not read: what was known stays.
_GARBLED = """
INSERT INTO register_elements (object_id, asked_at)
SELECT :object, :now WHERE EXISTS (SELECT 1 FROM register_objects WHERE id = :object)
ON CONFLICT (object_id) DO UPDATE SET asked_at = excluded.asked_at
"""
# The asteroids and comets, the last measured first, and when the JPL was asked of each.
_MOVING = """
SELECT o.id, e.asked_at, e.read_at FROM register_objects o
LEFT JOIN register_elements e ON e.object_id = o.id
WHERE o.kind <> 'star'
ORDER BY (SELECT MAX(at_utc) FROM register_measures WHERE object_id = o.id) DESC, o.id
"""
# The orbit kept of an object.
_STORED = "SELECT * FROM register_elements WHERE object_id = ?"


@dataclass(frozen=True, slots=True)
class Elements:
    """An orbit as the JPL gives it, and what it knows of the body: ecliptic J2000, TDB."""

    orbit_class: str
    hazardous: bool
    epoch_jd: float
    q_au: float
    e: float
    incl_deg: float
    node_deg: float
    perihelion_arg_deg: float
    perihelion_jd: float
    moid_au: float | None
    h: float | None
    diameter_km: float | None


class OrbitState(StrEnum):
    """Whether an object has its orbit."""

    READ = "read"
    UNREAD = "unread"  # not asked yet, or an answer that did not read
    UNKNOWN = "unknown"  # the JPL does not have it
    UNNAMED = "unnamed"  # no name but the observer's: there is nothing to ask


@dataclass(frozen=True, slots=True)
class OrbitSaid:
    """An orbit, and the Solar system around it on a day."""

    read_at: str
    at: str | None  # the instant shown; None: a day the planets do not reach
    view: FromAbove | None
    orbit_class: str  # the JPL's code: "APO", "MBA", "JFc"
    hazardous: bool
    perihelion_au: float
    perihelion_at: str | None  # the next from the instant asked; of an open orbit, its own
    period_y: float | None  # None: it does not come back
    incl_deg: float
    e: float
    moid_au: float | None
    h: float | None
    diameter_km: float | None  # measured
    likely_from_km: float | None  # from its brightness, when nobody measured it
    likely_to_km: float | None


@dataclass(frozen=True, slots=True)
class ObjectOrbit:
    """Whether an object has its orbit, and which."""

    state: OrbitState
    orbit: OrbitSaid | None


# Columns after `object_id`, `asked_at` and `read_at`; `class` is a word of Python's.
_COLUMNS = {f.name: "class" if f.name == "orbit_class" else f.name for f in fields(Elements)}
# Writes what it said of an object still there.
_KEEP = f"""
INSERT OR REPLACE INTO register_elements
  (object_id, asked_at, known, read_at, {", ".join(_COLUMNS.values())})
SELECT :object, :now, :known, :read, {", ".join(f":{c}" for c in _COLUMNS)}
WHERE EXISTS (SELECT 1 FROM register_objects WHERE id = :object)
"""  # noqa: S608 - constant columns


def _number(value: object) -> float | None:
    """A number the JPL writes as text; None: it has none."""
    return None if value is None else float(str(value))


def read(answer: object) -> Elements | None:
    """An answer's orbit; None: the JPL does not know the object. ValueError: not its answer."""
    if not isinstance(answer, Mapping):
        raise ValueError
    if answer.get("message") == _NOT_FOUND:
        return None
    try:
        orbit, body = answer["orbit"], answer["object"]
        at = {x["name"]: x["value"] for x in orbit["elements"]}
        known = {x["name"]: x["value"] for x in answer.get("phys_par", [])}
        return Elements(
            str(body["orbit_class"]["code"]), body["pha"] is True, float(orbit["epoch"]),
            float(at["q"]), float(at["e"]), float(at["i"]), float(at["om"]), float(at["w"]),
            float(at["tp"]), _number(orbit["moid"]), _number(known.get("H")),
            _number(known.get("diameter")),
        )  # fmt: skip
    except (KeyError, TypeError) as err:
        raise ValueError from err


def _ask(conn: sqlite3.Connection, object_id: int, name: str, now: datetime) -> str:
    """One object asked and written: 'ok', or why not with what was there left as it was."""
    query = urllib.parse.urlencode({"des": name, "phys-par": 1, "full-prec": 1})
    answer, failure = net.ask_why(_fetch, f"{URL}?{query}")
    if failure is not None:
        return str(failure)
    try:
        found = read(answer)
    except ValueError:
        log.warning("ricerca: la risposta del JPL SBDB non si legge")
        # it leaves its turn to the others: asked again the day after, not in every round
        with transaction(conn):
            conn.execute(_GARBLED, {"object": object_id, "now": iso_z(now)})
        return Outcome.BAD_ANSWER
    row = asdict(found) if found else dict.fromkeys(_COLUMNS)
    said = {
        "object": object_id, "now": iso_z(now), "known": found is not None,
        "read": iso_z(now) if found else None,
    }  # fmt: skip
    with transaction(conn):
        conn.execute(_KEEP, row | said)
    return Outcome.OK


def _due(conn: sqlite3.Connection, now: datetime) -> list[tuple[int, str]]:
    """The objects to ask, each by its name: those never asked first."""
    names = residuals.official_names(conn)
    never, again = [], []
    for r in conn.execute(_MOVING):
        name = residuals.official(names[r["id"]])
        asked = parse_iso(r["asked_at"])
        if name is None:
            continue
        if asked is None:
            never.append((r["id"], name))
        elif now - asked >= (KNOWN if r["read_at"] == r["asked_at"] else UNKNOWN):
            again.append((asked, r["id"], name))
    return never + [(i, name) for _, i, name in sorted(again)]


def step(conn: sqlite3.Connection, now: datetime) -> str | None:
    """A round when it is due, an object at a time; None: nothing to ask, or another is going."""
    if not checks.due(conn, AGENCY, now, anybody=True):
        return None
    wanted = _due(conn, now)[: residuals.ROUND_MOST]
    if not wanted or not residuals.ASKING.acquire(blocking=False):
        return None
    status, unread = str(Outcome.OK), 0
    try:
        for object_id, name in wanted:
            said = _ask(conn, object_id, name, now)
            # one that does not read may be that object's alone: the others are asked all the same
            unread = unread + 1 if said == Outcome.BAD_ANSWER else 0
            if said not in (Outcome.OK, Outcome.BAD_ANSWER) or unread > residuals.UNREAD_MOST:
                status = said
                break
    finally:
        residuals.ASKING.release()
    with transaction(conn):
        again = MORE if status == Outcome.OK else residuals.BACK_OFF
        checks.record(conn, AGENCY, now, Round(status, 0, again))
    return status


def ask_now(conn: sqlite3.Connection, object_id: int, now: datetime) -> str:
    """The orbit of an object never asked, asked at once: 'ok', or why not. After a refusal the JPL
    is left alone here too."""
    name = residuals.official(residuals.official_names(conn)[object_id])
    row = conn.execute(_STORED, (object_id,)).fetchone()
    if name is None or (row is not None and row["known"] is not None):
        return Outcome.OK
    if row is not None:
        return Outcome.BAD_ANSWER  # asked lately: its day after will come
    last = checks.state(conn, AGENCY)
    if last["status"] not in (None, Outcome.OK) and last["next_at"] > iso_z(now):
        return last["status"]
    if not residuals.ASKING.acquire(blocking=False):
        return BUSY
    try:
        said = _ask(conn, object_id, name, now)
    finally:
        residuals.ASKING.release()
    if said not in (Outcome.OK, Outcome.BAD_ANSWER):
        with transaction(conn):
            checks.record(conn, AGENCY, now, Round(said, 0, residuals.BACK_OFF))
    return said


def _elements(row: sqlite3.Row) -> Elements:
    """The orbit kept."""
    said: dict[str, Any] = {name: row[column] for name, column in _COLUMNS.items()}
    said["hazardous"] = bool(said["hazardous"])
    return Elements(**said)


def likely_km(h: float) -> tuple[float, float]:
    """How large an asteroid may be for its brightness, the least and the most."""
    least, most = (_SIZE_KM / math.sqrt(p) * 10 ** (-h / 5) for p in ALBEDOS)
    return least, most


def _period_d(el: Elements) -> float | None:
    """The days of a turn around the Sun; None: an open orbit."""
    if el.e >= 1:
        return None
    return kepler.period_d(el.q_au / (1 - el.e))


def _perihelion_jd(el: Elements, at_jd: float) -> float:
    """The next passage from an instant; of an open orbit, its only one."""
    period = _period_d(el)
    if period is None:
        return el.perihelion_jd
    return el.perihelion_jd + period * math.ceil((at_jd - el.perihelion_jd) / period)


def _date(jd: float) -> str | None:
    """A Julian day as an instant; None: out of the calendar."""
    try:
        return iso_z(instant(jd))
    except (OverflowError, ValueError):
        return None


def of(conn: sqlite3.Connection, object_id: int, at: datetime) -> ObjectOrbit:
    """The orbit of an object of the register, and where it is at an instant."""
    row = conn.execute(_STORED, (object_id,)).fetchone()
    if row is None or not row["known"]:
        if residuals.official(residuals.official_names(conn)[object_id]) is None:
            return ObjectOrbit(OrbitState.UNNAMED, None)
        return ObjectOrbit(
            OrbitState.UNREAD if row is None or row["known"] is None else OrbitState.UNKNOWN, None
        )
    el = _elements(row)
    reached = bodies.covers(at)
    at_jd = float(bodies.as_times([at]).tt[0])  # pyright: ignore[reportAttributeAccessIssue]
    orbit = Orbit(
        "body", "", Kind.ASTEROID, el.q_au, el.e, el.perihelion_arg_deg, el.node_deg, el.incl_deg,
        el.perihelion_jd, el.epoch_jd, perturbed=True, h=None, slope=None,
    )  # fmt: skip
    # [C Kepler's third law: years squared are au cubed]
    years = (el.q_au / (1 - el.e)) ** 1.5 if el.e < 1 else None
    likely = likely_km(el.h) if el.h is not None and el.diameter_km is None else (None, None)
    said = OrbitSaid(
        row["read_at"], iso_z(at) if reached else None,
        from_above.seen(orbit, at_jd) if reached else None,
        el.orbit_class, el.hazardous, el.q_au, _date(_perihelion_jd(el, at_jd)),
        years, el.incl_deg, el.e, el.moid_au, el.h, el.diameter_km, *likely,
    )  # fmt: skip
    return ObjectOrbit(OrbitState.READ, said)
