"""A setup's night, written by the user (piano-della-notte.md; notte-col-plugin.md par. 5), and
the setups a night plan can be made for: the plugin's dropdown."""

import sqlite3
from dataclasses import dataclass, fields, replace
from enum import StrEnum
from typing import Any

from ..vocab.instruments import InstrumentKind
from . import guide_limit, project_read, rigs, step_times, unfiltered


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
    cool_s: float | None = None
    unpark_s: float | None = None
    open_s: float | None = None
    park_s: float | None = None
    close_s: float | None = None
    warm_s: float | None = None
    slew_s: float | None = None
    focus_s: float | None = None
    filter_s: float | None = None
    dither_s: float | None = None
    download_s: float | None = None
    focus_every_h: float | None = None
    flip_s: float | None = None
    panel_s: float | None = None
    flat_s: float | None = None
    flat_on: bool | None = None
    flip_pause_min: float | None = None
    flip_after_min: float | None = None
    flip_max_min: float | None = None
    winter_temp_c: float | None = None
    spring_temp_c: float | None = None
    summer_temp_c: float | None = None
    autumn_temp_c: float | None = None
    sky_flat_sun_deg: float | None = None  # None: `night_flats.SUN_DEG`
    flat_panel: bool | None = None  # by hand, until the profile says it
    research_flip: bool | None = None  # a flip inside a Ricerca series; None: no
    streak_px: int | None = None  # how far a NEO may trail on a frame; None: `research_moving`
    field_pct: int | None = None  # the part of the field it may cross; None: the same
    guide_loss_pct: float | None = None  # how much guiding may widen the stars; None: `guide_limit`
    guide_limit_arcsec: float | None = None  # the guide RMS that stops a frame; None: the same


FIELDS = tuple(f.name for f in fields(NightSetup))  # the table's columns after `rig_key`
# The seconds of a step nobody wrote nor measured.
USUAL_S = {"slew_s": 180, "focus_s": 300, "download_s": 5}  # [D trial_plan.py: over real nights]
# A setup's written night.
_READ = f"SELECT {', '.join(FIELDS)} FROM rig_night WHERE rig_key = ?"  # noqa: S608
# A setup's night, written whole.
_WRITE = (
    f"INSERT INTO rig_night (rig_key, {', '.join(FIELDS)})"  # noqa: S608 - constant columns
    f" VALUES (?{', ?' * len(FIELDS)}) ON CONFLICT (rig_key) DO UPDATE SET "
    + ", ".join(f"{f} = excluded.{f}" for f in FIELDS)
)
# Columns read back as an enum or a bool, not as SQLite stores them.
_KINDS = {"start_event": StartEvent, "end_event": EndEvent, "flat_on": bool, "flat_panel": bool,
          "research_flip": bool}  # fmt: skip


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
    """Whole: a field not sent is cleared, but what the profile has said stays. ValueError for
    an event without its offset."""
    values = values | from_profile(read(conn, rig_key), read_profile(conn, rig_key))
    for side in ("start", "end"):
        if (values.get(f"{side}_event") is None) != (values.get(f"{side}_offset_min") is None):
            raise ValueError(f"{side}: evento e scarto vanno insieme")
    row = [values.get(f) for f in FIELDS]
    row[FIELDS.index("flat_on")] = None if values.get("flat_on") is None else int(values["flat_on"])
    conn.execute(_WRITE, (rig_key, *row))


@dataclass(frozen=True, slots=True)
class Profile:
    """The setup's N.I.N.A. profile as the plugin's last asks said it (par. 5); None: not said."""

    panel_said: bool | None = None  # the flat panel in `rig_night` is the profile's
    flip_said: bool | None = None  # the flip in `rig_night` is the profile's
    focus_steps: float | None = None  # autofocus, initial offset steps
    focus_exposure_s: float | None = None
    solve_exposure_s: float | None = None
    guide_settle_s: float | None = None
    camera_temp_c: float | None = None
    camera_cool_min: float | None = None
    camera_warm_min: float | None = None
    wheel_positions: int | None = None  # 0: the profile has no wheel
    frame_gap_s: float | None = None  # a download, from the announced frames: `download_times`
    focal_mm: float | None = None  # telescope and camera, for `research_formula`
    focal_ratio: float | None = None
    pixel_um: float | None = None
    camera_bit: int | None = None  # of the files, not of the converter
    camera_gain: int | None = None  # the camera's now: the electrons asked of the user are at it
    camera_e_adu: float | None = None  # electrons a step of the files, at that gain


PROFILE_FIELDS = tuple(f.name for f in fields(Profile))  # the table's columns after `rig_key`
# The profile's last words.
_READ_PROFILE = f"SELECT {', '.join(PROFILE_FIELDS)} FROM rig_profile WHERE rig_key = ?"  # noqa: S608
# The profile's words, written whole.
_WRITE_PROFILE = (
    f"INSERT OR REPLACE INTO rig_profile (rig_key, {', '.join(PROFILE_FIELDS)})"  # noqa: S608
    f" VALUES (?{', ?' * len(PROFILE_FIELDS)})"
)
# The gear's numbers a zero does not write: N.I.N.A. has them empty.
_NEVER_ZERO = ("focal_mm", "focal_ratio", "pixel_um", "camera_bit", "camera_e_adu")
# The flip's numbers: the user's in `rig_night` until an ask says the profile's, written over them.
FLIP_FIELDS = ("flip_pause_min", "flip_after_min", "flip_max_min")
# A flip number or the panel of the profile, over the written one.
_WRITE_OVER = {
    f: f"INSERT INTO rig_night (rig_key, {f}) VALUES (?, ?)"  # noqa: S608 - constant columns
    f" ON CONFLICT (rig_key) DO UPDATE SET {f} = excluded.{f}"
    for f in (*FLIP_FIELDS, "flat_panel")
}
# Frames of a centring: one to see where it points, one to check the correction.
_CENTRING_FRAMES = 2  # [D notte-col-plugin.md par. 5: 2 frames, the slew itself not counted]
# The camera's temperature fields, one per season.
SEASON_TEMPS = ("winter_temp_c", "spring_temp_c", "summer_temp_c", "autumn_temp_c")


def read_profile(conn: sqlite3.Connection, rig_key: str) -> Profile:
    """The profile's last words for the setup; every field None before the first ask."""
    row = conn.execute(_READ_PROFILE, (rig_key,)).fetchone()
    if row is None:
        return Profile()
    values = dict(row)
    for name in ("panel_said", "flip_said"):
        if values[name] is not None:
            values[name] = bool(values[name])
    return Profile(**values)


def write_profile(conn: sqlite3.Connection, rig_key: str, said: dict[str, Any]) -> None:
    """What an ask says, over the last words: a field not in `said` stays, a None clears it (a
    flip's or panel's None says nothing). A negative number that is no temperature: a None."""
    clean = {
        k: None if v is not None and v < 0 and k != "camera_temp_c" else v for k, v in said.items()
    } | {k: None for k in _NEVER_ZERO if k in said and not (said[k] and said[k] > 0)}
    flip = {f: v for f in FLIP_FIELDS if (v := clean.pop(f, None)) is not None}
    whole = len(flip) == len(FLIP_FIELDS)  # part of it would pass a written number off as its own
    for f, v in flip.items() if whole else ():
        conn.execute(_WRITE_OVER[f], (rig_key, v))
    if whole:
        clean["flip_said"] = True
    if (panel := clean.pop("flat_panel", None)) is not None:
        conn.execute(_WRITE_OVER["flat_panel"], (rig_key, panel))
        clean["panel_said"] = True
    p = replace(read_profile(conn, rig_key), **clean)
    conn.execute(_WRITE_PROFILE, (rig_key, *(getattr(p, f) for f in PROFILE_FIELDS)))


def _times(p: Profile) -> dict[str, float]:
    """The night's times nobody has to write: the profile's frames and waits alone, movements not
    counted, and the download the announced frames show."""
    out = {
        "cool_s": p.camera_cool_min and p.camera_cool_min * 60,
        "warm_s": p.camera_warm_min and p.camera_warm_min * 60,
        "dither_s": p.guide_settle_s,
        "download_s": p.frame_gap_s,
    }
    if p.solve_exposure_s is not None:
        out["slew_s"] = round(_CENTRING_FRAMES * p.solve_exposure_s, 1)
    if p.focus_steps is not None and p.focus_exposure_s is not None:
        # [D notte-col-plugin.md par. 5: an autofocus is 2 x steps + 1 frames]
        out["focus_s"] = round((2 * p.focus_steps + 1) * p.focus_exposure_s, 1)
    return {k: v for k, v in out.items() if v is not None}


def automatic(p: Profile, cooled: bool) -> dict[str, float]:
    """What an empty field of the card stands for: "automatico (value)"; seasons, the profile's
    temperature (the plan sends null for it). Nothing of cooling for a camera not known to cool."""
    if not cooled:
        p = replace(p, camera_temp_c=None, camera_cool_min=None, camera_warm_min=None)
    temp = p.camera_temp_c
    return _times(p) | ({} if temp is None else dict.fromkeys(SEASON_TEMPS, temp))


def from_profile(ns: NightSetup, p: Profile) -> dict[str, float | bool]:
    """The flip's numbers and the panel once the profile has said them: read only on the card."""
    read_only = [*(FLIP_FIELDS if p.flip_said else ()), *(["flat_panel"] if p.panel_said else [])]
    said = {f: getattr(ns, f) for f in read_only}
    return {k: v for k, v in said.items() if v is not None}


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
    no_wheel: bool = False  # the user says there is none
    wheel_unknown: bool = False  # nobody says whether there is one

    @property
    def wheel(self) -> bool:
        """A wheel chosen for the setup, seen in its frames, or in its N.I.N.A. profile."""
        return self.wheel_slots is not None or self.slots_unknown

    @property
    def takes_wheel(self) -> bool:
        """Whether a profile's wheel is this setup's: with none known, only on a mono camera; on
        another the wrong setup may be asked (Issue #163)."""
        return self.wheel or (self.colour is False and not self.no_wheel)

    @property
    def sub_line(self) -> str:
        """The line under the setup's name, in the plugin's dropdown and the page's; a wheel nobody
        speaks of is not said."""
        line = sub_line(self.colour, self.wheel_slots, self.wheel)
        return line.split(" · ")[0] if self.wheel_unknown else line  # glifo-ok: board sep


# Setup keys with at least one open project.
_OPEN = f"SELECT DISTINCT rig_key FROM projects WHERE {project_read.OPEN}"  # noqa: S608
_SLOTS = "SELECT slots FROM instruments WHERE id = ?"  # a filter wheel's slots
# The wheel most seen in a setup's frames (FWHEEL), as the setup's card lists it.
_SEEN_WHEEL = (
    "SELECT piece_id FROM rig_parts WHERE rig_id = ? AND kind = 'filter_wheel'"
    " AND piece_id IS NOT NULL ORDER BY position LIMIT 1"
)
# A setup's camera: its name and the type its files voted; no row without one.
_CAMERA = (
    "SELECT i.name, i.camera_type FROM rigs AS r JOIN instruments AS i ON i.id = r.camera_id"
    " WHERE r.id = ?"
)
# What the files say of a camera's cooling, by name.
_COOLED = "SELECT cooled FROM instruments WHERE kind = ? AND name = ?"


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
    wheel of its profile, else of `wheel_piece`; "Senza ruota" wins over both."""
    w = _wheel(conn, rig_id, key)
    bare = Plannable(
        rig_id, key, name, None, w.slots,
        slots_unknown=w.unsized, no_wheel=w.none, wheel_unknown=w.unknown,
    )  # fmt: skip
    cam = conn.execute(_CAMERA, (rig_id,)).fetchone()
    if cam is None:
        return bare
    kind = unfiltered.camera_type(conn, cam["name"], cam["camera_type"])
    colour = None if kind is None else kind == "color"
    return replace(bare, colour=colour, cooled=_cooled(conn, cam["name"]), camera=cam["name"])


@dataclass(frozen=True, slots=True)
class _Wheel:
    """A setup's wheel: its places, or a wheel whose places are not known, "Senza ruota", or
    nobody says; all empty, a profile without one."""

    slots: int | None = None
    unsized: bool = False
    none: bool = False
    unknown: bool = False


def wheel_piece(conn: sqlite3.Connection, rig_id: int) -> int | None:
    """The wheel the user chose for the setup, else the one most seen in its frames."""
    wheel = rigs.chosen_for(conn, rig_id).get("filter_wheel")
    if wheel is None:
        seen = conn.execute(_SEEN_WHEEL, (rig_id,)).fetchone()
        wheel = None if seen is None else seen[0]
    return wheel


def _wheel(conn: sqlite3.Connection, rig_id: int, key: str) -> _Wheel:
    """The setup's wheel: "Senza ruota", then the profile's places, then the piece's slots."""
    if rigs.says_no_wheel(conn, key):
        return _Wheel(none=True)
    said = read_profile(conn, key).wheel_positions
    if said:
        return _Wheel(said)
    piece = wheel_piece(conn, rig_id)
    if piece is None:
        return _Wheel(unknown=said is None)
    slots = conn.execute(_SLOTS, (piece,)).fetchone()[0]
    return _Wheel(slots, unsized=slots is None)


def wheel_slots(conn: sqlite3.Connection, rig_id: int, rig_key: str) -> int | None:
    """The places of the setup's wheel; None: no wheel, or its places not known."""
    return _wheel(conn, rig_id, rig_key).slots


def _cooled(conn: sqlite3.Connection, camera: str) -> bool | None:
    """Whether a camera cools: its card, else its files; None: not known."""
    files = conn.execute(_COOLED, (InstrumentKind.CAMERA, camera)).fetchone()[0]
    said = unfiltered.camera_card(conn, camera, "cooled", files)
    return None if said is None else bool(said)


def cools(conn: sqlite3.Connection, rig_key: str) -> bool:
    """Whether the setup has a camera known to cool."""
    rig = dict(rigs.rigs_with_keys(conn)).get(rig_key)
    camera = rig["camera"] if rig else None
    return bool(camera and _cooled(conn, camera))


def for_the_night(conn: sqlite3.Connection, rig_key: str) -> NightSetup:
    """The night as it runs, automatics in the empty fields. Zero, no such step: cooling of a camera
    not known to cool, filter changes without a wheel."""
    ns = read(conn, rig_key)
    automatics = _times(read_profile(conn, rig_key))
    automatics |= {f: t.seconds for f, t in step_times.read(conn, rig_key).items()}
    if (rig := dict(rigs.rigs_with_keys(conn)).get(rig_key)) is not None:
        automatics |= guide_limit.automatic(conn, rig["id"], ns.guide_loss_pct)
    ns = replace(ns, **{k: v for k, v in automatics.items() if getattr(ns, k) is None})
    if rigs.says_no_wheel(conn, rig_key):
        ns = replace(ns, filter_s=0.0)
    if cools(conn, rig_key):
        return ns
    return replace(ns, cool_s=0.0, warm_s=0.0)


def sub_line(colour: bool | None, wheel_slots: int | None, wheel: bool | None = None) -> str:
    """'mono / ruota 7 filtri', "a colori / senza ruota", 'mono / ruota' (a wheel, slots not
    known): the plugin shows it. `wheel` None: a wheel when its slots are known."""
    kind = {True: "a colori", False: "mono", None: "camera"}[colour]
    if wheel is None:
        wheel = wheel_slots is not None
    slots = "ruota" if wheel_slots is None else f"ruota {wheel_slots} filtri"
    return f"{kind} · {slots if wheel else 'senza ruota'}"  # glifo-ok: board sep
