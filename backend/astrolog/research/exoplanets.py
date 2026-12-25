"""Transiting planets into `periodic_stars`: ExoClock's ephemerides, how much each needs measuring
and the telescope it takes; then those of the NASA archive ExoClock does not follow."""

import csv
import io
import math
import sqlite3
from collections.abc import Collection, Mapping
from urllib.parse import quote

from .. import net
from ..units import sexagesimal
from ..vocab.planets import EXOCLOCK, UNFOLLOWED
from . import lists
from .lists import Star

# The whole list, one JSON object per planet. [C ExoClock, Database, Planets: for programs]
PLANETS_URL = "https://www.exoclock.space/database/planets_json"
# Who the list comes from.
# [C arXiv 2511.14407, ExoClock's ephemerides; NASA Exoplanet Archive, Acknowledging the Archive]
_CREDIT = "ExoClock, Kokori et al. 2025; NASA Exoplanet Archive"
KIND = "transito"  # the event's kind, the plugin's word for it
# The priorities follow the last observations: read again each week.
EVERY_DAYS = 7  # [T] a planet turns to alert when somebody measures it late
# A page of apology is an answer too: fewer planets than this is not the list.
LEAST_PLANETS = 300  # [T] less than half of what ExoClock holds
# Confirmed planets seen in transit, one row each, with an ephemeris and its errors.
# [C NASA Exoplanet Archive, TAP, table pscomppars: depth in per cent, duration in hours]
_ARCHIVE_FIELDS = (
    "pl_name,ra,dec,sy_gaiamag,sy_vmag,pl_tranmid,pl_tranmiderr1,pl_tranmiderr2,pl_orbper,"
    "pl_orbpererr1,pl_orbpererr2,pl_trandur,pl_trandep"
)
# Its question, as a page's address.
ARCHIVE_URL = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync?format=csv&query=" + quote(
    " ".join(("select", _ARCHIVE_FIELDS, "from pscomppars where tran_flag=1 and pl_controv_flag=0"))
)
# Under this depth a small telescope sees the air's scintillation, not the planet.
SHALLOWEST_MMAG = 3.0  # [T] a third of a per cent
# Over a metre nobody here has the telescope: thousands of Kepler's faint ones stay out.
LARGEST_IN = 40.0  # [T] one metre
# ExoClock's least telescope from magnitude, depth and hours, as powers fitted on its own list.
# [P 25/12: on the half not fitted, nine in ten within 0.77 and 1.52 times its number]
_TELESCOPE = (0.86, 0.098, -0.889, -0.383)
# The smallest it asks for.
_SMALLEST_IN = 5.0  # [C ExoClock, planets_json: no planet asks for less]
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
    if ra is None or dec is None or priority not in EXOCLOCK or not name:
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


def telescope_in(mag: float, depth_mmag: float, hours: float) -> float:
    """Inches of the smallest telescope that measures a transit, as ExoClock would ask."""
    base, by_mag, by_depth, by_hours = _TELESCOPE
    asked = 10 ** (
        base + by_mag * mag + by_depth * math.log10(depth_mmag) + by_hours * math.log10(hours)
    )
    return max(_SMALLEST_IN, asked)


def _key(name: str) -> str:
    """One key for a planet however written: 'HAT-P-32 b', 'HAT-P-32b'."""
    return "".join(ch for ch in name.lower() if ch.isalnum())


def _unfollowed(row: Mapping[str, str]) -> Star | None:
    """A planet of the archive a plan can hold; None without a number, too shallow, or asking for
    more than a metre. ValueError: not a number, or no depth or hours to speak of."""

    def number(*keys: str) -> float:
        return float(next(row[k] for k in keys if row[k] or k == keys[-1]))

    def error(key: str) -> float:
        return max(abs(number(f"{key}err1")), abs(number(f"{key}err2")))

    mag, hours = number("sy_gaiamag", "sy_vmag"), number("pl_trandur")
    share, period = number("pl_trandep") / 100, number("pl_orbper")
    if period <= 0:
        return None
    depth = -2.5 * math.log10(1 - share) * _MMAG  # [C Pogson: m = -2.5 log10 F]
    aperture = telescope_in(mag, depth, hours)
    if depth < SHALLOWEST_MMAG or aperture > LARGEST_IN:
        return None
    return Star(
        kind=KIND, name=row["pl_name"].strip(), t0_jd=number("pl_tranmid"),
        t0_err_d=error("pl_tranmid"), period_d=period, period_err_d=error("pl_orbper"),
        ra_deg=number("ra"), dec_deg=number("dec"), mag_max=mag, mag_min=mag + depth / _MMAG,
        duration_d=hours / _DAY_H, priority=UNFOLLOWED, recent=0, oc_min=0.0, aperture_in=aperture,
    )  # fmt: skip


def unfollowed(answer: str, followed: Collection[str]) -> list[Star]:
    """The archive's planets whose names ExoClock does not have. ValueError: not its table."""
    rows = csv.DictReader(io.StringIO(answer))
    if not {*_ARCHIVE_FIELDS.split(",")} <= {*(rows.fieldnames or ())}:
        raise ValueError("NASA: colonne diverse")
    known, found = {_key(name) for name in followed}, []
    for row in rows:
        try:
            star = None if _key(row["pl_name"]) in known else _unfollowed(row)
        except ValueError:
            continue
        if star is not None:
            found.append(star)
    return found


def _read(_conn: sqlite3.Connection) -> list[Star]:
    """ExoClock's list as it is now, then the archive's others."""
    followed = planets(lists.ask(lambda u: _fetch(u), PLANETS_URL))
    archive = str(lists.ask(lambda u: _fetch(u), ARCHIVE_URL))
    return followed + unfollowed(archive, [p.name for p in followed])


# The planets as `research.lists` downloads them.
LIST = lists.Listed("exoplanets", KIND, _CREDIT, EVERY_DAYS, _read)
