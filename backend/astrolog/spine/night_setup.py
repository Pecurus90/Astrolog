"""A setup's night, written by the user (piano-della-notte.md; notte-col-plugin.md par. 5), and
the setups a night plan can be made for: the plugin's dropdown."""

import sqlite3
from dataclasses import dataclass, fields, replace
from enum import StrEnum
from typing import Any

from ..vocab.instruments import InstrumentKind
from . import project_read, rigs, unfiltered


class StartEvent(StrEnum):
    """What the night starts from, lightest first: sunset, end of civil, nautical, astronomical."""

    SUNSET = "sunset"
    CIVIL = "civil"
    NAUTICAL = "nautical"
    ASTRONOMICAL = "astronomical"


class EndEvent(StrEnum):
    """What the night ends at, darkest first: astronomical dawn, nautical, civil, sunrise."""

    ASTRONOMICAL = "astronomical"
    NAUTICAL = "nautical"
    CIVIL = "civil"
    SUNRISE = "sunrise"


@dataclass(frozen=True, slots=True)
class NightSetup:
    """One setup's night as written; None: not written ("nessuna convenzione: scegli tu")."""

    start_event: StartEvent | None = None
    start_offset_min: int | None = None
    end_event: EndEvent | None = None
    end_offset_min: int | None = None
    cool_min: float | None = None
    unpark_min: float | None = None
    open_min: float | None = None
    park_min: float | None = None
    close_min: float | None = None
    warm_min: float | None = None
    slew_min: float | None = None
    focus_min: float | None = None
    filter_s: float | None = None
    dither_s: float | None = None
    download_s: float | None = None
    focus_every_h: float | None = None
    flip_min: float | None = None
    panel_s: float | None = None
    flat_min: float | None = None
    flat_on: bool | None = None
    flip_pause_min: float | None = None
    flip_after_min: float | None = None
    flip_max_min: float | None = None
    winter_temp_c: float | None = None
    spring_temp_c: float | None = None
    summer_temp_c: float | None = None
    autumn_temp_c: float | None = None
    sky_flat_sun_deg: float | None = None  # None: `night_flats.SUN_DEG`


FIELDS = tuple(f.name for f in fields(NightSetup))  # the table's columns after `rig_key`
# A setup's written night.
_READ = f"SELECT {', '.join(FIELDS)} FROM rig_night WHERE rig_key = ?"  # noqa: S608
# A setup's night, written whole.
_WRITE = (
    f"INSERT INTO rig_night (rig_key, {', '.join(FIELDS)})"  # noqa: S608 - constant columns
    f" VALUES (?{', ?' * len(FIELDS)}) ON CONFLICT (rig_key) DO UPDATE SET "
    + ", ".join(f"{f} = excluded.{f}" for f in FIELDS)
)
# Columns read back as an enum or a bool, not as SQLite stores them.
_KINDS = {"start_event": StartEvent, "end_event": EndEvent, "flat_on": bool}


def read(conn: sqlite3.Connection, rig_key: str) -> NightSetup:
    """The setup's night; every field None when nothing is written."""
    row = conn.execute(_READ, (rig_key,)).fetchone()
    if row is None:
        return NightSetup()
    values = dict(zip(FIELDS, row, strict=True))
    for name, kind in _KINDS.items():
        if values[name] is not None:
            values[name] = kind(values[name])
    return NightSetup(**values)


def write(conn: sqlite3.Connection, rig_key: str, values: dict[str, Any]) -> None:
    """Whole: a field not sent is cleared. ValueError for an event without its offset."""
    for side in ("start", "end"):
        if (values.get(f"{side}_event") is None) != (values.get(f"{side}_offset_min") is None):
            raise ValueError(f"{side}: evento e scarto vanno insieme")
    row = [values.get(f) for f in FIELDS]
    row[FIELDS.index("flat_on")] = None if values.get("flat_on") is None else int(values["flat_on"])
    conn.execute(_WRITE, (rig_key, *row))


# The profile's last word on a flat panel (par. 5: AstroLog keeps the profile's values per setup).
_READ_PANEL = "SELECT flat_panel FROM rig_profile WHERE rig_key = ?"
# The panel the plugin's ask said, over the last one.
_WRITE_PANEL = (
    "INSERT INTO rig_profile (rig_key, flat_panel) VALUES (?, ?)"
    " ON CONFLICT (rig_key) DO UPDATE SET flat_panel = excluded.flat_panel"
)


def read_panel(conn: sqlite3.Connection, rig_key: str) -> bool | None:
    """Whether the setup's N.I.N.A. profile has a flat panel; None: no ask has said it yet."""
    row = conn.execute(_READ_PANEL, (rig_key,)).fetchone()
    return None if row is None or row[0] is None else bool(row[0])


def write_panel(conn: sqlite3.Connection, rig_key: str, panel: bool) -> None:
    """What the plugin's ask says of the profile's flat panel, kept for the asks that do not."""
    conn.execute(_WRITE_PANEL, (rig_key, int(panel)))


@dataclass(frozen=True, slots=True)
class Plannable:
    """A setup with open projects: the plugin's dropdown and the page's."""

    id: int
    rig_key: str
    name: str
    colour: bool | None  # None: the camera's type is not known
    wheel_slots: int | None  # None: no wheel, or its slots not known
    cooled: bool | None = None  # None: not known whether the camera cools
    camera: str | None = None  # its name, None without one
    slots_unknown: bool = False  # a wheel whose slots are not known

    @property
    def wheel(self) -> bool:
        """A wheel chosen for the setup, or seen in its frames."""
        return self.wheel_slots is not None or self.slots_unknown

    @property
    def sub_line(self) -> str:
        """The line under the setup's name, in the plugin's dropdown and the page's."""
        return sub_line(self.colour, self.wheel_slots, self.wheel)


# Setup keys with at least one open project.
_OPEN = f"SELECT DISTINCT rig_key FROM projects WHERE {project_read.OPEN}"  # noqa: S608
_SLOTS = "SELECT slots FROM instruments WHERE id = ?"  # a filter wheel's slots
# The wheel most seen in a setup's frames (FWHEEL), as the setup's card lists it.
_SEEN_WHEEL = (
    "SELECT piece_id FROM rig_parts WHERE rig_id = ? AND kind = 'filter_wheel'"
    " AND piece_id IS NOT NULL ORDER BY position LIMIT 1"
)
# A camera's name and the type its files voted.
_CAMERA = "SELECT name, camera_type FROM instruments WHERE id = ?"
# What the files say of a camera's cooling, by name.
_COOLED = "SELECT cooled FROM instruments WHERE kind = ? AND name = ?"
# A setup's camera.
_RIG_CAMERA = "SELECT camera_id FROM rigs WHERE id = ?"


def plannable(conn: sqlite3.Connection) -> list[Plannable]:
    """Every setup with an open project, by name: a plan has nothing to put in the others."""
    open_keys = {r[0] for r in conn.execute(_OPEN)}
    names = rigs.titles(conn)
    out = []
    for key, row in rigs.rigs_with_keys(conn):
        if key in open_keys:
            out.append(_plannable(conn, row["id"], key, names[row["id"]]))
    return sorted(out, key=lambda p: (p.name, p.id))


def listed(conn: sqlite3.Connection) -> list[Plannable]:
    """The page's dropdown: the plannable setups; with no open project, every setup (board v100,
    nessun progetto, keeps 'FRA400' and its line)."""
    return plannable(conn) or every(conn)


def every(conn: sqlite3.Connection) -> list[Plannable]:
    """Every setup, by name: Impostazioni writes a night before the first project."""
    names = rigs.titles(conn)
    out = [_plannable(conn, r["id"], k, names[r["id"]]) for k, r in rigs.rigs_with_keys(conn)]
    return sorted(out, key=lambda p: (p.name, p.id))


def _plannable(conn: sqlite3.Connection, rig_id: int, key: str, name: str) -> Plannable:
    """One setup's colour, cooling and wheel: the camera's card (written, else the files'), the
    wheel the user chose for it, else the one most seen in its frames."""
    wheel = rigs.chosen_for(conn, rig_id).get("filter_wheel")
    if wheel is None:
        seen = conn.execute(_SEEN_WHEEL, (rig_id,)).fetchone()
        wheel = None if seen is None else seen[0]
    slots = None if wheel is None else conn.execute(_SLOTS, (wheel,)).fetchone()[0]
    camera = conn.execute(_RIG_CAMERA, (rig_id,)).fetchone()[0]
    cam = None if camera is None else conn.execute(_CAMERA, (camera,)).fetchone()
    kind = None if cam is None else unfiltered.camera_type(conn, cam["name"], cam["camera_type"])
    colour = None if kind is None else kind == "color"
    cooled = None if cam is None else _cooled(conn, cam["name"])
    unknown = wheel is not None and slots is None
    named = None if cam is None else cam["name"]
    return Plannable(rig_id, key, name, colour, slots, cooled, named, unknown)


def _cooled(conn: sqlite3.Connection, camera: str) -> bool | None:
    """Whether a camera cools: its card, else its files; None: not known."""
    files = conn.execute(_COOLED, (InstrumentKind.CAMERA, camera)).fetchone()[0]
    said = unfiltered.camera_card(conn, camera, "cooled", files)
    return None if said is None else bool(said)


def for_the_night(conn: sqlite3.Connection, rig_key: str) -> NightSetup:
    """The written night as it runs: a camera not known to cool has no cooling and no warming, as
    the plugin gets none (zero: the setup has no such step)."""
    ns = read(conn, rig_key)
    cameras = {key: r["camera"] for key, r in rigs.rigs_with_keys(conn)}
    camera = cameras.get(rig_key)
    if camera and _cooled(conn, camera):
        return ns
    return replace(ns, cool_min=0.0, warm_min=0.0)


def sub_line(colour: bool | None, wheel_slots: int | None, wheel: bool | None = None) -> str:
    """'mono / ruota 7 filtri', "a colori / senza ruota", 'mono / ruota' (a wheel, slots not
    known): the plugin shows it. `wheel` None: a wheel when its slots are known."""
    kind = {True: "a colori", False: "mono", None: "camera"}[colour]
    if wheel is None:
        wheel = wheel_slots is not None
    slots = "ruota" if wheel_slots is None else f"ruota {wheel_slots} filtri"
    return f"{kind} · {slots if wheel else 'senza ruota'}"  # glifo-ok: board sep
