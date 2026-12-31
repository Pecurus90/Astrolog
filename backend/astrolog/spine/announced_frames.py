"""The light frames the N.I.N.A. plugin announced (notte-col-plugin.md par. 2, 8), as they arrived,
and the archive's frame each one became once a scan read its file."""

import sqlite3
from collections import defaultdict
from dataclasses import dataclass
from typing import NamedTuple

from .counts import COUNTED

# The plan's block of star frames (D4): the project's, outside its hours.
STARS = "stelle"


@dataclass(frozen=True, slots=True)
class Shot:
    """One announced frame, in the table's column order; None: N.I.N.A. did not say it."""

    id: str
    setup_id: int | None
    project_id: int | None
    night_date: str | None
    block: str | None
    file_path: str | None
    file_name: str | None
    object_name: str | None
    ra_deg: float | None
    dec_deg: float | None
    filter_name: str | None
    filter_key: str
    exposure_s: float | None
    binning: int | None
    gain: float | None
    offset: float | None
    start_utc: str | None
    mid_utc: str | None
    width_px: int | None
    height_px: int | None
    sensor_temp_c: float | None
    hfr_px: float | None
    star_count: int | None
    guide_rms_arcsec: float | None
    guide_ra_arcsec: float | None
    guide_dec_arcsec: float | None
    median_adu: float | None
    arrived_at: str


# Same shot: start to the millisecond, size and exposure, as `pipeline/fingerprint.py`; a header
# without fractions of a second is told by the file's name. The plugin sends no camera name.
_SAME = """
FROM announced_frames a JOIN frames f
  ON f.date_obs IN (substr(a.start_utc, 1, 23), substr(a.start_utc, 1, 19) || '.000')
 AND f.exposure_s BETWEEN a.exposure_s - 0.0005 AND a.exposure_s + 0.0005
 AND (a.width_px IS NULL OR f.naxis1 = a.width_px)
 AND (a.height_px IS NULL OR f.naxis2 = a.height_px)
 AND (f.date_obs = substr(a.start_utc, 1, 23) OR EXISTS (
      SELECT 1 FROM pipeline_files pf WHERE pf.frame_id = f.id AND a.file_name <> ''
         AND substr('/' || pf.rel_path, -length(a.file_name) - 1) = '/' || a.file_name))
"""
# Every announced frame with its frame of the archive, and whether the Selection put it out.
_MATCHES = f"SELECT a.id, f.id, f.set_aside {_SAME}"
_STAR_FRAMES = f"SELECT f.id {_SAME} WHERE a.block = '{STARS}'"  # The star blocks' alone.
# SQL: frame `f` was not announced from a star block.
NOT_STARS = f"f.id NOT IN ({_STAR_FRAMES})"

# Setup, night, star width and guide RMS of the frames that have both; copies and rejected out.
_GUIDED = f"""
SELECT f.rig_id, f.local_night, s.fwhm_arcsec, a.guide_rms_arcsec
{_SAME} JOIN pipeline_sky s ON s.frame_id = f.id JOIN rigs g ON g.id = f.rig_id
WHERE {COUNTED} AND f.local_night IS NOT NULL
  AND s.fwhm_arcsec IS NOT NULL AND a.guide_rms_arcsec > 0 AND f.exposure_s >= ?
"""


class Match(NamedTuple):
    """A frame of the archive, and whether the Selection put it out of it."""

    frame_id: int
    aside: bool


def matches(conn: sqlite3.Connection) -> dict[str, list[Match]]:
    """Announced id -> the archive's frames of the same shot (more than one: copies)."""
    out: dict[str, list[Match]] = defaultdict(list)
    for announced, frame, aside in conn.execute(_MATCHES):
        out[announced].append(Match(frame, aside is not None))
    return dict(out)


def guided(conn: sqlite3.Connection, shortest_s: float) -> list[tuple[int, str, float, float]]:
    """Setup, night, star FWHM and guide RMS, arcsec, of every frame with both, from an exposure."""
    return [tuple(r) for r in conn.execute(_GUIDED, (shortest_s,))]


def star_frames(conn: sqlite3.Connection) -> set[int]:
    """The archive's frames announced from a star block: no goal, so no hours (D4)."""
    return {r[0] for r in conn.execute(_STAR_FRAMES)}
