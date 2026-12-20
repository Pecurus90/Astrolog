"""A rig's stable key from its id, for the routes that save by key: projects, Planner, night."""

import sqlite3

from fastapi import HTTPException

from ..spine import rigs


def rig_key_by_id(conn: sqlite3.Connection, rig_id: int) -> str:
    """The stable key of a rig by id; 404 `rig_not_found`."""
    for key, r in rigs.rigs_with_keys(conn):
        if r["id"] == rig_id:
            return key
    raise HTTPException(status_code=404, detail={"code": "rig_not_found"})
