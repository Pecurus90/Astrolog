"""The rules between frames, written at the end of Behind's round (step 40.7): eccentricity against
the setup, low signal within DSPX's group, one suggestion per frame. Pages read, never recompute."""

import sqlite3
from collections import defaultdict
from collections.abc import Iterable
from typing import Any, NamedTuple

from ..db.transaction import transaction
from .setup_rules import (
    eccentricity_outliers,
    elongated_stars,
    low_signal_outliers,
    too_many_to_say,
)

# originals of a setup with their measures; a copy is the same sky, it would vote twice
_FRAMES = """
SELECT f.id, f.rig_id, f.filter_id, CAST(round(f.exposure_s * 1000) AS INTEGER) AS exposure_ms,
       f.gain, f."offset", f.binning,
       m.eccentricity, m.psf_signal_weight, m.stars
FROM frames AS f JOIN pipeline_measures AS m ON m.frame_id = f.id
WHERE f.image_type = 'light' AND f.copy_of IS NULL AND f.rig_id IS NOT NULL
  AND m.outcome IN ('measured', 'too_few_stars')
ORDER BY f.id
"""
_NOTE = (
    'INSERT INTO pipeline_group_notes (rule, rig_id, filter_id, exposure_ms, gain, "offset",'
    " binning) VALUES (?, ?, ?, ?, ?, ?, ?)"
)


class _Group(NamedTuple):
    """DSPX groups: same camera settings, filter and exposure (pre-processing.html 9.2.4), every
    night together: a whole bad night stands out against the good ones."""

    rig_id: int
    filter_id: int | None
    exposure_ms: int | None
    gain: Any
    offset: Any
    binning: Any


def rebuild(conn: sqlite3.Connection) -> None:
    """Every suggestion and note again, in one transaction: a group is decided on all its frames."""
    with transaction(conn):  # read under the lock: a frame or a setup gone meanwhile cannot fail it
        rows = conn.execute(_FRAMES).fetchall()
        conn.execute("DELETE FROM pipeline_frame_suggestions")
        conn.execute("DELETE FROM pipeline_group_notes")
        suggested = _eccentricity(conn, rows)
        _low_signal(conn, rows, suggested)


def _eccentricity(conn: sqlite3.Connection, rows: Iterable[sqlite3.Row]) -> set[int]:
    """By setup over every night (ADR 0039: the shape of the stars is the setup's)."""
    by_rig: dict[int, list[sqlite3.Row]] = defaultdict(list)
    for r in rows:
        if r["eccentricity"] is not None:
            by_rig[r["rig_id"]].append(r)
    suggested: set[int] = set()
    for rig_id, group in by_rig.items():
        values = [r["eccentricity"] for r in group]
        out = eccentricity_outliers(values)
        if elongated_stars(values):
            conn.execute(_NOTE, ("elongated_stars", rig_id, *([None] * 5)))
        if too_many_to_say(len(out), len(values)):
            conn.execute(_NOTE, ("eccentricity_is_the_group", rig_id, *([None] * 5)))
            continue
        suggested |= _suggest(conn, (group[i]["id"] for i in out), "eccentricity", set())
    return suggested


def _low_signal(conn: sqlite3.Connection, rows: Iterable[sqlite3.Row], suggested: set[int]) -> None:
    """By DSPX group; a frame already suggested keeps its first suggestion."""
    groups: dict[_Group, list[sqlite3.Row]] = defaultdict(list)
    for r in rows:
        key = _Group(
            r["rig_id"], r["filter_id"], r["exposure_ms"], r["gain"], r["offset"], r["binning"]
        )  # fmt: skip
        groups[key].append(r)
    for key, group in groups.items():
        out = low_signal_outliers(
            [r["psf_signal_weight"] for r in group], [r["stars"] for r in group]
        )
        if too_many_to_say(len(out), len(group)):
            conn.execute(_NOTE, ("low_signal_is_the_group", *key))
            continue
        _suggest(conn, (group[i]["id"] for i in out), "low_signal", suggested)


def _suggest(
    conn: sqlite3.Connection, frame_ids: Iterable[int], rule: str, taken: set[int]
) -> set[int]:
    new = sorted(set(frame_ids) - taken)
    conn.executemany(
        "INSERT INTO pipeline_frame_suggestions (frame_id, rule) VALUES (?, ?)",
        [(i, rule) for i in new],
    )
    return set(new)
