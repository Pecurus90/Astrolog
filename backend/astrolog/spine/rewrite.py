"""Which of two twins is more original, from the rewrite mark the scan wrote (`frames.rewrite_mark`,
`pipeline/rewrite.py`): the mark alone takes nothing from anyone. It lets `copies.py` choose."""

import sqlite3

from ..pipeline.rewrite import RewriteMark
from ..vocab.software import normalize_software

__all__ = ["MARK_WEIGHT", "RewriteMark", "originality"]

# Calibrations applied: pixels changed. Two programs: header touched only, as solvers or
# metadata fixers do to a raw. Calibrated wins. [P docs/domini/glossario.md] order only
MARK_WEIGHT = {None: 0, RewriteMark.REWRITTEN: 1, RewriteMark.CALIBRATED: 2}


def originality(row: sqlite3.Row) -> tuple[int, int]:
    """Lower is more original. The capture software alone is not enough: a processor often keeps
    the acquiring program's key."""
    return (
        MARK_WEIGHT[row["rewrite_mark"]],
        0 if normalize_software(row["software_raw"]) is not None else 1,
    )
