"""What each project of a setup can shoot on one night, every five minutes (piano-della-notte.md,
"Il piano automatico"): rows, hours to shoot, and per instant floor, twilight and Moon per row."""

# The Moon is read per instant, as a block's bands need (PN, "Luna per oggetto"); the
# Dashboard's night card reads it once at midnight.

import datetime as dt
import sqlite3
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Any, cast

import numpy as np

from ..clock import midnight_of
from ..db import config
from ..ephemeris import bodies, many, moon, sun
from ..ephemeris.grid import night_grid
from ..site_of import Site
from ..units import angular_separations_deg
from ..vocab.filters import DISPLAY_ORDER, MoonBand, Passband, moon_band
from . import project_read, project_seasons
from .night_frame import NightFrame
from .night_light import NightWeather
from .planner_create import start_exposure
from .planner_setups import NoFieldError, rig_setup
from .project_panels import Framing, panel_centers

# The grid of the night, in minutes.
STEP_MIN = 5  # [D tavola v97 Piano della notte: blocks move by 5 min, arrows by 5]
# The star rows (D4) of every open project.
_STARS = (
    "SELECT project_id, filter_key, goal_s, exposure_s, binning FROM project_goals"
    " WHERE role = 'stars' ORDER BY project_id, filter_key"
)


@dataclass(frozen=True, slots=True)
class Line:
    """One filter row of a candidate: what N.I.N.A. shoots and the seconds still to shoot."""

    filter_key: str  # '' without a filter
    filter_name: str | None  # Gear's name, the one the wheel carries
    band: MoonBand
    exposure_s: float
    binning: int
    goal_s: float
    done_s: float
    to_shoot_s: float  # (goal - done) x (1 + margin) - provisional, never below zero
    shown: int = 0  # place in every list of filters (`DISPLAY_ORDER`)
    passband: str | None = None  # canonical, gives the colour; None: no filter known


@dataclass(frozen=True, slots=True)
class FieldGap:
    """Why a setup has no field: the datum missing (`rig_numbers`) and its camera's name."""

    missing: str | None  # None: the setup's numbers are not written yet
    camera: str | None


@dataclass(frozen=True, slots=True)
class Planet:
    """What ExoClock says of a transiting planet."""

    priority: str  # "alert" | "high" | "medium" | "low"
    recent: int  # observations of late
    oc_min: float  # how late the last observations found it, minutes, negative: early
    aperture_in: float  # the least telescope
    known: bool = False  # the setup's own diameter is written, and is enough


@dataclass(frozen=True, slots=True)
class Event:
    """A Ricerca event at a fixed hour, and the block that holds it whole."""

    at: dt.datetime  # the minimum's middle
    first: dt.datetime  # what must be shot, the prediction's error in: no flip in here
    last: dt.datetime
    start: dt.datetime  # its block, as long outside the event as the night allows
    end: dt.datetime
    flip: bool  # the flip's zone falls in the block or its change, outside the event
    computed: bool  # its exposure comes from the setup's own frames
    alt_deg: float  # at the event
    error: dt.timedelta  # one standard deviation of the prediction
    magnitudes: tuple[float, float]  # out of the event and at its faintest
    last_year: int | None  # of the last minimum measured; None: a transit
    planet: Planet | None  # None: a minimum
    done: str | None = None  # the last night its series was shot whole


@dataclass(frozen=True, slots=True)
class Moving:
    """What a NEO or a comet asks of its block: it may stand at any hour it is up, no longer."""

    source: str  # "neocp" | "mpc": where N.I.N.A. finds its place
    title: str  # as the MPC writes it: "29P/Schwassmann-Wachmann"
    rate_arcsec_min: float  # at its fastest over the usable hours
    sigma_arcsec: float | None  # one standard deviation of its place; None: not said
    streak_px: int  # how far it may trail on a frame
    exposure_s: float
    most_s: float  # the longest by hand: over it the object trails, or three frames do not fit
    length: dt.timedelta
    magnitude: float | None
    wanted: bool | None  # the MPC asks for observations; None: it does not say
    computed: bool  # frame and limit come from the setup's own frames
    done: str | None  # the last night it was shot well, on any setup
    ra: np.ndarray  # per instant, degrees
    dec: np.ndarray
    settled: bool = True  # once done it comes last; False: one night only, a second is wanted
    dither_every: int = 0  # frames between two dithers; 0: none
    dither_s: float = 0.0  # what each takes
    parts: int = 1  # blocks in a row for N.I.N.A., the object found and centred again in each


@dataclass(frozen=True, slots=True)
class Visit:
    """What a pulsating variable asks of its block, at any hour it is up: a few frames, or a whole
    cycle of a fast one."""

    type: str  # the VSX's: "M", "SRB"
    period_d: float
    magnitudes: tuple[float, float]  # its brightest and its faintest
    tonight: tuple[float, float] | None  # its brightest and faintest tonight; None: a fast one, all
    cadence_days: int  # it asks to be shot every so many days
    last: str | None  # the night of the user's last visit
    late: float  # cadences passed since then: due from one on
    exposure_s: float
    most_s: float  # the longest by hand: over it its frames do not fit the block
    length: dt.timedelta
    computed: bool  # its exposure comes from the setup's own frames
    peak: dt.datetime | None = None  # an RR Lyrae: its maximum, the block stands around it


@dataclass(frozen=True, slots=True)
class Campaign:
    """What a star the AAVSO asks for wants of its block: a few frames in each of its filters, or a
    series of hours in one."""

    type: str  # the VSX's; "": not said
    magnitudes: tuple[float, float | None]  # its brightest and its faintest; None: not said
    cadence_d: float  # observations wanted every so many days
    priority: bool
    late: float  # cadences since anybody's last observation, in the filter that waits the most
    lately: str | None  # anybody's last observation, UTC
    last: str | None  # the night of the user's last visit
    bands: tuple[str, ...]  # the filters asked that the setup has, the AAVSO's words
    exposure_s: float
    most_s: float  # the longest by hand: over it its frames do not fit the block
    length: dt.timedelta
    computed: bool  # its exposure comes from the setup's own frames
    note: str  # what the AAVSO writes of it
    notice: str | None  # the title of the notice that asks for it
    notice_url: str | None
    series: bool  # followed for hours, not measured once


@dataclass(frozen=True, slots=True)
class Supernova:
    """What a supernova wants of its block: a few frames in each filter the setup has."""

    designation: str  # "2026ahvu"
    type: str  # "Ia-91T"; "": nobody has classified it
    host: str  # its galaxy; "": not known
    mag: float  # the last anybody measured
    seen: str  # its day
    peak_mag: float
    peak_day: str
    cadence_days: int
    last: str | None  # the night of the user's last visit
    bands: tuple[str, ...]
    exposure_s: float
    most_s: float  # the longest by hand: over it its frames do not fit the block
    length: dt.timedelta
    computed: bool  # its exposure comes from the setup's own frames
    alone: bool = False  # gone by now: its galaxy is shot without it
    galaxy_night: str | None = None  # the archive's last night of its galaxy before it blew up


@dataclass(frozen=True)
class Candidate:
    """A project, or one panel of a mosaic, on the night's grid; in Ricerca a star's event."""

    project_id: int  # Ricerca: the star's id in its list
    panel: int  # 0: the whole field; Ricerca: the event's cycle
    panel_count: int
    name: str
    ra_deg: float
    dec_deg: float
    lines: tuple[Line, ...]
    stars: tuple[Line, ...]
    up: np.ndarray  # per instant: above the floor (minimum altitude or low edge), under the roof
    walled: np.ndarray  # per instant: the floor there is the horizon, not the minimum
    roofed: np.ndarray  # per instant: above the site's high edge
    allowed: np.ndarray  # instants x lines: up, sky dark enough for its band, Moon far enough
    transit: dt.datetime | None
    closes: bool  # its last good month is the night's (T8)
    alt: np.ndarray | None = None  # per instant, degrees: the block's curve on the page
    field_gap: FieldGap | None = None  # a mosaic planned as one field, and why
    event: Event | None = None  # Ricerca: the hour is the event's, never moved
    kind: str = "oggetto"  # its blocks' kind: each kind numbers its own objects
    moving: Moving | None = None  # Ricerca: it has no centre of its own
    visit: Visit | None = None  # Ricerca: a pulsating variable, due tonight
    campaign: Campaign | None = None  # Ricerca: a star the AAVSO asks for
    supernova: Supernova | None = None  # Ricerca: one due tonight
    defocus: bool = False  # Ricerca: in focus it fills its pixel too soon for a series

    @property
    def series(self) -> bool:
        """A series through one filter, its exposure measured on the star by N.I.N.A.; not a few
        frames, nor a project."""
        fast = self.visit is not None and self.visit.tonight is None
        return self.event is not None or fast or bool(self.campaign and self.campaign.series)

    @property
    def free(self) -> Moving | Visit | Campaign | Supernova | None:
        """What it asks when its block may stand at any hour; None: it has an hour, or a project."""
        return self.moving or self.visit or self.campaign or self.supernova

    @property
    def to_shoot_s(self) -> float:
        """Every row's seconds still to shoot."""
        return sum(ln.to_shoot_s for ln in self.lines)

    def transits_in(self, start: dt.datetime, end: dt.datetime) -> bool:
        """The object crosses the meridian strictly inside the span."""
        return self.transit is not None and start < self.transit < end


@dataclass(frozen=True)
class NightSky:
    """The night's grid: instants every `STEP_MIN`, Sun band, Moon altitude and position."""

    frame: NightFrame
    instants: list[dt.datetime]
    sky: list[sun.Sky]
    moon_alt: np.ndarray
    moon_ra: np.ndarray
    moon_dec: np.ndarray
    moon_age: float
    weather: NightWeather | None = None  # the forecast on the grid; None without one

    @property
    def passes(self) -> tuple[np.ndarray, np.ndarray]:
        """The cells a plan avoids at its first pass, the forecast's poor ones, and at its second:
        none (rule 6)."""
        none = np.zeros(len(self.instants), dtype=bool)
        return (none if self.weather is None else self.weather.poor), none

    def at(self, i: int) -> dt.datetime:
        """The instant of grid index `i`."""
        return self.instants[i]

    def index(self, t: dt.datetime) -> int:
        """The grid index at or before `t`, clipped to the grid."""
        k = int((t - self.instants[0]).total_seconds() // (STEP_MIN * 60))
        return max(0, min(k, len(self.instants) - 1))

    def index_from(self, t: dt.datetime) -> int:
        """The grid index at or after `t`, clipped to the grid."""
        k = self.index(t)
        return k if self.at(k) >= t else min(k + 1, len(self.instants) - 1)


def night_sky(site: Site, frame: NightFrame) -> NightSky:
    """The Sun band and the Moon on the whole noon-to-noon window, one ephemeris call each."""
    instants = night_grid(frame.window_start, hours=frame.hours, step_min=STEP_MIN)
    kinds = [_band_at(frame.bands, t) for t in instants]
    place = (site.latitude, site.longitude)
    moon_alt = np.array(moon.altitudes(instants, *place))
    ra, dec, _ = cast(Any, bodies.astrometric("moon", instants, place).radec())
    at = midnight_of(frame.day, site.timezone) or frame.window_start
    age = moon.ages_days([at])[0]
    return NightSky(
        frame, instants, kinds, moon_alt, np.asarray(ra.degrees), np.asarray(dec.degrees), age
    )


def _band_at(bands: tuple[sun.SkyBand, ...], t: dt.datetime) -> sun.Sky:
    """The Sun band holding `t`; past the last, the last."""
    for b in bands:
        if b.starts_at <= t < b.ends_at:
            return b.kind
    return bands[-1].kind


def candidates(conn: sqlite3.Connection, ns: NightSky, site: Site, rig_key: str) -> list[Candidate]:
    """The setup's open projects with a centre, one per panel of a mosaic. A body that moves has
    no centre: it is not a deep-sky candidate (planner.md, Sistema solare)."""
    prefs = config.read(conn)
    slots = project_read.slots_by_project(conn)
    stars = _stars(conn, prefs)
    mine = {r[0] for r in conn.execute(_OF_SETUP, (rig_key,))}
    where = Where(ns, site, prefs)
    out = []
    for r in project_read.rows(conn):
        if r["id"] not in mine or r["rig_id"] is None or r["framing"] is None:
            continue
        mine_slots, mine_stars = slots.get(r["id"], []), stars.get(r["id"], ())
        centres, gap = _centres(conn, r)
        if gap is not None:
            r, mine_slots = {**r, "panel_count": 1}, _whole(mine_slots)
        found = _of_project(where, r, mine_slots, mine_stars, centres)
        out += [replace(c, field_gap=gap) for c in found]
    return out


class Lack(StrEnum):
    """What a project lacks for the plan: goal hours or framing (it stays out), or a filter on a
    row of a setup with a wheel (it is shot through the one mounted)."""

    NO_GOAL = "no_goal"
    NO_FRAMING = "no_framing"
    NO_FILTER = "no_filter"


@dataclass(frozen=True, slots=True)
class LeftOut:
    """A project the plan has a word about, and the word's kind."""

    project_id: int
    name: str
    kind: Lack


def left_out(conn: sqlite3.Connection, rig_key: str) -> list[LeftOut]:
    """The setup's open projects no night can plan: no goal hours, else no framing."""
    slots = project_read.slots_by_project(conn)
    mine = {r[0] for r in conn.execute(_OF_SETUP, (rig_key,))}
    out = []
    for r in project_read.rows(conn):
        if r["id"] not in mine:
            continue
        if not any(s.get("goal_s") for s in slots.get(r["id"], [])):
            out.append(LeftOut(r["id"], _name(r), Lack.NO_GOAL))
        elif r["framing"] is None:
            out.append(LeftOut(r["id"], _name(r), Lack.NO_FRAMING))
    return out


def _name(r: dict) -> str:
    """A project's name in the plan: its own, else its object's."""
    return r["name"] or r["object_name"]  # the query gives the slug when the object has no name


# The setup's open projects.
_OF_SETUP = f"SELECT id FROM projects WHERE rig_key = ? AND {project_read.OPEN}"  # noqa: S608


# The camera of a setup, by name; null without one.
_CAMERA_OF = (
    "SELECT i.name FROM rigs r LEFT JOIN instruments i ON i.id = r.camera_id WHERE r.id = ?"
)


def _centres(
    conn: sqlite3.Connection, r: dict
) -> tuple[list[tuple[float, float]], FieldGap | None]:
    """Each panel's centre; one centre for the whole field. A setup without its field has no
    panels (mosaico.md): one centre too, and what the field lacks."""
    f = r["framing"]
    whole = [(f["ra_deg"], f["dec_deg"])]
    if r["panel_count"] <= 1:
        return whole, None
    missing = None
    try:
        s = rig_setup(conn, r["rig_id"])
    except NoFieldError as e:
        s, missing = None, e.missing
    if s is None:
        return whole, FieldGap(missing, conn.execute(_CAMERA_OF, (r["rig_id"],)).fetchone()[0])
    framing = Framing(
        f["ra_deg"], f["dec_deg"], f["rotation_deg"], f["cols"], f["rows"], f["overlap_pct"]
    )
    return panel_centers(framing, s.width_deg, s.height_deg), None


def _whole(slots: list[dict]) -> list[dict]:
    """A mosaic's rows as one field: per filter, the goals its panels would have shot, summed;
    hours done and announced stay on every panel (`_lines` sums them)."""
    shared = project_read.shares_field(slots)
    goals: dict[str, dict] = {}
    for s in slots:
        if s.get("goal_s") and (s["panel"] == 0) == shared:
            bare = {**s, "panel": 0, "goal_s": 0, "done_s": 0, "provisional_s": 0}
            goals.setdefault(s["filter_key"], bare)["goal_s"] += s["goal_s"]
    return [{**s, "goal_s": None} for s in slots] + list(goals.values())


@dataclass(frozen=True, slots=True)
class Where:
    """The night, the site and the preferences every candidate is computed with."""

    sky: NightSky
    site: Site
    prefs: config.Preferences


def _of_project(
    where: Where,
    r: dict,
    slots: list[dict],
    stars: tuple[Line, ...],
    centres: list[tuple[float, float]],
) -> list[Candidate]:
    """One candidate per panel, its rows and its sky; a panel with nothing to shoot stays out."""
    count = r["panel_count"]
    closes = r["window_until_month"] == int(where.sky.frame.day[5:7])
    name = _name(r)
    out = []
    for k, (ra, dec) in enumerate(centres):
        panel = 0 if count <= 1 else k + 1
        lines = _lines(slots, panel, count, where.prefs)
        if not any(ln.to_shoot_s > 0 for ln in lines):
            continue
        ident = (r["id"], panel, count, name, ra, dec)
        out.append(_candidate(where, ident, lines, stars if panel <= 1 else (), closes))
    return out


def _lines(
    slots: list[dict], panel: int, count: int, prefs: config.Preferences
) -> tuple[Line, ...]:
    """The rows of a panel, on its own frames (0: the whole field, on every panel's). A mosaic's
    panels share the field's goal only when none has its own (`project_read.panels`)."""
    own = [s for s in slots if s["panel"] == panel and s.get("goal_s")]
    if count > 1 and project_read.shares_field(slots):
        own = [
            {**s, "goal_s": s["goal_s"] / count}
            for s in slots
            if s["panel"] == 0 and s.get("goal_s")
        ]
    out = []
    for s in own:
        band = moon_band(s["passband"])
        of_key = [x for x in slots if x["filter_key"] == s["filter_key"]]
        counted = [x for x in of_key if count <= 1 or x["panel"] == panel]
        made = sum(x["done_s"] for x in counted)
        said = sum(x["provisional_s"] for x in counted)
        exposure = s["exposure_s"] or float(start_exposure(band, prefs))
        out.append(
            Line(
                s["filter_key"],
                s["filter_name"],
                band,
                exposure,
                s.get("binning") or 1,
                s["goal_s"],
                made,
                project_read.to_shoot_s(s["goal_s"], made, said, prefs.planner_margin_pct),
                shown(s["passband"]),
                s["passband"],
            )
        )
    return tuple(sorted(out, key=lambda ln: (ln.shown, ln.filter_key)))


def shown(passband: str | None) -> int:
    """A row's place in every list of filters of the app: L R G B, Ha OIII SII, then the rest."""
    try:
        return DISPLAY_ORDER.index(Passband(passband))
    except ValueError:
        return len(DISPLAY_ORDER)


def _stars(conn: sqlite3.Connection, prefs: config.Preferences) -> dict[int, tuple[Line, ...]]:
    """Each project's star rows (D4): short frames outside the goal."""
    names = project_read.filter_names(conn)
    out: dict[int, list[Line]] = {}
    for pid, key, goal, exposure, binning in conn.execute(_STARS):
        name, passband = names.get(key, (None, None))
        band = moon_band(passband)
        each_s = exposure or prefs.planner_stars_s
        total = goal or prefs.planner_stars_frames * each_s
        out.setdefault(pid, []).append(
            Line(
                key, name, band, each_s, binning or 1, total, 0.0, total, shown(passband), passband
            )
        )
    return {p: tuple(v) for p, v in out.items()}


def open_sky(
    alt: np.ndarray, az: np.ndarray, site: Site, prefs: config.Preferences
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Per instant of an object's path: above its floor and under the high edge; the floor there
    is the horizon, not the minimum altitude; over the high edge."""
    horizon = site.horizon_at()
    wall = np.array([np.nan if horizon is None else (horizon(a) or np.nan) for a in az])
    floor = np.fmax(float(prefs.planner_alt_deg), wall)
    roofed = np.zeros(len(alt), dtype=bool)
    if site.ceiling is not None:
        roofed = alt > many.horizon_many(site.ceiling, az)
    walled = np.nan_to_num(wall, nan=-90.0) > prefs.planner_alt_deg
    return (alt > floor) & ~roofed, walled, roofed


def _candidate(
    where: Where,
    ident: tuple[int, int, int, str, float, float],
    lines: tuple[Line, ...],
    stars: tuple[Line, ...],
    closes: bool,
) -> Candidate:
    """Floor, transit and each row's allowed instants: up, its twilight, its Moon distance."""
    ns, site, prefs = where.sky, where.site, where.prefs
    pid, panel, count, name, ra, dec = ident
    sky = many.fixed_altaz_many(
        np.array([ra]), np.array([dec]), ns.instants, site.latitude, site.longitude
    )
    alt = sky.alt[:, 0]
    up, walled, roofed = open_sky(alt, sky.az[:, 0], site, prefs)
    sep = angular_separations_deg(ns.moon_ra, ns.moon_dec, ra, dec)
    moon_floor = config.moon_rule(prefs).floor_deg
    allowed = np.zeros((len(ns.instants), len(lines)), dtype=bool)
    for j, ln in enumerate(lines):
        darkest = project_seasons.darkest(frozenset({ln.band}), prefs)
        dark = np.array([sun.at_least(k, darkest) for k in ns.sky])
        far = moon.avoidance_deg(*config.moon_avoidance(prefs, ln.band), ns.moon_age)
        moon_ok = (ns.moon_alt <= moon_floor) | (sep >= far)
        allowed[:, j] = up & dark & moon_ok
    (transit,) = many.transits(ns.instants, sky.ha)
    return Candidate(
        pid,
        panel,
        count,
        name,
        ra,
        dec,
        lines,
        stars,
        up,
        walled,
        roofed,
        allowed,
        transit,
        closes,
        alt,
    )
