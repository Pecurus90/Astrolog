"""The measures' catalogue against the schema, and why a written measure is NULL
(measure_list.py, measure_read.py, docs/domini/misure.md)."""

import re

import pytest

from astrolog import measure_read
from astrolog.db.connect import SCHEMA_PATH
from astrolog.measure_list import MEASURES, NOT_MEASURES, Table


def _columns(table: str) -> set[str]:
    body = SCHEMA_PATH.read_text(encoding="utf-8").split(f"CREATE TABLE {table} (")[1]
    body = body.split(") STRICT;")[0]
    return {m.group(1) for m in re.finditer(r"^  ([a-z_0-9]+) ", body, re.MULTILINE)} - {"CHECK"}


@pytest.mark.parametrize("table", list(Table))
def test_every_column_is_a_measure_of_the_catalogue_or_named_as_none(table: Table) -> None:
    listed = {e.key for e in MEASURES if e.table is table}
    assert listed | NOT_MEASURES[table] == _columns(table)
    assert not listed & NOT_MEASURES[table]


def test_the_catalogue_names_each_measure_once() -> None:
    keys = [e.key for e in MEASURES]
    assert len(keys) == len(set(keys))


_PX_NULL = {"outcome": "measured", "hfd_px": 2.0, "fwhm_px": None, "off_axis_px": None}


@pytest.mark.parametrize(
    ("measure", "key", "silent"),
    [
        ({**_PX_NULL, "outcome": "too_few_stars", "hfd_px": None}, "hfd_arcsec", "too_few_stars"),
        ({**_PX_NULL, "outcome": "too_few_stars"}, "fwhm_zenith_arcsec", "too_few_stars"),
        (_PX_NULL, "fwhm_zenith_arcsec", "under_5_stars"),
        (_PX_NULL, "off_axis_arcsec", "centre_or_ring_empty"),
        ({**_PX_NULL, "fwhm_px": 2.5}, "fwhm_zenith_arcsec", "no_site_time_or_centre"),
    ],
)
def test_a_sky_value_silent_from_its_pixels_says_the_pixels_reason(
    measure: dict, key: str, silent: str
) -> None:
    """A solved frame high in the sky: the arcseconds are NULL because the pixels are."""
    sky = {"solved": 1, "altitude_deg": 50.0, "airmass": 1.3}
    entry = next(e for e in MEASURES if e.key == key)
    if silent == "no_site_time_or_centre":
        sky = {**sky, "altitude_deg": None, "airmass": None}
    assert measure_read._why(entry, sky, measure) == silent


def test_below_the_horizon_only_under_it() -> None:
    entry = next(e for e in MEASURES if e.key == "hfd_zenith_arcsec")
    sky = {"solved": 1, "altitude_deg": -3.0, "airmass": None}
    assert measure_read._why(entry, sky, _PX_NULL) == "below_horizon"
