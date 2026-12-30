"""Writes the sky aloft per source; the upper wind arrives with the models, in the forecast. Each
source is on its own: a silent or broken one keeps its old rows and stops none of the others."""

import json
import logging
import sqlite3
import zoneinfo
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any, cast

from .. import net
from ..clock import day_window, iso_z, night_of, night_window
from ..db import config, troubles
from ..db.troubles import What
from ..site_of import Site
from . import cams, meteoblue, nights, verdict
from .fetches import Source
from .forecast import DAY, KIND, NightRow, Outcome, Status, write_rows
from .openmeteo import BadAnswerError, Series

log = logging.getLogger(__name__)

type Parse = Callable[[Any], Series]

# The keyless sources -> the module that asks and reads each.
SOURCES = {Source.CAMS: cams}
# Every sky source; seeing comes only from Meteoblue, with the user's key.
ALL_SOURCES = (*SOURCES, Source.METEOBLUE)

# The real call, named in this module so the route tests replace it here.
_fetch = net.fetch


def _parsed(source: Source, parse: Parse, answer: Any) -> Series | None:
    """A source's answer read as hourly series; None, logged, when it is not one."""
    try:
        return parse(answer)
    except BadAnswerError:
        log.info(
            "meteo: una fonte del cielo non ha risposto una previsione", extra={"source": source}
        )
        return None


# The summary a source already wrote for a site's night, null before the seeing's.
_SUMMARY = (
    "SELECT summary_json FROM weather_nights"
    " WHERE site_id = ? AND night_date = ? AND kind = ? AND source = ?"
)


def _night_seeing(
    conn: sqlite3.Connection, site: Site, night: nights.Night, values: Series
) -> str | None:
    """The night's mean seeing in the dark, for Statistics. A series that starts inside the night
    has lost its first hours: what was written before them stays."""
    date, pairs = night
    start, _ = night_window(date, site.timezone)
    old = conn.execute(_SUMMARY, (site.id, date, KIND, Source.METEOBLUE)).fetchone()
    told: str | None = None if old is None else old[0]
    if told is not None and pairs[0][1] > start:
        return told
    sky = nights.sky(site.latitude, site.longitude, [night])
    hours, _ = verdict.window(nights.hours(values[1], pairs, start.tzinfo, sky=sky))
    mean = verdict.mean_of(hours, "seeing_arcsec")
    return None if mean is None else json.dumps({"seeing_arcsec": mean})


def _write(
    conn: sqlite3.Connection,
    site: Site,
    source: Source,
    series: Series | None,
    now: datetime,
) -> Outcome:
    """Replaces a source's forecast nights for the site, tonight on, and its days, today on;
    nothing usable: BAD_ANSWER. The seeing of the nights gone by stays, for Statistics."""
    if series is None:
        return Outcome.BAD_ANSWER
    times, values = series
    zone = cast("str", site.timezone)  # the round asks the sky only after a forecast with a zone
    tz = zoneinfo.ZoneInfo(zone)
    current = night_of(now.astimezone(tz))
    seeing = source == Source.METEOBLUE
    rows = []
    for night, pairs in nights.covered(zone, times, current, whole=False):
        hours = nights.hours(values, pairs, tz)
        if not nights.empty(hours):
            told = _night_seeing(conn, site, (night, pairs), series) if seeing else None
            rows.append(
                NightRow(site.id, night, KIND, source, iso_z(now), nights.hours_json(hours), told)
            )
    if not rows:
        log.info("meteo: una fonte del cielo non porta nessuna notte", extra={"source": source})
        return Outcome.BAD_ANSWER
    today = now.astimezone(tz).date().isoformat()
    for day, pairs in nights.covered(zone, times, today, whole=False, window=day_window):
        told_hours = nights.hours_json(nights.hours(values, pairs, tz))
        rows.append(NightRow(site.id, day, DAY, source, iso_z(now), told_hours, None))
    write_rows(conn, site.id, [source], rows, since=current if seeing else "")
    return Outcome.OK


def _one(
    conn: sqlite3.Connection,
    site: Site,
    source: Source,
    fetch: net.Fetch,
    now: datetime,
) -> Status:
    """Asks one keyless sky source for the site and writes its nights; the outcome."""
    module = SOURCES[source]
    answer = net.ask(fetch, module.url(site.latitude, site.longitude))
    if answer is None:
        return net.Failure.UNREACHABLE
    return _write(conn, site, source, _parsed(source, module.parse, answer), now)


def _meteoblue(
    conn: sqlite3.Connection, site: Site, fetch: net.Fetch, now: datetime
) -> Status | None:
    """The outcome, recorded with its attempt; `None` without a key or before it is due."""
    key = config.read(conn).meteoblue_key
    if not key or not meteoblue.due(conn, site.id, now):
        return None
    asked = meteoblue.url(site.latitude, site.longitude, key)
    answer, failure, refused = net.ask_told(fetch, asked)
    if refused or failure is None:
        troubles.note(conn, What.KEY, meteoblue.NAME, wrong=refused)
    outcome = failure or _write(
        conn, site, Source.METEOBLUE, _parsed(Source.METEOBLUE, meteoblue.parse, answer), now
    )
    # only a refusal speaks of the key; a silence keeps the seeing it gave last time
    if outcome == net.Failure.REFUSED:
        meteoblue.drop_seeing(conn, now)
    meteoblue.record(conn, site.id, outcome, now)
    return outcome


def refresh(
    conn: sqlite3.Connection,
    site: Site,
    *,
    fetch: net.Fetch | None = None,
    now: datetime | None = None,
) -> dict[Source, Status]:
    """`{source: outcome}`; Meteoblue is there only when it was asked."""
    moment = now or datetime.now(UTC)
    outcomes: dict[Source, Status] = {
        source: _one(conn, site, source, fetch or _fetch, moment) for source in SOURCES
    }
    outcome = _meteoblue(conn, site, fetch or _fetch, moment)
    if outcome is not None:
        outcomes[Source.METEOBLUE] = outcome
    return outcomes
