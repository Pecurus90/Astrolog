"""The round of the notifications (notifiche.md par. 2): it looks at what the app already wrote,
tells what is new and sends it, never inside the plugin's request."""

import datetime as dt
import logging
import sqlite3
import threading
from pathlib import Path

from ..clock import iso_z, night_date, seconds_between
from ..db import config
from ..db.connect import connect
from ..db.transaction import transaction
from ..site_of import home_site
from ..spine import backup, tower
from . import nina_alerts, register

log = logging.getLogger(__name__)

# How often it looks: the status comes every 15 s, and an alert half a minute late is in time.
_TICK_S = 60 / 3  # [T] three looks a minute
# A round so late means the machine slept: what was silent meanwhile was AstroLog.
_SLEPT_S = 3 * 60  # [T]


def scheduler(db_path: str, stop: threading.Event) -> None:
    """A round every `_TICK_S`, until stop."""
    up_since = last = dt.datetime.now(dt.UTC)
    while not stop.wait(_TICK_S):
        now = dt.datetime.now(dt.UTC)
        if seconds_between(last, now) > _SLEPT_S:
            up_since = now
        last = now
        try:
            round_once(db_path, now, up_since)
        except Exception:
            log.exception("notifiche: il giro e' caduto")


def round_once(db_path: str | Path, now: dt.datetime, up_since: dt.datetime) -> int:
    """Tells what is new and sends what is due; how many alerts were told."""
    conn = connect(db_path)
    try:
        told = 0
        try:  # a look that falls does not hold back what already waits to leave
            told = _nina(conn, now, up_since)
        except Exception:
            log.exception("notifiche: gli avvisi di N.I.N.A. non si sono letti")
        if told:  # what was told outlives the database
            backup.write_quietly(conn, db_path)
        register.deliver(conn, now)
        return told
    finally:
        conn.close()


def _nina(conn: sqlite3.Connection, now: dt.datetime, up_since: dt.datetime) -> int:
    """N.I.N.A.'s alerts."""
    home, prefs = home_site(conn), config.read(conn)
    tonight = str(night_date(iso_z(now), home.timezone if home else None))
    found = nina_alerts.found(tower.cards(conn, now, tonight), up_since, prefs.language)
    fresh = register.new(conn, found)
    if not fresh:
        return 0
    with transaction(conn):
        return register.tell(conn, fresh, now, on=prefs.notify_nina == 1)
