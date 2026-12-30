"""The Sun's card of the Dashboard (sole.md): written by the round for where the home site is, once
an hour and when new data arrive; the route only reads it."""

import datetime as dt
import sqlite3
import zoneinfo
from collections.abc import Mapping, Sequence
from typing import Any

from fastapi import APIRouter, Depends

from .. import solar_activity
from ..clock import iso_z, night_date, seconds_between
from ..ephemeris import NAUTICAL_DEG, geomagnetic, sun
from ..site_of import Site, home_site
from ..solar_activity import Source
from ..units import SECONDS_PER_HOUR
from .deps import get_db
from .models_sun import (
    Aurora,
    AuroraChance,
    KpLevel,
    KpNow,
    KpSlot,
    SolarActivity,
    SunActivity,
    SunCard,
    SunFlare,
    SunInSky,
    SunRegion,
    SunSpots,
)

router = APIRouter(prefix="/api/v1", tags=["tonight"])

# The card's own clock: the last 24 hours and the running Kp move on without new data. [T]
_REWRITTEN_EVERY = dt.timedelta(hours=1)
# How late the data are before the card says so: two rounds missed. [T]
_LATE = dt.timedelta(hours=3)
# How many regions the card lists and numbers on the disc. [C tavola v139, Dashboard.dc.html:499]
_LARGEST = 3
# What a group adds to the sunspot number besides its spots.
# [C NOAA SWPC, glossary, "sunspot number": R = k(10g + s)]
_A_GROUP = 10
# The Kp's three hours, eight a day, for three days. [C NOAA SWPC, planetary K-index: 3-hour]
_SLOT, _SLOTS_A_DAY, _DAYS = dt.timedelta(hours=3), 8, 3
# How often the Sun is looked at within a slot, to know if it gets dark. [T]
_LOOKS = 6
# Kp of the first alert and of a storm.
# [C NOAA SWPC, planetary K-index: alerts from 4, "5 or more indicating a geomagnetic storm"]
_ACTIVE_KP, _STORM_KP = 4, 5
# The highest Kp, that only itself reaches.
# [C NOAA Space Weather Scales, G4: "Kp = 8, including a 9-"]
_TOP_KP = 9
# The span a day's activity is judged on. [C NOAA SWPC, glossary, "solar activity"]
_FLARES_SPAN = dt.timedelta(hours=24)
# A strong M flare, and how many flares lift the word a step. [C as above]
_STRONG_M, _MANY = 5.0, 5
_LETTERS = "ABCMX"  # a flare's classes, each ten times the one before

Kept = Mapping[Source, tuple[Any, str]]


def _strength(flare_class: str) -> tuple[int, float]:
    """Orders the classes: letter, then number."""
    return _LETTERS.index(flare_class[0]), float(flare_class[1:])


def activity_of(classes: Sequence[str]) -> SolarActivity:
    """NOAA's word for a day with these flares."""
    felt = [_strength(c) for c in classes]
    small, medium = _LETTERS.index("C"), _LETTERS.index("M")
    strong = sum(s >= (medium, _STRONG_M) for s in felt)
    felt_m = sum(s >= (medium, 0) for s in felt)
    if strong >= _MANY:
        return SolarActivity.VERY_HIGH
    if strong or felt_m >= _MANY:
        return SolarActivity.HIGH
    if felt_m:
        return SolarActivity.MODERATE
    return SolarActivity.LOW if any(s >= (small, 0) for s in felt) else SolarActivity.VERY_LOW


def whole_kp(kp: float) -> int:
    """The Kp's whole number: 5 minus is already a 5, 9 minus still an 8."""
    return round(kp) if kp >= _TOP_KP else min(round(kp), _TOP_KP - 1)


def kp_level(kp: float) -> KpLevel:
    """What a Kp says."""
    whole = whole_kp(kp)
    if whole >= _STORM_KP:
        return KpLevel.STORM
    return KpLevel.ACTIVE if whole >= _ACTIVE_KP else KpLevel.QUIET


def spots_of(
    days: Sequence[dict[str, Any]], regions: Sequence[dict[str, Any]]
) -> tuple[SunSpots, list[dict[str, Any]]]:
    """The latest day whose regions make its sunspot number, with them; if none does, the latest
    without its spots: a late file would pass for a clean Sun."""
    for day in reversed(days):
        there = [r for r in regions if r["day"] == day["day"]]
        spots = sum(r["spots"] for r in there)
        if _A_GROUP * len(there) + spots == day["wolf"]:
            return SunSpots(**day, spots=spots, groups=len(there)), there
    return SunSpots(**days[-1], spots=None, groups=None), []


def _largest(regions: Sequence[dict[str, Any]]) -> list[SunRegion]:
    """The largest, then those with more spots, then the newest."""
    ordered = sorted(regions, key=lambda r: (r["area"], r["spots"], r["number"]), reverse=True)
    return [
        SunRegion(
            number=r["number"],
            spots=r["spots"],
            is_complex=r["complex"],
            is_new=r["new"],
            latitude=r["latitude"],
            longitude=r["longitude"],
        )
        for r in ordered[:_LARGEST]
    ]


def _told(moment: dt.datetime, zone: zoneinfo.ZoneInfo) -> str:
    """An instant with the site's clock, to the second."""
    return moment.astimezone(zone).isoformat(timespec="seconds")


def _midnight(day: dt.date, zone: zoneinfo.ZoneInfo) -> dt.datetime:
    """A day's first instant at the site."""
    return dt.datetime.combine(day, dt.time(), zone)


def in_sky(today: dt.date, site: Site, zone: zoneinfo.ZoneInfo) -> SunInSky:
    """When the Sun rises and sets today; above the polar circles perhaps never."""
    start, end = _midnight(today, zone), _midnight(today + dt.timedelta(days=1), zone)
    hours = seconds_between(start, end) / SECONDS_PER_HOUR
    bands = sun.night_bands(start, site.latitude, site.longitude, hours)
    pairs = list(zip(bands, bands[1:], strict=False))
    rises = [b.starts_at for a, b in pairs if b.kind == sun.Sky.DAY != a.kind]
    sets = [a.ends_at for a, b in pairs if a.kind == sun.Sky.DAY != b.kind]
    stays = "up" if bands[0].kind == sun.Sky.DAY else "down"
    return SunInSky(
        rises_at=_told(rises[0], zone) if rises else None,
        sets_at=_told(sets[-1], zone) if sets else None,
        always=None if rises or sets else stays,
    )


def slots_of(
    found: Mapping[str, float], today: dt.date, site: Site, zone: zoneinfo.ZoneInfo
) -> list[KpSlot]:
    """Three of the site's days of Kp, from the three hours its midnight falls in."""
    midnight = _midnight(today, zone).astimezone(dt.UTC)
    day = midnight.replace(hour=0, minute=0, second=0)  # their hours count from midnight UTC
    first = day + (midnight - day) // _SLOT * _SLOT
    starts = [first + i * _SLOT for i in range(_SLOTS_A_DAY * _DAYS)]
    looks = [s + j * _SLOT / _LOOKS for s in starts for j in range(_LOOKS)]
    heights = sun.altitudes(looks, site.latitude, site.longitude)
    slots = []
    for i, start in enumerate(starts):
        kp = found.get(iso_z(start))
        slots.append(
            KpSlot(
                starts_at=_told(start, zone),
                kp=None if kp is None else whole_kp(kp),
                kp_level=None if kp is None else kp_level(kp),
                night=min(heights[i * _LOOKS : (i + 1) * _LOOKS]) < NAUTICAL_DEG,
            )
        )
    return slots


def aurora_of(slots: Sequence[KpSlot], now: dt.datetime, site: Site) -> Aurora | None:
    """Whether a coming night's Kp reaches the one the site needs; None: no Kp is foreseen."""
    needs = geomagnetic.kp_for_aurora(geomagnetic.latitude(site.latitude, site.longitude))
    coming = [
        (s.kp, s.starts_at, s.night)
        for s in slots
        if s.kp is not None and dt.datetime.fromisoformat(s.starts_at) > now - _SLOT
    ]
    if not coming:
        return None
    nights = [(kp, at) for kp, at, night in coming if night]
    kp, at = max(nights, key=lambda n: n[0], default=(None, None))
    if needs is None:
        chance = AuroraChance.NEVER
    elif kp is None:
        chance = AuroraChance.NO_NIGHT
    else:
        chance = AuroraChance.POSSIBLE if kp >= needs else AuroraChance.UNLIKELY
    possible = chance == AuroraChance.POSSIBLE
    return Aurora(
        chance=chance,
        needs_kp=needs,
        kp=kp,
        night=night_date(at, site.timezone) if possible else None,
    )


def _flares(kept: Kept, now: dt.datetime) -> list[dict[str, Any]] | None:
    """The last 24 hours' flares; None when the satellite's data are late: nobody was looking."""
    if Source.FLARES not in kept or Source.WATCHING not in kept:
        return None
    (flares, asked_at), (watching, _) = kept[Source.FLARES], kept[Source.WATCHING]
    if min(watching, asked_at) < iso_z(now - _LATE):
        return None
    return [f for f in flares if f["at"] >= iso_z(now - _FLARES_SPAN)]


def _strongest(flares: Sequence[dict[str, Any]], zone: zoneinfo.ZoneInfo) -> SunFlare | None:
    """The strongest of these flares; None without any."""
    if not flares:
        return None
    top = max(flares, key=lambda f: _strength(f["class"]))
    return SunFlare(flare_class=top["class"], at=_told(dt.datetime.fromisoformat(top["at"]), zone))


def card_of(kept: Kept, now: dt.datetime, site: Site, zone: zoneinfo.ZoneInfo) -> SunCard:
    """The card from what is kept."""
    today = now.astimezone(zone).date()
    oldest = dt.datetime.fromisoformat(min(at for _, at in kept.values()))
    day, regions = None, []
    if Source.DAYS in kept:
        there = kept[Source.REGIONS][0] if Source.REGIONS in kept else []
        day, regions = spots_of(kept[Source.DAYS][0], there)
    flares = _flares(kept, now)
    slots = slots_of(kept[Source.KP][0], today, site, zone) if Source.KP in kept else []
    begun = [s for s in slots if dt.datetime.fromisoformat(s.starts_at) <= now]
    current = begun[-1].kp if begun else None
    return SunCard(
        stale_since=_told(oldest, zone) if oldest < now - _LATE else None,
        sky=in_sky(today, site, zone),
        day=day,
        flare_activity=None if flares is None else activity_of([f["class"] for f in flares]),
        flare=_strongest(flares or [], zone),
        regions=_largest(regions),
        kp_now=None if current is None else KpNow(kp=current, kp_level=kp_level(current)),
        days=[(today + dt.timedelta(days=i)).isoformat() for i in range(_DAYS)],
        slots=slots,
        aurora=aurora_of(slots, now, site),
    )


# The card written for where the site is now.
_READ = """SELECT written_at, card_json FROM sun_card
WHERE latitude = ? AND longitude = ? AND timezone = ?"""
# Writes the one card there is, in the place of the one before.
_WRITE = """INSERT OR REPLACE
INTO sun_card(id, latitude, longitude, timezone, written_at, card_json)
VALUES(1, ?, ?, ?, ?, ?)"""


def _written(conn: sqlite3.Connection, site: Site) -> tuple[str, SunCard] | None:
    """The card for where the site is now, and when it was written."""
    row = conn.execute(_READ, (site.latitude, site.longitude, site.timezone)).fetchone()
    return (row["written_at"], SunCard.model_validate_json(row["card_json"])) if row else None


def read_card(conn: sqlite3.Connection) -> SunCard | None:
    """The card as written; None before the first, or for a site the round has not seen."""
    home = home_site(conn)
    found = _written(conn, home) if home else None
    return found[1] if found else None


def step(conn: sqlite3.Connection, site: Site | None, now: dt.datetime) -> bool:
    """New data when their time has come, then the card when they arrived, an hour or the site's
    day has passed, or the site moved; True when it was rewritten. The caller commits the card."""
    arrived = solar_activity.step(conn, now)
    if site is None or not site.timezone:
        return False
    try:
        zone = zoneinfo.ZoneInfo(site.timezone)
    except (ValueError, zoneinfo.ZoneInfoNotFoundError):
        return False
    kept = solar_activity.kept(conn)
    if not kept or not (arrived or _old(_written(conn, site), now, zone)):
        return False
    card = card_of(kept, now, site, zone).model_dump_json()
    conn.execute(_WRITE, (site.latitude, site.longitude, site.timezone, iso_z(now), card))
    return True


def _old(found: tuple[str, SunCard] | None, now: dt.datetime, zone: zoneinfo.ZoneInfo) -> bool:
    """No card here, or one of an hour ago or of the site's day before."""
    if found is None:
        return True
    written_at, card = found
    today = now.astimezone(zone).date().isoformat()
    return written_at <= iso_z(now - _REWRITTEN_EVERY) or card.days[0] != today


@router.get("/sun/activity", response_model=SunActivity)
def sun_activity(conn: sqlite3.Connection = Depends(get_db)) -> SunActivity:
    """The Sun's activity from NOAA's Space Weather Prediction Center, as the round wrote it for
    the home site: spots, flares, regions, three days of Kp, aurora. Always 200; nothing is
    computed nor asked for here."""
    return SunActivity(status=solar_activity.last_round(conn), card=read_card(conn))
