"""A frame is a copy only if a twin is more original; on equal evidence both count, since guessing
would merge two real frames shot at the same instant. A copy points to the leader in one step."""

import sqlite3
from collections.abc import Collection, Iterable
from itertools import groupby
from typing import Any

from . import rewrite

# module level: mutmut upper-cases a row key in a function, and `sqlite3.Row` ignores case

_ID, _COPY_OF = "id", "copy_of"  # Frame row keys: its id, the frame it copies.


def _shot(row: sqlite3.Row) -> tuple[Any, Any, Any]:
    """What makes two files the same shot: start time, camera as written, exposure."""
    return row["date_obs"], row["instrument_raw"], row["exposure_s"]


def decide(
    rows: Iterable[sqlite3.Row], frame_ids: Collection[int]
) -> tuple[dict[int, int | None], list[int]]:
    """`(copy of, twins to redo)`; `rows`: broods sorted by shot, with the scan's mark. Twins done
    pointing elsewhere are redone: a raw arriving after its copy would count twice."""
    in_queue = set(frame_ids)
    copy_of: dict[int, int | None] = dict.fromkeys(frame_ids)
    redo: list[int] = []
    for _, brood in groupby(rows, key=_shot):
        seen = [(r[_ID], rewrite.originality(r), r[_COPY_OF]) for r in brood]
        best = min(rank for _, rank, _ in seen)
        leader = min(i for i, rank, _ in seen if rank == best)
        for i, rank, was in seen:
            copy_of[i] = None if rank == best else leader
            if i not in in_queue and was != copy_of[i]:
                redo.append(i)
    return copy_of, redo
