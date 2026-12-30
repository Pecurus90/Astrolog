"""Writes the forecast: asks the service, splits the hours into nights and writes each night per
model as it came. The page reads `view`, rebuilt by the round once the sky sources are in too."""

import logging
import sqlite3
import zoneinfo
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import astuple, dataclass, fields
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, TypeGuard, cast

from .. import net
from ..clock import day_window, iso_z, night_date
from ..db.replace_table import replace_rows
from ..site_of import Site
from ..units import SECONDS_PER_HOUR
from . import nights, openmeteo

log = logging.getLogger(__name__)

# [T] global models run every six hours; every three catches each run a few hours after release.
REFRESH_EVERY_S = 3 * SECONDS_PER_HOUR
# [T] sooner after a failed round, but not every minute: a NAS without network would hammer the
# service for nothing.
RETRY_S = 15 * 60


class Outcome(StrEnum):
    """How a forecast round ended: ok, no site, no time zone, or a bad answer."""

    OK = "ok"
    NO_SITE = "no_site"
    NO_TIMEZONE = "no_timezone"
    BAD_ANSWER = "bad_answer"


# How a weather call went, as `weather_fetches.status` holds it.
type Status = Outcome | net.Failure

KIND = "forecast"  # `weather_nights.kind` of a forecast night
DAY = "day"  # `weather_nights.kind` of a forecast civil day, midnight to midnight: the Sun's

# The real call, named in this module so the route tests replace it here.
_fetch = net.fetch


@dataclass(frozen=True, slots=True)
class NightRow:
    """A `weather_nights` row: the fields are the table's columns, in order."""

    site_id: int
    night_date: str
    kind: str
    source: str
    fetched_at: str
    hourly_json: str
    summary_json: str | None


COLUMNS = tuple(f.name for f in fields(NightRow))  # `weather_nights` columns, in order


def source_of(model: str) -> str:
    """The source name a forecast model's rows carry: `open-meteo/<model>`."""
    return f"open-meteo/{model}"


def write_rows(
    conn: sqlite3.Connection,
    site_id: int,
    sources: Sequence[str],
    rows: Iterable[NightRow],
    since: str = "",
) -> None:
    """All or nothing for these sources of the site, nights and days: other sources, other sites,
    the observed weather and the nights before `since` stay."""
    marks = ", ".join("?" * len(sources))  # segnaposto-ok: the sources, the caller's constants
    replace_rows(
        conn,
        "weather_nights",
        COLUMNS,
        [astuple(r) for r in rows],
        where=f"site_id = ? AND source IN ({marks})"
        " AND (kind = ? OR (kind = ? AND night_date >= ?))",
        args=(site_id, *sources, DAY, KIND, since),
    )


def _rows(
    site: Site,
    models: Mapping[str, Mapping[str, list[Any]]],
    covered: Sequence[nights.Night],
    fetched_at: str,
    kind: str,
) -> list[NightRow]:
    """Each model's nights, or days by `kind`, that carry a value, with each hour's sky band; the
    judgement is `view`'s, which joins the sky sources first."""
    if not covered:
        return []
    sky = nights.sky(site.latitude, site.longitude, covered)
    tz = zoneinfo.ZoneInfo(cast("str", site.timezone))  # `refresh` returned before without one
    rows = []
    for model, series in models.items():
        for night, pairs in covered:
            hours = nights.hours(series, pairs, tz, sky=sky)
            if not nights.empty(hours):
                rows.append(
                    NightRow(
                        site.id,
                        night,
                        kind,
                        source_of(model),
                        fetched_at,
                        nights.hours_json(hours),
                        None,
                    )
                )
    return rows


def refresh(
    conn: sqlite3.Connection,
    site: Site | None,
    *,
    fetch: net.Fetch | None = None,
    now: datetime | None = None,
) -> Status:
    """Asks the forecast for the site and writes it; a code says how it went. A silent or nightless
    answer deletes nothing: the previous forecast stays with its time."""
    if site is None:
        return Outcome.NO_SITE
    zone, moment = site.timezone, now or datetime.now(UTC)
    # a zone this machine's tzdata does not know has no night either
    current = night_date(iso_z(moment), zone) if zone else None
    if zone is None or current is None:
        return Outcome.NO_TIMEZONE
    answer = net.ask(fetch or _fetch, openmeteo.forecast_url(site.latitude, site.longitude))
    if answer is None:
        return net.Failure.UNREACHABLE  # `net` already logged the silence
    try:
        times, models = openmeteo.parse(answer)
    except openmeteo.BadAnswerError:
        log.info("meteo: il servizio non ha risposto una previsione")
        return Outcome.BAD_ANSWER
    # Whole nights only: beyond the model's horizon, better no night than half a night.
    covered = nights.covered(zone, times, current, whole=True)
    if not covered:
        log.info("meteo: la risposta non porta nessuna notte intera")
        return Outcome.BAD_ANSWER
    arrived = iso_z(now or datetime.now(UTC))
    rows = _rows(site, models, covered, arrived, KIND)
    if not rows:
        log.info("meteo: la risposta porta solo ore vuote")
        return Outcome.BAD_ANSWER
    today = moment.astimezone(zoneinfo.ZoneInfo(zone)).date().isoformat()
    days = nights.covered(zone, times, today, whole=True, window=day_window)
    rows += _rows(site, models, days, arrived, DAY)
    write_rows(conn, site.id, [source_of(m) for m in openmeteo.MODELS], rows)
    return Outcome.OK


class Cadence:
    """When the background round is due: at once for a new or changed home site, then every
    `every_s`, sooner after a failure. A site without timezone is not hurried like a failure."""

    def __init__(self, every_s: float) -> None:
        """Sets the interval between rounds; nothing done yet, so the first round is due."""
        self.every_s = every_s
        self._done_for: tuple[Any, ...] | None = None
        self._next = 0.0

    def due(self, site: Site | None, now: float) -> TypeGuard[Site]:
        """Whether a round is due: the home site is new or changed, or its time has come."""
        if site is None:
            return False
        return self._key(site) != self._done_for or now >= self._next

    def done(self, site: Site, outcome: Status, now: float) -> None:
        """Records a round for the site; the next is due after the interval, sooner after a
        failure."""
        self._done_for = self._key(site)
        wait = (
            self.every_s
            if outcome in (Outcome.OK, Outcome.NO_TIMEZONE)
            else min(self.every_s, RETRY_S)
        )
        self._next = now + wait

    @staticmethod
    def _key(site: Site) -> tuple[Any, ...]:
        """The site's identity for the cadence: id, coordinates and zone."""
        return (site.id, site.latitude, site.longitude, site.timezone)
