"""Crea's star rows for a saved project (planner.md, "Frame per le stelle"): Modifica turns the
stars on with the Planner's own rule, not a copy of it."""

import sqlite3

from ..db import config
from ..spine import planner_create as pc
from ..spine import rigs
from .models_planner_create import CreateIn
from .models_projects import GoalIn
from .planner import create_setup

_OF = "SELECT catalog_slug, rig_key FROM projects WHERE id = ?"  # A project's object and rig key.


def proposed_stars(conn: sqlite3.Connection, project_id: int) -> list[GoalIn]:
    """The star rows Crea proposes for the project's object and rig, whole field; none without
    the rig or the filters ("mancano R, G, B")."""
    slug, key = conn.execute(_OF, (project_id,)).fetchone()
    rig = next((r["id"] for k, r in rigs.rigs_with_keys(conn) if k == key), None)
    if rig is None:
        return []
    setup, _, _, panels = create_setup(conn, CreateIn.model_validate({"rig_id": rig}), slug)
    p = pc.propose(setup, None, pc.Ask(stars=True, panels=panels), config.read(conn))
    return [
        GoalIn(
            filter=r.filter_name or None,
            goal_s=r.goal_s,
            exposure_s=r.exposure_s,
            gain=r.gain,
            offset=r.offset,
            binning=r.binning,
        )  # fmt: skip
        for r in p.star_rows
    ]
