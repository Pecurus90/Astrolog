"""The Sun's activity from NOAA's Space Weather Prediction Center into `solar_data` (sole.md):
spots, radio flux, active regions, flares, Kp. A failed round leaves what there was."""

import json
import logging
import re
import sqlite3
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum

from . import net
from .clock import iso_z
from .db.transaction import transaction
from .orbits.fetch import Outcome

log = logging.getLogger(__name__)

# The doors to the network, that the tests replace.
_fetch = net.fetch

_HOST = "https://services.swpc.noaa.gov/"  # NOAA's public files, no key
# Between two rounds, and after a failed one. [T] the regions change once a day, the Kp every three
# hours, a flare lasts minutes: an hour is fresh enough
EVERY, RETRY = timedelta(hours=1), timedelta(minutes=30)
# The days kept: the last closed and some before, for when a file is late. [T]
_DAYS_KEPT = 4
# A region gone behind the limb, that their own sunspot number no longer counts.
# [M the 29 days of December 2026: ten a group plus the spots is their number only without these]
_GONE = "d"
# A spot group that is not simple: gamma or delta in its Mount Wilson class.
# [C NOAA SWPC, glossary, "Mount Wilson magnetic classification"]
_COMPLEX = re.compile("[GD]")
# A flare's class: its letter and how many times that power.
_CLASS = re.compile(r"[ABCMX]\d+(\.\d+)?")
# A day's line: date, radio flux, sunspot number.
_DAY = re.compile(r"(\d{4}) (\d\d) (\d\d) +(-?\d+) +(-?\d+) ")

# Writes how a source's round went; a failed one keeps what was found before.
_RECORD = """
INSERT INTO solar_data(source, found_json, attempted_at, status, succeeded_at, next_at)
VALUES(:source, :found, :at, :status, :ok_at, :next)
ON CONFLICT(source) DO UPDATE SET found_json = COALESCE(excluded.found_json, found_json),
  attempted_at = excluded.attempted_at, status = excluded.status,
  succeeded_at = COALESCE(excluded.succeeded_at, succeeded_at), next_at = excluded.next_at
"""


class Source(StrEnum):
    """The files the Sun's activity comes from."""

    DAYS = "days"
    REGIONS = "regions"
    FLARES = "flares"
    WATCHING = "watching"
    KP = "kp"


def _instant(text: str) -> str:
    """One of their instants, UTC with or without its letter, in the database's form."""
    moment = datetime.fromisoformat(text)
    return iso_z(moment if moment.tzinfo else moment.replace(tzinfo=UTC))


def _days(answer: object) -> list[dict]:
    """The last days closed, the latest at the end: sunspot number and radio flux of each, null
    when not measured."""
    rows = _DAY.findall(str(answer))[-_DAYS_KEPT:]
    if not rows:
        raise ValueError
    return [
        {
            "day": date(int(year), int(month), int(day)).isoformat(),
            "flux": int(flux) if int(flux) > 0 else None,
            "wolf": int(wolf) if int(wolf) >= 0 else None,
        }
        for year, month, day, flux, wolf in rows
    ]


def _region(row: dict) -> dict:
    """A region with spots, as the card and the disc want it."""
    magnetic = row["mag_class"]
    return {
        "day": row["observed_date"],
        "number": int(row["region"]),
        "spots": int(row["number_spots"]),
        "area": int(row["area"] or 0),
        "complex": None if not magnetic else bool(_COMPLEX.search(magnetic)),
        "new": row["first_date"][:10] == row["observed_date"],
        "latitude": float(row["latitude"]),
        "longitude": float(row["carrington_longitude"]),
    }


def _regions(answer: object) -> list[dict]:
    """The spotted regions of the last days, without those gone behind the limb."""
    rows = list(answer)  # type: ignore[call-overload]
    days = sorted({r["observed_date"] for r in rows})[-_DAYS_KEPT:]
    return [
        _region(r)
        for r in rows
        if r["observed_date"] in days and r["number_spots"] and r["status"] != _GONE
    ]


def _flares(answer: object) -> list[dict]:
    """The week's flares with their peak; one still growing has no class yet."""
    return [
        {"class": r["max_class"], "at": _instant(r["max_time"])}
        for r in answer  # type: ignore[attr-defined]
        if _CLASS.fullmatch(str(r["max_class"]))
    ]


def _watching(answer: object) -> str:
    """The last minute the satellite looked at the Sun: without it, no flare is not a quiet Sun."""
    return max(_instant(r["time_tag"]) for r in answer)  # type: ignore[attr-defined]


def _kp(answer: object) -> dict[str, float]:
    """Kp by the start of its three hours: measured, then foreseen."""
    found = {_instant(r["time_tag"]): float(r["kp"]) for r in answer}  # type: ignore[attr-defined]
    if not found:
        raise ValueError
    return found


def _filled(found: dict[str, float], before: dict[str, float]) -> dict[str, float]:
    """The Kp with the three hours their file skips, over and not yet measured, as they were."""
    first, last = min(found), max(found)
    return {at: kp for at, kp in before.items() if first < at < last} | found


# Each source's file and how it is read.
_FILES: dict[Source, tuple[str, Callable[[object], object]]] = {
    Source.DAYS: ("text/daily-solar-indices.txt", _days),
    Source.REGIONS: ("json/solar_regions.json", _regions),
    Source.FLARES: ("json/goes/primary/xray-flares-7-day.json", _flares),
    Source.WATCHING: ("json/goes/primary/xray-flares-latest.json", _watching),
    Source.KP: ("products/noaa-planetary-k-index-forecast.json", _kp),
}
# What an answer that is not the documented one raises when read.
_UNREADABLE = (ValueError, KeyError, TypeError, IndexError, AttributeError)


def step(conn: sqlite3.Connection, now: datetime) -> bool:
    """Asks for the files whose time has come; True when one arrived."""
    waits = dict(conn.execute("SELECT source, next_at FROM solar_data").fetchall())
    due = [s for s in Source if waits.get(s.value, "") <= iso_z(now)]
    # all, not any: every file is asked for
    return sum([_ask(conn, source, now) for source in due]) > 0


def _ask(conn: sqlite3.Connection, source: Source, now: datetime) -> bool:
    """One file asked for and written; whether it arrived."""
    path, read = _FILES[source]
    answer, failure = net.ask_why(_fetch, _HOST + path)
    found, status = None, str(failure or Outcome.OK)
    if failure is None:
        try:
            said = read(answer)
            if source is Source.KP and source in (before := kept(conn)):
                said = _filled(said, before[source][0])  # type: ignore[arg-type]
            found = json.dumps(said)
        except _UNREADABLE:
            log.warning("sole: i dati di NOAA non si leggono, restano quelli di prima")
            status = str(Outcome.BAD_ANSWER)
    came = found is not None
    with transaction(conn):
        conn.execute(
            _RECORD,
            {
                "source": source.value,
                "found": found,
                "at": iso_z(now),
                "status": status,
                "ok_at": iso_z(now) if came else None,
                "next": iso_z(now + (EVERY if came else RETRY)),
            },
        )
    return came


def kept(conn: sqlite3.Connection) -> dict[Source, tuple[object, str]]:
    """What there is of each source and when it arrived."""
    rows = conn.execute(
        "SELECT source, found_json, succeeded_at FROM solar_data WHERE found_json IS NOT NULL"
    )
    return {Source(r["source"]): (json.loads(r["found_json"]), r["succeeded_at"]) for r in rows}


def last_round(conn: sqlite3.Connection) -> str | None:
    """How the last round went, by a source that failed if any did; None: never asked."""
    rows = [r["status"] for r in conn.execute("SELECT status FROM solar_data ORDER BY source")]
    return max(rows, key=lambda s: s != Outcome.OK, default=None)
