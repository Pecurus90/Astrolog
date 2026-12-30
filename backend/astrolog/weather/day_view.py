"""A site's forecast days as the Meteo reads them for the Sun: the whole hours from sunrise to
sunset on the night's Transparency, the good ones, their best seeing (meteo.md, "Il Sole")."""

import json
import sqlite3
from collections.abc import Sequence
from dataclasses import asdict
from datetime import datetime
from typing import Any

from ..clock import day_window, iso_z
from ..db.replace_table import replace_rows
from ..ephemeris import sun
from ..ephemeris.sun import Sky
from ..levels import MoonRule, Verdict
from ..site_of import Site
from . import forecast, joined, judge, score, verdict
from .verdict import Hour

# `weather_day_view` columns, in order.
COLUMNS = ("site_id", "day_date", "model", "over_at", "hours_json", "summary_json")


def window(hours: Sequence[Hour]) -> list[Hour]:
    """The whole hours with the Sun up, from their start to the next one's: 07:26 begins at 08. A
    day with none keeps the hours it touches; empty where the Sun never rises."""
    after = [*hours[1:], hours[-1]] if hours else []
    whole = [h for h, n in zip(hours, after, strict=True) if h.sky == n.sky == Sky.DAY]
    return whole or [h for h in hours if h.down_share < 1]


def shown(hours: Sequence[Hour]) -> list[Hour]:
    """The hours the page draws: from the one before the civil dawn to the one after the dusk."""
    light = [i for i, h in enumerate(hours) if h.sky in (Sky.DAY, Sky.CIVIL)]
    return list(hours[max(light[0] - 1, 0) : light[-1] + 2]) if light else []


def _good_runs(day: Sequence[Hour], after: dict[str, str]) -> list[judge.Span]:
    """Each unbroken run of good hours, in time order."""
    return judge.runs(day, lambda h: Verdict.GO if _is_good(h) else None, after)


def _best_seeing(good: Sequence[Hour], after: dict[str, str]) -> dict[str, Any] | None:
    """The good hour with the steadiest air, the earliest at the same number; None without any."""
    known = [h for h in good if h.values.get("seeing_arcsec") is not None]
    if not known:
        return None
    best = min(known, key=lambda h: h.values["seeing_arcsec"])
    since, until, _ = verdict.when([best], lambda _: True, after)
    return {
        "since": since,
        "until": until,
        "arcsec": judge.shown_values(best.values)["seeing_arcsec"],
    }


def _word(h: Hour) -> Verdict | None:
    """The hour's word on the night's thresholds, from the number written."""
    return joined.light(h)["verdict"]


def _is_good(h: Hour) -> bool:
    """Its Transparency has the word "good" of the night's verdict."""
    return _word(h) == Verdict.GO


def _best_word(day: Sequence[Hour]) -> Verdict | None:
    """The day's verdict is its best hour's (meteo.md, "Il Sole"): the Sun wants an hour, where the
    night's mean would call a clear morning before the clouds unfit."""
    said = {_word(h) for h in day}
    return next((v for v in (Verdict.GO, Verdict.MARGINAL, Verdict.NOGO) if v in said), None)


def summary_of(hours: Sequence[Hour]) -> dict[str, Any]:
    """The day's verdict, its mean Transparency, good hours and measures. As the night's, the
    verdict and the good hours need the clouds of every judged hour."""
    day, drawn = window(hours), shown(hours)
    after = {h.at: n.at for h, n in zip(hours, hours[1:], strict=False)}
    lights = [t for h in day if (t := score.transparency(h)) is not None]
    known = bool(day) and len(lights) == len(day)
    clear = sum(lights) / len(lights) if known else None
    clouds = verdict.mean_of(day, "cloud_total_pct") if known else None
    good = [h for h in day if _is_good(h)] if known else []
    scales = (judge.DAY_SCALES, judge.DAY_NEUTRAL)
    return {
        "verdict": _best_word(day) if known else None,
        "transparency": None if clear is None else score.shown_clarity(clear),
        "cloud_total_pct": clouds,
        "sky_word": verdict.sky_word(clouds),
        "cloud_shown_pct": verdict.shown_cloud_pct(clouds),
        "window_hours": len(day),
        "good_hours": len(good) if known else None,
        "good_spans": [asdict(s) for s in _good_runs(day, after)] if known else [],
        "seeing_best": _best_seeing(good, after),
        "without_aerosol": any(h.values.get("aerosol_optical_depth") is None for h in day),
        "shown_from": drawn[0].at if drawn else None,
        "shown_until": drawn[-1].at if drawn else None,
        "measures": [
            asdict(m) for m in judge.measures_over(hours, day, drawn, clouds, scales)
        ],
    }  # fmt: skip


def _marks(hours: Sequence[Hour], *, known: bool) -> joined.Marks:
    """The drawn hours, the judged ones, the good ones when the summary counts them."""
    day = window(hours)
    return joined.Marks(
        shown={h.at for h in shown(hours)},
        judged={h.at for h in day},
        clear={h.at for h in day if known and _is_good(h)},
        exposure={},
    )


def _sky_of(day: sun.SunDay, since: str | None, until: str | None) -> dict[str, Any]:
    """The Sun's times, and over the drawn hours its bands to the minute and its curve."""
    fields = {
        "sunrise": None if day.sunrise is None else day.sunrise.isoformat(timespec="seconds"),
        "sunset": None if day.sunset is None else day.sunset.isoformat(timespec="seconds"),
        "sun_up_s": day.up_s,
    }
    if since is None or until is None:
        return {**fields, "sky_bands": [], "sun_track": []}
    start, end = datetime.fromisoformat(since), datetime.fromisoformat(until)
    cut = [(max(b.starts_at, start), min(b.ends_at, end), b.kind) for b in day.bands]
    return {
        **fields,
        "sky_bands": [
            {
                "starts_at": a.isoformat(),
                "ends_at": b.isoformat(),
                "kind": kind.value,
                "judged": kind == Sky.DAY,
            }
            for a, b, kind in cut
            if a < b
        ],
        "sun_track": [
            {"at": at.isoformat(timespec="minutes"), "altitude_deg": altitude}
            for at, altitude in day.curve
            if start <= at <= end
        ],
    }


def rebuild(conn: sqlite3.Connection, site: Site, rule: MoonRule) -> None:
    """All of the site's days or none; other sites stay."""
    models = joined.model_rows(conn, site.id, forecast.DAY)
    read = [
        (r["night_date"], joined.model_of(r), hours, summary_of(hours))
        for r, hours in joined.hours_of(conn, site, forecast.DAY, models, {})
    ]
    suns, skies = {}, {}
    for day, told in {day: told for day, _, _, told in read}.items():
        # a day's hours are the same instants in every model: one Sun for all
        start, length = day_window(day, site.timezone)
        suns[day] = sun.civil_day(start, site.latitude, site.longitude, length)
        skies[day] = _sky_of(suns[day], told["shown_from"], told["shown_until"])
    rows = []
    for day, model, hours, told in read:
        said = [other["verdict"] for d, _, _, other in read if d == day]
        rows.append(
            (
                site.id,
                day,
                model,
                iso_z(suns[day].over_at),
                joined.hours_json(hours, rule, _marks(hours, known=told["good_hours"] is not None)),
                json.dumps({**told, "agreement": joined.agreement(said), **skies[day]}),
            )
        )
    replace_rows(
        conn, "weather_day_view", COLUMNS, rows, where="site_id = ?", args=(site.id,)
    )  # fmt: skip
