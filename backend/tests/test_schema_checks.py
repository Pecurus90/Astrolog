"""The schema's repeated `CHECK ... IN (...)` lists say the words of their home enum (#141): SQLite
has no enum, so the list stays in the schema and this test keeps it from drifting."""

import re
import sqlite3

from astrolog import net
from astrolog.db.connect import schema_sql
from astrolog.ephemeris import bodies
from astrolog.levels import SamplingClass, Verdict
from astrolog.orbits import fetch as orbits_fetch
from astrolog.pipeline.filters import StandardFilter
from astrolog.research import known_lists, published, register, reports
from astrolog.spine import research_events, research_plan
from astrolog.spine.body_frame import PlanetaryFilter
from astrolog.spine.frame_filter import OSC, STANDARD_ROWS
from astrolog.vocab.filters import Shooting
from astrolog.vocab.instruments import FilterSize
from astrolog.vocab.planets import PRIORITIES
from astrolog.weather import forecast

_CHECK_IN = re.compile(r"\bCHECK\s*\(\s*(\w+)\s+IN\s*\(([^)]*)\)", re.S)

# forecast's no_site/no_timezone never reach `weather_fetches`: weather/rounds.py keeps them out.
_FETCH_WEATHER = set(forecast.Outcome) - {forecast.Outcome.NO_SITE, forecast.Outcome.NO_TIMEZONE}

HOMES: dict[str, set[str]] = {
    "moon_nights.moon_level": set(Verdict),
    "pipeline_measures.tilt_level": set(Verdict),
    "pipeline_measures.sampling_class": set(SamplingClass),
    "project_measures.sampling": set(SamplingClass),
    # a median's verdict: the tilt's word or the sampling's (models_night_measures.MedianVerdict)
    "night_measures.verdict": set(Verdict) | set(SamplingClass),
    "object_measures.verdict": set(Verdict) | set(SamplingClass),
    "weather_fetches.status": _FETCH_WEATHER | set(net.Failure),
    "minor_bodies_fetch.status": set(orbits_fetch.Outcome) | set(net.Failure),
    "satellite_orbits.status": set(orbits_fetch.Outcome) | set(net.Failure),
    "solar_data.status": set(orbits_fetch.Outcome) | set(net.Failure),
    "sky_events.cloud_level": set(Verdict),
    "research_lists.status": set(orbits_fetch.Outcome) | set(net.Failure),
    "periodic_stars.kind": {x.kind for x in known_lists.LISTS.values() if x.write is None},
    "research_done.kind": {*research_events.KINDS, *research_plan.FREE},
    "research_lists.key": set(known_lists.LISTS),
    "periodic_stars.priority": set(PRIORITIES),
    "moving_targets_fetch.status": set(orbits_fetch.Outcome) | set(net.Failure),
    "register_objects.kind": set(register.Kind),
    "register_measures.state": set(published.State),
    "register_checks.status": set(orbits_fetch.Outcome) | set(net.Failure),
    "register_files.format": set(reports.Format),
    "instruments.filter_size": set(FilterSize),
    "filters.filter_size": set(FilterSize),
    "project_ahead.shooting": set(Shooting),
    "solar_projects.body": set(bodies.ALL),
    "solar_projects.filter": set(PlanetaryFilter),
    "header_aliases.standard": set(StandardFilter),
    "pipeline_filter_spellings.standard": set(StandardFilter),
    # declared subset: a filter row is a standard form or the colour matrix; "no filter" is the
    # `is_none` row, not a standard (spine/frame_filter.py)
    "filters.standard": set(STANDARD_ROWS),
}

# Words only these vocabularies use: a new column listing one must get its home above.
_MARKERS = (
    {
        "marginal",
        "nogo",
        "ideal",
        "bad_answer",
        "alert",
        "transito",
        "variabile",
        "binaries",
        "star",
        "ades_xml",
        "confirmed",
        "limited",
        "ha_oiii",
        "sii_oiii",
        "uvir",
        "neptune",
        "continuum",
    }
    | set(FilterSize)
    | set(Shooting)
)


def _checks() -> dict[str, list[str]]:
    """Every `column IN (...)` CHECK of the schema, as SQLite stores each table."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(schema_sql())
    rows = conn.execute("SELECT name, sql FROM sqlite_master WHERE type = 'table'").fetchall()
    conn.close()
    return {
        f"{table}.{column}": [w.strip().strip("'") for w in words.split(",")]
        for table, sql in rows
        for column, words in _CHECK_IN.findall(sql or "")
    }


def test_each_repeated_check_lists_the_words_of_its_home() -> None:
    checks = _checks()
    for column, home in HOMES.items():
        assert set(checks[column]) == home, column


def test_the_filters_standard_is_the_list_without_none_with_the_matrix() -> None:
    standard = set(_checks()["filters.standard"])
    assert standard == (set(StandardFilter) - {StandardFilter.NONE}) | {OSC}


def test_every_check_with_these_words_has_its_home_here() -> None:
    marked = {c for c, words in _checks().items() if set(words) & _MARKERS}
    assert marked == set(HOMES)
