"""The register of the user's measures (ricerca.md, "Il registro"): files imported into it and taken
out. The same measure in two files is one, says what the newest says, and stays while one does."""

import re
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum

from ..clock import iso_z, now_iso
from . import reports
from .reports import Format, Measure


class Kind(StrEnum):
    """What an object of the register is, as far as its files say."""

    ASTEROID = "asteroid"
    COMET = "comet"
    STAR = "star"  # whatever the AAVSO follows


# Two files write one instant this far apart at most: the 80 columns round the day.
SAME = timedelta(seconds=0.5)  # [C MPC OpticalObs: 0.00001 days, half of it either way]
# And one place: the seconds of a right ascension are cut to a hundredth.
SAME_DEG = 1 / 3600  # [C MPC OpticalObs: 0.01 s of time is 0.15 arcsec; an arcsecond holds it]
# An observer's own name is the same object in one file, or in another one of the same night.
A_NIGHT = timedelta(hours=12)  # [C MPC OpticalObs: one name an object in the same message]
# How many measures of one instant are looked at to find the same one.
_LOOKED = 200  # [T] frames of a second under a day's third decimal, 86 s, are fewer
# "2P", "73P-B", "C/2024 S1": how a comet is named. [C MPC PackedDes]
_COMET = re.compile(r"\d+[PDI]\b|[CPDXAI]/")

# Whose an official name is.
_OF_NAME = "SELECT object_id FROM register_names WHERE key = ? AND official = 1"
# Who that station called so nearest in time: in this file, or in the same night.
_OF_OWN = (
    "SELECT m.object_id FROM register_sources s JOIN register_measures m ON m.id = s.measure_id"
    " WHERE s.own = :own AND m.station = :station"
    " AND (s.file_id = :file OR m.at_utc BETWEEN :lo AND :hi)"
    " ORDER BY abs(julianday(m.at_utc) - julianday(:at)) LIMIT 1"
)
# The measure of that station at that instant in that place, whoever it is of; the official first.
_SEEN_THERE = (
    "SELECT m.id, m.object_id, s.own, EXISTS (SELECT 1 FROM register_names n"
    " WHERE n.object_id = m.object_id AND n.official = 1) AS official"
    " FROM register_measures m JOIN register_sources s ON s.measure_id = m.id"
    " WHERE m.station = ? AND m.at_utc BETWEEN ? AND ? AND m.what = ?"
    " AND min(abs(s.ra_deg - ?), 360 - abs(s.ra_deg - ?)) <= ? AND abs(s.dec_deg - ?) <= ?"
    " ORDER BY official DESC LIMIT 1"
)
# An object nobody had measured.
_NEW_OBJECT = "INSERT INTO register_objects (kind, name) VALUES (?, ?)"
# A measure is of somebody else.
_MOVE = "UPDATE register_measures SET object_id = ? WHERE id = ?"
# The name the observer gave it goes along.
_NAME_ALONG = (
    "INSERT OR IGNORE INTO register_names (key, object_id, official, written)"
    " SELECT key, ?, 0, written FROM register_names WHERE key = ? AND object_id = ?"
)
# One more name of an object.
_NEW_NAME = (
    "INSERT INTO register_names (key, object_id, official, written) VALUES (?, ?, ?, ?)"
    " ON CONFLICT (key, object_id) DO UPDATE SET official = max(official, excluded.official)"
)
# A file, before its measures.
_NEW_FILE = "INSERT INTO register_files (name, format, unread, imported_at) VALUES (?, ?, ?, ?)"
# The measures that may be the same: whether this file holds them already, and what they say.
_LIKE_IT = """
SELECT m.id, s.file_id = :file AS mine, s.ra_deg, s.dec_deg, s.mag
FROM (SELECT id FROM register_measures
      WHERE object_id = :object AND what = :what AND station = :station
        AND heliocentric = :heliocentric AND at_utc BETWEEN :lo AND :hi LIMIT :most) m
JOIN register_sources s ON s.measure_id = m.id
"""
# A measure the register did not have.
_NEW_MEASURE = (
    "INSERT INTO register_measures (object_id, what, station, at_utc, heliocentric)"
    " VALUES (?, ?, ?, ?, ?)"
)
# What a file says of a measure.
_SAYS = (
    "INSERT INTO register_sources (measure_id, file_id, at_utc, own, ra_deg, dec_deg, mag, mag_err,"
    " fainter, band, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
)
# The measures of a file.
_OF_FILE = "SELECT measure_id FROM register_sources WHERE file_id = ?"
# A measure is when the newest file that holds it says.
_WHEN = (
    "UPDATE register_measures SET at_utc = (SELECT s.at_utc FROM register_sources s"
    " WHERE s.measure_id = register_measures.id ORDER BY s.file_id DESC LIMIT 1) WHERE id = ?"
)
# What was said of a measure, and what its newest file says now.
_STANDS = (
    "SELECT m.said_ra_deg, m.said_dec_deg, s.ra_deg, s.dec_deg FROM register_measures m"
    " JOIN register_sources s ON s.measure_id = m.id"
    " WHERE m.id = ? AND m.said_ra_deg IS NOT NULL ORDER BY s.file_id DESC LIMIT 1"
)
# A corrected place is a measure nobody has judged yet.
_AGAIN = (
    "UPDATE register_measures SET state = 'provisional', published_in = NULL, said = NULL,"
    " said_ra_deg = NULL, said_dec_deg = NULL WHERE id = ?"
)
# The measures no file holds any more.
_ALONE = "DELETE FROM register_measures WHERE id NOT IN (SELECT measure_id FROM register_sources)"
# The objects left without any.
_EMPTY = "DELETE FROM register_objects WHERE id NOT IN (SELECT object_id FROM register_measures)"
# Every file with how many measures it holds, the newest first.
_FILES = (
    "SELECT f.id, f.name, f.format, f.unread, f.imported_at, COUNT(s.measure_id) AS measures"
    " FROM register_files f LEFT JOIN register_sources s ON s.file_id = f.id"
    " GROUP BY f.id ORDER BY f.id DESC"
)
# Every measure as the newest file that holds it says. [C SQLite: with MAX, the row it is from]
_MEASURES = (
    "SELECT o.name, o.kind, m.station, m.at_utc, m.heliocentric, s.ra_deg, s.dec_deg, s.mag,"
    " s.mag_err, s.fainter, s.band, s.raw, MAX(s.file_id) AS file_id"
    " FROM register_measures m JOIN register_objects o ON o.id = m.object_id"
    " JOIN register_sources s ON s.measure_id = m.id GROUP BY m.id ORDER BY m.at_utc, m.id"
)


@dataclass(frozen=True, slots=True)
class Imported:
    """How an import went."""

    file_id: int
    format: Format
    new: int  # measures the register did not have
    known: int  # and those it had, or the file holds twice
    unread: Sequence[str]  # the lines nobody could read


def key_of(name: str) -> str:
    """One key for an official name however spaced: '1998 sq108' is '1998SQ108'. The brackets of a
    number stay, or an observer's '1' would be Ceres."""
    return re.sub(r"\s", "", name).upper()


def _what(m: Measure) -> str:
    """What a measure is of: a place, or a brightness in its band."""
    return "place" if m.ra_deg is not None else f"mag {m.band or ''}"


def _kind(m: Measure, fmt: Format) -> Kind:
    """What the object of a measure is: the AAVSO's are stars, the Center's are not."""
    if fmt == Format.AAVSO:
        return Kind.STAR
    return Kind.COMET if any(map(_COMET.match, m.names)) else Kind.ASTEROID


def _around(m: Measure, far: timedelta) -> tuple[str, str]:
    """From and to, so far from a measure's instant."""
    return iso_z(m.at - far), iso_z(m.at + far)


def _seen_there(conn: sqlite3.Connection, m: Measure) -> sqlite3.Row | None:
    """What the station already measured at that instant in that place: the same object."""
    if m.ra_deg is None:
        return None
    asked = (
        m.station, *_around(m, SAME), _what(m), m.ra_deg, m.ra_deg, SAME_DEG, m.dec_deg, SAME_DEG,
    )  # fmt: skip
    return conn.execute(_SEEN_THERE, asked).fetchone()


def _called(conn: sqlite3.Connection, m: Measure, file_id: int) -> int | None:
    """Whom the observer called so, nearest in time; None: nobody lately."""
    lo, hi = _around(m, A_NIGHT)
    asked = {
        "own": key_of(m.own or ""), "station": m.station, "file": file_id, "lo": lo, "hi": hi,
        "at": iso_z(m.at),
    }  # fmt: skip
    row = conn.execute(_OF_OWN, asked).fetchone()
    return None if row is None else row[0]


def _object(conn: sqlite3.Connection, m: Measure, fmt: Format, file_id: int) -> int:
    """The object of a measure. Its official names rule; the observer's own says who it is only
    without them, and never joins two: that is for the user's hand."""
    known = [conn.execute(_OF_NAME, (key_of(n),)).fetchone() for n in m.names]
    owner = next((r[0] for r in known if r is not None), None)
    there = _seen_there(conn, m)
    if not m.names:
        owner = there["object_id"] if there else _called(conn, m, file_id)
    if owner is None:
        name = m.names[0] if m.names else m.own
        owner = conn.execute(_NEW_OBJECT, (_kind(m, fmt), name)).lastrowid
        assert owner is not None  # an INSERT gives one
    new = [(n, True) for n, r in zip(m.names, known, strict=True) if r is None]
    new += [(m.own, False)] if m.own else []
    conn.executemany(_NEW_NAME, [(key_of(n), owner, official, n) for n, official in new])
    if m.names and there is not None and not there["official"]:  # it has a name at last
        conn.execute(_MOVE, (owner, there["id"]))
        conn.execute(_NAME_ALONG, (owner, there["own"], there["object_id"]))
    return owner


def _keep(conn: sqlite3.Connection, m: Measure, owner: int, file_id: int) -> bool:
    """Writes what a file says of a measure; whether the register did not have it."""
    lo, hi = _around(m, SAME)
    asked = {
        "object": owner, "what": _what(m), "station": m.station, "heliocentric": m.heliocentric,
        "lo": lo, "hi": hi, "file": file_id, "most": _LOOKED,
    }  # fmt: skip
    like = conn.execute(_LIKE_IT, asked).fetchall()
    mine = {r["id"] for r in like if r["mine"]}
    says = (m.ra_deg, m.dec_deg, m.mag)
    if any((r["ra_deg"], r["dec_deg"], r["mag"]) == says for r in like if r["mine"]):
        return False  # the file has it twice
    # two different ones in a file are two; of another file's, the nearest in what it says
    others = [r for r in like if r["id"] not in mine]
    twin = min(others, key=lambda r: _apart(m, r), default=None)
    if twin is None:
        row = (owner, _what(m), m.station, iso_z(m.at), m.heliocentric)
        measure_id = conn.execute(_NEW_MEASURE, row).lastrowid
    else:
        measure_id = twin["id"]
    own = key_of(m.own) if m.own else None
    said = (measure_id, file_id, iso_z(m.at), own, *says, m.mag_err, m.fainter, m.band, m.raw)
    conn.execute(_SAYS, said)
    _follow(conn, measure_id)
    return twin is None


def _follow(conn: sqlite3.Connection, measure_id: int | None) -> None:
    """A measure is where and when its newest file says; what was said of another place no longer
    holds."""
    conn.execute(_WHEN, (measure_id,))
    r = conn.execute(_STANDS, (measure_id,)).fetchone()
    if r is not None and not near((r[0], r[1]), (r[2], r[3])):
        conn.execute(_AGAIN, (measure_id,))


def _turn(a: float, b: float) -> float:
    """Degrees between two right ascensions, the short way: 359.99 and 0 are near."""
    return min(abs(a - b), 360 - abs(a - b))


def near(a: tuple[float, float], b: tuple[float, float]) -> bool:
    """Whether two places are the same, as two formats write it."""
    return _turn(a[0], b[0]) <= SAME_DEG and abs(a[1] - b[1]) <= SAME_DEG


def _apart(m: Measure, r: sqlite3.Row) -> float:
    """How different two measures are: in degrees, then in magnitudes."""
    pairs = ((m.dec_deg, r["dec_deg"]), (m.mag, r["mag"]))
    turn = 0.0 if m.ra_deg is None else _turn(m.ra_deg, r["ra_deg"])
    return turn + sum(abs(a - b) for a, b in pairs if a is not None and b is not None)


def put(conn: sqlite3.Connection, name: str, text: str) -> Imported:
    """A file into the register. ValueError: nothing in it reads. Caller's transaction."""
    report = reports.read(text)
    if not report.measures:
        raise ValueError
    row = (name, report.format, len(report.unread), now_iso())
    file_id = conn.execute(_NEW_FILE, row).lastrowid
    assert file_id is not None  # an INSERT gives one
    new = 0
    for m in report.measures:
        new += _keep(conn, m, _object(conn, m, report.format, file_id), file_id)
    conn.execute(_EMPTY)  # who had only measures that took another's name
    return Imported(file_id, report.format, new, len(report.measures) - new, tuple(report.unread))


def take_out(conn: sqlite3.Connection, file_id: int) -> bool:
    """Forgets a file with the measures no other holds; False: not there. Caller's transaction."""
    its = conn.execute(_OF_FILE, (file_id,)).fetchall()
    if not conn.execute("DELETE FROM register_files WHERE id = ?", (file_id,)).rowcount:
        return False
    conn.execute(_ALONE)
    for (measure_id,) in its:
        _follow(conn, measure_id)
    conn.execute(_EMPTY)
    return True


def files(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Every file imported, the newest first."""
    return conn.execute(_FILES).fetchall()


def measures(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Every measure once, by its instant, with what the newest of its files says."""
    return conn.execute(_MEASURES).fetchall()
