"""What a place's coordinates tell: time zone, elevation, sky brightness, and search by name. A
silent service gives `None` or an empty list, never a fallback zero: zero is sea level."""

import datetime
import math
import threading
import time
import urllib.parse
import zoneinfo
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Protocol

from tzfpy import get_tz

from . import net
from .units import believable_sqm, sqm_from_brightness, sqm_of_bortle

# A degree of arc on the mean-radius Earth, not a measure of the place.
# [C IUGG mean radius R1 6371.0088 km: 2*pi*R1/360 = 111.195]
_KM_PER_DEGREE = 111.2

# Elevation: Copernicus 90 m terrain model, free, no key, to be credited. Sky: World Atlas
# artificial zenith brightness, free personal key (500 requests a day), to be credited.
ELEVATION_URL = "https://api.open-meteo.com/v1/elevation"
SKY_URL = "https://www.lightpollutionmap.info/QueryRaster/"  # artificial sky brightness at a point
SEARCH_URL = "https://nominatim.openstreetmap.org/search"  # places by name, OpenStreetMap

# The search service's policy allows one request a second: a condition of the service, so it
# holds for every caller, not only the route.
SEARCH_MIN_INTERVAL_S = 1.0
_search_lock = threading.Lock()
_last_search = 0.0

_ZONES: set[str] | None = None  # known time zone names, read on first use


# How a place's sky brightness is known; `sky_of` says which way wins.
class SkySource(StrEnum):
    """How a site's sky brightness is known: SQM written by the user, the light-pollution service,
    the Bortle class chosen, or the measure on the frames adopted."""

    MEASURED = "measured"
    SERVICE = "service"
    SCALE = "scale"
    FRAMES = "frames"  # the measure on the frames, adopted (pipeline/site_sky.py)


# Moving the place redoes only what came from the coordinates: what the user wrote stays theirs.
class ElevationSource(StrEnum):
    """Where a site's elevation came from: written by the user or asked to the service."""

    DECLARED = "declared"
    SERVICE = "service"


class CoordsSource(StrEnum):
    """Where the site's coordinates come from, said beside them (tavola v82, Impostazioni)."""

    PLACE = "place"  # a place found by name (`GET /places`)
    DECLARED = "declared"  # written by hand


@dataclass(frozen=True, slots=True)
class Place:
    """A place found by name: a candidate, not a site."""

    name: str
    latitude: float
    longitude: float


# The real call, named in this module so the tests replace it here.
_fetch = net.fetch


def _ask(fetch: net.Fetch | None, url: str) -> Any:
    """A service's answer through the given call or the module's; None when it fails."""
    return net.ask(fetch or _fetch, url)


def valid_timezone(name: str | None) -> bool:
    """Looked up in the list, not opened: "Europe" (a folder of the zone database) and a made-up
    name fail with different exceptions, and a guard chasing them gets them wrong."""
    global _ZONES
    if _ZONES is None:
        _ZONES = zoneinfo.available_timezones()
    return bool(name) and name in _ZONES


def distance_km(
    lat_a: float | None, lon_a: float | None, lat_b: float | None, lon_b: float | None
) -> float | None:
    """The flat formula: it decides whether two coordinates are the same place, and at those
    distances it differs from the spherical one by metres."""
    if lat_a is None or lon_a is None or lat_b is None or lon_b is None:
        return None
    north = (lat_a - lat_b) * _KM_PER_DEGREE
    east = (lon_a - lon_b) * _KM_PER_DEGREE * math.cos(math.radians((lat_a + lat_b) / 2))
    return math.hypot(north, east)


class Located(Protocol):
    """Anything with coordinates: a site, or a candidate place."""

    @property
    def latitude(self) -> float | None:
        """The latitude in degrees, or None when unknown."""

    @property
    def longitude(self) -> float | None:
        """The longitude in degrees, or None when unknown."""


def by_distance[S: Located](
    latitude: float | None, longitude: float | None, sites: Iterable[S]
) -> list[tuple[float, S]]:
    """Sorted on the true distance: rounded ones would tie two near sites, and comparing the rows
    on a tie would raise instead of sorting. Sites without coordinates stay out."""
    measured = []
    for site in sites:
        km = distance_km(latitude, longitude, site.latitude, site.longitude)
        if km is not None:
            measured.append((km, site))
    return sorted(measured, key=lambda pair: pair[0])


def coordinates_key(latitude: float | None, longitude: float | None) -> str | None:
    """Two decimals, about a kilometre: the same scale as the same-place tolerance. Two frames
    either side of a boundary become two questions instead of one; nothing is lost."""
    if latitude is None or longitude is None:
        return None
    # A small negative such as -0.003 prints "-0.00", another key for the same point: normalised
    # on the number (below half a hundredth is zero), not on the string.
    lat = 0.0 if abs(latitude) < 0.005 else latitude
    lon = 0.0 if abs(longitude) < 0.005 else longitude
    return f"{lat:.2f},{lon:.2f}"


def timezone_of_frame(
    latitude: float | None, longitude: float | None, home_tz: str | None
) -> str | None:
    """The header coordinates' zone, or home's (`None`, i.e. UTC, without a home)."""
    return timezone_of(latitude, longitude) or home_tz


def timezone_of(latitude: float | None, longitude: float | None) -> str | None:
    """From the real boundaries, offline, so it works at a dark site without network."""
    if latitude is None or longitude is None:
        return None
    name = get_tz(longitude, latitude)  # the library wants (longitude, latitude)
    return name if valid_timezone(name) else None


def utc_offset_minutes(timezone: str | None, at: datetime.datetime) -> int | None:
    """The zone's offset on that day: summer time moves it, so it is never a column."""
    if timezone is None:
        return None
    offset = zoneinfo.ZoneInfo(timezone).utcoffset(at)
    return None if offset is None else int(offset.total_seconds() // 60)


def elevation_of(
    latitude: float | None, longitude: float | None, *, fetch: net.Fetch | None = None
) -> float | None:
    """Terrain elevation of a point from the elevation service, metres; None when unknown."""
    if latitude is None or longitude is None:
        return None
    query = urllib.parse.urlencode({"latitude": latitude, "longitude": longitude})
    data = _ask(fetch, f"{ELEVATION_URL}?{query}")
    values = data.get("elevation") if isinstance(data, dict) else None
    if not values or values[0] is None:
        return None
    try:
        return float(values[0])
    except (TypeError, ValueError):
        return None


def sky_sqm_of(
    latitude: float | None,
    longitude: float | None,
    key: str | None,
    *,
    fetch: net.Fetch | None = None,
) -> float | None:
    """Without a key nothing is asked: the app works anyway, the sky is measured or chosen."""
    if not key or latitude is None or longitude is None:
        return None
    artificial = _bare_number(_ask(fetch, _sky_point_url(f"{longitude},{latitude}", key)))
    return None if artificial is None else believable_sqm(sqm_from_brightness(artificial))


def _sky_point_url(point: str, key: str) -> str:
    """Query of the World Atlas 2015 sky brightness at a `lon,lat` point, with the user's key."""
    query = urllib.parse.urlencode({"ql": "wa_2015", "qt": "point", "qd": point, "key": key})
    return f"{SKY_URL}?{query}"


def _bare_number(data: object) -> float | None:
    """The service answers a bare number: anything else is a fault."""
    if not isinstance(data, str | int | float):
        return None
    try:
        return float(data)
    except ValueError:
        return None


class SkyKeyCheck(StrEnum):
    """The answer of a sky brightness key check: ok, refused, unreachable, bad answer, spent
    today."""

    OK = "ok"
    REFUSED = "refused"
    UNREACHABLE = "unreachable"
    BAD_ANSWER = "bad_answer"
    # 429, the day's requests used up: says nothing of the key, so not saved.
    SPENT_TODAY = "spent_today"


# Any point answers a number with a good key; this one is not a user's place. [T]
_KEY_PROBE = "0,0"


def check_sky_key(key: str, *, fetch: net.Fetch | None = None) -> SkyKeyCheck:
    """One request of the day's 500. A bad key gets a 200 with a sentence, not a number
    ("Invalid authentication.")."""
    answer, failure = net.ask_why(fetch or _fetch, _sky_point_url(_KEY_PROBE, key))
    if failure == net.Failure.LIMITED:
        return SkyKeyCheck.SPENT_TODAY
    if failure is not None:
        return SkyKeyCheck(failure.value)
    if isinstance(answer, str) and answer.strip().lower().startswith("invalid"):
        return SkyKeyCheck.REFUSED
    return SkyKeyCheck.BAD_ANSWER if _bare_number(answer) is None else SkyKeyCheck.OK


def elevation_from(
    latitude: float | None,
    longitude: float | None,
    *,
    declared: float | None = None,
    fetch: net.Fetch | None = None,
) -> tuple[float | None, ElevationSource | None]:
    """Never an elevation without its source: an old number left on new coordinates would be
    indistinguishable from a measure."""
    if declared is not None:
        return declared, ElevationSource.DECLARED
    asked = elevation_of(latitude, longitude, fetch=fetch)
    return (asked, ElevationSource.SERVICE) if asked is not None else (None, None)


def sky_of(  # noqa: PLR0913
    latitude: float | None,
    longitude: float | None,
    *,
    sqm: float | None = None,
    bortle: int | None = None,
    key: str | None = None,
    fetch: net.Fetch | None = None,
) -> tuple[float | None, SkySource | None]:
    """In order of trust: the measure is a fact; the chosen class beats the service because who
    chooses it is looking at that sky, while the service looks at a 2015 map."""
    if sqm is not None:
        return sqm, SkySource.MEASURED
    if bortle is not None:
        return sqm_of_bortle(bortle), SkySource.SCALE
    asked = sky_sqm_of(latitude, longitude, key, fetch=fetch)
    return (asked, SkySource.SERVICE) if asked is not None else (None, None)


type Clock = Callable[[], float]
type Sleep = Callable[[float], object]


def _wait_turn(now: Clock, sleep: Sleep) -> None:
    """Clock and wait come from outside: a test must not stop a second to prove a rule."""
    global _last_search
    with _search_lock:
        since = now() - _last_search
        if _last_search and since < SEARCH_MIN_INTERVAL_S:
            sleep(SEARCH_MIN_INTERVAL_S - since)
        _last_search = now()


def search(
    name: str | None,
    *,
    fetch: net.Fetch | None = None,
    limit: int = 5,  # [T]
    now: Clock = time.monotonic,
    sleep: Sleep = time.sleep,
) -> list[Place]:
    """Empty when nothing is found or the service is silent: the manual way stays open."""
    if not name or not name.strip():
        return []
    _wait_turn(now, sleep)
    query = urllib.parse.urlencode({"q": name.strip(), "format": "jsonv2", "limit": limit})
    url = f"{SEARCH_URL}?{query}"
    data = net.ask(fetch or (lambda u: _fetch(u, timeout_s=net.WATCHED_TIMEOUT_S)), url)
    if not isinstance(data, list):
        return []
    out = []
    for row in data:
        if not isinstance(row, dict) or not row.get("display_name"):
            continue
        try:
            latitude, longitude = float(row["lat"]), float(row["lon"])
        except (KeyError, TypeError, ValueError):
            continue  # a place without readable coordinates is not a place
        out.append(Place(row["display_name"], latitude, longitude))
    return out
