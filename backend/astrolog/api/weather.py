"""The read does not compute: each night is read as `weather.view` wrote it, with the sources
joined, every measure judged and the models' agreement counted."""

import json
import sqlite3
from dataclasses import asdict
from datetime import UTC, date, datetime
from typing import Final, Literal, cast

from fastapi import APIRouter, Depends

from .. import net
from ..clock import in_zone, night_date, now_iso
from ..db import config
from ..db.transaction import transaction
from ..site_of import Site, home_site, home_tonight
from ..spine import project_tonight
from ..vocab.bodies import name_in
from ..weather import fetches, forecast, judge, meteoblue, openmeteo, rounds, sky, view
from .deps import get_db
from .models_tonight import NextGoodNightOut
from .models_weather import (
    JudgedCode,
    KeyStatus,
    MeteoblueKeyIn,
    MeteoblueKeyOut,
    RefreshStatus,
    WeatherBriefOut,
    WeatherDayOut,
    WeatherNightOut,
    WeatherOut,
    WeatherRefreshOut,
    WeatherRequestOut,
    WeatherScaleOut,
    WeatherSeeingOut,
    WeatherSourceOut,
    WeatherStepOut,
)

router = APIRouter(prefix="/api/v1", tags=["weather"])

# A site's forecast nights of one model from a night on: hours and summary, in date order.
_NIGHTS = (
    "SELECT night_date, hours_json, summary_json FROM weather_view"
    " WHERE site_id = ? AND model = ? AND night_date >= ? ORDER BY night_date"
)
# A site's forecast days of one model still going or to come at an instant, in date order.
_DAYS = (
    "SELECT day_date, hours_json, summary_json FROM weather_day_view"
    " WHERE site_id = ? AND model = ? AND over_at > ? ORDER BY day_date LIMIT ?"
)
# How a day is called by its distance from today at the site.
_RELATIVE: dict[int, Literal["today", "tomorrow"]] = {0: "today", 1: "tomorrow"}
# When a site's nights of one kind were last fetched from the sources matching a pattern.
_LAST_FETCHED = (
    "SELECT MAX(fetched_at) FROM weather_nights WHERE site_id = ? AND kind = ? AND source LIKE ?"
)
_SKY_SOURCES = ", ".join("?" * len(sky.ALL_SOURCES))  # segnaposto-ok: the sources, constants
# Per sky source, its last fetch of a site's nights from a night on.
_ARRIVED = (
    "SELECT source, MAX(fetched_at) AS fetched_at FROM weather_nights"  # noqa: S608
    f" WHERE site_id = ? AND kind = ? AND source IN ({_SKY_SOURCES}) AND night_date >= ?"
    " GROUP BY source ORDER BY source"
)

# [P docs/domini/meteo.md: three full nights] no source says from which day an hourly forecast
# stops being worth reading.
FULL_NIGHTS = 3
# [P docs/domini/meteo.md] the current night and the six after; one more sometimes comes, not shown
MAX_NIGHTS = 7


def _scales(conn: sqlite3.Connection) -> list[WeatherScaleOut]:
    """The Moon's steps are the settings' rule, the others fixed: a lookup, not a computation."""
    return [
        WeatherScaleOut(
            code=cast(JudgedCode, s.code),
            steps=[WeatherStepOut(**asdict(x)) for x in s.steps],
            lower_is_worse=s.lower_is_worse,
        )
        for s in judge.scales(config.moon_rule(config.read(conn)))
    ]


def _night(row: sqlite3.Row, rank: int, language: str) -> WeatherNightOut:
    """A forecast night for the API: hourly in the first full nights, then a trend without hours,
    usable hours, upper wind, events, setups, measures but the Moon; planets named in `language`."""
    summary = json.loads(row["summary_json"])
    summary["events"] = [
        {**e, "body_name": name_in(e["body"], language) if e.get("body") else None}
        for e in summary.get("events", [])
    ]
    if rank >= FULL_NIGHTS:
        # the trend carries nothing read from the forecast's hours; the Moon is an ephemeris
        summary.update(
            measures=[m for m in summary["measures"] if m["code"] == "moon"],
            usable_hours=None,
            usable_since=None,
            usable_until=None,
            wind_700hpa_kmh=None,
            wind_700hpa_tenths=None,
            events=[],
            setups=[],
        )
        return WeatherNightOut(night=row["night_date"], trend=True, hours=[], **summary)
    return WeatherNightOut(
        night=row["night_date"], trend=False, hours=json.loads(row["hours_json"]), **summary
    )


def _day(row: sqlite3.Row, rank: int, today: date) -> WeatherDayOut:
    """A forecast day for the API: hourly in the first full days, then a trend as the nights'."""
    summary = json.loads(row["summary_json"])
    trend = rank >= FULL_NIGHTS
    if trend:
        summary.update(measures=[], good_hours=None, good_spans=[], seeing_best=None)
    ahead = (date.fromisoformat(row["day_date"]) - today).days
    return WeatherDayOut(
        day=row["day_date"],
        relative=_RELATIVE.get(ahead),
        trend=trend,
        hours=[] if trend else json.loads(row["hours_json"]),
        **summary,
    )


def _days(conn: sqlite3.Connection, home: Site, model: str) -> list[WeatherDayOut]:
    """The days not over yet: today until its sunset, then the next."""
    now = now_iso()
    today = cast("datetime", in_zone(now, home.timezone)).date()
    rows = conn.execute(_DAYS, (home.id, model, now, MAX_NIGHTS)).fetchall()
    return [_day(r, i, today) for i, r in enumerate(rows)]


def _last_request(conn: sqlite3.Connection, site_id: int) -> WeatherRequestOut | None:
    """The site's last forecast request: when it was tried and how it went; None if never."""
    last = fetches.last(conn, site_id, fetches.Source.FORECAST)
    return (
        None if last is None else WeatherRequestOut(at=last["attempted_at"], status=last["status"])
    )


def _seeing(conn: sqlite3.Connection, site_id: int, arrived: dict[str, str]) -> WeatherSeeingOut:
    """Meteoblue's last attempt only with a key: it is what lets the page say why there is no
    seeing."""
    seeing_source = "meteoblue" if "meteoblue" in arrived else None
    key = bool(config.read(conn).meteoblue_key)
    last = meteoblue.last_attempt(conn, site_id) if key else None
    return WeatherSeeingOut(
        key=key, source=seeing_source, meteoblue=last["status"] if last else None
    )


@router.get("/weather", response_model=WeatherOut)
def weather(conn: sqlite3.Connection = Depends(get_db)) -> WeatherOut:
    """The coming nights of the home site, from the model chosen in the preferences, as the
    forecast wrote them: changing model is reading another row.

    Without a home site `site` is `null` and there are no nights; with a site whose time zone is
    missing or unknown, `missing` is `no_timezone`.

    **Three full nights, then a trend**: from the fourth (`trend`) only the verdict, the clouds,
    the dark hours and the agreement, without usable hours, measures, hours or upper wind. Seeing
    comes only from Meteoblue: an hour it does not cover stays empty. `scales` are the thresholds
    the judgement used, for the page to draw.

    **`days` are the same forecast for the Sun**, three full and then a trend: today until its
    sunset, then the next; where the Sun does not rise a day has no judged hour."""
    prefs = config.read(conn)
    chosen, language = prefs.weather_model, prefs.language
    empty = WeatherOut(
        site=None,
        missing=None,
        model=chosen,
        models=list(openmeteo.MODELS),
        fetched_at=None,
        last_request=None,
        full_nights=FULL_NIGHTS,
        retry_s=forecast.RETRY_S,
        seeing=WeatherSeeingOut(
            key=bool(config.read(conn).meteoblue_key), source=None, meteoblue=None
        ),
        sources=[],
        scales=_scales(conn),
        nights=[],
        days=[],
        opens=cast("Literal['deep_sky', 'sun']", prefs.weather_opens),
    )
    home = home_site(conn)
    if home is None:
        return empty
    current = night_date(now_iso(), home.timezone) if home.timezone else None
    if current is None:
        return empty.model_copy(update={"site": home.name, "missing": forecast.Outcome.NO_TIMEZONE})
    rows = conn.execute(_NIGHTS, (home.id, chosen, current)).fetchall()
    arrived = {
        r["source"]: r["fetched_at"]
        for r in conn.execute(_ARRIVED, (home.id, forecast.KIND, *sky.ALL_SOURCES, current))
    }
    return empty.model_copy(
        update={
            "site": home.name,
            "fetched_at": conn.execute(
                _LAST_FETCHED, (home.id, forecast.KIND, forecast.source_of("%"))
            ).fetchone()[0],
            "nights": [_night(r, i, language) for i, r in enumerate(rows[:MAX_NIGHTS])],
            "days": _days(conn, home, chosen),
            "seeing": _seeing(conn, home.id, arrived),
            "last_request": _last_request(conn, home.id),
            "sources": [WeatherSourceOut(source=f, fetched_at=q) for f, q in arrived.items()],
        }
    )


def weather_round(conn: sqlite3.Connection, site: Site | None) -> forecast.Status:
    """A weather round, then each running project's exposure tonight on the new hours: the
    weather does not know the spine (pyproject, the layers), so the two meet here."""
    status = rounds.refresh(conn, site)
    if status not in (forecast.Outcome.NO_SITE, forecast.Outcome.NO_TIMEZONE):
        project_tonight.refresh(conn, home_tonight(conn))
    return status


@router.post("/weather/refresh", response_model=WeatherRefreshOut)
def refresh(conn: sqlite3.Connection = Depends(get_db)) -> WeatherRefreshOut:
    """Asks for the forecast now. If the service is silent the previous one stays, and the reply
    says why."""
    home = home_site(conn)
    status = weather_round(conn, home)
    return WeatherRefreshOut(status=cast(RefreshStatus, status))


def brief_of(conn: sqlite3.Connection, site_id: int, night: str) -> WeatherBriefOut | None:
    """One night's summary from the chosen model, as written; Tonight reads it."""
    s = summary_of(conn, site_id, night)
    return None if s is None else WeatherBriefOut(**s)


def summary_of(conn: sqlite3.Connection, site_id: int, night: str) -> dict | None:
    """The one reading of a night's summary from the chosen model (Tonight, the Piano della
    notte); None without the night or before its summary is written."""
    chosen = config.read(conn).weather_model
    row = conn.execute(_NIGHTS + " LIMIT 1", (site_id, chosen, night)).fetchone()
    if row is None or row["night_date"] != night:
        return None
    s = json.loads(row["summary_json"])
    return s if "dark_s" in s else None


def next_good_of(conn: sqlite3.Connection, site_id: int, night: str) -> NextGoodNightOut | None:
    """After `night`, the first of the Meteo's nights judged `go`, as written: a choice among
    written verdicts, nothing computed."""
    prefs = config.read(conn)
    rows = conn.execute(_NIGHTS, (site_id, prefs.weather_model, night)).fetchall()[:MAX_NIGHTS]
    for rank, row in enumerate(rows):
        shown = _night(row, rank, prefs.language)
        if shown.night == night or shown.verdict != "go":
            continue
        seconds = None if shown.trend else shown.exposure_s
        return NextGoodNightOut(night=shown.night, exposure_s=seconds)
    return None


REMOVED: Final = "removed"  # the Meteoblue key's status once the user removed it


def _same_key_status(conn: sqlite3.Connection, key: str) -> KeyStatus | None:
    """The key already saved, last heard ok or limited: nothing to ask, the brake stays."""
    if key != config.read(conn).meteoblue_key:
        return None
    home = home_site(conn)
    last = meteoblue.last_attempt(conn, home.id) if home is not None else None
    status = last["status"] if last is not None else forecast.Outcome.OK
    return cast(KeyStatus, status) if status in (forecast.Outcome.OK, net.Failure.LIMITED) else None


@router.put("/weather/meteoblue-key", response_model=MeteoblueKeyOut)
def put_meteoblue_key(
    body: MeteoblueKeyIn, conn: sqlite3.Connection = Depends(get_db)
) -> MeteoblueKeyOut:
    """Tries the key on the account and saves it, or removes it when it is sent empty. A pasted key
    carries spaces and line breaks along: an invisible character at the end would give a refusal
    nobody can explain, so they are trimmed.

    **A key the account does not recognise is not saved**, and the hint stays the previous key's:
    saving it would mean finding out only at the next round, with seeing that does not arrive and
    no idea why. `limited` (429: credits or requests run out) is a key the account knows: saved,
    asked again after the minimum gap. **A new key is used at once**: the previous seeing and the
    last attempt are forgotten, and the weather round starts now instead of after Meteoblue's
    minimum gap (`meteoblue.MIN_GAP_H`). **The same key saved again** asks nothing and keeps the
    brake, unless its last round failed otherwise. Only the hint (`config.hint`) comes out."""
    trimmed = (body.key or "").strip()
    if not trimmed:
        with transaction(conn):
            config.write(conn, "meteoblue_key", None)
            meteoblue.forget(conn, now=datetime.now(UTC))
            home = home_site(conn)
            if home is not None:
                view.rebuild(conn, home)
        return MeteoblueKeyOut(status=REMOVED, hint=None)
    kept = _same_key_status(conn, trimmed)
    if kept is not None:
        return MeteoblueKeyOut(status=kept, hint=config.hint(trimmed))
    outcome = meteoblue.check_key(trimmed)
    if outcome not in (forecast.Outcome.OK, net.Failure.LIMITED):
        return MeteoblueKeyOut(
            status=cast(KeyStatus, outcome), hint=config.hint(config.read(conn).meteoblue_key)
        )
    now = datetime.now(UTC)
    home = home_site(conn)
    with transaction(conn):
        config.write(conn, "meteoblue_key", trimmed)
        meteoblue.forget(conn, now=now)
        if outcome == net.Failure.LIMITED and home is not None:
            meteoblue.record(conn, home.id, outcome, now)  # asking now would be refused again
    if home is not None and outcome == forecast.Outcome.OK:
        weather_round(conn, home)
    return MeteoblueKeyOut(status=cast(KeyStatus, outcome), hint=config.hint(trimmed))
