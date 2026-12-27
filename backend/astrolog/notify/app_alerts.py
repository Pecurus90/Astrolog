"""The app's own alerts (notifiche.md par. 1): archive, weather, projects, system, a switch each.
Read from what the app already wrote; the register keeps what was already told."""

import datetime as dt
import json
import shutil
import sqlite3
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import Final

from ..clock import in_zone, iso_z, kept, seconds_between
from ..db import config, troubles
from ..db.troubles import Trouble, What
from ..site_of import Site
from ..spine import project_read
from ..spine.project_ahead import Group
from ..spine.project_tonight import State
from ..weather.score import shown_clarity, verdict_of
from . import register, words
from .push import Message
from .register import Notice

_HOUR_S, _DAY_S = 3600, 86400  # [T] units
# Folders are read one after the other: this long without a new one, the round is over.
_QUIET_S = 2 * 60  # [T]
# How long a scan, a lost frame, a trouble are news.
_SCAN_LASTS_S, _TROUBLE_LASTS_S = 2 * _HOUR_S, _DAY_S  # [T]
# A folder that does not answer for less is a NAS waking up.
_AWAY_S = 10 * 60  # [T]
# Frames announced longer ago than this are no longer looked for.
_LOST_DAYS = 14  # [T]
# The hour, at the site, from which the night is told: the forecast of the afternoon is in.
_EVENING_H = 17  # [T]
# The night is worse when it loses more than this of the clarity told, out of 100.
_WORSE = 5  # [T notifiche.md par. 1]
# The hour, at the site, of what happens at midnight: nobody is woken for a new month.
_MORNING_H = 9  # [T]
# Free space under which AstroLog's disk is almost full, and over which it no longer is.
_LOW_GIB, _ENOUGH_GIB = 2, 3  # [T] a night of previews and a new catalogue fit
# Bytes of a gibibyte.
_GIB = 2**30  # [C IEC 80000-13: gibi]

# The scans closed after an instant; a read of `Behind` never closes, so it stays out.
_SCANS = "SELECT SUM(born) AS new, MAX(ended_at) AS ended FROM pipeline_scans WHERE ended_at > ?"
# Scans that failed after an instant, where the folder's one before had not. A folder away is a
# trouble of its own: its closed receipt would tell it twice.
_FAILED = (
    "SELECT s.ended_at, r.path FROM pipeline_scans AS s"
    " JOIN pipeline_roots AS r ON r.id = s.root_id"
    " WHERE s.ended_at > ? AND s.status IN ('aborted', 'error')"
    " AND s.reason IS NOT 'root_unreachable'"
    " AND COALESCE((SELECT p.status IN ('aborted', 'error') AND p.reason IS NOT 'root_unreachable'"
    " FROM pipeline_scans AS p WHERE p.root_id = s.root_id AND p.ended_at IS NOT NULL"
    " AND p.id < s.id ORDER BY p.id DESC LIMIT 1), 0) = 0 ORDER BY s.id"
)
# Announced frames never found, by night.
_LOST = (
    "SELECT night_date, SUM(frames) AS n FROM project_announced"
    " WHERE state = 'not_found' AND night_date >= ? GROUP BY night_date ORDER BY night_date"
)
# A night's summary from the chosen model.
_NIGHT = "SELECT summary_json FROM weather_view WHERE site_id = ? AND night_date = ? AND model = ?"
# The projects that this month is good for and the one before was not.
_SEASON = (
    "SELECT a.project_id FROM project_seasons AS a JOIN project_seasons AS b"
    " ON b.project_id = a.project_id WHERE a.month = ? AND a.good = 1 AND b.month = ?"
    " AND b.good = 0"
)


class Alert(StrEnum):
    """The switches, each the preference `notify_<alert>`."""

    SCAN = "scan"
    SCAN_FAILED = "scan_failed"
    LOST = "lost"
    NIGHT = "night"
    GOAL = "goal"
    SEASON = "season"
    BACKUP = "backup"
    KEY = "key"
    DISK = "disk"
    # the Ricerca's (`research_alerts`)
    NEO = "neo"
    COMET = "comet"
    SUPERNOVA = "supernova"
    CAMPAIGN = "campaign"
    TONIGHT = "tonight"
    FOLLOWED = "followed"
    MEASURES = "measures"
    MPEC = "mpec"


# Kinds where a switch has more than one.
_FOLDER: Final = "folder"  # of SCAN_FAILED: it does not answer
_WORSENED: Final = "worsened"  # of NIGHT
_OPEN: Final = "open"  # of GOAL, never told: the project was seen short of it


@dataclass(frozen=True, slots=True)
class Now:
    """What every look needs."""

    conn: sqlite3.Connection
    at: dt.datetime
    prefs: config.Preferences
    home: Site | None
    tonight: str  # home's
    data_dir: Path
    scanning: Callable[[], bool]
    is_away: Callable[[sqlite3.Connection, str], bool]  # a folder, asked now
    to_confirm: Callable[[sqlite3.Connection], int]

    @property
    def local(self) -> dt.datetime | None:
        """The hour at home; None without a home or its zone."""
        zone = self.home.timezone if self.home else None
        return in_zone(iso_z(self.at), zone) if zone else None

    def since(self, seconds: float) -> str:
        """The instant so many seconds ago, as the database writes it."""
        return iso_z(self.at - dt.timedelta(seconds=seconds))

    def notice(  # noqa: PLR0913
        self,
        alert: Alert,
        episode: str,
        said: Mapping[str, object] = MappingProxyType({}),
        *,
        kind: str | None = None,
        subject: str = "",
        at: str | None = None,
        lasts_s: int = _SCAN_LASTS_S,
        path: str,
        quiet: bool = False,
    ) -> Notice:
        """A notice in the app's language; `at`: when it happened, now if not said."""
        what = kind or alert
        title, body = words.app(self.prefs.language, what, said)
        return Notice(
            alert=alert,
            subject=subject,
            kind=what,
            episode=episode,
            at=kept(at) if at else self.at,
            message=Message(
                title=words.short(title, register.TITLE_MOST),
                body=words.short(body, register.BODY_MOST),
                path=path,
                tag=f"{alert}-{register.print_of(subject)}",
                lasts_s=lasts_s,
            ),
            quiet=quiet,
        )

    def seen(self, alert: Alert, kind: str, episode: str, subject: str = "") -> Notice:
        """Something the register keeps and nobody is told."""
        return self.notice(alert, episode, kind=kind, subject=subject, path="", quiet=True)


def _scans(now: Now) -> Iterator[Notice]:
    """New frames in the archive since the last time it was told, one for a whole round of folders
    however long, and what is to confirm."""
    if now.scanning():
        return
    told = register.last_at(now.conn, Alert.SCAN) or ""
    row = now.conn.execute(_SCANS, (told,)).fetchone()
    if not row["new"]:
        return
    if _QUIET_S <= seconds_between(kept(row["ended"]), now.at) < _SCAN_LASTS_S:
        said = {"new": row["new"], "asks": now.to_confirm(now.conn)}
        path = "/da-confermare" if said["asks"] else "/archivio"
        yield now.notice(Alert.SCAN, row["ended"], said, at=row["ended"], path=path)


def _scans_failed(now: Now) -> Iterator[Notice]:
    """A scan that fails after one that did not; a folder that stays away."""
    page = "/impostazioni/cartelle"
    for row in now.conn.execute(_FAILED, (now.since(_SCAN_LASTS_S),)).fetchall():
        said, at = {"folder": row["path"]}, row["ended_at"]
        yield now.notice(Alert.SCAN_FAILED, at, said, subject=row["path"], at=at, path=page)
    for t in _folders_away(now):
        yield now.notice(
            Alert.SCAN_FAILED, t.since, {"folder": t.about}, kind=_FOLDER, subject=t.about,
            at=t.since, lasts_s=_TROUBLE_LASTS_S, path=page,
        )  # fmt: skip


def _folders_away(now: Now) -> list[Trouble]:
    """The folders away for long and still so: asked again, since only a scan would find one that
    came back."""
    away = []
    for t in troubles.every(now.conn):
        if t.what != What.FOLDER or seconds_between(kept(t.since), now.at) < _AWAY_S:
            continue
        if now.is_away(now.conn, t.about):
            away.append(t)
        else:
            troubles.over(now.conn, What.FOLDER, t.about)
    return away


def _lost(now: Now) -> Iterator[Notice]:
    """Frames N.I.N.A. announced that no scan found: one a night."""
    since = (dt.date.fromisoformat(now.tonight) - dt.timedelta(days=_LOST_DAYS)).isoformat()
    for row in now.conn.execute(_LOST, (since,)).fetchall():
        said = {"night": row["night_date"], "frames": row["n"]}
        night = row["night_date"]  # the subject too, or on a device a night would hide another
        yield now.notice(Alert.LOST, night, said, subject=night, path="/progetti")


def _night(now: Now) -> Iterator[Notice]:
    """From the evening: tonight is good, once; then, if it is, that it got worse."""
    if now.home is None or not is_evening(now):
        return
    known = clarity(now, now.home)
    if known is None:
        return
    # another site or model is another forecast: its clarity is not compared with this one's
    subject = f"{now.home.id} {now.prefs.weather_model}"
    shown = shown_clarity(known)
    before = register.last(now.conn, Alert.NIGHT, subject, Alert.NIGHT)
    if before is None or not before.episode.startswith(now.tonight):
        if verdict_of(known) == "go":
            said = {"clarity": shown, "project": _to_resume(now)}
            episode = f"{now.tonight} {shown}"
            yield now.notice(Alert.NIGHT, episode, said, subject=subject, path="/meteo")
        return
    told = int(before.episode.split()[1])
    if before.told and shown < told - _WORSE:
        said = {"before": told, "clarity": shown}
        yield now.notice(
            Alert.NIGHT, now.tonight, said, kind=_WORSENED, subject=subject, path="/meteo"
        )


def is_evening(now: Now) -> bool:
    """From the evening of tonight's date on, past midnight too."""
    if now.local is None:
        return False
    night = dt.date.fromisoformat(now.tonight)
    return now.local >= dt.datetime.combine(night, dt.time(_EVENING_H), now.local.tzinfo)


def clarity(now: Now, home: Site) -> float | None:
    """Tonight's Transparency at home, 0-100, as the Meteo wrote it; None: not known, or the hours
    it was judged on are over."""
    ask = (home.id, now.tonight, now.prefs.weather_model)
    row = now.conn.execute(_NIGHT, ask).fetchone()
    if row is None:
        return None
    summary = json.loads(row["summary_json"])
    ends = [dt.datetime.fromisoformat(b["ends_at"]) for b in summary["sky_bands"] if b["judged"]]
    return None if ends and max(ends) <= now.at else summary["transparency"]


def _to_resume(now: Now) -> str | None:
    """The first running project, by priority, that tonight gives some exposure to."""
    for r in _unfinished(now.conn):
        t = r["tonight"]
        if t is None or r["goal_reached"] or r["group"] != Group.RUNNING:
            continue
        if t["night_date"] == now.tonight and t["state"] == State.KNOWN and t["exposure_s"]:
            return _name(r)
    return None


def _unfinished(conn: sqlite3.Connection) -> list[dict]:
    """The projects not declared finished, by priority."""
    return [r for r in project_read.rows(conn) if r["group"] != Group.FINISHED]


def _name(project: Mapping[str, str]) -> str:
    """The project's name, else its object's."""
    return project["name"] or project["object_name"] or project["catalog_slug"]


def _goals(now: Now) -> Iterator[Notice]:
    """A project that reaches its goal, if it was ever seen short of one: those found full at the
    first look are no news."""
    for r in _unfinished(now.conn):
        if r["goal_s"] is None:
            continue
        subject = f"{r['catalog_slug']} {r['rig_title']}"
        said = {"name": _name(r), "done_s": r["done_s"]}
        goal = f"{r['goal_s']:.0f}"
        if not r["goal_reached"]:
            yield now.seen(Alert.GOAL, _OPEN, goal, subject)
            continue
        short_once = register.last(now.conn, Alert.GOAL, subject, _OPEN) is not None
        yield now.notice(
            Alert.GOAL, goal, said, subject=subject, path="/progetti", quiet=not short_once,
            lasts_s=_TROUBLE_LASTS_S,
        )  # fmt: skip


def _seasons(now: Now) -> Iterator[Notice]:
    """The first morning of a month: the projects that enter their good months, all in one."""
    local = now.local
    if local is None or local.day > 1 or local.hour < _MORNING_H:
        return
    before = (local.month - 2) % 12 + 1
    entering = {r[0] for r in now.conn.execute(_SEASON, (local.month, before)).fetchall()}
    waiting = [r for r in _unfinished(now.conn) if not r["goal_reached"]]
    names = [_name(r) for r in waiting if r["id"] in entering]
    if names:
        yield now.notice(Alert.SEASON, f"{local:%Y-%m}", {"names": names}, path="/progetti")


def _system(now: Now) -> Iterator[Notice]:
    """AstroLog's own: the answers' file not written, a key refused, its disk almost full."""
    free = shutil.disk_usage(now.data_dir).free / _GIB
    going = {t.what for t in troubles.every(now.conn)}
    low = free < (_ENOUGH_GIB if What.DISK in going else _LOW_GIB)
    troubles.note(now.conn, What.DISK, wrong=low)
    told_by = {
        What.BACKUP: (Alert.BACKUP, "/impostazioni/backup"),
        What.KEY: (Alert.KEY, "/impostazioni/servizi"),
        What.DISK: (Alert.DISK, "/"),
    }
    for t in troubles.every(now.conn):
        if t.what in told_by:
            alert, page = told_by[t.what]
            said = {"service": t.about, "free_gb": free}
            yield now.notice(
                alert,
                t.since,
                said,
                subject=t.about,
                at=t.since,
                lasts_s=_TROUBLE_LASTS_S,
                path=page,
            )


# Every look, each on its own: one that falls does not stop the others.
LOOKS = (_scans, _scans_failed, _lost, _night, _goals, _seasons, _system)
