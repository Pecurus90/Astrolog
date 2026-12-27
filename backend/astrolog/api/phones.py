"""Impostazioni > Notifiche, "Telefoni" (ADR 0056): a phone paired once with a code, its key, and
what it needs to open."""

import datetime as dt
import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from ..clock import iso_z
from ..db import config
from ..db.transaction import transaction
from ..notify import devices
from ..spine import phones
from .deps import get_db

router = APIRouter(prefix="/api/v1", tags=["settings"])


class Phone(BaseModel):
    """A paired phone."""

    id: int
    browser: str | None = Field(description="Its browser's name; null: not recognised.")
    system: str | None = Field(description="iPhone, Android...; null: not recognised.")
    added_at: str
    heard_at: str | None = Field(description="Its last call, to the minute; null: none yet.")


class PhonesOut(BaseModel):
    """The card "Telefoni"."""

    pairs: bool = Field(description="False on the NAS: there a phone opens the whole app.")
    proxy_port: int | None = Field(
        description="Where an https proxy calls; null on the NAS, or if another program has it."
    )
    phones: list[Phone] = Field(description="In order of arrival.")


class PairingCode(BaseModel):
    """The code to type on the phone; a new one cancels the one before."""

    code: str
    expires_at: str


class PairIn(BaseModel):
    """What the phone types."""

    code: str = Field(max_length=20)  # [T] six digits and a paste's spaces


class PhoneKey(BaseModel):
    """A phone's key: whole this once."""

    key: str


class PhoneHome(BaseModel):
    """What a paired phone dresses with."""

    language: str
    theme_accent: str


def _card(request: Request, conn: sqlite3.Connection) -> PhonesOut:
    """The whole card, after a read or a write."""
    state = request.app.state
    return PhonesOut(
        pairs=bool(state.token),
        proxy_port=state.proxy_port,
        phones=[Phone(**p) for p in phones.every(conn)],
    )


@router.get("/settings/phones", response_model=PhonesOut)
def paired_phones(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> PhonesOut:
    """The phones, in order of arrival, and whether pairing is needed here."""
    return _card(request, conn)


@router.post("/settings/phones/code", response_model=PairingCode)
def new_pairing_code(request: Request) -> PairingCode:
    """A code for one phone, good ten minutes; kept in memory alone."""
    pairing = phones.new_pairing(dt.datetime.now(dt.UTC))
    request.app.state.pairing = pairing
    return PairingCode(code=pairing.code, expires_at=iso_z(pairing.until))


@router.delete("/settings/phones/{phone_id}", response_model=PhonesOut)
def remove_phone(
    phone_id: int, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> PhonesOut:
    """Its key stops at once, and so do its notifications. 404 `phone_not_found`."""
    with transaction(conn):
        found = phones.remove(conn, phone_id)
    if not found:
        raise HTTPException(status_code=404, detail={"code": "phone_not_found"})
    return _card(request, conn)


@router.post("/phones/pair", response_model=PhoneKey)
def pair_phone(
    body: PairIn, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> PhoneKey:
    """The phone's key for the code it types. 403 `wrong_code`: another, used, worn or expired."""
    pairing: phones.Pairing | None = request.app.state.pairing
    if pairing is None or not pairing.takes(body.code.strip(), dt.datetime.now(dt.UTC)):
        raise HTTPException(status_code=403, detail={"code": "wrong_code"})
    browser, system = devices.named(request.headers.get("user-agent", ""))
    with transaction(conn):
        return PhoneKey(key=phones.add(conn, browser, system))


@router.get("/phones/home", response_model=PhoneHome)
def phone_home(conn: sqlite3.Connection = Depends(get_db)) -> PhoneHome:
    """The app's language and accent, for a phone that may not read the settings."""
    prefs = config.read(conn)
    return PhoneHome(language=prefs.language, theme_accent=prefs.theme_accent)
