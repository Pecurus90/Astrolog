"""NEOs and comets on a setup's night (ricerca.md, "NEO e comete"): how long a frame before the
object trails, how long a block before it leaves the field, and where in the night it goes."""

import datetime as dt
import json
import math
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass, replace
from enum import StrEnum

import numpy as np

from ..clock import parse_iso
from ..db import config
from ..ephemeris import many
from ..site_of import Site
from ..units import ARCSEC_PER_DEG, angular_separations_deg
from . import research_exposure, research_formula, rigs
from .night_block import flip_zone
from .night_compose import Block, Rules
from .night_sky import STEP_MIN, Candidate, Moving, NightSky, open_sky
from .planner_setups import NoFieldError, Setup, rig_setup
from .research_events import CLEAR_FIRST, SIGMAS, Rig, done, night_of, one_row, series_filter
from .research_exposure import Reach

KINDS = ("neo", "cometa")  # the blocks' kinds, the plugin's words for them
# How long an object may trail on a frame, unless the star's own width is smaller.
STREAK_ARCSEC = 6.0  # [D notte-col-plugin.md, R4 blocks: about six arcseconds]
# The part of the field the object may cross, unless the setup says another.
FIELD_PCT = 80  # [U NEOCP Helper, SensorAreaUsage: 0.8]
# Positions a night needs of an object.
POSITIONS = 3  # [C MPC, Reporting Observations: at least three observations a night]
# Minutes they are spread over.
ARC_MIN = 60  # [C MPC, Reporting Observations: over a period of an hour or so]
# The shortest arc that says an orbit, minutes.
ARC_LEAST_MIN = 30  # [C BAA, NEO follow-up 5.3: 30 to 60 minutes]
# Blocks in a row at most for one that leaves the field sooner than that.
PARTS_MOST = 3  # [C BAA, NEO follow-up 5.3: a fast one is centred again along its track]
# Frames stacked along the motion, at least: under them a dither takes time for nothing.
STACK_LEAST = 11  # [C MPC, Tycho Tracker: minimum 11; dithering "absolutely essential"]
# Frames between two dithers: of a long frame, of one shorter than this many seconds.
DITHER_EVERY, LONG_S = (5, 10), 30  # [D the plugin's ACCORDO: 5 to 10, or it takes half the time]
# A dither nobody wrote nor measured, seconds.
DITHER_S = 45  # [D trial_plan.py: 35-61 s over real nights]
# Signal over noise of one position, its frames stacked along the motion.
SNR_LEAST = 5  # [T] a detection at five sigma
# The faintest object proposed to a setup without measured frames.
START_MAG = 18.0  # [T] a small telescope with a minute's frame
# A comet's magnitude is the whole coma's: how much fainter its middle is, as a star.
HEAD_FAINTER_MAG = 3.0  # [T] a sixteenth of its light; the MPC gives no other number
_CELL = dt.timedelta(minutes=STEP_MIN)  # of the grid blocks stand on
# Two rows of a path this far apart hold no position between them: the MPC left the hours out.
_GAP = dt.timedelta(minutes=61)  # [D research/moving.py: hourly rows at the widest]

# The site's targets, by name.
_TARGETS = (
    "SELECT id, kind, source, name, title, sigma_arcsec, wanted, path_json FROM moving_targets"
    " WHERE site_id = ? ORDER BY id"
)
_ASKED = "SELECT 1 FROM moving_targets_fetch WHERE site_id = ?"  # whether the user ever asked


class Gap(StrEnum):
    """Why a setup has no moving object tonight, before looking at the sky."""

    NO_LIST = "no_list"  # never downloaded for this site
    NO_FILTER = "no_filter"  # no filter that lets a broad band through
    NO_FIELD = "no_field"  # no pixel, sensor or focal length: neither streak nor field
    NOT_ASKED = "not_asked"  # the plugin wants other kinds tonight


# Nights an object is wanted on before it counts as done.
NIGHTS = 2  # [C MPC, Reporting Observations: two nights close to each other]
# On how many nights each was shot well, on any setup.
_NIGHTS = (
    "SELECT kind, name, COUNT(DISTINCT night_date), MAX(night_date) FROM research_done"
    " GROUP BY kind, name"
)


@dataclass(frozen=True, slots=True)
class _Track:
    """A path on the night's grid; `known`: the instants the MPC gave positions around."""

    ra: np.ndarray
    dec: np.ndarray
    rate: np.ndarray
    sigma: np.ndarray  # arcsec, one standard deviation; NaN: the MPC gives none
    mag: np.ndarray  # NaN: the MPC gives none
    known: np.ndarray


def candidates(
    conn: sqlite3.Connection, sky: NightSky, site: Site, rig: Rig, rules: Rules
) -> tuple[tuple[Candidate, ...], Gap | None]:
    """The objects the setup can follow tonight: who needs observations first, then who sets
    first."""
    rows = conn.execute(_TARGETS, (site.id,)).fetchall()
    if not rows and conn.execute(_ASKED, (site.id,)).fetchone() is None:
        return (), Gap.NO_LIST
    glass = series_filter(conn, *rig[:3], order=CLEAR_FIRST)
    if glass is None:
        return (), Gap.NO_FILTER
    try:
        setup = rig_setup(conn, rig[0])
    except NoFieldError:
        setup = None
    if setup is None:
        return (), Gap.NO_FIELD
    night = night_of(sky, site, rules)
    if night is None:
        return (), None
    dark = night.dark.copy()
    dark[: night.edges[0]] = dark[night.edges[1] :] = False
    reach = research_formula.reach(conn, rig, glass)
    moon_floor = config.moon_rule(rules.prefs).floor_deg
    shot = {kind: done(conn, kind) for kind in KINDS}
    out = []
    for r in rows:
        track = _track(json.loads(r["path_json"]), sky.instants)
        path = many.fixed_altaz_paired(
            track.ra, track.dec, sky.instants, site.latitude, site.longitude
        )
        up, walled, roofed = open_sky(path.alt, path.az, site, rules.prefs)
        apart = angular_separations_deg(sky.moon_ra, sky.moon_dec, track.ra, track.dec)
        far = (apart >= rules.prefs.research_moon_deg) | (sky.moon_alt <= moon_floor)
        ok = up & track.known & dark & far
        last = shot[r["kind"]].get(r["name"])
        moving = _moving(r, last, track, ok, setup, reach, rules) if ok.any() else None
        if moving is None or not _starts(ok, moving.length // _CELL).any():
            continue
        line = one_row(glass, moving.exposure_s, moving.length, research_exposure.binning(reach))
        best = int(np.argmax(np.where(ok, path.alt, -90.0)))
        (transit,) = many.transits(sky.instants, path.ha[:, None])
        out.append(
            Candidate(
                r["id"],
                0,
                1,
                r["name"],
                float(track.ra[best]),
                float(track.dec[best]),
                (line,),
                (),
                up,
                walled,
                roofed,
                ok[:, None],
                transit,
                closes=False,
                alt=path.alt,
                kind=r["kind"],
                moving=moving,
            )  # fmt: skip
        )
    return tuple(sorted(out, key=_order)), None


def second_nights(
    conn: sqlite3.Connection, cands: Sequence[Candidate], day: str
) -> tuple[Candidate, ...]:
    """The candidates in order again, those shot on one night only, before `day`, among who needs
    observations."""
    nights = {(kind, name): (n, last) for kind, name, n, last in conn.execute(_NIGHTS)}
    out = []
    for c in cands:
        m = c.moving
        assert m is not None  # `candidates` gives one to each
        count, last = nights.get((c.kind, c.name), (NIGHTS, day))
        out.append(replace(c, moving=replace(m, settled=count >= NIGHTS or last >= day)))
    return tuple(sorted(out, key=_order))


def _order(c: Candidate) -> tuple[str, bool, int, int]:
    """Those already shot last, the oldest before; then who needs observations (to confirm, said by
    the MPC, or shot on one night only), then who sets first."""
    m = c.moving
    assert m is not None  # `candidates` gives one to each
    last = int(np.flatnonzero(c.allowed[:, 0])[-1])
    needed = m.source == "neocp" or m.wanted or not m.settled
    return (m.done or "") if m.settled else "", not needed, last, c.project_id


def _track(path: list[list], instants: Sequence[dt.datetime]) -> _Track:
    """The path's rows on the grid, between two of them along the great circle's chord: angles
    would break where the right ascension starts again."""
    times = [t for row in path if (t := parse_iso(row[0])) is not None]
    at = np.array([t.timestamp() for t in times])
    grid = np.array([t.timestamp() for t in instants])
    ra, dec = (np.radians([row[k] for row in path]) for k in (1, 2))
    xyz = np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])
    x, y, z = (np.interp(grid, at, v) for v in xyz)
    ends = np.concatenate(([-np.inf], at, [np.inf]))
    before = ends[np.searchsorted(ends, grid, "right") - 1]
    after = ends[np.searchsorted(ends, grid)]
    mag, sigma = (np.array([row[k] for row in path], dtype=float) for k in (3, 5))
    return _Track(
        np.degrees(np.arctan2(y, x)) % 360,
        np.degrees(np.arctan2(z, np.hypot(x, y))),
        np.interp(grid, at, [row[4] for row in path]),
        np.interp(grid, at, sigma),
        np.interp(grid, at, mag),
        after - before <= _GAP.total_seconds(),
    )


def _moving(  # noqa: PLR0913
    r: sqlite3.Row,
    shot: str | None,
    track: _Track,
    ok: np.ndarray,
    setup: Setup,
    reach: Reach,
    rules: Rules,
) -> Moving | None:
    """Its frame and its block at its fastest over the usable hours; None: too fast, too little
    known, too bright or too faint for the setup."""
    scale, rate = setup.scale_arcsec_px, float(track.rate[ok].max())
    streak_px = rules.setup.streak_px or _streak_px(setup, reach)
    trailing = math.inf if rate == 0 else streak_px * scale / rate * 60
    mag, spread = _known(track.mag[ok]), _known(-track.sigma[ok])
    exposure = min(reach.longest_s, trailing, _spares(r["kind"], mag, reach))
    if exposure < 1:
        return None
    exposure = float(int(exposure))
    said = [s for s in (r["sigma_arcsec"], spread and -spread) if s is not None]
    sigma = max(said, default=None)
    share = (rules.setup.field_pct or FIELD_PCT) / 100
    half = min(setup.width_deg, setup.height_deg) * ARCSEC_PER_DEG * share / 2
    room = half - SIGMAS * (sigma or 0.0)
    crossing = math.inf if rate == 0 else room / rate  # minutes, the change before it included
    change = rules.timing.change_s / 60
    minutes = min(ARC_MIN, crossing - change)
    length = _CELL * int(max(0.0, minutes) / STEP_MIN)
    download = rules.setup.download_s or 0.0
    frames = int(length / dt.timedelta(seconds=exposure + download))
    if frames < POSITIONS:
        return None
    parts = 1
    if minutes < ARC_LEAST_MIN:
        parts = min(PARTS_MOST, math.ceil(ARC_LEAST_MIN / (minutes + change)))
    whole = _CELL * int((parts * minutes + (parts - 1) * change) / STEP_MIN)
    every, dither = 0, 0.0
    if r["kind"] == "neo" and parts * frames >= STACK_LEAST:
        every = DITHER_EVERY[exposure < LONG_S]
        dither = DITHER_S if rules.setup.dither_s is None else rules.setup.dither_s
        frames = int(length / dt.timedelta(seconds=exposure + download + dither / every))
    if _too_faint(mag, reach, parts * frames * exposure):
        return None
    by_hand = float(int(min(trailing, length.total_seconds() / POSITIONS - download)))
    wanted = None if r["wanted"] is None else bool(r["wanted"])
    return Moving(
        r["source"], r["title"], rate, sigma, streak_px, exposure, by_hand, whole, mag,
        wanted, reach.measured, shot, track.ra, track.dec, dither_every=every,
        dither_s=dither, parts=parts,
    )  # fmt: skip


def _spares(kind: str, mag: float | None, reach: Reach) -> float:
    """Seconds before the object fills its pixel; a bright comet is never left out: its light is
    spread, and a second is as short as a frame gets."""
    if mag is None:
        return math.inf
    if kind == "neo":
        return reach.fills_s(mag)
    return max(1.0, reach.fills_s(mag + HEAD_FAINTER_MAG))


def _streak_px(setup: Setup, reach: Reach | None) -> int:
    """Pixels an object may trail when the setup says nothing: six arcseconds, or a star's own
    width when the measured frames show it smaller."""
    scale = setup.scale_arcsec_px
    streak = STREAK_ARCSEC
    if reach is not None and reach.measured:
        streak = min(streak, reach.fwhm_px * scale)
    return max(1, int(streak / scale))


def automatic(conn: sqlite3.Connection, rig_id: int, rig_key: str) -> dict[str, float]:
    """What the setup's two empty fields stand for: "automatico (value)"; no streak for a setup
    without its scale."""
    out: dict[str, float] = {"field_pct": FIELD_PCT}
    glass = series_filter(conn, rig_id, rig_key, not rigs.says_no_wheel(conn, rig_key), CLEAR_FIRST)
    reach = None if glass is None else research_exposure.reach(conn, rig_id, glass.name)
    try:
        setup = rig_setup(conn, rig_id)
    except NoFieldError:
        return out
    assert setup is not None  # the caller's setup exists
    return {**out, "streak_px": _streak_px(setup, reach)}


def _known(values: np.ndarray) -> float | None:
    """The least of the values the MPC gives; None when it gives none."""
    given = values[~np.isnan(values)]
    return float(given.min()) if len(given) else None


def _too_faint(mag: float | None, reach: Reach, shot_s: float) -> bool:
    """Whether the setup cannot see it in a third of the block's frames together."""
    if mag is None:
        return True
    if not reach.measured:
        return mag > START_MAG
    return reach.snr_1s * 10 ** (-0.4 * mag) * math.sqrt(shot_s / POSITIONS) < SNR_LEAST


def _starts(ok: np.ndarray, cells: int) -> np.ndarray:
    """The cells a block of that length may start at, every one of its own usable, edges in."""
    out = np.zeros(len(ok), dtype=bool)
    if cells < len(ok):
        held = np.concatenate(([0], np.cumsum(ok)))
        out[: len(ok) - cells] = held[cells + 1 :] - held[: len(ok) - cells] == cells + 1
    return out


def fill(
    sky: NightSky, cands: Sequence[Candidate], kept: Sequence[Block], rules: Rules
) -> list[Block]:
    """Each object where it stands highest in what `kept` leaves free, a change on both sides and
    clear of the flip; first in the hours fit for it, then in the poor ones (rule 6)."""
    out = list(kept)
    for avoid in sky.passes:
        for c in cands:
            if any((b.kind, b.project_id) == (c.kind, c.project_id) for b in out):
                continue
            block = _placed(sky, c, out, rules, avoid)
            if block is not None:
                out.append(block)
    return sorted(out, key=lambda b: b.start)


def _placed(
    sky: NightSky, c: Candidate, others: Sequence[Block], rules: Rules, avoid: np.ndarray
) -> Block | None:
    """The object's block at its best free hour; None: no room for it."""
    m = c.free
    assert m is not None and c.alt is not None  # `candidates` gives both to each
    cells = m.length // _CELL
    free = [
        k
        for k in np.flatnonzero(_starts(c.allowed[:, 0] & ~avoid, cells)).tolist()
        if clear(sky.at(k), sky.at(k) + m.length, c, others, rules)
    ]
    if not free:
        return None
    alt = c.alt
    k = max(free, key=lambda k: float(min(alt[k], alt[k + cells])))
    start = sky.at(k)
    return Block(f"{c.kind}.{c.project_id}", c.kind, c.project_id, 0, start, start + m.length)


def clear(
    start: dt.datetime, end: dt.datetime, c: Candidate, others: Sequence[Block], rules: Rules
) -> bool:
    """A change apart from every other block, and the flip's zone out of it, its change too."""
    change = dt.timedelta(seconds=rules.timing.change_s)
    zone = flip_zone(rules.setup, c.transit)
    if zone is not None and start - change < zone[1] and end > zone[0]:
        return False
    return all(end + change <= o.start or o.end + change <= start for o in others)


def held(sky: NightSky, c: Candidate, b: Block) -> Block | None:
    """A saved block on tonight's path: same hour, no longer than the object allows; None: there
    it is no longer up, known or clear of the Moon, or a few frames where a series is now wanted."""
    m = c.free
    assert m is not None  # `candidates` gives one to each
    if c.campaign is not None and c.campaign.series and b.end - b.start < m.length:
        return None
    end = min(b.end, b.start + m.length)
    usable = c.allowed[sky.index(b.start) : sky.index_from(end) + 1, 0]
    return replace(b, end=end) if usable.all() else None


def in_block(sky: NightSky, c: Candidate, b: Block) -> Candidate:
    """The candidate where it is at the middle of its block: the plugin reads one place."""
    m = c.moving
    assert m is not None  # `candidates` gives one to each
    k = sky.index(b.start + (b.end - b.start) / 2)
    return replace(c, ra_deg=float(m.ra[k]), dec_deg=float(m.dec[k]))
