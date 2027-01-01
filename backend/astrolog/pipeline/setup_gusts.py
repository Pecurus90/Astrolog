"""The setup's gust limits (ADR 0039, misure.md): each observed hour's gust against the median FWHM
of the setup's originals in it. After Behind's round and the weather history; judge reads it later.
"""

import json
import sqlite3
from collections import defaultdict
from datetime import UTC, datetime, timedelta

from ..db.announced import FOCUSED
from ..db.night_weather import OF_THE_NIGHT
from ..db.transaction import transaction
from ..frame_type import FrameType
from ..units import median_of
from .setup_rules import gust_limits

# originals only: a copy is the same sky, it would vote twice; arcsec, so a setup's binnings agree
_FRAMES = f"""
SELECT f.rig_id, n.site_id, s.mid_utc, s.fwhm_arcsec
FROM frames AS f
JOIN nights AS n ON n.id = f.night_id
JOIN pipeline_sky AS s ON s.frame_id = f.id
WHERE f.image_type = '{FrameType.LIGHT}' AND f.copy_of IS NULL AND f.rig_id IS NOT NULL
  AND s.fwhm_arcsec IS NOT NULL AND s.mid_utc IS NOT NULL AND {FOCUSED}
"""  # noqa: S608 - our constant
# Observed hourly weather of each site's nights with frames, per source
_HOURS = f"""
SELECT w.site_id, w.hourly_json FROM nights n JOIN weather_nights w ON {OF_THE_NIGHT}
ORDER BY w.site_id, w.night_date, w.source
"""  # noqa: S608 - a constant fragment
_CLEAR = "DELETE FROM pipeline_setup_gusts"  # empties the per-setup gust limits
# One setup's gust limits: calm FWHM (arcsec), uncertain and unusable gust (km/h), hours used
_WRITE = (
    "INSERT INTO pipeline_setup_gusts (rig_id, calm_fwhm_arcsec, uncertain_kmh, unusable_kmh,"
    " hours) VALUES (?, ?, ?, ?, ?)"
)
_HALF_HOUR = timedelta(minutes=30)  # [T] to the nearest whole hour

type _Hour = tuple[int, datetime]  # site, UTC instant


def rebuild(conn: sqlite3.Connection) -> None:
    """Every setup again, in one transaction; a setup the fit does not hold has no row."""
    with transaction(conn):
        gusts = _gusts(conn)
        by_rig = _fwhm_by_hour(conn)
        conn.execute(_CLEAR)
        for rig_id, hours in sorted(by_rig.items()):
            points = [(gusts[h], median_of(v)) for h, v in hours.items() if h in gusts]
            found = gust_limits(points)
            if found is not None:
                limits = (found.calm_fwhm, found.uncertain_kmh, found.unusable_kmh)
                conn.execute(_WRITE, (rig_id, *limits, len(points)))


def _gusts(conn: sqlite3.Connection) -> dict[_Hour, float]:
    """The archive's gust is the hour's instant ([C Open-Meteo Historical Weather API, hourly
    table: wind_gusts_10m "Instant"]); the first source of a night wins an hour."""
    found: dict[_Hour, float] = {}
    for site_id, hourly in conn.execute(_HOURS, ("observed",)):
        for hour in json.loads(hourly):
            gust = hour.get("wind_gust_kmh")
            if gust is not None:
                at = datetime.fromisoformat(hour["at"]).astimezone(UTC)
                found.setdefault((site_id, at), gust)
    return found


def _fwhm_by_hour(conn: sqlite3.Connection) -> dict[int, dict[_Hour, list[float]]]:
    """Each frame at the nearest hour of its site, by its mid exposure."""
    by_rig: dict[int, dict[_Hour, list[float]]] = defaultdict(lambda: defaultdict(list))
    for rig_id, site_id, mid_utc, fwhm in conn.execute(_FRAMES):
        nearest = (datetime.fromisoformat(mid_utc) + _HALF_HOUR).replace(
            minute=0, second=0, microsecond=0
        )
        by_rig[rig_id][(site_id, nearest)].append(fwhm)
    return by_rig
