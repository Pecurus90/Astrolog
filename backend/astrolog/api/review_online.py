"""The "Cerca online" of Da confermare (step 41.5, ADR 0026): the card's name goes to Sesame of the
CDS only at the user's click; the answer is written, and the page reads it."""

import sqlite3
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .. import net
from ..clock import now_iso
from ..spine import online_names
from . import review_page as page
from .deps import get_db
from .models_review import OnlineFound

router = APIRouter(prefix="/api/v1", tags=["review"])


class OnlineAsk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str = Field(description="The card's key, as `GET /review` gives it.")


class OnlineAsked(BaseModel):
    status: Literal["found", "not_found", "offline"] = Field(
        description="`offline`: the service did not answer; on screen it says so, and the card "
        "keeps its last answer."
    )
    answer: OnlineFound | None


@router.post("/review/objects/online", response_model=OnlineAsked)
def search_online(body: OnlineAsk, conn: sqlite3.Connection = Depends(get_db)) -> OnlineAsked:
    """Asks Sesame for the name of one card, every click anew.

    404 `not_found` if the card is gone or no longer asked (an old page); 409 `not_a_free_name`
    if the card is not a name the catalog lacks with no sky."""
    open_cards, _ = page.objects(conn)
    card = next((c for c in open_cards if c.key == body.key), None)
    if card is None:
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    # the page's own rule, worked out before a catalog entry found online fills the candidates
    if not card.online.can_ask or not card.name:
        raise HTTPException(status_code=409, detail={"code": "not_a_free_name"})
    said = online_names.ask(conn, card.name, now_iso())
    if isinstance(said, net.Failure):
        return OnlineAsked(status="offline", answer=None)
    return OnlineAsked(
        status="found" if said.found else "not_found",
        answer=OnlineFound(
            found=said.found,
            name=said.oname,
            ra_deg=said.ra_deg,
            dec_deg=said.dec_deg,
            type_code=said.type_code,
            source=said.resolver,
        ),
    )
