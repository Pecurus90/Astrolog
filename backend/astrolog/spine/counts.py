"""Frames, hours and untimed frames, counted in one place so no two pages tell different numbers.
Rewritten copies never count, and a subject is a key from a closed list, never SQL from outside."""

import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from ..vocab.instruments import RIG_KINDS, InstrumentKind

# Kinds the frame names itself, each with its `<kind>_raw`; a copy of this list elsewhere would let
# a new kind be created but never renamed, so it is reborn as a duplicate.
ON_THE_FRAME = (InstrumentKind.FILTER_WHEEL, InstrumentKind.FOCUSER, InstrumentKind.GUIDE_CAMERA)
# Kinds no capture software writes: on the frame only by the user's choice on its rig.
CHOSEN_ONLY = (InstrumentKind.REDUCER, InstrumentKind.GUIDE_SCOPE, InstrumentKind.OAG)
# Kinds the frame carries in a column of its own; forgetting one where hours are tied or a piece is
# detached makes a merge crash.
CARRIED = (*ON_THE_FRAME, InstrumentKind.MOUNT, *CHOSEN_ONLY)


# A spacer no frame carries: it reaches the frames of the rigs that declare it (`rig_spacers`).
# A row value against the whole table, not a sub-select searched per (frame, piece).
_SPACERS = " OR (f.rig_id, i.id) IN (SELECT rig_id, piece_id FROM rig_spacers)"


def _piece(through_rigs: str) -> str:
    """A frame reaches a piece through its rig, which depends on the caller's `FROM`, or through
    the columns it carries, which never change."""
    return "(" + through_rigs + "".join(f" OR f.{k}_id = i.id" for k in CARRIED) + _SPACERS + ")"


# For callers with `rigs g` already joined: the same link, without a correlated sub-select per pair.
_WITH_RIGS = _piece("i.id IN (g.optics_id, g.camera_id)")

# (piece, frame) pairs, so all pieces are counted at once by grouping instead of one correlated
# sub-select per piece; `UNION` drops a frame reaching the same piece twice.
_THROUGH_RIGS = RIG_KINDS
# SQL: every (piece, frame) pair, through the rig or the frame's own columns.
PIECE_FRAMES = " UNION ".join(
    [
        f"SELECT g.{k}_id AS piece, f.id AS frame FROM frames f"  # noqa: S608 - our kinds
        f" JOIN rigs g ON g.id = f.rig_id WHERE g.{k}_id IS NOT NULL"
        for k in _THROUGH_RIGS
    ]
    + [
        f"SELECT f.{k}_id AS piece, f.id AS frame FROM frames f"  # noqa: S608 - our kinds
        f" WHERE f.{k}_id IS NOT NULL"
        for k in CARRIED
    ]
    + [
        "SELECT s.piece_id AS piece, f.id AS frame FROM frames f"
        " JOIN rig_spacers s ON s.rig_id = f.rig_id"
    ]
)

# Frames no open project holds (archivio.md: the Archive shows finished work).
OUT_OF_PROJECTS = (
    "NOT EXISTS (SELECT 1 FROM project_frames pf JOIN projects pj ON pj.id = pf.project_id"
    " WHERE pf.frame_id = f.id AND pj.finished_at IS NULL)"
)
# Frames no confirmed mosaic took and no open project holds: a mosaic's frames count in its row.
ALONE = f"f.mosaic_key IS NULL AND {OUT_OF_PROJECTS}"
# SQL: frame `f` counts: not a copy, not set aside.
COUNTED = "f.copy_of IS NULL AND f.set_aside IS NULL"
_OF_MOSAIC = "f.mosaic_key = r.mosaic_key"  # SQL: frame `f` belongs to row `r`'s mosaic.
COUNTING = "p.counts_in_mosaic = 1"  # SQL: panel `p` counts in its mosaic.


class Subject(StrEnum):
    """What a count is grouped by: object, night, archive, rig, filter, mosaic, proposal, row,
    instrument."""

    OBJECT = "object"
    NIGHT = "night"
    ARCHIVE = "archive"
    RIG = "rig"
    FILTER = "filter"
    MOSAIC = "mosaic"
    PROPOSAL = "proposal"
    ROW = "row"
    INSTRUMENT = "instrument"


# Each subject needs its table already in the caller's `FROM`, except `archive`.
_SUBJECTS = {
    Subject.OBJECT: "f.object_id = o.id",
    Subject.NIGHT: "f.night_id = n.id",
    Subject.ARCHIVE: "f.night_id IS NOT NULL",
    Subject.RIG: "f.rig_id = g.id",
    Subject.FILTER: "f.filter_id = x.id",
    Subject.MOSAIC: _OF_MOSAIC,
    # what Da confermare proposes, answered or not
    Subject.PROPOSAL: "f.panel_id IN (SELECT p.id FROM panels p WHERE p.mosaic_id = m.id"  # noqa: S608
    f" AND {COUNTING})",
    # an Archive row: a mosaic, or an object with only its frames outside mosaics
    Subject.ROW: f"({_OF_MOSAIC} OR (r.mosaic_key IS NULL AND f.object_id = r.id AND {ALONE}))",
    # optics and camera through the rig, the carried kinds through the frame's own columns
    Subject.INSTRUMENT: _piece(
        "f.rig_id IN (SELECT id FROM rigs WHERE optics_id = i.id OR camera_id = i.id)"
    ),
}

# The same count when grouping, and the order: most time first.
AGGREGATE = "COUNT(*) AS frames, COALESCE(SUM(f.exposure_s), 0) AS integration_s"
# SQL aggregate: how many frames lack an exposure time, as `untimed`.
UNTIMED = "SUM(f.exposure_s IS NULL) AS untimed"
ORDER_BY_TIME = "ORDER BY integration_s DESC, frames DESC"  # SQL: most integration first.

# The column is derived from the link, so it can never be written differently from its `WHERE`.
_ONE_COLUMN = re.compile(r"f\.(\w+) = \w+\.\w+$")


def column_of(subject: Subject) -> str:
    """Raises for links that are not one column (the whole archive, a piece reached two ways):
    grouping them on a column would count other frames."""
    where = _SUBJECTS[subject]  # closed list: an unknown key is a KeyError
    match = _ONE_COLUMN.fullmatch(where)
    if match is None:
        raise KeyError(f"il legame di {subject} non e' una colonna sola: {where}")
    return match.group(1)


def of(subject: Subject, *, rigs_joined: bool = False) -> str:
    """Asked, never rewritten, so that whoever counts something else on the same frames ties them
    the same way."""
    where = _SUBJECTS[subject]
    if not rigs_joined:
        return where
    if subject != Subject.INSTRUMENT:
        raise KeyError(f"la forma coi setup esiste solo per il pezzo, non per {subject}")
    return _WITH_RIGS


def marks(values: tuple[Any, ...]) -> str:
    """`?, ?, ?` for the bar's choices: one criterion holds a few dozen at most."""
    return ", ".join("?" * len(values))  # segnaposto-ok: scelte della barra, 60 al piu'


@dataclass(frozen=True)
class Scope:
    """Which frames count when the user narrows by years (night dates), site or gear: a row tells
    what was asked. Values of one field are either; fields hold together."""

    years: tuple[str, ...] = ()
    sites: tuple[int, ...] = ()
    optics: tuple[int, ...] = ()
    cameras: tuple[int, ...] = ()
    # One production, null pieces too: (optics, camera) of its rig, (None, None) without a rig.
    production: tuple[int | None, int | None] | None = None
    panel: int | None = None  # one panel of a mosaic: its window's tab

    @property
    def sql(self) -> tuple[str, list[Any]]:
        """`(" AND ...", values)` on frames `f`, or `("", [])` when nothing narrows."""
        nights = [
            (c, v)
            for c, v in (
                ("substr(n.night_date, 1, 4) IN ({})", self.years),
                ("n.site_id IN ({})", self.sites),
            )
            if v
        ]
        rigs = [
            (c, v)
            for c, v in (
                ("g.optics_id IN ({})", self.optics),
                ("g.camera_id IN ({})", self.cameras),
            )
            if v
        ]
        parts = []
        for table, link, found in (("nights n", "night_id", nights), ("rigs g", "rig_id", rigs)):
            if found:
                parts.append(
                    f"f.{link} IN (SELECT {table[-1]}.id FROM {table} WHERE "  # noqa: S608 - our columns
                    + " AND ".join(c.format(marks(v)) for c, v in found)
                    + ")"
                )
        values: list[Any] = [x for _, v in nights + rigs for x in v]
        if self.production is not None:
            parts.append(
                "(SELECT g.optics_id FROM rigs g WHERE g.id = f.rig_id) IS ?"
                " AND (SELECT g.camera_id FROM rigs g WHERE g.id = f.rig_id) IS ?"
            )
            values += list(self.production)
        if self.panel is not None:
            parts.append("f.panel_id = ?")
            values.append(self.panel)
        return "".join(f" AND {p}" for p in parts), values


# A night on `n` whose frames the Selection all set aside leaves the lists; one with no frame yet
# (declared, waiting for a stage) stays as before.
SHOWN_NIGHT = (
    "(NOT EXISTS (SELECT 1 FROM frames a WHERE a.night_id = n.id AND a.set_aside IS NOT NULL)"
    " OR EXISTS (SELECT 1 FROM frames k WHERE k.night_id = n.id"
    " AND k.copy_of IS NULL AND k.set_aside IS NULL))"
)


def counts_on(subject: Subject, narrowed: str = "") -> str:
    """The three sub-selects `frames`, `integration_s`, `untimed` for that subject. `narrowed` is
    a `Scope`'s SQL: its values go three times, once per sub-select."""
    where = of(subject) + narrowed
    three = f"""
       (SELECT COUNT(*) FROM frames f
         WHERE {where} AND {COUNTED}) AS frames,
       (SELECT COALESCE(SUM(f.exposure_s), 0) FROM frames f
         WHERE {where} AND {COUNTED}) AS integration_s,
       (SELECT COUNT(*) FROM frames f
         WHERE {where} AND {COUNTED}
           AND f.exposure_s IS NULL) AS untimed"""  # noqa: S608
    return three
