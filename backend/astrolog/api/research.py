"""The Ricerca section's routes (ricerca.md): the lists it keeps and their download, the
night's plan of their minima, a star looked for by name."""

import sqlite3
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from ..clock import now_iso
from ..db import config
from ..db.transaction import transaction
from ..research import campaigns, lists, moving
from ..research.known_lists import LISTS
from ..spine import (
    night_plan,
    night_setup,
    research_moving,
    research_search,
    research_view,
    rig_wheel,
)
from .deps import get_db
from .models_research import ResearchAsk, ResearchPlan, StarFound
from .models_weather import MeteoblueKeyIn, MeteoblueKeyOut
from .night_plan import BARE, acted, asked_night, asked_site, page_head

router = APIRouter(prefix="/api/v1/research", tags=["night plan"])


# The lists the Ricerca keeps whole, as the routes name them.
ListKey = Literal["binaries", "exoplanets", "variables", "campaigns", "supernovae"]


class ListOut(BaseModel):
    """The local copy of a list the Ricerca keeps whole: last and next try, how many, source."""

    key: ListKey
    status: Literal["ok", "refused", "limited", "unreachable", "bad_answer"] | None = Field(
        description="How the last download went; null: never asked, nothing to plan from."
    )
    attempted_at: str | None = Field(description="The last try, UTC with the Z.")
    succeeded_at: str | None = Field(description="The last download that went through.")
    next_at: str | None = Field(
        description="When the app downloads again by itself: a month after a success for the "
        "binaries and the variables, a week for the exoplanets, a day for the campaigns and "
        "the supernovae, a day after a failure."
    )
    rows: int = Field(description="Stars or planets in the copy: a failed download leaves them.")
    source: str = Field(description="Who the list comes from, for the credit.")


def _list(conn: sqlite3.Connection, key: ListKey) -> ListOut:
    """The copy's state as the last round wrote it."""
    what = LISTS[key]
    return ListOut.model_validate({"key": key, **lists.state(conn, what), "source": what.credit})


@router.get("/lists/{key}", response_model=ListOut)
def read_list(key: ListKey, conn: sqlite3.Connection = Depends(get_db)) -> ListOut:
    """The state of the local copy of a list. Always 200 for a list the app keeps."""
    return _list(conn, key)


@router.post("/lists/{key}/refresh", response_model=ListOut)
def refresh_list(key: ListKey, conn: sqlite3.Connection = Depends(get_db)) -> ListOut:
    """Downloads the list now (1.4 MB and some ten seconds the binaries, 1.7 MB the exoplanets,
    2.6 the supernovae)
    and answers with how it went: 200 also when a service does not answer, `status` says why. From
    here on the app reads it again by itself."""
    lists.refresh(conn, LISTS[key], datetime.now(UTC))
    return _list(conn, key)


@router.put("/campaigns-key", response_model=MeteoblueKeyOut)
def put_campaigns_key(
    body: MeteoblueKeyIn, conn: sqlite3.Connection = Depends(get_db)
) -> MeteoblueKeyOut:
    """Tries the key on the AAVSO's Target Tool, saves it and downloads the campaigns; sent empty,
    removes it with them. Spaces and line breaks of a paste are trimmed. A key the service does
    not recognise is not saved, and the hint stays the previous key's; `limited` is a key it
    knows, its download comes the day after. Only the hint (`config.hint`) comes out."""
    trimmed = (body.key or "").strip()
    if not trimmed:
        with transaction(conn):
            config.write(conn, "campaigns_key", None)
            campaigns.forget(conn)
        return MeteoblueKeyOut(status="removed", hint=None)
    outcome = campaigns.check_key(trimmed)
    if outcome in ("ok", "limited"):
        with transaction(conn):
            config.write(conn, "campaigns_key", trimmed)
        lists.refresh(conn, campaigns.LIST, datetime.now(UTC))
    return MeteoblueKeyOut.model_validate(
        {"status": outcome, "hint": config.hint(config.read(conn).campaigns_key)}
    )


class MovingOut(BaseModel):
    """A site's copy of the NEOs and comets: last and next try, how many, source."""

    site_id: int = Field(description="The site asked, else home.")
    status: Literal["ok", "refused", "limited", "unreachable", "bad_answer"] | None = Field(
        description="How the last download went; null: never asked for this site."
    )
    attempted_at: str | None = Field(description="The last try, UTC with the Z.")
    succeeded_at: str | None = Field(description="The last download that went through.")
    next_at: str | None = Field(
        description="When the app downloads again by itself: six hours after a success, an hour "
        "after a failure."
    )
    neos: int = Field(description="Near-Earth objects in the copy, to confirm or confirmed.")
    comets: int = Field(description="Comets in the copy.")
    source: str = Field(description="Who the paths come from, for the credit.")


# A site's last download.
_MOVING = (
    "SELECT status, attempted_at, succeeded_at, next_at FROM moving_targets_fetch WHERE site_id = ?"
)
# Its copy counted by kind.
_MOVING_COUNT = (
    "SELECT COUNT(*) FILTER (WHERE kind = 'neo') AS neos,"
    " COUNT(*) FILTER (WHERE kind = 'cometa') AS comets FROM moving_targets WHERE site_id = ?"
)


def _moving(conn: sqlite3.Connection, site_id: int) -> MovingOut:
    """The copy's state as the last round wrote it."""
    row = conn.execute(_MOVING, (site_id,)).fetchone()
    never = dict.fromkeys(("status", "attempted_at", "succeeded_at", "next_at"))
    counts = dict(conn.execute(_MOVING_COUNT, (site_id,)).fetchone())
    last = dict(row) if row else never
    return MovingOut.model_validate({"site_id": site_id, **last, **counts, "source": moving.SOURCE})


@router.get("/moving", response_model=MovingOut)
def read_moving(
    site_id: int | None = None, conn: sqlite3.Connection = Depends(get_db)
) -> MovingOut:
    """The state of a site's NEOs and comets. 404 `site_not_found`; 422 `no_active_site`."""
    return _moving(conn, asked_site(conn, site_id, None, []).id)


@router.post("/moving/refresh", response_model=MovingOut)
def refresh_moving(
    site_id: int | None = None, conn: sqlite3.Connection = Depends(get_db)
) -> MovingOut:
    """Downloads them now for the site (some ten seconds), sending the Minor Planet Center its
    coordinates to two decimals: 200 also when it does not answer, `status` says why. From here on
    the app reads them again by itself. 404 `site_not_found`; 422 `no_active_site`."""
    site = asked_site(conn, site_id, None, [])
    moving.refresh(conn, site, datetime.now(UTC))
    return _moving(conn, site.id)


def _night(
    conn: sqlite3.Connection, setup_id: int | None, site_id: int | None, night_id: str | None
) -> tuple[night_plan.Night, night_setup.Plannable | None, list[night_setup.Plannable], str]:
    """The Ricerca night asked, its setup (the first by name when none is asked; None: no setup),
    every setup, and tonight."""
    listed = night_setup.every(conn)
    p = next((x for x in listed if x.id == setup_id), listed[0] if listed else None)
    site = asked_site(conn, site_id, None, [])
    key = p.rig_key if p else BARE
    n, tonight = asked_night(conn, key, site, night_id, kind=night_plan.NightKind.RESEARCH)
    return n, p, listed, tonight


@router.post("/tonight", response_model=ResearchPlan)
def research_plan(ask: ResearchAsk, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    """The setup's Ricerca plan after the page's action, opened on the automatic one: the minima
    proposed, the series at their hour, the night. Every setup, open projects or not. 404
    `site_not_found`; 422 `no_active_site`, `sito_senza_fuso`, `notte_non_valida`,
    `notte_passata`, `block_not_found`, `candidate_not_found`, `nothing_to_undo`, `bad_exposure`
    (1 s to 30 min, or until a NEO trails), `bad_span`, `fixed_hour`, `in_plan`, `not_up`,
    `no_room`."""
    n, p, listed, tonight = _night(conn, ask.setup_id, ask.site_id, ask.night_id)
    detail = night_plan.Ask(
        ask.block_id,
        ask.target_id if ask.kind in research_moving.KINDS else ask.star_id,
        ask.cycle,
        ask.start,
        exposure_s=ask.exposure_s,
        kind=ask.kind,
        kinds=ask.kinds,
    )
    saved = acted(conn, n, ask.action, detail, plans=p is not None)
    waiting = rig_wheel.to_confirm(conn, p.rig_key) if p and p.wheel else []
    return {
        **page_head(conn, n, p, listed, tonight),
        **research_view.page(n, saved),
        "to_confirm": [{"position": k, "name": name} for k, name in waiting],
    }


@router.get("/binaries/search", response_model=StarFound)
def search_binary(
    name: str = Query(min_length=1, max_length=40),  # [T]
    setup_id: int | None = None,
    site_id: int | None = None,
    night_id: str | None = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    """'Aggiungi oggetto': a star of the list however it is written ('Algol', 'beta Per', 'U Cep'),
    its minimum that night or why there is none, the last night it was done, the next minimum.
    Changes nothing. 200 also for a name not in the list. The night's 404 and 422."""
    n, _, _, _ = _night(conn, setup_id, site_id, night_id)
    saved = night_plan.load(conn, n.key) or night_plan.Saved((), None, now_iso(), None)
    return research_search.search(conn, n, saved, name)
