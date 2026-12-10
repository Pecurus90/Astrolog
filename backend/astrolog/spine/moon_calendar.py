"""The Moon calendar of the home site, written by the background round: this month and the next,
each night with its Moon, its dark hours without it, and its step on the Moon rule."""

import calendar
import datetime as dt
import json
import sqlite3

from ..clock import night_date, night_window
from ..db import config
from ..db.replace_table import replace_rows
from ..ephemeris import moon
from ..levels import MoonRule, moon_level
from ..site_of import Site

# Columns of a site's Moon night: phase, dark time with and without Moon, its event, Sun down.
COLUMNS = (
    "site_id", "night_date", "latitude", "longitude", "phase_key", "illumination_pct",
    "dark_s", "moonless_dark_s", "event", "event_at", "moon_level", "sun_down_from",
    "sun_down_until", "basis",
)  # fmt: skip
# Raised when a night is computed another way: every calendar is rewritten.
VERSION = 2  # [T] a counter, not a rule


def basis_of(site: Site, rule: MoonRule) -> str:
    """What a written night depends on beyond its place: formula, zone, the rule (#141)."""
    return json.dumps([VERSION, site.timezone, rule.floor_deg, rule.good_pct, rule.limit_pct])


def nights_of(today: dt.date) -> list[str]:
    """From the first of this month to the last of the next."""
    first = today.replace(day=1)
    year, month = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
    last = dt.date(year, month, calendar.monthrange(year, month)[1])
    return [(first + dt.timedelta(days=i)).isoformat() for i in range((last - first).days + 1)]


def step(conn: sqlite3.Connection, site: Site | None, today: dt.date) -> bool:
    """Rewrites only when a night is missing or the site moved; True when it did. Without a site or
    a zone there is no sky to compute."""
    if site is None or not site.timezone:
        return False
    wanted = nights_of(today)
    basis = basis_of(site, config.moon_rule(config.read(conn)))
    have = conn.execute(
        "SELECT COUNT(*) FROM moon_nights WHERE site_id = ? AND latitude = ? AND longitude = ?"
        " AND basis = ? AND night_date BETWEEN ? AND ?",
        (site.id, site.latitude, site.longitude, basis, wanted[0], wanted[-1]),
    ).fetchone()[0]
    if have == len(wanted):
        return False
    rebuild(conn, site, wanted)
    return True


def rebuild(conn: sqlite3.Connection, site: Site, wanted: list[str]) -> None:
    """Replaces all the site's Moon nights with the given dates: phase, dark hours, main phases,
    step."""
    tz = site.timezone
    windows = [(d, *night_window(d, tz)) for d in wanted]
    rule = config.moon_rule(config.read(conn))
    basis = basis_of(site, rule)
    nights = moon.calendar_nights(windows, site.latitude, site.longitude, rule.floor_deg)
    # true hours on from the start: added in UTC, else the clock-change night gains an hour
    start = windows[0][1]
    end = windows[-1][1].astimezone(dt.UTC) + dt.timedelta(hours=windows[-1][2])
    events = {}
    for e in moon.main_phases(start, end):
        when = e.at.astimezone(start.tzinfo)
        events[night_date(when.isoformat(), tz)] = (e.kind, when.isoformat())
    rows = [
        (
            site.id,
            n.night,
            site.latitude,
            site.longitude,
            n.phase_key.value,
            n.illumination_pct,
            n.dark_s,
            n.moonless_dark_s,
            *events.get(n.night, (None, None)),
            moon_level(n.illumination_pct, rule),
            *_in_zone(n.sun_down, start.tzinfo),
            basis,
        )  # fmt: skip
        for n in nights
    ]
    replace_rows(conn, "moon_nights", COLUMNS, rows, where="site_id = ?", args=(site.id,))


def _in_zone(
    span: tuple[dt.datetime, dt.datetime] | None, zone: dt.tzinfo | None
) -> tuple[str | None, str | None]:
    """A time span as ISO start and end in the given zone; two None without a span."""
    if span is None:
        return None, None
    return span[0].astimezone(zone).isoformat(), span[1].astimezone(zone).isoformat()


def refresh(conn: sqlite3.Connection, site: Site | None) -> None:
    """The Moon rule changed: the same nights again, at once. Its floor moves the dark without the
    Moon, so the sky is recomputed, not only the steps."""
    if site is None or not site.timezone:
        return
    wanted = [
        r[0]
        for r in conn.execute(
            "SELECT night_date FROM moon_nights WHERE site_id = ? ORDER BY night_date", (site.id,)
        )
    ]
    if wanted:
        rebuild(conn, site, wanted)
