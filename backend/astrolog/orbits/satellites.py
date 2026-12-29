"""The orbits of the ISS, Tiangong and Hubble from CelesTrak into `satellite_orbits` (eventi.md). A
failed round leaves the orbits as they were."""

import csv
import json
import logging
import sqlite3
from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import NamedTuple

from .. import net
from ..clock import iso_z
from ..db.transaction import transaction
from ..ephemeris import bodies
from ..ephemeris.satellites import Satellite
from .fetch import Outcome

log = logging.getLogger(__name__)

# One satellite's orbit, comma separated: the form their policy asks for.
# [C CelesTrak, usage-policy.php: "please use FORMAT=csv"]
URL = "https://celestrak.org/NORAD/elements/gp.php?CATNR={}&FORMAT=csv"
# Hours between two rounds, and after a failed one. They publish every 2 hours at most, and ask who
# is refused to stop. [T] the orbit's own error grows by half a second a day
EVERY_H, RETRY_H = 6, 2
# How soon a person may ask again. [C CelesTrak, usage-policy.php: updates once every 2 hours]
AGAIN = timedelta(hours=2)

_fetch = net.fetch

# Writes how a satellite's round went; a failed one keeps the orbit of before.
_RECORD = """
INSERT INTO satellite_orbits(satellite, omm_json, epoch, attempted_at, status, next_at)
VALUES(:satellite, :omm, :epoch, :at, :status, :next)
ON CONFLICT(satellite) DO UPDATE SET omm_json = COALESCE(excluded.omm_json, omm_json),
  epoch = COALESCE(excluded.epoch, epoch),
  attempted_at = excluded.attempted_at, status = excluded.status, next_at = excluded.next_at
"""


class Orbit(NamedTuple):
    """A satellite's orbit as kept: its fields and the instant it was measured for, UTC."""

    omm: dict[str, str]
    epoch: str


def kept(conn: sqlite3.Connection) -> dict[Satellite, Orbit]:
    """The orbits there are."""
    rows = conn.execute(
        "SELECT satellite, omm_json, epoch FROM satellite_orbits WHERE omm_json IS NOT NULL"
        " ORDER BY satellite"
    )
    return {Satellite(r["satellite"]): Orbit(json.loads(r["omm_json"]), r["epoch"]) for r in rows}


def last_round(conn: sqlite3.Connection) -> tuple[str | None, bool]:
    """How the last round went, by the first satellite that failed, and whether every orbit is
    there, fresh or old. None: never asked."""
    rows = conn.execute("SELECT status, omm_json FROM satellite_orbits").fetchall()
    status = max((r["status"] for r in rows), key=lambda s: s != Outcome.OK, default=None)
    return status, sum(r["omm_json"] is not None for r in rows) == len(Satellite)


def due(conn: sqlite3.Connection, now: datetime, *, forced: bool) -> bool:
    """A satellite never asked, or whose written time has come; `forced`: the last try is old
    enough to ask again."""
    rows = conn.execute("SELECT attempted_at, next_at FROM satellite_orbits").fetchall()
    if len(rows) < len(Satellite):
        return True
    if forced:
        return min(r["attempted_at"] for r in rows) <= iso_z(now - AGAIN)
    return min(r["next_at"] for r in rows) <= iso_z(now)


def _read(answer: object) -> Mapping[str, str]:
    """The one row of the answer; `ValueError`, `KeyError`, `TypeError`: no orbit SGP4 reads."""
    (row,) = csv.DictReader(str(answer).splitlines())
    bodies.satellite(row)
    return row


def step(conn: sqlite3.Connection, now: datetime, *, forced: bool = False) -> bool:
    """One round when due: the three, one question each; the first failure of the service stops it,
    as they ask. True when an orbit came."""
    if not due(conn, now, forced=forced):
        return False
    came, failure = False, None
    for satellite in Satellite:
        omm, status = None, str(failure)
        if failure is None:
            answer, failure = net.ask_why(_fetch, URL.format(satellite.value))
            status = str(failure or Outcome.OK)
            if failure is None:
                try:
                    omm = _read(answer)
                except (ValueError, KeyError, TypeError):  # TypeError: a row cut short
                    log.warning("satelliti: l'orbita non si legge, resta quella di prima")
                    status = str(Outcome.BAD_ANSWER)
        came = came or omm is not None
        wait = EVERY_H if omm is not None else RETRY_H
        with transaction(conn):
            conn.execute(
                _RECORD,
                {
                    "satellite": satellite.value,
                    "omm": None if omm is None else json.dumps(omm),
                    "epoch": None if omm is None else omm["EPOCH"][:19] + "Z",
                    "at": iso_z(now),
                    "status": status,
                    "next": iso_z(now + timedelta(hours=wait)),
                },
            )
    return came
