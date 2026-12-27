"""Meteoblue seeing, hourly, for seven nights. The user's key rides only in the request: the log
names the service without its query, and a service error by its code, never its text."""

import math
import sqlite3
import urllib.parse
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from .. import net
from ..clock import night_date
from ..db import troubles
from ..db.troubles import What
from . import fetches
from .fetches import Source
from .forecast import Outcome, Status
from .openmeteo import BadAnswerError, Series

URL = "https://my.meteoblue.com/packages/seeing-1h"  # Meteoblue's hourly seeing package
USAGE_URL = "https://my.meteoblue.com/account/usage"  # the account's credit use; costs no credits

NAME = "Meteoblue"  # the service as the user knows it
# [C meteoblue free API: "10 million credits", "for one year"]
# https://docs.meteoblue.com/en/weather-apis/free-weather-api/overview
FREE_YEAR_CREDITS = 10_000_000
# Credits one seeing call spends.
CREDITS_PER_CALL = 8_000  # [M cost of one call, as the account's usage page reports it]
CALLS_PER_YEAR = FREE_YEAR_CREDITS // CREDITS_PER_CALL  # seeing calls a free year pays for
# [T] twice a day at most, since one answer already brings seven nights; never more than the cap.
MIN_GAP_H = max(12, math.ceil(24 * 365 / CALLS_PER_YEAR))

type KeyOutcome = Literal[Outcome.OK, Outcome.BAD_ANSWER] | net.Failure

# The real call, named in this module so the route tests replace it here.
_fetch = net.fetch

__all__ = ["BadAnswerError", "check_key", "due", "last_attempt", "parse", "record", "url"]


def url(latitude: float, longitude: float, key: str) -> str:
    """Request of a site's hourly seeing for seven days in UTC, with the user's key."""
    query = urllib.parse.urlencode(
        {"lat": latitude, "lon": longitude, "apikey": key, "forecastDays": 7, "tz": "UTC"}
    )
    return f"{URL}?{query}"


def parse(payload: Any) -> Series:
    """The declared `utc_timeoffset` is removed even though UTC is asked: if the parameter were
    ever ignored, nothing slips."""
    data = payload.get("data_1h") if isinstance(payload, dict) else None
    if not isinstance(data, dict) or not isinstance(data.get("time"), list):
        raise BadAnswerError("manca la serie oraria del seeing")
    offset = timedelta(hours=float((payload.get("metadata") or {}).get("utc_timeoffset") or 0))
    try:
        instants = [
            datetime.fromisoformat(str(t).replace(" ", "T")).replace(tzinfo=UTC) - offset
            for t in data["time"]
        ]
    except ValueError as err:
        raise BadAnswerError("orari illeggibili") from err
    values = data.get("seeing_arcsec")
    if not isinstance(values, list) or len(values) != len(instants):
        raise BadAnswerError("manca il seeing")
    return instants, {"seeing_arcsec": list(values)}


def check_key(key: str, *, fetch: net.Fetch | None = None) -> KeyOutcome:
    """Asks the account's usage, which costs no credits."""
    answer, failure = net.ask_why(
        fetch or _fetch, f"{USAGE_URL}?{urllib.parse.urlencode({'apikey': key})}"
    )
    if failure:
        return failure
    if not isinstance(answer, dict) or not isinstance(answer.get("items"), list):
        return Outcome.BAD_ANSWER
    return Outcome.OK


def last_attempt(conn: sqlite3.Connection, site_id: int) -> sqlite3.Row | None:
    """The last Meteoblue call for a site and how it went; None if never."""
    return fetches.last(conn, site_id, Source.METEOBLUE)


def due(conn: sqlite3.Connection, site_id: int, now: datetime) -> bool:
    """A failed attempt counts too: retrying at once would spend credits."""
    attempt = last_attempt(conn, site_id)
    return attempt is None or fetches.age(attempt, now) >= timedelta(hours=MIN_GAP_H)


def record(conn: sqlite3.Connection, site_id: int, status: Status, now: datetime) -> None:
    """Writes a Meteoblue call for a site and its outcome."""
    fetches.record(conn, site_id, Source.METEOBLUE, status, now)


def forget(conn: sqlite3.Connection, *, now: datetime) -> None:
    """Key removed or changed: the coming seeing and the last attempt no longer hold."""
    conn.execute("DELETE FROM weather_fetches WHERE source = ?", (Source.METEOBLUE,))
    troubles.over(conn, What.KEY, NAME)
    drop_seeing(conn, now)


def drop_seeing(conn: sqlite3.Connection, now: datetime) -> None:
    """The seeing of a key that no longer holds must not pass for tonight's; a night gone by
    keeps the seeing it had, for the statistics."""
    for site in conn.execute("SELECT id, timezone FROM sites"):
        conn.execute(
            "DELETE FROM weather_nights WHERE source = ? AND site_id = ? AND night_date >= ?",
            (Source.METEOBLUE, site["id"], night_date(now.isoformat(), site["timezone"])),
        )
