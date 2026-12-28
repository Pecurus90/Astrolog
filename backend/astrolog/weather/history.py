"""Observed weather from the Open-Meteo archive: the nights you shot first (`step`), then the other
nights of their years (`fill`, for Statistics). One call per round, one site, at most a year."""

import json
import logging
import sqlite3
import zoneinfo
from collections.abc import Mapping
from dataclasses import asdict, astuple, dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

from .. import net
from ..clock import iso_z, night_date
from ..db.night_weather import GIVEN_UP, OF_THE_NIGHT
from ..pipeline import setup_gusts
from . import fetches, nights, openmeteo, score, verdict
from .fetches import Source
from .forecast import COLUMNS, NightRow, Outcome, Status

log = logging.getLogger(__name__)

URL = "https://archive-api.open-meteo.com/v1/archive"  # Open-Meteo's archive of observed weather
KIND = "observed"  # `weather_nights.kind` of an observed night
# [C Open-Meteo: ERA5 joins five days later, final only then]
# https://open-meteo.com/en/docs/historical-weather-api
DELAY_DAYS = 5
MAX_DAYS = 366  # [T] one call, at most a year

# The forecast's quantities without the upper wind and the visibility: the archive has neither.
VARIABLES = {k: v for k, v in openmeteo.VARIABLES.items() if "hPa" not in k and k != "visibility"}

# The real call, named in this module so tests replace it here.
_fetch = net.fetch
# module level: mutmut changes the case of text in functions, and a log line is read by nobody

_GUSTS_FALLEN = "meteo: raffiche dei setup non riscritte"  # Log: setup gusts not rewritten.

# Nights shot at a site with a zone, with no observed weather and not given up, by site and date.
_MISSING = f"""
SELECT n.site_id, n.night_date, s.latitude, s.longitude, s.timezone
FROM nights n JOIN sites s ON s.id = n.site_id
WHERE s.timezone IS NOT NULL AND NOT {GIVEN_UP} AND NOT EXISTS (
  SELECT 1 FROM weather_nights w WHERE {OF_THE_NIGHT}
)
ORDER BY n.site_id, n.night_date
"""  # noqa: S608 - a constant fragment

# The other nights of a site, from its first one, in the years it has nights: a good night you did
# not shoot (ADR 0024). ERA5 starts in 1940. The shot ones stay to `step`, that redoes the gusts.
_EVERY = f"""
WITH RECURSIVE n(site_id, night_date, ends) AS (
  SELECT y.site_id, MAX(y.year || '-01-01', f.opens), MIN(y.year || '-12-31', ?)
  FROM (SELECT DISTINCT site_id, substr(night_date, 1, 4) AS year FROM nights) y
  JOIN (SELECT site_id, MIN(night_date) AS opens FROM nights GROUP BY site_id) f
    ON f.site_id = y.site_id
  WHERE y.year > '1940'
  UNION ALL
  SELECT site_id, date(night_date, '+1 day'), ends FROM n WHERE night_date < ends
)
SELECT n.site_id, n.night_date, s.latitude, s.longitude, s.timezone
FROM n JOIN sites s ON s.id = n.site_id
WHERE n.night_date <= n.ends AND s.timezone IS NOT NULL AND NOT {GIVEN_UP} AND NOT EXISTS (
  SELECT 1 FROM weather_nights w WHERE {OF_THE_NIGHT}
) AND NOT EXISTS (
  SELECT 1 FROM nights o WHERE o.site_id = n.site_id AND o.night_date = n.night_date
)
ORDER BY n.site_id, n.night_date
"""  # noqa: S608 - a constant fragment

# The history is final: a night already written is never touched.
_INSERT = (
    f"INSERT INTO weather_nights({', '.join(COLUMNS)})"
    f" VALUES({', '.join('?' * len(COLUMNS))}) ON CONFLICT DO NOTHING"  # segnaposto-ok: columns
)


def parse(payload: Any) -> openmeteo.Series:
    """Hourly observed quantities from the archive's answer; BadAnswerError when incomplete."""
    return openmeteo.parse_single(payload, VARIABLES)


def asked_from(night: str) -> str:
    """The first night date (noon to noon, site zone) on which the archive is asked for `night`:
    a night ends the morning after, and that morning must be five days old."""
    return (date.fromisoformat(night) + timedelta(days=DELAY_DAYS + 1)).isoformat()


def last_due(today: date) -> str:
    """The last night date the archive is asked for when tonight is `today`."""
    return (today - timedelta(days=DELAY_DAYS + 1)).isoformat()


def arrives_on(night: str, timezone: str, now: datetime | None = None) -> str | None:
    """The day a young night's weather is asked; `None` once it is due, when only the service's
    answer is missing and a date would be a promise already broken."""
    today = night_date(iso_z(now or datetime.now(UTC)), timezone)
    first = asked_from(night)
    return first if today is not None and today < first else None


def _summary_json(hours: list[verdict.Hour]) -> str:
    """The score and the clouds' okta word, written once: the Nights read them as they are."""
    summary = score.assess(hours)
    cover = summary.cloud_total_pct
    return json.dumps({**asdict(summary), "sky_word": verdict.sky_word(cover),
                       "cloud_shown_pct": verdict.shown_cloud_pct(cover)})  # fmt: skip


@dataclass(frozen=True, slots=True)
class _Round:
    """What a round asks: `alone` after a failed round of many, `skipped_through` the last night
    failed alone, passed over until the nights after it run out."""

    site: dict[str, Any]
    dates: list[str]
    alone: str | None
    skipped_through: str | None


def _missing(conn: sqlite3.Connection, walk: Source, now: datetime) -> list[sqlite3.Row]:
    """The nights a walk still lacks, by site and date: the shot ones, or the others."""
    if walk == Source.ARCHIVE:
        return conn.execute(_MISSING, (KIND,)).fetchall()
    return conn.execute(_EVERY, (now.date().isoformat(), KIND)).fetchall()


def _due_site(conn: sqlite3.Connection, walk: Source, now: datetime) -> _Round | None:
    """The first site with nights old enough for the reanalysis and no weather, and what to ask."""
    per_site: dict[int, tuple[dict[str, Any], list[str]]] = {}
    for r in _missing(conn, walk, now):
        today = night_date(iso_z(now), r["timezone"])
        if today is None or today < asked_from(r["night_date"]):
            continue
        per_site.setdefault(r["site_id"], (dict(r), []))[1].append(r["night_date"])
    for site_id, (site, dates) in per_site.items():
        attempt = fetches.last(conn, site_id, walk)
        if fetches.failed_recently(attempt, now):
            continue
        through = attempt["skipped_through"] if attempt is not None else None
        after = [d for d in dates if through is None or d > through]
        if not after:  # every night passed over: from the start again
            through, after = None, dates
        if attempt is not None and attempt["status"] != Outcome.OK and not attempt["alone_night"]:
            return _Round(site, after[:1], after[0], through)
        return _Round(site, after, None, through)
    return None


def step(
    conn: sqlite3.Connection, *, fetch: net.Fetch | None = None, now: datetime | None = None
) -> Status | None:
    """One call at most for the nights shot: the outcome, or `None` when there was nothing to ask or
    a failed round is still waiting."""
    return _walk(conn, Source.ARCHIVE, fetch, now or datetime.now(UTC))


def fill(
    conn: sqlite3.Connection, *, fetch: net.Fetch | None = None, now: datetime | None = None
) -> Status | None:
    """As `step`, for the nights without frames; its own walk, so neither stops the other."""
    return _walk(conn, Source.ARCHIVE_EVERY, fetch, now or datetime.now(UTC))


def _walk(
    conn: sqlite3.Connection, walk: Source, fetch: net.Fetch | None, moment: datetime
) -> Status | None:
    """One call of a walk: asks its next nights, writes them and how it went."""
    due = _due_site(conn, walk, moment)
    if due is None:
        return None
    site, dates = due.site, due.dates
    start = date.fromisoformat(dates[0])
    # up to the last night needed, never beyond a year: the archive refuses future days
    until = min(start + timedelta(days=MAX_DAYS - 1), date.fromisoformat(dates[-1]))
    wanted = {d for d in dates if date.fromisoformat(d) <= until}
    # a day before and two after in UTC: the night runs noon to noon in the site's timezone
    query = openmeteo.url(
        URL,
        site["latitude"],
        site["longitude"],
        VARIABLES,
        start_date=(start - timedelta(days=1)).isoformat(),
        end_date=(until + timedelta(days=2)).isoformat(),
    )
    answer, failure = net.ask_why(fetch or _fetch, query)
    outcome = failure or _write(conn, site, wanted, answer, moment)
    fetches.record(conn, site["site_id"], walk, outcome, moment)
    failed_alone = due.alone is not None and outcome != Outcome.OK
    through = due.alone if failed_alone else due.skipped_through
    fetches.record_pass(conn, site["site_id"], walk, due.alone, through)
    if due.alone is not None and outcome == Outcome.BAD_ANSWER:
        _count_refusal(conn, site, due.alone, moment)
    # new hours of gust reach the setups' limits: only those of the nights shot
    if outcome == Outcome.OK and walk == Source.ARCHIVE:
        try:
            setup_gusts.rebuild(conn)
        except Exception:  # the history is written: the round did not fall
            log.warning(_GUSTS_FALLEN, exc_info=True)
    return outcome


# Counts one more day the archive had nothing for a night, at most once a day.
_REFUSED = """
INSERT INTO weather_missing(site_id, night_date, failed_days, last_failed_on) VALUES(?, ?, 1, ?)
ON CONFLICT(site_id, night_date) DO UPDATE SET failed_days = failed_days + 1,
  last_failed_on = excluded.last_failed_on WHERE last_failed_on <> excluded.last_failed_on
"""


def _count_refusal(
    conn: sqlite3.Connection, site: Mapping[str, Any], night: str, now: datetime
) -> None:
    """The archive answered and had nothing for the night alone: one more day, once a day."""
    today = night_date(iso_z(now), site["timezone"])
    conn.execute(_REFUSED, (site["site_id"], night, today))


def _write(
    conn: sqlite3.Connection,
    site: Mapping[str, Any],
    wanted: set[str],
    answer: Any,
    now: datetime,
) -> Outcome:
    """Writes each wanted night the answer covers whole, hours and summary; else BAD_ANSWER."""
    try:
        times, series = parse(answer)
    except openmeteo.BadAnswerError:
        log.info("meteo: l'archivio non ha risposto una serie", extra={"site_id": site["site_id"]})
        return Outcome.BAD_ANSWER
    covered = [
        n
        for n in nights.covered(site["timezone"], times, min(wanted), whole=True)
        if n[0] in wanted
    ]
    if not covered:
        log.info("meteo: l'archivio non copre le notti chieste", extra={"site_id": site["site_id"]})
        return Outcome.BAD_ANSWER
    sky = nights.sky(site["latitude"], site["longitude"], covered)
    tz = zoneinfo.ZoneInfo(site["timezone"])
    fetched_at = iso_z(now)
    rows = []
    for night, pairs in covered:
        hours = nights.hours(series, pairs, tz, sky=sky)
        rows.append(
            NightRow(
                site["site_id"],
                night,
                KIND,
                Source.ARCHIVE,
                fetched_at,
                nights.hours_json(hours),
                _summary_json(hours),
            )
        )
    conn.executemany(_INSERT, [astuple(r) for r in rows])
    return Outcome.OK
