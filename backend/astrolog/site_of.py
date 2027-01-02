"""Which declared site a place belongs to (docs/domini/sito.md): one rule for the nights and for the
site's sky from the frames, below both pipelines (ADR 0030). Reads sites and declarations only."""

import datetime as dt
import hashlib
import json
import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from functools import lru_cache, partial
from typing import Self

from .clock import kept, night_date, night_window, now_iso
from .db.declared import declared, declared_by_key
from .ephemeris import sun
from .ephemeris.horizon import Point, altitude_at
from .ephemeris.target import Horizon
from .place import by_distance, coordinates_key, distance_km

# Below this the header's coordinates and the site's are the same place: two decimals already
# move a coordinate by 1.1 km, and a consumer GPS errs by metres. Beyond it, ask.
SAME_PLACE_KM = 1.0

# The user's answer "these coordinates are that site", as `spine.declarations` writes it.
COORDINATES = "coordinates"
COORDINATES_SITE = "site"  # field of that answer holding the site's name

# Reads sites as `Site` wants them, the edges as JSON.
_SITE = (
    "SELECT id, name, latitude, longitude, timezone, sky_sqm, elevation_m,"
    " horizon_window_json ->> '$.floor' AS horizon,"
    " horizon_window_json ->> '$.ceiling' AS ceiling FROM sites"
)


class SiteMiss(StrEnum):
    """Why a place has no site: the same codes the nights use."""

    NO_ACTIVE_SITE = "no_active_site"
    SITE_UNCLEAR = "site_unclear"


@dataclass(frozen=True, slots=True)
class Site:
    """A declared site as the rules read it: the columns of `_SITE`."""

    id: int
    name: str
    latitude: float
    longitude: float
    timezone: str | None
    sky_sqm: float | None
    elevation_m: float | None = None
    # the low edge from 0 to 360, margin in (`ephemeris.edges`); None: the minimum altitude alone
    horizon: tuple[Point, ...] | None = None
    # the high edge, margin in, the zenith where the sky is free; None: free everywhere
    ceiling: tuple[Point, ...] | None = None

    @classmethod
    def of(cls, row: sqlite3.Row) -> Self:
        """A site from its database row, the edges decoded from JSON."""
        return cls(
            row["id"],
            row["name"],
            row["latitude"],
            row["longitude"],
            row["timezone"],
            row["sky_sqm"],
            row["elevation_m"],
            _line(row["horizon"]),
            _line(row["ceiling"]),
        )

    def horizon_at(self) -> Horizon | None:
        """The low edge as altitude by azimuth, or None without one."""
        return None if self.horizon is None else partial(altitude_at, self.horizon)

    def ceiling_at(self) -> Horizon | None:
        """The high edge as altitude by azimuth, or None without one."""
        return None if self.ceiling is None else partial(altitude_at, self.ceiling)

    def covers(self, azimuth: float, altitude: float) -> bool:
        """Whether that direction is behind the low edge or the high one."""
        low, high = self.horizon_at(), self.ceiling_at()
        return (low is not None and (low(azimuth) or 0) > altitude) or (
            high is not None and (high(azimuth) or 0) < altitude
        )

    def place(self) -> tuple[object, ...]:
        """What a night's sky here is computed from: a key for the rows written from it."""
        edges = (self.horizon, self.ceiling)
        drawn = hashlib.sha256(repr(edges).encode()).hexdigest() if any(edges) else None
        return (self.latitude, self.longitude, self.timezone, drawn)


def _line(points: str | None) -> tuple[Point, ...] | None:
    """An edge's points from JSON; None without that edge."""
    return None if points is None else tuple((az, alt) for az, alt in json.loads(points))


def _site(row: sqlite3.Row | None) -> Site | None:
    """A site from a `_SITE` row; None for no row."""
    return None if row is None else Site.of(row)


type Sites = tuple[Site | None, list[Site]]


def home_site(conn: sqlite3.Connection) -> Site | None:
    """The default site, home; None before one is declared."""
    return _site(conn.execute(_SITE + " WHERE is_default = 1").fetchone())


def home_timezone(conn: sqlite3.Connection) -> str | None:
    """The night zone of a frame that does not say where it was taken."""
    row = conn.execute("SELECT timezone FROM sites WHERE is_default = 1").fetchone()
    return None if row is None else row["timezone"]


def night_said(conn: sqlite3.Connection, said: str | None, instant: str | None) -> str | None:
    """The night a sender says it belongs to; without a real one, the instant's, noon to noon at
    home."""
    try:
        return dt.date.fromisoformat(str(said)).isoformat()
    except ValueError:
        return night_date(instant, home_timezone(conn))


@lru_cache(maxsize=64)  # [T] a few sites and nights
def _sunrise(night: str, zone: str, latitude: float, longitude: float) -> dt.datetime | None:
    """Kept: every page asks it, and it is the same all night."""
    start, hours = night_window(night, zone)
    return sun.sun_events(sun.night_bands(start, latitude, longitude, hours)).sunrise


def tonight_ends(site: Site, night: str) -> dt.datetime:
    """When tonight stops being `night`: its sunrise, or its noon where the Sun does not rise. In
    UTC."""
    zone = str(site.timezone)
    rises = _sunrise(night, zone, site.latitude, site.longitude)
    return (rises or night_window(_after(night), zone)[0]).astimezone(dt.UTC)


def _after(night: str) -> str:
    """The night that follows."""
    return (dt.date.fromisoformat(night) + dt.timedelta(days=1)).isoformat()


def tonight_at(site: Site, now: str) -> str | None:
    """The night to plan: the one going on, and from sunrise the evening that comes. The
    archive's nights stay noon to noon (`night_date`). None: no zone known."""
    night = night_date(now, site.timezone) if site.timezone else None
    if night is None or kept(now) < tonight_ends(site, night):
        return night
    return _after(night)


def home_tonight(conn: sqlite3.Connection) -> dt.date:
    """`tonight_at` home; without a home or its zone, today in UTC."""
    home = home_site(conn)
    return _or_today(tonight_at(home, now_iso()) if home else None)


def home_night(conn: sqlite3.Connection) -> dt.date:
    """The archive's night of now at home, noon to noon: until noon still last night. Without a
    home or its zone, today in UTC: the archive does not depend on the site."""
    home = home_site(conn)
    return _or_today(night_date(now_iso(), home.timezone) if home else None)


def _or_today(night: str | None) -> dt.date:
    """The night's date, or today's in UTC."""
    return dt.date.fromisoformat(night) if night else kept(now_iso()).date()


def sites(conn: sqlite3.Connection) -> list[Site]:
    """Every declared site."""
    return [Site.of(row) for row in conn.execute(_SITE)]


def known_sites(conn: sqlite3.Connection) -> Sites:
    """Home and all: read once per round, nobody writes sites during one."""
    return home_site(conn), sites(conn)


def site_by_name(conn: sqlite3.Connection, name: str) -> Site | None:
    """By NAME: the user's answer travels on it, because ids are reused."""
    return _site(conn.execute(_SITE + " WHERE name = ?", (name,)).fetchone())


def site_for_coordinates(conn: sqlite3.Connection, key: str | None) -> str | None:
    """Name of the site the user said these coordinates belong to; None without an answer."""
    return _said_name(declared(conn, COORDINATES, key, COORDINATES_SITE))


def _said_name(value: object) -> str | None:
    """A declared site name, only when it is a non-empty string."""
    return value if isinstance(value, str) and value else None


def coordinates_answers(conn: sqlite3.Connection) -> dict[str, str]:
    """`site_for_coordinates` of every place at once, for a page that asks about many."""
    said = declared_by_key(conn, COORDINATES, COORDINATES_SITE)
    return {k: name for k, v in said.items() if (name := _said_name(v))}


def named(sites_known: Iterable[Site], name: str) -> Site | None:
    """`site_by_name` among sites already read."""
    return next((s for s in sites_known if s.name == name), None)


def site_at(
    conn: sqlite3.Connection,
    lat: float | None,
    lon: float | None,
    known: Sites,
    said: Mapping[str, str] | None = None,
) -> tuple[Site, bool] | SiteMiss:
    """Home within 1 km (or anywhere without coordinates), then the user's answer for those
    coordinates, then the nearest within 1 km. True: the user said it. `said`: answers read once."""
    home, all_sites = known
    away_km = None if home is None else distance_km(lat, lon, home.latitude, home.longitude)
    if home is not None and (away_km is None or away_km <= SAME_PLACE_KM):
        return home, False
    if lat is None or lon is None:
        return SiteMiss.NO_ACTIVE_SITE
    place = coordinates_key(lat, lon)
    said_site = site_for_coordinates(conn, place) if said is None else said.get(place or "")
    if said_site:
        site = site_by_name(conn, said_site) if said is None else named(all_sites, said_site)
        if site is None:
            # The declared site was deleted (a rename carries the answer): ask again, not home.
            return SiteMiss.SITE_UNCLEAR
        return site, True
    near = [s for km, s in by_distance(lat, lon, all_sites) if km <= SAME_PLACE_KM]
    if near:
        return near[0], False
    return SiteMiss.SITE_UNCLEAR if home is not None else SiteMiss.NO_ACTIVE_SITE
