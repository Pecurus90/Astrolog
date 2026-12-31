"""The last live status of each setup (notte-col-plugin.md par. 8): N.I.N.A. sends one every few
seconds and only the last is kept. What changed from the one before goes in the night's diary."""

import sqlite3
from dataclasses import astuple, dataclass, fields, replace
from enum import StrEnum
from typing import Final

from ..clock import kept, seconds_between
from ..site_of import night_said
from . import night_events
from .night_events import NightEvent

# Diary kinds of the app's own, seen between two statuses.
OBJECT: Final = "object"  # a new one began
FLIP: Final = "flip"  # the same object, the other side
STAR_LOST: Final = "star_lost"  # PHD2 looks for its guide star
GUIDE_BACK: Final = "guide_back"  # and has it again


# Offline after this many statuses missed.
MISSED: Final = 3  # [D ACCORDO, 26/12, and the board v92.3]


class Phase(StrEnum):
    """The sequence, as the plugin writes it."""

    RUNNING = "in_corso"
    WAITING = "attesa"
    STILL = "ferma"
    TRIAL = "prova"  # the app's own: the sequence that measures the times, not the night's


class Guide(StrEnum):
    """PHD2's state, as the plugin writes it; `calibra` and `ferma` pass through."""

    GUIDING = "guida"
    LOST = "stella_persa"


# What a setup's night last said of its guide star.
_LAST_GUIDE = (
    "SELECT kind FROM night_events WHERE setup_id = ? AND night_date = ? AND kind IN (?, ?)"
    " ORDER BY arrived_at DESC, rowid DESC LIMIT 1"
)
# The mount moves: its side is not settled yet.
_MOVING: Final = "in_movimento"


@dataclass(frozen=True, slots=True, kw_only=True)
class LiveStatus:
    """One status, its fields the table's columns; None: N.I.N.A. does not say it."""

    setup_id: int
    interval_s: float
    said_at: str  # on N.I.N.A.'s clock
    night_date: str | None = None
    block: str | None = None
    object_name: str | None = None
    phase: str | None = None
    wait_ends_at: str | None = None
    exposing: bool = False
    exposure_start: str | None = None
    exposure_s: float | None = None
    exposure_filter: str | None = None
    exposure_binning: int | None = None
    guide_phase: str | None = None
    guide_rms_arcsec: float | None = None
    guide_ra_arcsec: float | None = None
    guide_dec_arcsec: float | None = None
    camera_temp_c: float | None = None
    cooler_pct: float | None = None
    mount_phase: str | None = None
    pier_side: str | None = None
    settled_side: str | None = None  # the side of the last exposure on this object
    air_temp_c: float | None = None
    dew_point_c: float | None = None
    disk_free_gb: float | None = None
    roof: str | None = None
    safe: bool | None = None
    # on AstroLog's clock, since when each has been as it is: the last status alone does not say;
    # `phase` counts from the last silence, when the plugin's queue may still be on its way
    phase_since: str | None = None
    roof_since: str | None = None
    safe_since: str | None = None
    arrived_at: str

    def of_trial(self) -> "LiveStatus":
        """What a trial's status says of the night: the equipment, and that no object of it is
        being shot."""
        return LiveStatus(
            phase=Phase.TRIAL, **{name: getattr(self, name) for name in _BESIDE_THE_SEQUENCE}
        )


# The fields that do not tell what the sequence does.
_BESIDE_THE_SEQUENCE: Final = (
    "setup_id", "interval_s", "said_at", "night_date", "camera_temp_c", "cooler_pct",
    "mount_phase", "pier_side", "air_temp_c", "dew_point_c", "disk_free_gb", "roof", "safe",
    "arrived_at",
)  # fmt: skip


def arrive(conn: sqlite3.Connection, status: LiveStatus, project_id: int | None) -> bool:
    """Caller's transaction. Keeps the status over the setup's last and writes what changed;
    `False`: no such setup, nothing kept."""
    if not is_setup(conn, status.setup_id):
        return False
    now = replace(status, night_date=night_said(conn, status.night_date, status.said_at))
    before = of(conn, now.setup_id)
    if before is not None and before.night_date != now.night_date:
        before = None  # another night: nothing to compare
    now = replace(
        now,
        settled_side=_settled(before, now),
        phase_since=_since(before if _followed(before, now) else None, now, "phase"),
        roof_since=_since(before, now, "roof"),
        safe_since=_since(before, now, "safe"),
    )
    names = [f.name for f in fields(now)]
    marks = ", ".join("?" * len(names))  # segnaposto-ok: the columns
    conn.execute(
        f"INSERT OR REPLACE INTO live_status ({', '.join(names)}) VALUES ({marks})",  # noqa: S608
        astuple(now),
    )
    for kind, level in _changes(before, now, _was_lost(conn, now)):
        night_events.arrive(conn, _event(now, kind, level, project_id))
    return True


def is_setup(conn: sqlite3.Connection, setup_id: int) -> bool:
    """The setup is one of AstroLog's."""
    return conn.execute("SELECT 1 FROM rigs WHERE id = ?", (setup_id,)).fetchone() is not None


def of(conn: sqlite3.Connection, setup_id: int) -> LiveStatus | None:
    """The setup's last status; None: its plugin never sent one."""
    row = conn.execute("SELECT * FROM live_status WHERE setup_id = ?", (setup_id,)).fetchone()
    if row is None:
        return None
    said = dict(row)
    safe = None if said["safe"] is None else bool(said["safe"])
    return LiveStatus(**{**said, "exposing": bool(said["exposing"]), "safe": safe})


def _was_lost(conn: sqlite3.Connection, now: LiveStatus) -> bool:
    """The night's diary has the guide star lost and not found yet."""
    row = conn.execute(_LAST_GUIDE, (now.setup_id, now.night_date, STAR_LOST, GUIDE_BACK))
    last = row.fetchone()
    return last is not None and last[0] == STAR_LOST


def _settled(before: LiveStatus | None, now: LiveStatus) -> str | None:
    """The side it exposes the object from; without an exposure of the sequence the last known: the
    object is said before the mount goes to it, still on the side of the one before."""
    exposes = now.exposing and now.exposure_s is not None and now.mount_phase != _MOVING
    if now.pier_side is not None and exposes:
        return now.pier_side
    same = before is not None and before.object_name == now.object_name
    return before.settled_side if before is not None and same else None


def _followed(before: LiveStatus | None, now: LiveStatus) -> bool:
    """The plugin was not silent between the two: no more statuses missed than it may."""
    if before is None:
        return False
    silence_s = seconds_between(kept(before.arrived_at), kept(now.arrived_at))
    return silence_s <= MISSED * now.interval_s


def _since(before: LiveStatus | None, now: LiveStatus, what: str) -> str:
    """Since when a field has had its value: carried from the status before while it is the same."""
    if before is not None and getattr(before, what) == getattr(now, what):
        return getattr(before, f"{what}_since") or now.arrived_at
    return now.arrived_at


def _changes(
    before: LiveStatus | None, now: LiveStatus, was_lost: bool
) -> list[tuple[str, str | None]]:
    """The diary's kinds and levels this status brings: a new object, a flip on the same one, the
    guide star lost and found."""
    out: list[tuple[str, str | None]] = []
    same = before is not None and before.object_name == now.object_name
    if now.object_name is not None and not same:
        out.append((OBJECT, None))
    sides = (before.settled_side if before else None, now.settled_side)
    if now.object_name is not None and same and None not in sides and sides[0] != sides[1]:
        out.append((FLIP, "info"))
    before_guide = before.guide_phase if before else None
    if now.guide_phase == Guide.LOST and before_guide != Guide.LOST:
        out.append((STAR_LOST, "errore"))
    if now.guide_phase == Guide.GUIDING and was_lost:
        out.append((GUIDE_BACK, "info"))
    return out


def _event(now: LiveStatus, kind: str, level: str | None, project_id: int | None) -> NightEvent:
    """A change as a line of the night; its id cannot meet one of the plugin's uuids."""
    return NightEvent(
        id=f"live-{now.setup_id}-{kind}-{now.said_at}",
        setup_id=now.setup_id,
        project_id=project_id,
        night_date=now.night_date,
        block=now.block,
        happened_at=now.said_at,
        kind=kind,
        level=level,
        object_name=now.object_name,
        arrived_at=now.arrived_at,
    )
