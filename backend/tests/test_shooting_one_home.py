"""Issue #141, group 1, "Tipo di ripresa": one Python function writes the kind (ADR 0034), ING rule
of factory (TN 127): broadband under the limit, past it narrowband only while the Moon is up."""

import json
from datetime import UTC, datetime

import pytest

from astrolog.levels import MoonRule, broadband_dark_s
from astrolog.site_of import Site
from astrolog.spine.nights import shooting_of
from astrolog.vocab.filters import Shooting, shooting
from astrolog.weather import forecast, view
from test_weather_forecast import Finto, db, risposta  # noqa: F401 - `db` e' una fixture

RULE = MoonRule()
DARK, MOONLESS = 8 * 3600, 3 * 3600


@pytest.mark.parametrize(
    ("lit", "moonless", "kind"),
    [
        (10, MOONLESS, Shooting.BROADBAND),  # dark time
        (50, MOONLESS, Shooting.BROADBAND),  # grey time: broadband still, at its limit
        (70, MOONLESS, Shooting.MIXED),  # bright, Moon up part of the dark
        (70, 0, Shooting.NARROWBAND),  # bright, Moon up all the dark
        (70, DARK, Shooting.BROADBAND),  # bright, Moon down all the dark
    ],
)
def test_the_kind_follows_the_ing_rule(lit: float, moonless: int, kind: Shooting) -> None:
    broad = broadband_dark_s(lit, DARK, moonless, RULE)
    assert shooting(broad, DARK - broad) == kind


def test_no_dark_no_kind() -> None:
    assert shooting(0, 0) is None


def test_the_nights_page_at_half_moon_says_broadband_as_tonight() -> None:
    """Luna al 50% col buio senza Luna piu' corto del buio: Notti e Progetti dicevano 'misto'."""
    row = {"id": 1, "dark_s": DARK, "moonless_dark_s": MOONLESS, "illumination_pct": 50}
    said = shooting_of([row], RULE)[1]  # type: ignore[list-item]
    assert said["kind"] == "broadband"
    assert said["broadband_hours"] == 8.0


def test_a_meteo_night_without_astronomical_dark_has_its_kind_in_the_nautical_dark(db) -> None:  # noqa: F811
    """London, end of June: no astronomical dark, the Meteo judges the nautical (ADR 0035); the
    full Moon up there still says its kind, as the Moon line did before."""
    london = Site(1, "Londra", 51.5, -0.12, "Europe/London", None)
    now = datetime(2026, 6, 28, 12, 0, tzinfo=UTC)
    forecast.refresh(db, london, fetch=Finto(risposta(inizio="2026-06-28T00:00")), now=now)
    view.rebuild(db, london)
    row = db.execute(
        "SELECT summary_json FROM weather_view WHERE model = 'best_match' AND night_date = ?",
        ("2026-06-29",),
    ).fetchone()
    summary = json.loads(row["summary_json"])
    assert summary["window"] == "nautical"
    assert summary["shooting"] is not None
