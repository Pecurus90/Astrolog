"""The rules between frames, written at the end of Behind's round (step 40.7): eccentricity against
the setup, low signal within DSPX's group, one suggestion per frame. Pages read, never recompute."""

import sqlite3
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, fields
from enum import StrEnum
from typing import Any, NamedTuple

from ..db.transaction import transaction
from ..frame_type import FrameType
from ..units import EXPOSURE_MS
from .setup_rules import (
    eccentricity_outliers,
    elongated_stars,
    low_signal_outliers,
    too_many_to_say,
)

# originals of a setup with their measures, not deleted (as the Selezione, #141); a copy votes twice
_FRAMES = f"""
SELECT f.id, f.rig_id, f.filter_id, {EXPOSURE_MS},
       f.gain, f."offset", f.binning,
       m.eccentricity, m.psf_signal_weight, m.stars
FROM frames AS f JOIN pipeline_measures AS m ON m.frame_id = f.id
WHERE f.image_type = '{FrameType.LIGHT}' AND f.copy_of IS NULL AND f.rig_id IS NOT NULL
  AND f.set_aside IS NOT 'deleted'
  AND m.outcome IN ('measured', 'too_few_stars')
ORDER BY f.id
"""  # noqa: S608 - our constant
# Writes a note on a whole setup group: rule, rig, filter, exposure, gain, offset, binning.
_NOTE = (
    'INSERT INTO pipeline_group_notes (rule, rig_id, filter_id, exposure_ms, gain, "offset",'
    " binning) VALUES (?, ?, ?, ?, ?, ?, ?)"
)


class Rule(StrEnum):
    """`pipeline_frame_suggestions.rule`."""

    ECCENTRICITY = "eccentricity"
    LOW_SIGNAL = "low_signal"


class GroupNote(StrEnum):
    """`pipeline_group_notes.rule`."""

    ELONGATED_STARS = "elongated_stars"
    ECCENTRICITY_IS_THE_GROUP = "eccentricity_is_the_group"
    LOW_SIGNAL_IS_THE_GROUP = "low_signal_is_the_group"


class _Group(NamedTuple):
    """DSPX groups: same camera settings, filter and exposure (pre-processing.html 9.2.4), every
    night together: a whole bad night stands out against the good ones."""

    rig_id: int
    filter_id: int | None
    exposure_ms: int | None
    gain: Any
    offset: Any
    binning: Any


@dataclass(frozen=True)
class _Shot:
    """A row of `_FRAMES`, by name once: mutmut upper-cases a key written in a function, and
    `sqlite3.Row` ignores case."""

    id: int
    rig_id: int
    filter_id: int | None
    exposure_ms: int | None
    gain: Any
    offset: Any
    binning: Any
    eccentricity: float | None
    psf_signal_weight: float | None
    stars: int | None

    @classmethod
    def of(cls, row: sqlite3.Row) -> "_Shot":
        """Reads one frame row of the suggestions query into a shot, field by field."""
        return cls(**{f.name: row[f.name] for f in fields(cls)})

    @property
    def group(self) -> _Group:
        """The frame's group across nights: rig, filter, exposure, gain, offset and binning."""
        return _Group(
            self.rig_id, self.filter_id, self.exposure_ms, self.gain, self.offset, self.binning
        )


# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# Empties the frame suggestions and the group notes before a rebuild.
_CLEAR = ("DELETE FROM pipeline_frame_suggestions", "DELETE FROM pipeline_group_notes")
# One rule suggested on one frame.
_SUGGEST = "INSERT INTO pipeline_frame_suggestions (frame_id, rule) VALUES (?, ?)"
# a setup's note: no filter, exposure, gain, offset, binning
_NO_SETTINGS = (None, None, None, None, None)


def rebuild(conn: sqlite3.Connection) -> None:
    """Every suggestion and note again, in one transaction: a group is decided on all its frames."""
    with transaction(conn):  # read under the lock: a frame or a setup gone meanwhile cannot fail it
        shots = [_Shot.of(r) for r in conn.execute(_FRAMES)]
        for clear in _CLEAR:
            conn.execute(clear)
        suggested = _eccentricity(conn, shots)
        _low_signal(conn, shots, suggested)


def _eccentricity(conn: sqlite3.Connection, shots: Iterable[_Shot]) -> set[int]:
    """By setup over every night (ADR 0039: the shape of the stars is the setup's)."""
    by_rig: dict[int, list[_Shot]] = defaultdict(list)
    for s in shots:
        if s.eccentricity is not None:
            by_rig[s.rig_id].append(s)
    suggested: set[int] = set()
    for rig_id, group in by_rig.items():
        values = [s.eccentricity for s in group if s.eccentricity is not None]
        out = eccentricity_outliers(values)
        if elongated_stars(values):
            conn.execute(_NOTE, (GroupNote.ELONGATED_STARS, rig_id, *_NO_SETTINGS))
        if too_many_to_say(len(out), len(values)):
            conn.execute(_NOTE, (GroupNote.ECCENTRICITY_IS_THE_GROUP, rig_id, *_NO_SETTINGS))
            continue
        suggested |= _suggest(conn, (group[i].id for i in out), Rule.ECCENTRICITY, set())
    return suggested


def _low_signal(conn: sqlite3.Connection, shots: Iterable[_Shot], suggested: set[int]) -> None:
    """By DSPX group; a frame already suggested keeps its first suggestion."""
    groups: dict[_Group, list[_Shot]] = defaultdict(list)
    for s in shots:
        groups[s.group].append(s)
    for key, group in groups.items():
        out = low_signal_outliers([s.psf_signal_weight for s in group], [s.stars for s in group])
        if too_many_to_say(len(out), len(group)):
            conn.execute(_NOTE, (GroupNote.LOW_SIGNAL_IS_THE_GROUP, *key))
            continue
        _suggest(conn, (group[i].id for i in out), Rule.LOW_SIGNAL, suggested)


def _suggest(
    conn: sqlite3.Connection, frame_ids: Iterable[int], rule: Rule, taken: set[int]
) -> set[int]:
    """Writes the rule's suggestion on frames not already taken; the frame ids written."""
    new = sorted(set(frame_ids) - taken)
    conn.executemany(_SUGGEST, [(i, rule) for i in new])
    return set(new)
