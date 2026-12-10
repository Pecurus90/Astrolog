"""A mosaic whose counting panels no longer touch is two (`docs/domini/mosaico.md`): asked only of
a mosaic that lost a panel or saw one stop or start counting, and only among its own panels."""

import json
import sqlite3
from collections.abc import Mapping
from typing import Any

from . import declarations as decl
from . import mosaic_weight
from .mosaic_geometry import Relation, overlap

# A mosaic's panels with their sky and whether they count.
_PANELS = """
SELECT id, ra_deg, dec_deg, width_deg, height_deg, rotation_deg, radius_deg, counts_in_mosaic
FROM panels WHERE mosaic_id = ? ORDER BY id
"""

# Fingerprints of the listed panels' frames, oldest first.
_OLDEST = """
SELECT s.fingerprint FROM frames f JOIN pipeline_frames s ON s.id = f.id
WHERE f.panel_id IN (SELECT value FROM json_each(?))
ORDER BY f.date_obs IS NULL, f.date_obs, f.id
"""

# The panel of the frame whose fingerprint is the mosaic's key.
_KEY_PANEL = """
SELECT f.panel_id FROM mosaics m JOIN pipeline_frames s ON s.fingerprint = m.key
JOIN frames f ON f.id = s.id WHERE m.id = ?
"""
# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# Opens an empty mosaic row on a key; returns its id.
_NEW_MOSAIC = "INSERT INTO mosaics(key, ra_deg, dec_deg, proposed) VALUES(?, 0, 0, '') RETURNING id"
MOVE_PANEL = "UPDATE panels SET mosaic_id = ? WHERE id = ?"  # Moves a panel to another mosaic.
_HELD = "SELECT 1 FROM mosaics WHERE key = ?"  # Whether a mosaic key is taken.


def split(conn: sqlite3.Connection, mosaic_id: int, origin: Mapping[int, int | None]) -> list[int]:
    """The part with the most of the mosaic's own work keeps its row, key and answer; each other
    part is a new question. Panels that do not count go with the longest panel: they bind none."""
    panels = [dict(r) for r in conn.execute(_PANELS, (mosaic_id,))]
    weights = mosaic_weight.shares(mosaic_weight.of_panels(conn, [p["id"] for p in panels]))
    parts = _parts([p for p in panels if p["counts_in_mosaic"]])
    if len(parts) < 2:
        return []
    # the keeper is chosen on the counting panels alone, before the others join a part
    keeper = _keeper(conn, mosaic_id, parts, weights, origin)
    longest = max(parts, key=lambda part: max(weights.get(i, 0.0) for i in part))
    longest |= {p["id"] for p in panels if not p["counts_in_mosaic"]}
    new = []
    for part in parts:
        if part is keeper:
            continue
        ids = sorted(part)
        (new_id,) = conn.execute(_NEW_MOSAIC, (_fresh_key(conn, ids),)).fetchone()
        conn.executemany(MOVE_PANEL, [(new_id, i) for i in ids])
        new.append(new_id)
    return new


def _parts(panels: list[dict[str, Any]]) -> list[set[int]]:
    """Connected by the relation `_join` binds with, in the order of their oldest panel."""
    parent = {p["id"]: p["id"] for p in panels}

    def root(i: int) -> int:
        while parent[i] != i:
            i = parent[i]
        return i

    for n, a in enumerate(panels):
        for b in panels[n + 1 :]:
            if overlap(a, b) == Relation.PARTIAL:
                parent[root(b["id"])] = root(a["id"])
    parts: dict[int, set[int]] = {}
    for p in panels:
        parts.setdefault(root(p["id"]), set()).add(p["id"])
    return list(parts.values())


def _keeper(
    conn: sqlite3.Connection,
    mosaic_id: int,
    parts: list[set[int]],
    weights: Mapping[int, float],
    origin: Mapping[int, int | None],
) -> set[int]:
    """Its own work: panels a merge of this run brought, or born in it, do not take the answer.
    Even, the part holding the key's frame, as a restored backup would (ADR 0017)."""
    key_panels = {r[0] for r in conn.execute(_KEY_PANEL, (mosaic_id,))}

    def own(part: set[int]) -> tuple[float, bool]:
        work = sum(weights.get(i, 0.0) for i in part if origin.get(i, mosaic_id) == mosaic_id)
        return work, bool(part & key_panels)

    return max(parts, key=own)


def _fresh_key(conn: sqlite3.Connection, panel_ids: list[int]) -> str:
    """The oldest fingerprint no mosaic holds and no answer was given to: the part is a new
    question, and must not inherit one."""
    oldest = [r[0] for r in conn.execute(_OLDEST, (json.dumps(panel_ids),))]
    for candidate in oldest:
        if not _taken(conn, candidate):
            return candidate
    n = 2
    while _taken(conn, f"{oldest[0]}:{n}"):
        n += 1
    return f"{oldest[0]}:{n}"


def _taken(conn: sqlite3.Connection, key: str) -> bool:
    """Whether a mosaic holds this key or an answer was given to it."""
    held = conn.execute(_HELD, (key,)).fetchone()
    return held is not None or (
        decl.declared(conn, decl.EntityType.MOSAIC, key, decl.MOSAIC_FIELD) is not None
    )
