"""The proofs next to a question of To confirm: the nights and the rigs of a group's frames, read
in one query for every owner, never one per card."""

import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from . import counts, rig_card
from .stages import SKY_TRIED


@dataclass(frozen=True, slots=True)
class FrameRig:
    """Optics and camera of some frames, as the user calls them: either can be missing."""

    optics: str | None
    camera: str | None
    frames: int


@dataclass(slots=True)
class Proofs:
    """Evidence beside a To-confirm question: the nights of a group's frames and their
    optics-camera pairs with frame counts, most used first."""

    nights: list[str] = field(default_factory=list)
    rigs: list[FrameRig] = field(default_factory=list)


def _sql(owner: str, source: str, where: str) -> str:
    """SQL counting frames per owner, night, optics and camera."""
    return f"""
SELECT {owner} AS owner, f.local_night AS night, o.name AS optics, c.name AS camera,
       COUNT(*) AS n
FROM {source} LEFT JOIN rigs g ON g.id = f.rig_id
{rig_card.pieces_join("g")}
WHERE {counts.COUNTED} AND {owner} IS NOT NULL {where}
GROUP BY owner, night, optics, camera
"""  # noqa: S608 - constant fragments from the caller


def of(
    conn: sqlite3.Connection,
    owner: str,
    *,
    source: str = "frames f",
    where: str = "",
    args: Iterable[Any] = (),
) -> dict[Any, Proofs]:
    """`owner` is a column of `f` (or of `source`); `where` an `AND ...`. Rigs most used first."""
    return _assembled(conn.execute(_sql(owner, source, where), tuple(args)))


# What the triggers keep per object, night and rig (`object_proofs`): no frame is walked (#16).
_OF_OBJECTS = f"""
SELECT p.object_id AS owner, p.night, o.name AS optics, c.name AS camera, SUM(p.frames) AS n
FROM object_proofs p LEFT JOIN rigs g ON g.id = p.rig_id
{rig_card.pieces_join("g")}
GROUP BY owner, p.night, optics, camera
"""  # noqa: S608 - constant fragments of the spine


def of_objects(conn: sqlite3.Connection) -> dict[Any, Proofs]:
    """`of(conn, "f.object_id")`, read from what is written."""
    return _assembled(conn.execute(_OF_OBJECTS))


def _assembled(rows: Iterable[sqlite3.Row]) -> dict[Any, Proofs]:
    """Per owner: nights in order, optics-camera pairs by frames, most used first."""
    nights: dict[Any, set[str]] = {}
    rigs: dict[Any, dict[tuple[str | None, str | None], int]] = {}
    for r in rows:
        if r["night"]:
            nights.setdefault(r["owner"], set()).add(r["night"])
        if r["optics"] or r["camera"]:
            pair = rigs.setdefault(r["owner"], {})
            pair[r["optics"], r["camera"]] = pair.get((r["optics"], r["camera"]), 0) + r["n"]
    out: dict[Any, Proofs] = {}
    for key in nights.keys() | rigs.keys():
        pairs = sorted(
            rigs.get(key, {}).items(), key=lambda p: (-p[1], p[0][0] or "", p[0][1] or "")
        )
        out[key] = Proofs(
            nights=sorted(nights.get(key, ())),
            rigs=[FrameRig(optics=o, camera=c, frames=n) for (o, c), n in pairs],
        )
    return out


# A frame back in line for the solver: the sky has not looked at it yet.
_WAITING_SKY = f"""
SELECT DISTINCT f.object_id FROM frames f
WHERE f.object_id IS NOT NULL AND f.copy_of IS NULL AND NOT {SKY_TRIED.format(frame="f.id")}
"""  # noqa: S608 - constant of the spine


def waiting_for_sky(conn: sqlite3.Connection) -> set[int]:
    """The objects with some frame the solver has not looked at yet."""
    return {r["object_id"] for r in conn.execute(_WAITING_SKY)}
