"""The register read by object (ricerca-registro.md, "Oggetti"): what the user measured, of whom and
when, and the words the user writes on it. The words outlive the files: they are kept by name."""

import sqlite3
from collections import Counter, defaultdict
from collections.abc import Container, Iterable, Mapping, Sequence
from dataclasses import astuple, dataclass
from datetime import datetime
from typing import Any

from ..clock import night_date
from ..site_of import home_timezone
from . import register
from .published import State
from .register import AT_STATION

# How many measures are read at most, the newest.
MEASURES_MOST = 5000  # [T] a point a pixel, on a screen of five thousand
# A curve is never drawn on fewer magnitudes than these.
SCALE_LEAST = 0.2  # [T] ten times a good error, or the noise would look like a change

# Every measure as its newest file says, by its instant. [C SQLite: with MAX, the row it is from]
_SEEN = f"""
SELECT m.id, m.object_id, m.what, m.station, m.at_utc, m.heliocentric, m.state, m.published_in,
       m.said, s.own, s.ra_deg, s.dec_deg, s.mag, s.mag_err, s.fainter, s.band,
       MAX(s.file_id) AS file_id
FROM register_measures m JOIN register_sources s ON s.measure_id = m.id
WHERE {AT_STATION} AND (:object IS NULL OR m.object_id = :object)
GROUP BY m.id ORDER BY m.at_utc, m.id
"""  # noqa: S608 - constant text
# The stations measured from, and the site with that code.
_STATIONS = """
SELECT m.station AS code, (SELECT name FROM sites WHERE mpc_code = m.station ORDER BY id) AS site,
       COUNT(*) AS measures
FROM register_measures m GROUP BY m.station ORDER BY measures DESC, code
"""
# Where each station of the user's is.
_ZONES = "SELECT mpc_code, timezone FROM sites ORDER BY id DESC"
# The names of the objects, the official first.
_NAMES = """
SELECT object_id, key, written, official FROM register_names
WHERE :object IS NULL OR object_id = :object ORDER BY official DESC, key
"""
# The names an observer gave, each with where and when: another night it is somebody else's.
_OWN = """
SELECT DISTINCT m.object_id, s.own || ' ' || m.station || ' ' || s.at_utc AS key
FROM register_sources s JOIN register_measures m ON m.id = s.measure_id
WHERE s.own IS NOT NULL AND (:object IS NULL OR m.object_id = :object)
ORDER BY s.at_utc, 2
"""
# The words the user wrote.
_WORDS = "SELECT key, note, names, watched, priority, archived, uncounted FROM register_notes"
# The same, written.
_WRITE = (
    "INSERT INTO register_notes (key, note, names, watched, priority, archived, uncounted)"
    " VALUES (?, ?, ?, ?, ?, ?, ?)"
)


@dataclass(frozen=True, slots=True)
class Words:
    """What the user wrote on an object."""

    note: str = ""
    names: str = ""
    watched: bool = False  # to be observed
    priority: bool = False  # before the others of those
    archived: bool = False  # out of the list
    uncounted: bool = False  # out of the counts


def state_of(states: Container[str]) -> State:
    """The state of some measures together: waiting if one is, else confirmed if one is."""
    return next(s for s in (State.PROVISIONAL, State.CONFIRMED, State.REJECTED) if s in states)


@dataclass(frozen=True, slots=True)
class Seen:
    """An object with what its measures add up to."""

    id: int
    kind: str
    name: str
    names: Sequence[str]  # the others it goes by, the official first
    words: Words
    measures: int
    states: Mapping[str, int]
    nights: int
    first_night: str | None  # None: out of the calendar
    last_night: str | None
    mag_min: float | None  # in the band of the last one
    mag_max: float | None
    band: str | None

    @property
    def state(self) -> State:
        """What is left to know of it."""
        return state_of(self.states)


@dataclass(frozen=True, slots=True)
class CurvePoint:
    """A magnitude on its curve."""

    id: int
    at_utc: str
    night: str | None
    mag: float
    fainter: bool  # not seen: fainter than `mag`
    x: float  # from 0, the first, to 1, the last; alone: in the middle
    y: float  # from 0, the brightest, to 1, the faintest


@dataclass(frozen=True, slots=True)
class LightCurve:
    """The magnitudes of an object in a band."""

    band: str | None
    brightest: float
    faintest: float
    top: float  # the magnitudes at the drawing's edges
    bottom: float
    points: Sequence[CurvePoint]


def _keys(conn: sqlite3.Connection, object_id: int | None = None) -> dict[int, list[str]]:
    """The names the user's words of each object may be under, the one to write them by first."""
    out: dict[int, list[str]] = defaultdict(list)
    asked = {"object": object_id}
    for r in conn.execute(_NAMES, asked):
        if r["official"]:
            out[r["object_id"]].append(r["key"])
    for r in conn.execute(_OWN, asked):
        out[r["object_id"]].append(r["key"])
    return out


# What the user marks an object as.
MARKS = ("watched", "priority", "archived", "uncounted")


def _all_words(conn: sqlite3.Connection) -> dict[str, Words]:
    """Everything the user wrote, by the name it is kept under."""
    return {
        r["key"]: Words(r["note"], r["names"], **{mark: bool(r[mark]) for mark in MARKS})
        for r in conn.execute(_WORDS)
    }


def _words(keys: Iterable[str], written: Mapping[str, Words]) -> Words:
    """The user's words under any of those names: two objects made one keep both."""
    found = [written[k] for k in keys if k in written]
    return Words(
        "\n".join(w.note for w in found if w.note), ", ".join(w.names for w in found if w.names),
        **{mark: any(getattr(w, mark) for w in found) for mark in MARKS},
    )  # fmt: skip


def zones(conn: sqlite3.Connection) -> tuple[dict[str, str | None], str | None]:
    """The time zone of each station of the user's, and home's for the others."""
    return {r["mpc_code"]: r["timezone"] for r in conn.execute(_ZONES)}, home_timezone(conn)


def night(
    r: sqlite3.Row | Mapping[str, Any], where: Mapping[str, str | None], home: str | None
) -> str | None:
    """The night of a measure, noon to noon at its station; None: out of the calendar."""
    return night_date(r["at_utc"], where.get(r["station"], home))


def _nights(
    rows: Iterable[sqlite3.Row], where: Mapping[str, str | None], home: str | None
) -> list[str]:
    """The nights of some measures, in order."""
    said = {night(r, where, home) for r in rows}
    return sorted(n for n in said if n is not None)


def _magnitudes(rows: Sequence[sqlite3.Row]) -> tuple[float | None, float | None, str | None]:
    """The brightest and the faintest in the band of the last measure that saw it, and the band."""
    seen = [r for r in rows if r["mag"] is not None and not r["fainter"]]
    if not seen:
        return None, None, None
    band = seen[-1]["band"]
    its = [r["mag"] for r in seen if r["band"] == band]
    return min(its), max(its), band


def listed(
    conn: sqlite3.Connection, station: str | None = None, object_id: int | None = None
) -> list[Seen]:
    """The objects measured from a station, or from all, the last measured first."""
    rows: dict[int, list[sqlite3.Row]] = defaultdict(list)
    for r in conn.execute(_SEEN, {"station": station, "object": object_id}):
        rows[r["object_id"]].append(r)
    names: dict[int, list[str]] = defaultdict(list)
    for r in conn.execute(_NAMES, {"object": object_id}):
        names[r["object_id"]].append(r["written"])
    keys = _keys(conn, object_id)
    written = _all_words(conn)
    where, home = zones(conn)
    out = []
    for o in conn.execute("SELECT id, kind, name FROM register_objects"):
        its = rows.get(o["id"])
        if not its:
            continue
        nights = _nights(its, where, home)
        out.append(
            Seen(
                o["id"], o["kind"], o["name"], [n for n in names[o["id"]] if n != o["name"]],
                _words(keys[o["id"]], written), len(its), Counter(r["state"] for r in its),
                len(nights), next(iter(nights), None), next(reversed(nights), None),
                *_magnitudes(its),
            )
        )  # fmt: skip
    return sorted(out, key=lambda o: (rows[o.id][-1]["at_utc"], o.id), reverse=True)


def one(conn: sqlite3.Connection, object_id: int) -> Seen | None:
    """An object from every station; None: not there."""
    return next(iter(listed(conn, object_id=object_id)), None)


def measures(conn: sqlite3.Connection, object_id: int, every: bool = False) -> list[dict[str, Any]]:
    """Its measures by their instant with their night, the newest `MEASURES_MOST`, or all."""
    rows = conn.execute(_SEEN, {"station": None, "object": object_id}).fetchall()
    where = zones(conn)
    return [dict(r) | {"night": night(r, *where)} for r in rows[0 if every else -MEASURES_MOST :]]


def curves(rows: Iterable[Mapping[str, Any]]) -> list[LightCurve]:
    """The magnitudes of some measures in order, a curve a band: where each point falls, from 0 to
    1, the first on the left and the brightest on top."""
    bands: dict[str | None, list[Mapping[str, Any]]] = defaultdict(list)
    for r in rows:
        if r["mag"] is not None:
            bands[r["band"]].append(r)
    return [_curve(band, its) for band, its in bands.items()]


def _curve(band: str | None, rows: Sequence[Mapping[str, Any]]) -> LightCurve:
    """The curve of a band."""
    mags = [r["mag"] for r in rows]
    when = [datetime.fromisoformat(r["at_utc"]) for r in rows]
    brightest, faintest = min(mags), max(mags)
    half = max(faintest - brightest, SCALE_LEAST) / 2
    top = (brightest + faintest) / 2 - half
    long = (when[-1] - when[0]).total_seconds()
    points = [
        CurvePoint(
            r["id"], r["at_utc"], r["night"], r["mag"], bool(r["fainter"]),
            (at - when[0]).total_seconds() / long if long else 0.5,
            (r["mag"] - top) / (2 * half),
        )
        for r, at in zip(rows, when, strict=True)
    ]  # fmt: skip
    return LightCurve(band, brightest, faintest, top, top + 2 * half, points)


def stations(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Where the measures are from, the most used first."""
    return conn.execute(_STATIONS).fetchall()


def write(conn: sqlite3.Connection, object_id: int, words: Words) -> bool:
    """The user's words on an object in place of those it had; False: not there. Caller's
    transaction."""
    keys = _keys(conn, object_id)[object_id]
    if not keys:
        return False
    conn.executemany("DELETE FROM register_notes WHERE key = ?", [(k,) for k in keys])
    if words != Words():
        conn.execute(_WRITE, (keys[0], *astuple(words)))
    return True


def _written(conn: sqlite3.Connection) -> dict[int, tuple[list[str], Words]]:
    """The objects the user wrote on: under which names, and what."""
    written = _all_words(conn)
    found = {i: [k for k in keys if k in written] for i, keys in _keys(conn).items()}
    return {i: (keys, _words(keys, written)) for i, keys in found.items() if keys}


def take_out(conn: sqlite3.Connection, file_id: int) -> bool:
    """Forgets a file, as the register does; the words on an object still there stay on it, even
    without the measure they were kept by. False: no such file. Caller's transaction."""
    before = _written(conn)
    if not register.take_out(conn, file_id):
        return False
    after = _written(conn)
    here = {r[0] for r in conn.execute("SELECT id FROM register_objects")}
    for object_id, (keys, words) in before.items():
        if object_id in here and after.get(object_id, (keys, None))[1] != words:
            conn.executemany("DELETE FROM register_notes WHERE key = ?", [(k,) for k in keys])
            write(conn, object_id, words)
    return True


def join(conn: sqlite3.Connection, object_id: int, other_id: int) -> int | None:
    """Two objects the user says are one; whose the measures are now, None: one is not there.
    ValueError: a star and something that moves. Caller's transaction."""
    its, other = one(conn, object_id), one(conn, other_id)
    if its is None or other is None or object_id == other_id:
        return None
    if (its.kind == register.Kind.STAR) != (other.kind == register.Kind.STAR):
        raise ValueError
    return register.join(conn, object_id, other_id)
