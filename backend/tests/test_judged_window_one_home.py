"""Issue #141: the window the verdict judged is written by the backend, hour by hour and band by
band; the page reads the flag instead of rebuilding the window from the sky names."""

import json
from datetime import UTC, datetime

from astrolog.site_of import Site
from astrolog.weather import forecast, view
from test_weather_forecast import Finto, db, risposta  # noqa: F401 - `db` e' una fixture


def _night(conn, site: Site, night: str) -> tuple[list[dict], dict]:
    row = conn.execute(
        "SELECT hours_json, summary_json FROM weather_view"
        " WHERE model = 'best_match' AND night_date = ?",
        (night,),
    ).fetchone()
    return json.loads(row["hours_json"]), json.loads(row["summary_json"])


def test_hours_and_bands_say_whether_the_verdict_judged_them(db) -> None:  # noqa: F811
    """London, end of June: no astronomical dark, the window is the Sun below -12 (ADR 0035). The
    judged hours are the astronomical ones, the judged bands the astronomical twilight."""
    london = Site(1, "Londra", 51.5, -0.12, "Europe/London", None)
    now = datetime(2026, 6, 28, 12, 0, tzinfo=UTC)
    forecast.refresh(db, london, fetch=Finto(risposta(inizio="2026-06-28T00:00")), now=now)
    view.rebuild(db, london)
    hours, summary = _night(db, london, "2026-06-29")
    assert summary["window"] == "nautical"
    assert {h["sky"] for h in hours if h["judged"]} == {"astronomical"}
    assert any(h["sky"] == "nautical" and not h["judged"] for h in hours)
    judged = {b["kind"] for b in summary["sky_bands"] if b["judged"]}
    assert judged == {"astronomical"}
