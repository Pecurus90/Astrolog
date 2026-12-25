"""The register of the user's measures (ricerca.md, "Il registro"): files imported into it and taken
out. The same measure in two files is one, and stays while one of them does."""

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
# "2P", "0073P-B", "C/2024 S1": how a comet is named. [C MPC PackedDes]
_COMET = re.compile(r"\d+[PDI]\b|[CPDXAI]/")

_OF_NAME = "SELECT object_id FROM register_names WHERE key = ?"  # whose a name is
# An object nobody had measured.
_NEW_OBJECT = "INSERT INTO register_objects (kind, name) VALUES (?, ?)"
# One more name of an object.
_NEW_NAME = "INSERT INTO register_names (key, object_id, written) VALUES (?, ?, ?)"
# A file, before its measures.
_NEW_FILE = "INSERT INTO register_files (name, format, unread, imported_at) VALUES (?, ?, ?, ?)"
# The measure already there: same station, object, band when it is a brightness alone, and instant.
_TWIN = (
    "SELECT id FROM register_measures WHERE object_id = :object AND station = :station"
    " AND at_utc BETWEEN :lo AND :hi AND heliocentric = :heliocentric"
    " AND (ra_deg IS NULL) = :bare AND (ra_deg IS NOT NULL OR band IS :band) LIMIT 1"
)
# A measure the register did not have.
_NEW_MEASURE = """
INSERT INTO register_measures (object_id, station, at_utc, heliocentric, ra_deg, dec_deg, mag,
                               mag_err, fainter, band, raw)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""
# Says that a file holds a measure.
_FROM = "INSERT OR IGNORE INTO register_sources (measure_id, file_id) VALUES (?, ?)"
# The measures no file holds any more.
_ALONE = "DELETE FROM register_measures WHERE id NOT IN (SELECT measure_id FROM register_sources)"
# The objects left without any.
_EMPTY = "DELETE FROM register_objects WHERE id NOT IN (SELECT object_id FROM register_measures)"
# Every file with how many measures it holds, the newest first.
_FILES = (
    "SELECT f.id, f.name, f.format, f.unread, f.imported_at, COUNT(s.measure_id) AS measures"
    " FROM register_files f LEFT JOIN register_sources s ON s.file_id = f.id"
    " GROUP BY f.id ORDER BY f.imported_at DESC, f.id DESC"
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
    """One key for a name however spaced: '(3202)' is '3202', '1998 sq108' is '1998SQ108'."""
    return re.sub(r"[\s()]", "", name).upper()


def _kind(m: Measure, fmt: Format) -> Kind:
    """What the object of a measure is: the AAVSO's are stars, the Center's are not."""
    if fmt == Format.AAVSO:
        return Kind.STAR
    return Kind.COMET if _COMET.match(m.name) else Kind.ASTEROID


def _object(conn: sqlite3.Connection, m: Measure, fmt: Format) -> int:
    """The object of a measure, by either of its names; a new one when both are unknown. A name
    somebody else has already stays theirs: two objects become one only by the user's hand."""
    names = {key_of(n): n for n in (m.name, m.other) if n}
    owners = {k: row[0] for k in names if (row := conn.execute(_OF_NAME, (k,)).fetchone())}
    if owners:
        owner = next(iter(owners.values()))
    else:
        owner = conn.execute(_NEW_OBJECT, (_kind(m, fmt), m.name)).lastrowid
        assert owner is not None  # an INSERT gives one
    missing = [(k, owner, n) for k, n in names.items() if k not in owners]
    conn.executemany(_NEW_NAME, missing)
    return owner


def _keep(conn: sqlite3.Connection, m: Measure, owner: int) -> tuple[int, bool]:
    """The row of a measure, and whether it is new."""
    asked = {
        "object": owner, "station": m.station, "lo": iso_z(m.at - SAME), "hi": iso_z(m.at + SAME),
        "heliocentric": m.heliocentric, "bare": m.ra_deg is None, "band": m.band,
    }  # fmt: skip
    twin = conn.execute(_TWIN, asked).fetchone()
    if twin is not None:
        return twin[0], False
    row = (
        owner, m.station, iso_z(m.at), m.heliocentric, m.ra_deg, m.dec_deg, m.mag, m.mag_err,
        m.fainter, m.band, m.raw,
    )  # fmt: skip
    new = conn.execute(_NEW_MEASURE, row).lastrowid
    assert new is not None  # an INSERT gives one
    return new, True


def put(conn: sqlite3.Connection, name: str, text: str) -> Imported:
    """A file into the register. ValueError: nothing in it reads. Caller's transaction."""
    report = reports.read(text)
    if not report.measures:
        raise ValueError
    file_id = conn.execute(
        _NEW_FILE, (name, report.format, len(report.unread), now_iso())
    ).lastrowid
    assert file_id is not None  # an INSERT gives one
    new = 0
    for m in report.measures:
        measure_id, fresh = _keep(conn, m, _object(conn, m, report.format))
        conn.execute(_FROM, (measure_id, file_id))
        new += fresh
    return Imported(file_id, report.format, new, len(report.measures) - new, tuple(report.unread))


def take_out(conn: sqlite3.Connection, file_id: int) -> bool:
    """Forgets a file with the measures no other holds; False: not there. Caller's transaction."""
    if not conn.execute("DELETE FROM register_files WHERE id = ?", (file_id,)).rowcount:
        return False
    conn.execute(_ALONE)
    conn.execute(_EMPTY)
    return True


def files(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Every file imported, the newest first."""
    return conn.execute(_FILES).fetchall()
