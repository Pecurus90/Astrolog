"""A night's measures per object and filter: each frame takes those of the pipeline frame with its
id, while a file of it is present and not broken (ADR 0049). SQL on both, imports none."""

import json
import sqlite3
from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field

from ..db.announced import FOCUSED
from ..db.replace_table import replace_rows
from ..db.transaction import transaction
from ..frame_type import FrameType
from ..levels import sampling_class, tilt_level
from ..measure_list import MEASURES, Silent, Table
from ..measure_read import sqm_silent
from ..spine.announced_frames import NOT_STARS
from ..spine.counts import ALONE, COUNTED
from ..units import median, median_of, quantile
from . import night_rigs

TREND = 24  # points of the line under each tile [D tavola v76, MisureFrame:226]
TREND_MIN = 4  # fewer values draw no line [D tavola v76, MisureFrame:226]

_ALIAS = {Table.MEASURES: "m", Table.SKY: "k", Table.SQM: "q"}  # SQL alias of each measure table
_KEYS = tuple(e.key for e in MEASURES)  # column of every measure, in the list order
# A file of a frame keeps lending its measures while present: unreadable, incomplete, fault are
# tried again; a broken one keeps its frame (scan.KEEPS_FRAME) and lends none until it changes.
_LENDS = """EXISTS (SELECT 1 FROM pipeline_files pf WHERE pf.frame_id = f.id
  AND pf.state = 'present' AND pf.skip_reason IS NOT 'broken')"""
# Why a frame of `f` will never be measured, or NULL: only broken files present.
NEVER = """CASE WHEN b.id IS NULL AND EXISTS (SELECT 1 FROM pipeline_files pf
  WHERE pf.frame_id = f.id AND pf.state = 'present' AND pf.skip_reason = 'broken')
  THEN 'broken' END"""
# Every measure of a frame `f`, `b` its pipeline frame while it lends: the night's read uses them.
VALUES = ", ".join(f"{_ALIAS[e.table]}.{e.key}" for e in MEASURES)
# Joins of frame `f` to its pipeline frame `b` and its measure, sky and SQM rows.
JOINS = f"""
LEFT JOIN pipeline_frames b ON b.id = f.id AND {_LENDS}
LEFT JOIN pipeline_measures m ON m.frame_id = b.id
LEFT JOIN pipeline_sky k ON k.frame_id = b.id
LEFT JOIN pipeline_sqm q ON q.frame_id = b.id"""

# The frames the Nights page counts (spine/counts.py), with their measures while they lend.
_FRAMES = f"""
SELECT f.night_id, f.object_id, f.filter_id, f.mosaic_key, f.panel_id, g.optics_id, g.camera_id,
       f.rig_id, f.exposure_s AS counted_s, k.mid_utc,
       {NEVER} AS skip_reason, b.id AS pipeline_frame_id, m.outcome, c.camera, c.gain,
       c.exposure_s, c.pier_side, {ALONE} AS alone, {FOCUSED} AS focused, {VALUES}
FROM frames f{JOINS}
LEFT JOIN pipeline_cards c ON c.file_id = b.card_file_id
LEFT JOIN rigs g ON g.id = f.rig_id
WHERE f.night_id IS NOT NULL AND {COUNTED}
ORDER BY c.start_utc IS NULL, c.start_utc, f.id
"""  # noqa: S608 - our columns

# Statistic columns of one measure in a night or Archive row group: spread, trend, verdict.
_STATS = (
    "key", "frames", "measured", "median", "q1", "q3", "low", "high", "trend", "verdict",
    "per_filter", "silent",
)  # fmt: skip
# Why a set has no sky brightness, in the board's order: no frame for it, then the bias
# [D tavola v76, MisureFrame:236]
_SQM_SET_SILENT = (
    (frozenset({Silent.SQM_NOT_THIS_FILTER}), Silent.SQM_NOT_THIS_FILTER),
    (frozenset({Silent.SQM_NOT_THIS_FILTER, Silent.NEEDS_CAMERA_BIAS}), Silent.NEEDS_CAMERA_BIAS),
)
# A night's set: the night, its object or all, its filter or all, frames naming no filter
_NIGHT_KEY = ("night_id", "object_id", "filter_id", "unfiltered")
# An Archive row (object outside mosaics, mosaic, or panel), its production or all, night, filter
_OBJECT_KEY = (
    "object_id", "mosaic_key", "panel_id", "every_production", "optics_id", "camera_id", "night_id",
    "filter_id", "unfiltered",
)  # fmt: skip
# Each filter its own scale: across filters these compare only per filter [D tavola v76, MisureFrame
# 190-195 `perF`, 236]
PER_FILTER = frozenset({"background_adu", "noise_adu", "sqm"})
# The median judged by the frame's own rule, the same function the pipeline calls.
_VERDICTS: dict[str, Callable[[float], str | None]] = {
    "hfd_tilt_pct": tilt_level,
    "fwhm_px": sampling_class,
}
# A set's group columns: frames, those still waiting, setup changes, pier side counts
_GROUP_STATS = ("frames", "pending", "differs_values", "pier_east", "pier_west")
# Setup fields a set's frames are compared on
_SETUP = ("camera", "gain", "exposure")  # the same three, or background and noise do not compare

# The columns of `_NIGHT_KEY` or `_OBJECT_KEY`, in their order; None: all
type GroupKey = tuple[object, ...]


# module level: mutmut upper-cases row keys in functions, and sqlite3.Row ignores case
_FILTER_ID, _UNFILTERED = "filter_id", "unfiltered"  # Measure group row keys.


def every_filter(g: sqlite3.Row) -> bool:
    """A written measure group over every filter: no filter, not the frames naming none."""
    return g[_FILTER_ID] is None and not g[_UNFILTERED]


@dataclass(slots=True)
class _Group:
    """One measure group's frames gathered before writing: counts, setups, values per measure,
    filters, pier sides and SQM silences."""

    frames: int = 0
    pending: int = 0
    setups: set[tuple[object, object, object]] = field(default_factory=set)
    values: dict[str, list[float]] = field(default_factory=lambda: defaultdict(list))  # in time
    filters: dict[str, set[int | None]] = field(default_factory=lambda: defaultdict(set))  # with it
    pier: dict[str, int] = field(default_factory=lambda: {"east": 0, "west": 0})  # PIERSIDE
    sqm_silent: set[Silent | None] = field(default_factory=set)  # measured frames' reasons


# A camera's offsets (ADR 0048, 0049): the bias belongs to the camera as the files write it, so a
# camera of the page reaches it through its frames' files.
_OFFSETS = f"""
SELECT g.camera_id, c.camera, c.offset, COUNT(DISTINCT f.id) AS frames
FROM frames f JOIN rigs g ON g.id = f.rig_id
JOIN pipeline_frames pr ON pr.id = f.id AND {_LENDS}
JOIN pipeline_cards c ON c.file_id = pr.card_file_id
WHERE g.camera_id IS NOT NULL AND f.copy_of IS NULL AND c.camera IS NOT NULL
  AND c.frame_type = '{FrameType.LIGHT}'
GROUP BY g.camera_id, c.camera, c.offset
"""  # noqa: S608 - our constants

# A project's four medians, every filter together (planner.md, "La pagina Progetti").
_PROJECT_KEYS = ("fwhm_arcsec", "fwhm_px", "eccentricity", "sqm")
# FWHM (arcsec, px), eccentricity and SQM of the project frames its hours count.
_PROJECT_FRAMES = f"""
SELECT pf.project_id, k.fwhm_arcsec, m.fwhm_px, m.eccentricity, q.sqm
FROM project_frames pf JOIN frames f ON f.id = pf.frame_id{JOINS}
WHERE {COUNTED} AND {NOT_STARS}
"""  # noqa: S608 - our constants


def _project_rows(conn: sqlite3.Connection) -> Iterator[tuple[object, ...]]:
    """Per project with any value: frames, medians of FWHM (arcsec, px), eccentricity and SQM,
    and the sampling class of the FWHM."""
    by: dict[int, list[tuple[float | None, ...]]] = defaultdict(list)
    for r in conn.execute(_PROJECT_FRAMES):
        values = tuple(r[k] for k in _PROJECT_KEYS)
        if any(v is not None for v in values):
            by[r["project_id"]].append(values)
    for project_id, seen in by.items():
        medians = [median(col) for col in zip(*seen, strict=True)]
        sampling = sampling_class(medians[_PROJECT_KEYS.index("fwhm_px")])
        yield (project_id, len(seen), *medians, sampling)


def rebuild(conn: sqlite3.Connection) -> None:
    """All of it, in one transaction: whoever changes frames, files or nights calls it at its end
    (pipeline/run.py, spine/group.py, a camera's bias). The nights' and the Archive rows'."""
    with transaction(conn):
        write(conn)


def write(conn: sqlite3.Connection) -> None:
    """`rebuild` inside the caller's transaction: a project gesture moves frames in and out of
    the projects' medians and the Archive's object rows (`counts.ALONE`)."""
    offsets = ("camera_id", "camera", "offset", "frames")
    replace_rows(conn, "camera_offsets", offsets, conn.execute(_OFFSETS).fetchall())
    nights: dict[GroupKey, _Group] = defaultdict(_Group)
    rows: dict[GroupKey, _Group] = defaultdict(_Group)
    frames = conn.execute(_FRAMES).fetchall()
    night_rigs.write(conn, frames)
    for row in frames:
        why = _sqm_why(conn, row)
        for key in _keys_of(row["night_id"], row["object_id"], row["filter_id"]):
            _add(nights[key], row, why)
        for key in _row_keys_of(row):
            _add(rows[key], row, why)
    for table, columns, groups in (
        ("night_measure", _NIGHT_KEY, nights),
        ("object_measure", _OBJECT_KEY, rows),
    ):
        replace_rows(conn, f"{table}s", (*columns, *_STATS), _measure_rows(groups))
        replace_rows(conn, f"{table}_groups", (*columns, *_GROUP_STATS), _group_rows(groups))
    columns = ("project_id", "frames", *_PROJECT_KEYS, "sampling")
    replace_rows(conn, "project_measures", columns, _project_rows(conn))


def _keys_of(night: int, obj: int | None, flt: int | None) -> Iterator[GroupKey]:
    """The night whole, per object, per filter, per object and filter; NULL: all of them. A frame
    naming no filter goes in the set of those, not only in the whole."""
    yield night, None, None, 0
    if obj is not None:
        yield night, obj, None, 0
    yield night, None, flt, int(flt is None)
    if obj is not None:
        yield night, obj, flt, int(flt is None)


def _row_keys_of(row: sqlite3.Row) -> Iterator[GroupKey]:
    """Archive row of the frame (mosaic, else object), its production and all, night and all,
    filter and all; a mosaic's panel too, of all productions (`spine/counts.py`)."""
    mosaic = row["mosaic_key"]
    if mosaic is None and (row["object_id"] is None or not row["alone"]):
        return  # the Archive's object row holds only frames `counts.ALONE`
    owner = (None, mosaic, None) if mosaic is not None else (row["object_id"], None, None)
    flt = row["filter_id"]
    every = (1, None, None)
    asked = [(owner, (0, row["optics_id"], row["camera_id"])), (owner, every)]
    if mosaic is not None and row["panel_id"] is not None:
        asked.append(((None, mosaic, row["panel_id"]), every))
    for target, production in asked:
        for night in (row["night_id"], None):
            for filtered in ((None, 0), (flt, int(flt is None))):
                yield *target, *production, night, *filtered


def _waits(row: sqlite3.Row) -> bool:
    """Whether the frame is still to be measured: no outcome yet, or unreadable."""
    return row["outcome"] in (None, "unreadable")  # unreadable now is tried again: it waits


def _sqm_why(conn: sqlite3.Connection, row: sqlite3.Row) -> Silent | None:
    """The frame's own reason, read once for all its sets; None with a value or still waiting."""
    if _waits(row) or row["sqm"] is not None:
        return None
    return sqm_silent(conn, row["pipeline_frame_id"])


def _add(group: _Group, row: sqlite3.Row, sqm_why: Silent | None = None) -> None:
    """Counts a frame in a set: pier side, waiting, setup and each measure value with its filter."""
    group.frames += 1
    if row["pier_side"] is not None:
        group.pier[row["pier_side"]] += 1
    if _waits(row):
        group.pending += row["skip_reason"] is None
        return
    group.sqm_silent.add(sqm_why)
    if row["outcome"] == "measured":  # a file read badly has no setup to compare
        group.setups.add((row["camera"], row["gain"], row["exposure_s"]))
    for key in _KEYS:
        if (value := row[key]) is not None:
            group.values[key].append(float(value))
            group.filters[key].add(row["filter_id"])


def _measure_rows(groups: dict[GroupKey, _Group]) -> Iterator[tuple[object, ...]]:
    """Per set and measure: counts, median, quartiles, range, trend, verdict, or why silent."""
    for at, group in groups.items():
        for key in _KEYS:
            in_time = group.values.get(key, [])
            if not in_time:
                silent = _set_silent(group) if key == "sqm" else None
                yield *at, key, group.frames, 0, *(None,) * 7, 0, silent
                continue
            values = sorted(in_time)
            q1, q3, middle = quantile(values, 0.25), quantile(values, 0.75), median_of(values)
            verdict = _VERDICTS[key](middle) if key in _VERDICTS else None
            per_filter = key in PER_FILTER and len(group.filters[key]) > 1
            yield (*at, key, group.frames, len(values), middle, q1, q3, values[0], values[-1],
                   _trend(in_time), verdict, int(per_filter), None)  # fmt: skip


def _set_silent(group: _Group) -> Silent | None:
    """A frame still waiting may be the one with a value: no reason for the set yet."""
    if group.pending:
        return None
    return next((why for seen, why in _SQM_SET_SILENT if group.sqm_silent <= seen), None)


def _trend(in_time: list[float]) -> str | None:
    """Stretch i: values n*i/24 to n*(i+1)/24, at least one; under 24 values, points repeat."""
    n = len(in_time)
    if n < TREND_MIN:
        return None
    points = []
    for i in range(TREND):
        start = i * n // TREND
        stretch = in_time[start : max(start + 1, (i + 1) * n // TREND)]
        points.append(median_of(stretch))
    return json.dumps(points)


def _differs(setups: set[tuple[object, object, object]]) -> dict[str, list[object]]:
    """What changes, with its values: numbers from the largest, names in order."""
    out = {}
    for i, name in enumerate(_SETUP):
        seen = {s[i] for s in setups if s[i] is not None}
        if len({s[i] for s in setups}) > 1:
            if all(isinstance(v, int | float) for v in seen):
                out[name] = sorted((float(v) for v in seen), reverse=True)  # type: ignore[arg-type]
            else:
                out[name] = sorted(str(v) for v in seen)
    return out


def _group_rows(groups: dict[GroupKey, _Group]) -> Iterable[tuple[object, ...]]:
    """Per set: frames, waiting ones, setup fields that change with their values, pier counts."""
    rows = []
    for at, g in groups.items():
        differs = _differs(g.setups)
        rows.append((*at, g.frames, g.pending, json.dumps(differs),
                     g.pier["east"], g.pier["west"]))  # fmt: skip
    return rows
