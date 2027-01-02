"""The round of the notifications (notifiche.md par. 2): it looks at what the app already wrote,
tells what is new and sends it, never inside the plugin's request."""

import datetime as dt
import logging
import sqlite3
import threading
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path

from ..clock import seconds_between
from ..db import config
from ..db.connect import connect
from ..db.transaction import transaction
from ..site_of import home_site
from ..spine import backup, tower
from . import app_alerts, nina_alerts, register, research_alerts
from .register import Notice

log = logging.getLogger(__name__)

# How often it looks: the status comes every 15 s, and an alert half a minute late is in time.
_TICK_S = 60 / 3  # [T] three looks a minute
# How often it looks at the archive, the weather, the projects: they change by the hour.
_SLOW_S = 5 * 60  # [T]
# A round so late means the machine slept: what was silent meanwhile was AstroLog.
_SLEPT_S = 3 * 60  # [T]


@dataclass(frozen=True, slots=True)
class Host:
    """What the rounds ask of the app that runs them."""

    db_path: Path
    scanning: Callable[[], bool]
    is_away: Callable[[sqlite3.Connection, str], bool]
    to_confirm: Callable[[sqlite3.Connection], int]


def scheduler(host: Host, stop: threading.Event) -> None:
    """A round every `_TICK_S`, until stop; the slow looks at the first and every `_SLOW_S`."""
    up_since = last = dt.datetime.now(dt.UTC)
    slow_at: dt.datetime | None = None
    while not stop.wait(_TICK_S):
        now = dt.datetime.now(dt.UTC)
        if seconds_between(last, now) > _SLEPT_S:
            up_since = now
        last = now
        slow = slow_at is None or seconds_between(slow_at, now) >= _SLOW_S
        slow_at = now if slow else slow_at
        try:
            round_once(host, now, up_since, slow=slow)
        except Exception:
            log.exception("notifiche: il giro e' caduto")


def round_once(host: Host, now: dt.datetime, up_since: dt.datetime, *, slow: bool = False) -> int:
    """Tells what is new and sends what is due; how many alerts were told."""
    conn = connect(host.db_path)
    try:
        prefs, home = config.read(conn), home_site(conn)
        when = tower.when(home, now)
        # last night's end and copy come after sunrise: told until noon, whatever is asked since
        nina = replace(when, tonight=when.followed)
        looks: list[Callable[[], Iterable[Notice]]] = [
            lambda: nina_alerts.found(conn, nina, up_since, prefs.language)
        ]
        if slow:
            research = research_alerts.LOOKS if prefs.research_on else ()
            seen = app_alerts.Now(
                conn=conn,
                at=now,
                prefs=prefs,
                home=home,
                tonight=when.tonight,
                data_dir=host.db_path.parent,
                scanning=host.scanning,
                is_away=host.is_away,
                to_confirm=host.to_confirm,
            )
            looks += [partial(look, seen) for look in (*app_alerts.LOOKS, *research)]
        told = sum(_tell(conn, look, now, prefs) for look in looks)
        if told:  # what was told outlives the database
            backup.write_quietly(conn, host.db_path)
        register.deliver(conn, now)
        return told
    finally:
        conn.close()


def _tell(
    conn: sqlite3.Connection,
    look: Callable[[], Iterable[Notice]],
    now: dt.datetime,
    prefs: config.Preferences,
) -> int:
    """One look, told on its own: one that falls holds back neither the others nor what waits."""
    try:
        fresh = register.new(conn, look())
        if not fresh:
            return 0
        with transaction(conn):
            return register.tell(conn, fresh, now, lambda a: getattr(prefs, f"notify_{a}") == 1)
    except Exception:
        log.exception("notifiche: uno sguardo e' caduto")
        return 0
