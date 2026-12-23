"""A frame's download, from the pauses between the frames the plugin announced (notte-col-plugin.md
par. 5): written on the setup's profile when a frame arrives, "automatico (value)" on the card."""

import sqlite3
from collections import defaultdict
from itertools import pairwise

from ..clock import parse_iso
from ..db import config
from ..robust import MIN_VALUES
from ..units import quantile
from . import night_setup, rigs

# Nights looked at, the setup's last ones: a new cable or driver shows, an evening does not.
NIGHTS = 10  # [T] the same window as the guiding limit (plan 44.5.2.2)
# The setup's frames of its last nights, in shooting order.
_FRAMES = f"""
SELECT night_date, project_id, block, object_name, ra_deg, dec_deg, filter_name, binning,
       start_utc, exposure_s
FROM announced_frames
WHERE setup_id = :setup AND start_utc IS NOT NULL AND night_date IN (
      SELECT DISTINCT night_date FROM announced_frames WHERE setup_id = :setup
      ORDER BY night_date DESC LIMIT {NIGHTS})
ORDER BY start_utc
"""  # noqa: S608 - our constant
# What two frames in a row share when only the download, or a dither, lies between them.
_SAME = ("night_date", "project_id", "block", "object_name", "ra_deg", "dec_deg", "filter_name",
         "binning")  # fmt: skip


def _gap_s(a: sqlite3.Row, b: sqlite3.Row) -> float | None:
    """Seconds from the end of `a` to the start of `b`; None across a change, or not known."""
    first, then = parse_iso(a["start_utc"]), parse_iso(b["start_utc"])
    if first is None or then is None or a["exposure_s"] is None:
        return None
    if any(a[k] != b[k] for k in _SAME):
        return None
    gap = (then - first).total_seconds() - a["exposure_s"]
    return gap if gap >= 0 else None


def _of_setup(conn: sqlite3.Connection, setup_id: int, every: int) -> float | None:
    """The slowest binning's download; None with under `MIN_VALUES` gaps. With a dither every N
    the (N - 1) / N shortest gaps hold none: their median, whatever a dither or autofocus takes."""
    gaps: dict[int | None, list[float]] = defaultdict(list)
    for a, b in pairwise(conn.execute(_FRAMES, {"setup": setup_id}).fetchall()):
        if (gap := _gap_s(a, b)) is not None:
            gaps[a["binning"]].append(gap)
    middle = (every - 1) / every / 2
    known = [quantile(sorted(g), middle) for g in gaps.values() if len(g) >= MIN_VALUES]
    return round(max(known), 1) if known else None


def write(conn: sqlite3.Connection, setup_id: int | None) -> None:
    """Caller's transaction. Too few gaps keep the last value known; a dither on every frame
    clears it, as no gap is the download alone."""
    key = next((k for k, r in rigs.rigs_with_keys(conn) if r["id"] == setup_id), None)
    if key is None:
        return
    every = config.read(conn).nina_dither_every
    value = _of_setup(conn, setup_id, every) if setup_id is not None and every > 1 else None
    held = night_setup.read_profile(conn, key).frame_gap_s
    if value != held and (value is not None or every == 1):
        night_setup.write_profile(conn, key, {"frame_gap_s": value})


def follow(conn: sqlite3.Connection) -> None:
    """Caller's transaction: every setup again, once "Dithering ogni" has changed."""
    for _, row in rigs.rigs_with_keys(conn):
        write(conn, row["id"])
