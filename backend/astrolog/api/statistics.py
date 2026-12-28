"""Statistics (docs/domini/statistiche.md): a site's years beside each other. The nights' figures
are written by who writes; here they are picked and summed, as `year.py` does."""

import datetime as dt
import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from ..clock import night_date, now_iso
from ..site_of import home_tonight
from ..spine import stats_facts, stats_quality, stats_seasons, stats_year
from ..spine.stats_facts import Facts, StatsSite
from ..spine.stats_quality import QualityMeasure, StatsQuality
from ..spine.stats_seasons import SeasonMeasure, StatsSeasons
from ..units import bortle_of, bortle_to_propose
from ..weather import history
from .deps import get_db
from .models_statistics import StatisticsOut, StatsBortle, StatsChoices, StatsChosen

router = APIRouter(prefix="/api/v1/statistics", tags=["statistics"])

# A calendar year among the page's choices.
_Year = Annotated[int | None, Query(ge=1900, le=9999)]  # [T]
_Id = Annotated[int | None, Query(ge=1)]  # A site or a setup among the page's choices.
# A site's measured sky, the class it has and the proposal the user left
_SKY = """
SELECT m.nights, m.months, m.sqm, s.sky_sqm, d.bortle AS dismissed
FROM sites s LEFT JOIN site_sky_measures m ON m.site_id = s.id
LEFT JOIN site_sky_dismissed d ON d.site_id = s.id WHERE s.id = ?
"""


def _clock(conn: sqlite3.Connection, site: StatsSite | None) -> stats_facts.Clock:
    """Tonight at the site, and the last night old enough for the archive."""
    today = home_tonight(conn)
    if site is not None:
        zone = conn.execute("SELECT timezone FROM sites WHERE id = ?", (site.id,)).fetchone()[0]
        said = night_date(now_iso(), zone) if zone else None
        today = dt.date.fromisoformat(said) if said else today
    return stats_facts.Clock(today, history.last_due(today))


def _facts(conn: sqlite3.Connection, sites: list[StatsSite], wanted: int | None) -> Facts:
    """The asked site, or home, or the most used; 404 for a site without nights."""
    site = next((s for s in sites if wanted in (None, s.id)), None)
    if site is None:
        raise HTTPException(status_code=404, detail={"code": "site_without_nights"})
    return stats_facts.of(conn, site, history.KIND, _clock(conn, site))


def _years(
    facts: Facts, year: int | None, compare: int | None, *, every: bool, alone: bool
) -> tuple[int | None, int | None]:
    """The year asked or the last with nights; beside it the one asked or the one before."""
    if every:
        return None, None
    shown = next((y for y in facts.years if y == year), facts.years[-1])
    beside = next((y for y in facts.years if y == compare), shown - 1)
    if alone or beside == shown or beside not in facts.years:
        return shown, None
    return shown, beside


def _rig(facts: Facts, rig: int | None) -> int | None:
    """A setup the site does not know is every setup."""
    return next((r.id for r in facts.rigs if r.id == rig), None)


@router.get("", response_model=StatisticsOut)
def statistics(  # noqa: PLR0913 - one parameter per choice of the page
    site: _Id = None,
    year: _Year = None,
    every_year: bool = False,
    compare: _Year = None,
    no_compare: bool = False,
    rig: _Id = None,
    calendar_year: _Year = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> StatisticsOut:
    """A site's year at a glance, its calendar, hours, filters, setups and sky, beside another year.

    Every choice may be left out: the home site, the last year with nights, the one before it,
    every setup. While the year is not over the compared one stops on the same day (`same_day`).
    `every_year` shows them together, and `calendar_year` says which one the calendar draws.
    404 `site_without_nights`: the asked site has no nights."""
    sites = stats_facts.sites(conn)
    if not sites and site is None:
        today = _clock(conn, None).today.isoformat()
        empty = StatsChoices(sites=[], years=[], rigs=[], today=today)
        return StatisticsOut(choices=empty, measured=False, rigs=[])
    facts = _facts(conn, sites, site)
    shown, beside = _years(facts, year, compare, every=every_year, alone=no_compare)
    one = _rig(facts, rig)
    drawn = shown or next((y for y in facts.years if y == calendar_year), facts.years[-1])
    return StatisticsOut(
        choices=StatsChoices(
            sites=sites, years=facts.years, rigs=facts.rigs, today=facts.clock.today.isoformat()
        ),
        chosen=StatsChosen(site=facts.site.id, year=shown, compare=beside, rig=one),
        measured=bool(facts.measures),
        glance=stats_year.glance(facts, shown, beside, one),
        calendar=stats_year.calendar_of(facts, drawn, one),
        volumes=stats_year.volumes(facts, shown, beside, one),
        filters=stats_year.filters(conn, facts, shown, one),
        rigs=stats_year.setups(facts, shown, one),
        sky=stats_quality.sky(conn, facts, shown),
        bortle=_bortle(conn, facts.site.id),
    )


def _bortle(conn: sqlite3.Connection, site: int) -> StatsBortle:
    """The class the measures say, with the site page's rule for proposing it."""
    row = conn.execute(_SKY, (site,)).fetchone()
    return StatsBortle(
        bortle=bortle_of(row["sqm"]),
        nights=row["nights"] or 0,
        months=row["months"] or 0,
        propose=bortle_to_propose(row["sqm"], row["sky_sqm"], row["dismissed"]),
    )


@router.get("/quality", response_model=StatsQuality)
def quality(  # noqa: PLR0913 - one parameter per choice of the card
    measure: QualityMeasure = "fwhm",
    site: _Id = None,
    year: _Year = None,
    every_year: bool = False,
    compare: _Year = None,
    no_compare: bool = False,
    rig: _Id = None,
    by_setup: bool = False,
    first: _Id = None,
    second: _Id = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> StatsQuality:
    """One measure of the frames, a point per night and setup with its quartiles, FWHM and HFD at
    the zenith. Two years overlap on the day of the year; with `by_setup` two setups of the same
    period do, `first` and `second` or the two most used, and `rig` does not count.
    404 `site_without_nights`."""
    facts = _facts(conn, stats_facts.sites(conn), site)
    shown, beside = _years(facts, year, compare, every=every_year, alone=no_compare)
    asked = stats_quality.Asked(
        key=stats_quality.KEYS[measure], year=shown, other=beside, rig=_rig(facts, rig),
        by_setup=by_setup, first=first, second=second,
    )  # fmt: skip
    return stats_quality.quality(facts, asked)


@router.get("/seasons", response_model=StatsSeasons)
def seasons(
    measure: SeasonMeasure = SeasonMeasure.NIGHTS,
    site: _Id = None,
    rig: _Id = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> StatsSeasons:
    """One measure in every month of every year, with the months' means and the four
    meteorological seasons (winter carries the December before). The sky's measures count every
    night with its weather, the frames' only those shot; an empty cell says why.
    404 `site_without_nights`."""
    facts = _facts(conn, stats_facts.sites(conn), site)
    return stats_seasons.seasons(facts, measure, _rig(facts, rig))
