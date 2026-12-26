"""Comets and asteroids from the Minor Planet Center into `minor_bodies`: all the comets, and the
asteroids bright enough to be a target. A failed round leaves the copy as it was."""

import gzip
import logging
import sqlite3
from collections.abc import Iterator
from datetime import datetime, timedelta
from enum import StrEnum
from pathlib import Path

import numpy as np

from .. import net
from ..clock import iso_z
from ..db import config
from ..db.transaction import transaction
from ..ephemeris import mpc
from ..ephemeris.minor import magnitude_hg

log = logging.getLogger(__name__)

# Download of the MPC's comet elements, one comet per line.
# [C MPC, Orbital Elements for Software: every comet, past apparitions too]
COMETS_URL = "https://www.minorplanetcenter.net/iau/MPCORB/AllCometEls.txt"
# Download of the MPC's asteroid elements, gzipped.
# [C MPC, MPCORB: every numbered and multi-opposition minor planet, gzip]
ASTEROIDS_URL = "https://www.minorplanetcenter.net/iau/MPCORB/MPCORB.DAT.gz"
EVERY_DAYS = 30  # [P ADR 0026] once turned on, again every month
RETRY_DAYS = 1  # [T] a failed round is not repeated every hour
# The BAA charts "minor planets that reach magnitude 12.0 or brighter at opposition", from H, G.
BRIGHT_AT_OPPOSITION = 12.0  # [U BAA Computing Section, asteroid charts]
# Asteroid phase slope G used when the MPC gives none.
DEFAULT_G = 0.15  # [C Bowell et al. 1989: G when none was measured]
# Near-Earth objects stay out: their brightness is in the encounter, not measured here.
NEAR_EARTH_Q_AU = 1.3  # [C CNEOS: a near-Earth object has perihelion under 1.3 au]
ALWAYS_KEPT = "134340"  # [C MPC 134340] in_field leaves Pluto to the minor bodies
SETTING = "orbits_auto"  # preference key that turns the orbit downloads on

_download = net.download


class Outcome(StrEnum):
    """How a round of downloads ended when no network failure stopped it: ok or a bad answer."""

    OK = "ok"
    BAD_ANSWER = "bad_answer"


# Writes one orbit, touching the row only when its element line changed.
_UPSERT = """
INSERT INTO minor_bodies(designation, name, kind, line, updated_at) VALUES(?, ?, ?, ?, ?)
ON CONFLICT(designation) DO UPDATE SET name = excluded.name, kind = excluded.kind,
  line = excluded.line, updated_at = excluded.updated_at
WHERE minor_bodies.line <> excluded.line
"""
# Writes the outcome of the last round, the counts and when the next is due.
_RECORD = """
INSERT INTO minor_bodies_fetch(id, attempted_at, status, succeeded_at, comets, asteroids, next_at)
VALUES(1, :at, :status, :ok_at, :comets, :asteroids, :next)
ON CONFLICT(id) DO UPDATE SET attempted_at = excluded.attempted_at, status = excluded.status,
  succeeded_at = COALESCE(excluded.succeeded_at, minor_bodies_fetch.succeeded_at),
  comets = excluded.comets, asteroids = excluded.asteroids, next_at = excluded.next_at
"""
_COUNT = "SELECT kind, COUNT(*) AS n FROM minor_bodies GROUP BY kind"  # stored bodies per kind
_LAST = "SELECT succeeded_at, next_at FROM minor_bodies_fetch WHERE id = 1"  # last round's times


def enabled(conn: sqlite3.Connection) -> bool:
    """Whether the user turned the orbit downloads on."""
    return config.read(conn).orbits_auto == 1


def due(conn: sqlite3.Connection, now: datetime) -> bool:
    """Never fetched, or its written `next_at` has come."""
    row = conn.execute(_LAST).fetchone()
    return row is None or row["next_at"] <= iso_z(now)


def worth_keeping(orbit: mpc.Orbit) -> bool:
    """An asteroid that reaches the BAA's limit at its best opposition: Sun at q, Earth one au
    nearer, phase zero. Pluto always."""
    if orbit.designation == ALWAYS_KEPT:
        return True
    if orbit.h is None or orbit.q_au < NEAR_EARTH_Q_AU:
        return False
    g = DEFAULT_G if orbit.slope is None else orbit.slope
    q = np.array([orbit.q_au])
    best = magnitude_hg(orbit.h, g, q, q - 1, np.array([1.0]))
    return float(best[0]) <= BRIGHT_AT_OPPOSITION


def comets(path: Path) -> Iterator[tuple[mpc.Orbit, str]]:
    """`ValueError` on a line that does not read, or on none at all: a changed format, or an
    empty answer, is not written. The first line may be a heading, zeros without a name."""
    text = path.read_text(encoding="ascii", errors="replace")
    lines = [line for line in text.splitlines() if line.strip()]
    if lines and mpc.comet(lines[0]) is None:
        del lines[0]
    if not lines:
        raise ValueError("nessuna cometa letta")
    for line in lines:
        orbit = mpc.comet(line)
        if orbit is None:
            raise ValueError("riga di cometa troppo corta")
        yield orbit, line


def asteroids(path: Path) -> Iterator[tuple[mpc.Orbit, str]]:
    """The header and the blank separators are skipped; the rest is read, then filtered.
    `ValueError` when no line reads: a changed format, as for the comets."""
    read = 0
    with gzip.open(path, "rt", encoding="ascii", errors="replace") as lines:
        for raw in lines:
            line = raw.rstrip("\n")
            orbit = mpc.asteroid(line)
            read += orbit is not None
            if orbit is not None and worth_keeping(orbit):
                yield orbit, line
    if not read:
        raise ValueError("nessuna riga di asteroide letta")


def refresh(conn: sqlite3.Connection, folder: Path, now: datetime) -> int | None:
    """Rows new or changed, or `None` when the round failed and nothing was written."""
    comets_file, asteroids_file = folder / "AllCometEls.txt", folder / "MPCORB.DAT.gz"
    failure = None
    for url, dest in ((COMETS_URL, comets_file), (ASTEROIDS_URL, asteroids_file)):
        _, failure = net.ask_why(lambda u, d=dest: _download(u, d), url)
        if failure:
            break
    status: str = failure or Outcome.OK
    changed = None
    if not failure:
        try:
            read = [*comets(comets_file), *asteroids(asteroids_file)]
        except (ValueError, OSError, EOFError):
            log.warning("orbite: il file del MPC non si legge, la copia resta", exc_info=True)
            read, status = [], Outcome.BAD_ANSWER
        if read:
            changed = _write(conn, read, now)
    _record(conn, now, status)
    for leftover in (comets_file, asteroids_file):
        leftover.unlink(missing_ok=True)
    return changed


def _write(conn: sqlite3.Connection, read: list[tuple[mpc.Orbit, str]], now: datetime) -> int:
    """Upserts the orbits read in one transaction; rows new or changed."""
    stamp = iso_z(now)
    with transaction(conn):
        before = conn.total_changes
        conn.executemany(
            _UPSERT, [(o.designation, o.name, o.kind.value, line, stamp) for o, line in read]
        )
        return conn.total_changes - before


def _record(conn: sqlite3.Connection, now: datetime, status: str) -> None:
    """Writes the round's outcome and counts; next round in a month, or a day after a failure."""
    counts = {r["kind"]: r["n"] for r in conn.execute(_COUNT)}
    ok = status == Outcome.OK
    wait = EVERY_DAYS if ok else RETRY_DAYS
    with transaction(conn):
        conn.execute(
            _RECORD,
            {
                "at": iso_z(now),
                "status": status,
                "ok_at": iso_z(now) if ok else None,
                "comets": counts.get(mpc.Kind.COMET, 0),
                "asteroids": counts.get(mpc.Kind.ASTEROID, 0),
                "next": iso_z(now + timedelta(days=wait)),
            },
        )


def step(
    conn: sqlite3.Connection, folder: Path, now: datetime, *, forced: bool = False
) -> int | None:
    """One round if the user turned the orbits on and one is due (or asked now)."""
    if not enabled(conn) or not (forced or due(conn, now)):
        return None
    return refresh(conn, folder, now)
