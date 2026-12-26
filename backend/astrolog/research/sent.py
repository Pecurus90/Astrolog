"""What the user sent to the agencies and what became of it (ricerca-registro.md, "Invii"): for the
Minor Planet Center a sending is what it says it is, for the AAVSO a file, marked by hand."""

import sqlite3
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from ..clock import iso_z
from .published import State, reached
from .register import AT_STATION, PLACE


class Agency(StrEnum):
    """Who it was sent to."""

    MPC = "mpc"
    AAVSO = "aavso"


class SendingOutcome(StrEnum):
    """What became of a sending."""

    PROVISIONAL = "provisional"
    PARTIAL = "partial"  # confirmed, but not all of it
    CONFIRMED = "confirmed"
    REJECTED = "rejected"


# The places the Center told the sending of.
_SENT = f"""
SELECT m.submission AS key, o.name, m.state, m.published_in
FROM register_measures m JOIN register_objects o ON o.id = m.object_id
WHERE {PLACE} AND m.submission IS NOT NULL AND {AT_STATION}
ORDER BY m.at_utc, m.id
"""  # noqa: S608 - constant text
# The brightnesses, by the file they are in.
_FILED = f"""
SELECT f.id AS key, f.name AS file, f.imported_at, f.published_at, o.name, m.state, m.published_in
FROM register_files f
JOIN register_sources s ON s.file_id = f.id
JOIN register_measures m ON m.id = s.measure_id
JOIN register_objects o ON o.id = m.object_id
WHERE f.format = 'aavso' AND {AT_STATION}
ORDER BY m.at_utc, m.id
"""  # noqa: S608 - constant text
# The measures of a sending, as they were taken.
_ITS = f"""
SELECT m.id, m.object_id, o.name, m.station, m.at_utc, m.state, m.published_in, m.said
FROM register_measures m JOIN register_objects o ON o.id = m.object_id
WHERE m.submission = :submission AND {AT_STATION} ORDER BY m.at_utc, m.id
"""  # noqa: S608 - constant text
# The places the Center, asked, does not know.
_UNSENT = f"""
SELECT o.name FROM register_measures m JOIN register_objects o ON o.id = m.object_id
WHERE m.unknown_at IS NOT NULL AND {AT_STATION} ORDER BY m.at_utc DESC, m.id
"""  # noqa: S608 - constant text


@dataclass(frozen=True, slots=True)
class Sending:
    """Some measures sent together."""

    key: str  # the Center's name for it, or the file's id
    agency: Agency
    at: str | None  # when it reached the Center, or the file was imported
    file: str | None  # its name; None: the Center's
    by_hand: bool  # the user says it was published
    objects: Sequence[str]
    count: int
    confirmed: int
    rejected: int
    published_in: Sequence[str]
    outcome: SendingOutcome


@dataclass(frozen=True, slots=True)
class Unsent:
    """What the Center was asked of and does not know."""

    count: int
    objects: Sequence[str]


def _outcome(states: Counter[str], count: int) -> SendingOutcome:
    """What became of some measures."""
    if states[State.CONFIRMED] == count:
        return SendingOutcome.CONFIRMED
    if states[State.CONFIRMED]:
        return SendingOutcome.PARTIAL
    return (
        SendingOutcome.REJECTED if states[State.REJECTED] == count else SendingOutcome.PROVISIONAL
    )


def _sending(
    agency: Agency, rows: Sequence[sqlite3.Row], at: str | None, file: sqlite3.Row | None = None
) -> Sending:
    """The sending some measures make."""
    states = Counter(r["state"] for r in rows)
    return Sending(
        str(rows[0]["key"]), agency, at,
        None if file is None else file["file"],
        file is not None and file["published_at"] is not None,
        list(dict.fromkeys(r["name"] for r in rows)),
        len(rows), states[State.CONFIRMED], states[State.REJECTED],
        list(dict.fromkeys(r["published_in"] for r in rows if r["published_in"])),
        _outcome(states, len(rows)),
    )  # fmt: skip


def _grouped(conn: sqlite3.Connection, query: str, station: str | None) -> list[list[sqlite3.Row]]:
    """The rows of a query, those of one sending together."""
    out: dict[object, list[sqlite3.Row]] = defaultdict(list)
    for r in conn.execute(query, {"station": station}):
        out[r["key"]].append(r)
    return list(out.values())


def sendings(conn: sqlite3.Connection, station: str | None = None) -> list[Sending]:
    """What was sent from a station, or from all, the last first."""
    out = []
    for rows in _grouped(conn, _SENT, station):
        at = reached(rows[0]["key"])
        out.append(_sending(Agency.MPC, rows, None if at is None else iso_z(at)))
    out += [
        _sending(Agency.AAVSO, rows, rows[0]["imported_at"], rows[0])
        for rows in _grouped(conn, _FILED, station)
    ]
    return sorted(out, key=lambda s: (s.at or "", s.key), reverse=True)


def measures(
    conn: sqlite3.Connection, submission: str, station: str | None = None
) -> list[sqlite3.Row]:
    """The measures of a sending to the Center from a station, or from all, by their instant."""
    return conn.execute(_ITS, {"submission": submission, "station": station}).fetchall()


def unsent(conn: sqlite3.Connection, station: str | None = None) -> Unsent:
    """The places the Center does not know, the last measured object first."""
    names = [r["name"] for r in conn.execute(_UNSENT, {"station": station})]
    return Unsent(len(names), list(dict.fromkeys(names)))
