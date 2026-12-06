"""The Planner's Trova (planner.md, "Trova"): by name on the whole catalogue, Sesame of the CDS
only at the user's gesture, the answer added when the user flies to it."""

import sqlite3
from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Query

from .. import net
from ..clock import now_iso
from ..db.transaction import transaction
from ..spine import added_objects, online_names, planner_search
from .deps import get_db
from .models_planner import NameRow, NameSearch, OnlineName, PlannerAdded, PlannerOnline
from .models_review import OnlineFound

router = APIRouter(prefix="/api/v1", tags=["planner"])


@router.get("/planner/search", response_model=NameSearch)
def planner_search_name(
    q: str = Query("", max_length=200),  # [T]
    limit: int = Query(7, ge=1, le=20),  # [D tavola v84 Planner:749: 7 on the desktop]
    conn: sqlite3.Connection = Depends(get_db),
) -> NameSearch:
    """Objects of the catalogue and added ones whose designation or common name matches `q`; the
    Criteri do not count.

    - **Designation** in any common spelling (`m31`, `Messier 31`, `NGC 224`): the one written is
      `name`, the main one `primary`. While typing, designations that start so (`M 3`: `M 31`).
    - **Common name** from three characters: whole, its start, a word's start, inside.
    - **`misspelt`**: only when nothing else is found, from four characters, one letter off.

    Strongest match first, then objects in the archive, then the known and the brighter. A blank
    `q` finds nothing. `total` counts them all."""
    found = planner_search.find(conn, q, limit=limit)
    return NameSearch(
        total=found.total,
        rows=[NameRow.model_validate(asdict(r)) for r in found.rows],
    )


def _known(conn: sqlite3.Connection, said: online_names.Lookup) -> str | None:
    if said.slug:
        return said.slug
    added = added_objects.entry(conn, said.name)
    return added.slug if added else None


@router.post("/planner/online", response_model=PlannerOnline)
def planner_online(body: OnlineName, conn: sqlite3.Connection = Depends(get_db)) -> PlannerOnline:
    """Asks Sesame of the CDS for a name the catalogue lacks, every gesture anew. Only the name
    leaves the app; the answer is written, nothing is added."""
    said = online_names.ask(conn, body.name, now_iso())
    if isinstance(said, net.Failure):
        return PlannerOnline(status="offline", answer=None, key=None)
    if not said.found:
        return PlannerOnline(status="not_found", answer=None, key=None)
    return PlannerOnline(status="found", answer=OnlineFound.of(said), key=_known(conn, said))


@router.post("/planner/added", response_model=PlannerAdded)
def planner_add_found(body: OnlineName, conn: sqlite3.Connection = Depends(get_db)) -> PlannerAdded:
    """Fly there: the object Sesame found for `name` joins the added objects.

    404 `not_found` if never asked or not found; 409 `in_catalog` if the answer lands on a
    catalogue entry, which is already there."""
    said = online_names.read(conn).get(online_names.key_of(body.name))
    if said is None or not said.found:
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    if said.slug:
        raise HTTPException(status_code=409, detail={"code": "in_catalog"})
    with transaction(conn):
        key = added_objects.add(conn, said, now_iso())
    return PlannerAdded(key=key)
