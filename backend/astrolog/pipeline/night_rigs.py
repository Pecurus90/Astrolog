"""The nights per setup, for Statistics (ADR 0024): hours by object and filter, measures at the
zenith, sky brightness by Moon and hour. Written with `night_measures`, on the same frames."""

import sqlite3
from collections import defaultdict
from collections.abc import Iterable

from ..clock import in_zone
from ..db.replace_table import replace_rows
from ..measure_list import RigMeasure
from ..twilight import ASTRO_DEG
from ..units import median_of, quantile
from .site_sky import MOON_BELOW_DEG, SKY_LOW_DEG

# A zenith measure and the one it comes from: with the second alone the airmass is missing.
_RAW = {RigMeasure.FWHM: "fwhm_arcsec", RigMeasure.HFD: "hfd_arcsec"}

# One night's frames of a setup on an object with a filter; any of the three may be unknown.
SHOT_COLUMNS = (
    "night_id", "rig_id", "object_id", "filter_id", "frames", "integration_s", "untimed",
)  # fmt: skip
# One measure of a night's setup: frames with it, median, quartiles, frames without airmass.
MEASURE_COLUMNS = ("night_id", "rig_id", "key", "measured", "median", "q1", "q3", "no_airmass")
# The moonless sky of a night at one clock hour of the site
HOUR_COLUMNS = ("night_id", "hour", "frames", "sqm")

# Each night's zone: the hour of the sky is the one on the clock there.
_ZONES = "SELECT n.id, s.timezone FROM nights n JOIN sites s ON s.id = n.site_id"

type _Of = tuple[int, int | None]  # night, setup


def write(conn: sqlite3.Connection, frames: Iterable[sqlite3.Row]) -> None:
    """`frames`: the rows of `night_measures`, once each; inside the caller's transaction."""
    shots: dict[tuple[object, ...], list[float]] = defaultdict(lambda: [0, 0.0, 0])
    values: dict[tuple[_Of, RigMeasure], list[float]] = defaultdict(list)
    without: dict[tuple[_Of, RigMeasure], int] = defaultdict(int)
    hours: dict[tuple[int, int], list[float]] = defaultdict(list)
    zones: dict[int, str | None] = dict(conn.execute(_ZONES).fetchall())
    for row in frames:
        night, seconds = row["night_id"], row["counted_s"]
        of = (night, row["rig_id"])
        total = shots[(*of, row["object_id"], row["filter_id"])]
        total[0] += 1
        total[1] += seconds or 0.0
        total[2] += seconds is None
        sharp = (RigMeasure.FWHM, RigMeasure.HFD, RigMeasure.ECCENTRICITY)
        for key in sharp if row["focused"] else ():  # wide on purpose: not how the setup sees
            if row[key] is not None:
                values[of, key].append(row[key])
            elif key in _RAW and row[_RAW[key]] is not None:
                without[of, key] += 1
        moon = _sky_of(row)
        if moon is None:
            continue
        values[of, moon].append(row["sqm"])
        at = in_zone(row["mid_utc"], zones[night])
        if moon == RigMeasure.SQM_DARK and at is not None:
            hours[night, at.hour].append(row["sqm"])
    replace_rows(conn, "night_rig_shots", SHOT_COLUMNS, [(*k, *v) for k, v in shots.items()])
    measures = [
        (*of, key, *_spread(sorted(values.get((of, key), []))), without.get((of, key), 0))
        for of, key in values.keys() | without.keys()
    ]
    replace_rows(conn, "night_rig_measures", MEASURE_COLUMNS, measures)
    sky = [(*k, len(v), median_of(v)) for k, v in hours.items()]
    replace_rows(conn, "night_sky_hours", HOUR_COLUMNS, sky)


def _sky_of(row: sqlite3.Row) -> RigMeasure | None:
    """Which sky a frame measures, by the site's own rule (`site_sky`): bias known, dark, not low.
    A Moon between -5 degrees and the horizon is neither down nor up."""
    known = (row["sqm"], row["bias_adu"], row["sun_altitude_deg"], row["altitude_deg"])
    moon = row["moon_altitude_deg"]
    if None in known or moon is None:
        return None
    if row["sun_altitude_deg"] >= ASTRO_DEG or row["altitude_deg"] <= SKY_LOW_DEG:
        return None
    if moon < MOON_BELOW_DEG:
        return RigMeasure.SQM_DARK
    return RigMeasure.SQM_MOON if moon > 0 else None


def _spread(ordered: list[float]) -> tuple[int, float | None, float | None, float | None]:
    """How many values, their median and quartiles; none at all when only the airmass misses."""
    if not ordered:
        return 0, None, None, None
    return len(ordered), median_of(ordered), quantile(ordered, 0.25), quantile(ordered, 0.75)
