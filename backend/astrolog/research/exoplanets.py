"""Transiting planets into `periodic_stars`: ExoClock's ephemerides, how much each needs measuring
and the telescope it takes."""

import math
from collections.abc import Mapping

from .. import net
from ..pipeline.sky import sexagesimal
from . import lists
from .lists import Star

# The whole list, one JSON object per planet. [C ExoClock, Database, Planets: for programs]
PLANETS_URL = "https://www.exoclock.space/database/planets_json"
# Who the list comes from.
_CREDIT = "ExoClock, Kokori et al. 2025"  # [C arXiv 2511.14407, the ephemerides' release]
KIND = "transito"  # the event's kind, the plugin's word for it
# How much ExoClock wants a planet, most first.
PRIORITIES = ("alert", "high", "medium", "low")  # [C ExoClock, Database, Priorities]
# The priorities follow the last observations: read again each week.
EVERY_DAYS = 7  # [T] a planet turns to alert when somebody measures it late
# A page of apology is an answer too: fewer planets than this is not the list.
LEAST_PLANETS = 300  # [T] less than half of what ExoClock holds
# Hours of a day.
_DAY_H = 24  # [C ISO 8601: a day is 24 hours]
# Thousandths in a magnitude.
_MMAG = 1000  # [C SI: milli]

_fetch = net.fetch


def _planet(row: Mapping[str, object]) -> Star | None:
    """A planet with all a plan needs; None when a number is missing or cannot be."""

    def number(key: str) -> float:
        return float(str(row[key]))

    ra, dec = (sexagesimal(str(row[k]).replace(":", " ")) for k in ("ra_j2000", "dec_j2000"))
    priority, name = str(row["priority"]).lower(), str(row["name"]).strip()
    if ra is None or dec is None or priority not in PRIORITIES or not name:
        return None
    period, hours = number("period_days"), number("duration_hours")
    depth, aperture = number("depth_r_mmag"), number("min_telescope_inches")
    t0, t0_err, period_err = number("t0_bjd_tdb"), number("t0_unc"), number("period_unc")
    oc, mag = number("current_oc_min"), number("r_mag")
    sizes = (period, hours, depth, aperture)
    if min(sizes) <= 0 or not all(map(math.isfinite, (*sizes, t0, t0_err, period_err, oc, mag))):
        return None
    return Star(
        kind=KIND,
        name=name,
        t0_jd=t0,
        t0_err_d=abs(t0_err),
        period_d=period,
        period_err_d=abs(period_err),
        ra_deg=ra * 15,
        dec_deg=dec,
        mag_max=mag,
        mag_min=mag + depth / _MMAG,
        duration_d=hours / _DAY_H,
        priority=priority,
        recent=int(number("total_observations_recent")),
        oc_min=oc,
        aperture_in=aperture,
    )


def planets(answer: object) -> list[Star]:
    """Every planet of the list that can be planned. ValueError when too few: a changed format or
    a page that is not the list."""
    if not isinstance(answer, dict):
        raise ValueError("ExoClock: non e' l'elenco")
    found = []
    for row in answer.values():
        try:
            star = _planet(row)
        except (KeyError, TypeError, ValueError):
            continue
        if star is not None:
            found.append(star)
    if len(found) < LEAST_PLANETS:
        raise ValueError(f"solo {len(found)} pianeti")
    return found


def _read() -> list[Star]:
    """The list as ExoClock has it now."""
    return planets(lists.ask(lambda u: _fetch(u), PLANETS_URL))


# The planets as `research.lists` downloads them.
LIST = lists.Listed("exoplanets", KIND, _CREDIT, EVERY_DAYS, _read)
