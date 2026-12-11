"""Each object-rig pair with frames and no project: hours and framing of the project born from them.
The Planner reads them all; the first reading's question (ADR 0052) only those read then."""

import itertools
import math
import sqlite3
import statistics
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import astuple, dataclass, field

from ..db.replace_table import replace_rows
from ..vocab.bodies import moves
from .project_panels import MOSAIC_MAX, Framing, offsets, panel_of, shift, unshift
from .stages import StageName, pending_by_stage

# [C N.I.N.A. Framing Assistant: overlapPercentage = 0.2] (as `projects.overlap_pct`)
OVERLAP_PCT = 20.0
# no framing: frames count by name; 1 x 1 at N.I.N.A.'s 20% (`projects` defaults)
NO_FRAMING = (None, None, None, 1, 1, OVERLAP_PCT)
# [C N.I.N.A. PlateSolveSettings.cs rotationTolerance = 1.0] frames of one grid share its angle
_ROTATION_TOLERANCE_DEG = 1.0
# Most a grid's overlap measured on its two axes may differ, in percent points.
# [T a grid has one overlap: two axes measured apart by rounding and dither, not by more]
_OVERLAP_AGREE_PCT = 5.0
# The work after the reading that names objects and places frames on the sky (`chain.py`).
_SKY_STAGES = (StageName.SOLVE, StageName.NORMALIZE, StageName.IDENTIFY, StageName.GROUP)
# The first reading is the user's first gesture read to the end in at least one folder.
_FIRST = (
    "SELECT gesture FROM pipeline_scans WHERE status = 'ok' AND gesture IS NOT NULL"
    " ORDER BY id LIMIT 1"
)
# A gesture's scans still open and when the last one ended.
_CLOSED = "SELECT COUNT(*) - COUNT(ended_at), MAX(ended_at) FROM pipeline_scans WHERE gesture = ?"


def first_reading_end(conn: sqlite3.Connection) -> str | None:
    """When the first reading closed, every folder of its gesture; `None` before."""
    row = conn.execute(_FIRST).fetchone()
    if row is None:
        return None
    still_open, ended = conn.execute(_CLOSED, (row[0],)).fetchone()
    return ended if still_open == 0 else None


def asked(conn: sqlite3.Connection) -> bool:
    """The question is asked once the first reading closed and its sky settled: before, objects
    are still being named and a framing would be born empty."""
    if first_reading_end(conn) is None:
        return False
    return not any(pending_by_stage(conn, _SKY_STAGES).values())


@dataclass(frozen=True, slots=True)
class Sky:
    """A solved frame: centre J2000 and the WCS angle (CROTA2, `fits/header_wcs.py`)."""

    ra_deg: float
    dec_deg: float
    crota_deg: float | None
    mirrored: bool
    panel: int | None = None  # `frames.panel_id` of a mosaic's frame


def _around(values: Sequence[float], origin: float) -> float:
    """Median of right ascensions on the circle, unwrapped around one of them."""
    return (origin + statistics.median((v - origin + 180.0) % 360.0 - 180.0 for v in values)) % 360


def _axial_mean(angles: Sequence[float]) -> float:
    """Mean of angles modulo 180, doubled then halved (Mardia & Jupp, Directional Statistics,
    2000, 9.3): 179 and 1 average to 0, not 90."""
    s = sum(math.sin(math.radians(2 * a)) for a in angles)
    c = sum(math.cos(math.radians(2 * a)) for a in angles)
    return round(math.degrees(math.atan2(s, c)) / 2 % 180.0, 2) % 180.0


def framing_of(skies: Sequence[Sky], field_deg: tuple[float, float] | None) -> Framing | None:
    """One field over the frames' median centre, turned as they were; `None` when it cannot hold
    them all (a mirrored or unturned frame, no rig field, a frame outside), so none lose hours."""
    if not skies or field_deg is None or any(s.mirrored or s.crota_deg is None for s in skies):
        return None
    ra = _around([s.ra_deg for s in skies], skies[0].ra_deg)
    dec = statistics.median(s.dec_deg for s in skies)
    # the project's angle is minus the WCS one: same corners on 3 real frames, 2 rigs (44.1)
    turn = _axial_mean([-(s.crota_deg or 0.0) % 180.0 for s in skies])
    framing = Framing(ra, dec, turn, 1, 1, OVERLAP_PCT)
    inside = all(panel_of(framing, *field_deg, s.ra_deg, s.dec_deg) is not None for s in skies)
    return framing if inside else None


def _axial_gap(a: float, b: float) -> float:
    """Degrees between two angles read as axes, modulo 180: 0 to 90."""
    return abs((a - b + 90.0) % 180.0 - 90.0)


def _panel_centres(skies: Sequence[Sky]) -> list[tuple[float, float]]:
    """Each panel's centre, the median of its frames (as `framing_of`)."""
    by: dict[int, list[Sky]] = defaultdict(list)
    for s in skies:
        by[s.panel or 0].append(s)
    return [
        (_around([s.ra_deg for s in g], g[0].ra_deg), statistics.median(s.dec_deg for s in g))
        for g in by.values()
    ]


def _groups(values: Sequence[float], gap: float) -> list[float]:
    """Positions along one axis; those nearer than `gap` are one, at their mean."""
    groups: list[list[float]] = []
    for v in sorted(values):
        if groups and v - groups[-1][-1] < gap:
            groups[-1].append(v)
        else:
            groups.append([v])
    return [statistics.fmean(g) for g in groups]


def _axis(groups: Sequence[float], side: float) -> tuple[int, float | None]:
    """Panels along one axis and the overlap they say: the step is the nearest two groups."""
    if len(groups) == 1:
        return 1, None
    step = min(b - a for a, b in itertools.pairwise(groups))
    return round((groups[-1] - groups[0]) / step) + 1, (1 - step / side) * 100


def _overlap(*said: float | None) -> float | None:
    """One overlap for the grid, to 1%; the axes that say one must agree."""
    found = [o for o in said if o is not None]
    if not found or max(found) - min(found) > _OVERLAP_AGREE_PCT:
        return None
    pct = float(round(statistics.fmean(found)))
    return pct if 0 <= pct < 100 else None  # two panels two steps apart say a negative one


def _holds(
    grid: Framing, field_deg: tuple[float, float], centres: list[tuple[float, float]],
    skies: Sequence[Sky],
) -> bool:  # fmt: skip
    """Each panel near its own cell (a quarter side), one a cell; every frame inside a panel."""
    w, h = field_deg
    cells = offsets(grid, w, h)
    taken: set[int] = set()
    for c in centres:
        p = unshift(grid, *c)
        if p is None:
            return False
        x, y = p
        n = min(range(len(cells)), key=lambda i: math.dist((x, y), cells[i]))
        if abs(x - cells[n][0]) > w / 4 or abs(y - cells[n][1]) > h / 4 or n in taken:
            return False
        taken.add(n)
    return all(panel_of(grid, w, h, s.ra_deg, s.dec_deg) is not None for s in skies)


def mosaic_framing(skies: Sequence[Sky], field_deg: tuple[float, float] | None) -> Framing | None:
    """The grid a confirmed mosaic's panels say (DECISIONI v83 43 (c)); `None` when they cannot
    hold one. Only frames with a panel count: the others neither shape nor cancel it."""
    mine = [s for s in skies if s.panel is not None]
    if not mine or field_deg is None or any(s.mirrored or s.crota_deg is None for s in mine):
        return None
    turns = [-(s.crota_deg or 0.0) % 180.0 for s in mine]
    turn = _axial_mean(turns)
    if max(_axial_gap(t, turn) for t in turns) > _ROTATION_TOLERANCE_DEG:
        return None
    centres = _panel_centres(mine)
    if len(centres) == 1:
        return framing_of(mine, field_deg)
    ra = _around([c[0] for c in centres], centres[0][0])
    origin = Framing(ra, statistics.median(c[1] for c in centres), turn, 1, 1, OVERLAP_PCT)
    points = [p for c in centres if (p := unshift(origin, *c)) is not None]
    if len(points) < len(centres):
        return None
    xs = _groups([p[0] for p in points], field_deg[0] / 2)
    ys = _groups([p[1] for p in points], field_deg[1] / 2)
    (cols, ox), (rows, oy) = _axis(xs, field_deg[0]), _axis(ys, field_deg[1])
    overlap = _overlap(ox, oy)
    if overlap is None or max(cols, rows) > MOSAIC_MAX:
        return None
    centre = shift(origin, (xs[0] + xs[-1]) / 2, (ys[0] + ys[-1]) / 2)
    grid = Framing(*centre, turn, cols, rows, overlap)
    return grid if _holds(grid, field_deg, centres, mine) else None


@dataclass(slots=True)
class Pair:
    """The frames of one object and rig without a project, as the frames' loop meets them."""

    rig_id: int
    first: bool = False  # a frame read in the first reading
    mosaic: bool = False
    frames: int = 0
    integration_s: float = 0.0
    nights: set[str] = field(default_factory=set)
    skies: list[Sky] = field(default_factory=list)
    hours: dict[str, list[float]] = field(default_factory=lambda: defaultdict(new_tally))


def new_tally() -> list[float]:
    """A filter's frames, seconds and frames without a duration, as `tally` counts them."""
    return [0, 0.0, 0]


def tally(counted: list[float], frame: sqlite3.Row) -> None:
    """One frame into a filter's hours: a frame without a duration adds no seconds, it is said."""
    counted[0] += 1
    counted[1] += frame["exposure_s"] or 0.0
    counted[2] += frame["exposure_s"] is None


def meet(pair: Pair, frame: sqlite3.Row, filter_key: str, first_end: str | None, slug: str) -> None:
    """One frame into its pair of `slug`: read in the first reading, in a mosaic, counted, solved.
    A panel only in the pair of the mosaic's catalog answer: a `name:` one stays without a grid."""
    pair.first |= first_end is not None and frame["read_at"] <= first_end
    pair.mosaic |= frame["mosaic_key"] is not None
    if frame["set_aside"] is not None:
        return  # hours and framing count as a project's would (selezione.md, "Le ore")
    if frame["ra_deg"] is not None:
        panel = frame["panel_id"] if frame["mosaic_slug"] == slug else None
        pair.skies.append(Sky(frame["ra_deg"], frame["dec_deg"], frame["crota_deg"],
                              bool(frame["mirrored"]), panel))  # fmt: skip
    if frame["night"] is not None:
        pair.nights.add(frame["night"])
    pair.frames += 1
    pair.integration_s += frame["exposure_s"] or 0.0
    tally(pair.hours[filter_key], frame)


def write(
    conn: sqlite3.Connection,
    pairs: dict[tuple[str, str], Pair],
    fields: dict[int, tuple[float, float]],
) -> None:
    """Whole, with `project_frames`; bodies and comets stay out. A mosaic's pair has the grid of
    its panels (a `name:` answer none) and is not asked: Da confermare answers the mosaic."""
    offers: list[tuple[object, ...]] = []
    hours: list[tuple[object, ...]] = []
    for (slug, key), p in pairs.items():
        if p.frames == 0 or moves(slug):
            continue
        field_deg = fields.get(p.rig_id)
        if any(s.panel is not None for s in p.skies):
            f = mosaic_framing(p.skies, field_deg)
        else:
            f = None if p.mosaic else framing_of(p.skies, field_deg)
        sky = NO_FRAMING if f is None else astuple(f)
        last = max(p.nights, default=None)
        asked = int(p.first and not p.mosaic)
        offers.append((slug, key, p.rig_id, p.frames, p.integration_s, last,
                       len(p.nights) or None, asked, *sky))  # fmt: skip
        hours += [(slug, key, k, int(n), s, int(u)) for k, (n, s, u) in p.hours.items()]
    replace_rows(
        conn,
        "project_offers",
        ("catalog_slug", "rig_key", "rig_id", "frames", "integration_s", "last_night",
         "nights", "asked", "ra_deg", "dec_deg", "rotation_deg", "cols", '"rows"', "overlap_pct"),
        offers,
    )  # fmt: skip
    replace_rows(
        conn,
        "project_offer_hours",
        ("catalog_slug", "rig_key", "filter_key", "frames", "integration_s", "untimed"),
        hours,
    )
