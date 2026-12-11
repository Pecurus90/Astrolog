"""Each group's reference for the "same for all" stretch (ADR 0051): background nearest the
median; kept while within one Qn of it, so a group growing by a night is not read again."""

import sqlite3
from collections.abc import Iterable, Sequence

from .. import frame_previews
from ..db.replace_table import replace_rows
from ..robust import MIN_VALUES, qn
from ..units import median_of
from .formula import Measure
from .shots import Shot

_COLUMNS = ("frame_id", "reference_id", "curve")  # columns of `selection_references`


def _chosen(candidates: dict[int, float], held: int | None) -> int:
    """`held` while within one Qn of the median (none under MIN_VALUES: the nearest), else the
    nearest, the lower id on a tie."""
    backgrounds = list(candidates.values())
    median = median_of(backgrounds)
    spread = (qn(backgrounds) or 0.0) if len(backgrounds) >= MIN_VALUES else 0.0
    if held in candidates and abs(candidates[held] - median) <= spread:
        return held
    return min(candidates, key=lambda i: (abs(candidates[i] - median), i))


def _held(members: Sequence[Shot], previous: dict[int, int]) -> int | None:
    """The reference most of the group's frames had before; None if none had one."""
    found = [previous[s.id] for s in members if s.id in previous]
    return max(set(found), key=found.count) if found else None


def rows_for(
    conn: sqlite3.Connection, groups: Iterable[Sequence[Shot]]
) -> list[tuple[object, ...]]:
    """(frame_id, reference_id, curve) for each frame with a preview of a group that has a
    reference; read before the table is written again."""
    previous = dict(conn.execute("SELECT frame_id, reference_id FROM selection_references"))
    curves = dict(conn.execute(
        "SELECT frame_id, curve FROM pipeline_previews WHERE version = ? AND outcome = 'written'",
        (frame_previews.VERSION,),
    ).fetchall())  # fmt: skip
    rows: list[tuple[object, ...]] = []
    for members in groups:
        candidates = {
            s.id: s.values[Measure.BACKGROUND] for s in members
            if s.measured and Measure.BACKGROUND in s.values and s.id in curves
        }  # fmt: skip
        if not candidates:
            continue
        reference = _chosen(candidates, _held(members, previous))
        rows.extend((s.id, reference, curves[reference]) for s in members if s.id in curves)
    return rows


def write(conn: sqlite3.Connection, rows: list[tuple[object, ...]]) -> None:
    """Replaces every frame's "same for all" reference and curve with the rows given."""
    replace_rows(conn, "selection_references", _COLUMNS, rows)
