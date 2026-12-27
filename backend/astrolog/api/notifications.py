"""Impostazioni > Notifiche (notifiche.md par. 3): the devices that receive them, and a try."""

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, StringConstraints

from ..db import config
from ..db.transaction import transaction
from ..notify import devices, push, words
from .deps import get_db

router = APIRouter(prefix="/api/v1", tags=["settings"])

# The longest address and key taken: a browser's own are far shorter.
_LONGEST = 2000  # [T] the services' addresses are some two hundred characters
# How long the service keeps a try for a device that is off.
_TRY_LASTS_S = 60  # [T] whoever pressed the button is watching

# A text a browser gives: never empty, never endless.
type Given = Annotated[str, StringConstraints(min_length=1, max_length=_LONGEST)]


class PushDevice(BaseModel):
    """A browser that receives the notifications."""

    id: int
    browser: str | None = Field(description="Its name, a proper noun; null: not recognised.")
    system: str | None = Field(description="Windows, Mac, iPhone...; null: not recognised.")
    added_at: str
    endpoint_end: str = Field(
        description="The end of its address: how a browser finds itself. The whole never comes out."
    )


class NotificationsOut(BaseModel):
    """The section: what a browser subscribes with, and who already did."""

    public_key: str = Field(description="VAPID's, base64url: `applicationServerKey`.")
    devices: list[PushDevice] = Field(description="In order of arrival.")


class DeviceIn(BaseModel):
    """What `PushManager.subscribe` gives a browser."""

    endpoint: Given
    p256dh: Given
    auth: Given


class Tried(BaseModel):
    """How the try went for a device. `sent`: the service took it; nobody says if it is shown."""

    id: int
    outcome: push.Outcome


class TryOut(BaseModel):
    """One outcome for each device, those that are gone already taken off the list."""

    tried: list[Tried]


def _devices(request: Request, conn: sqlite3.Connection) -> list[devices.Device]:
    """Every device; to a paired phone, its own alone."""
    phone = _phone_of(request)
    return [d for d in devices.every(conn) if phone in (None, d.phone_id)]


def _phone_of(request: Request) -> int | None:
    """The paired phone that calls, as `access` found it."""
    return getattr(request.state, "phone_id", None)


def _section(request: Request, conn: sqlite3.Connection) -> NotificationsOut:
    """The whole section, after a read or a write."""
    return NotificationsOut(
        public_key=devices.public_key(conn),
        devices=[
            PushDevice(
                id=d.id,
                browser=d.browser,
                system=d.system,
                added_at=d.added_at,
                endpoint_end=d.endpoint_end,
            )
            for d in _devices(request, conn)
        ],
    )


@router.get("/notifications", response_model=NotificationsOut)
def notifications(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> NotificationsOut:
    """The key to subscribe with and the devices, in order of arrival; to a phone, its own."""
    return _section(request, conn)


@router.post("/notifications/devices", response_model=NotificationsOut)
def add_push_device(
    body: DeviceIn, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> NotificationsOut:
    """The browser that calls receives the notifications from now on; its name comes from its
    `User-Agent`. The same address again is the same device. 422 `unknown_push_service`."""
    try:
        with transaction(conn):
            agent = request.headers.get("user-agent", "")
            keys = (body.endpoint, body.p256dh, body.auth)
            entered = getattr(request.state, "entered", None)
            devices.add(conn, *keys, agent, _phone_of(request), entered and entered.id)
    except devices.UnknownServiceError as e:
        raise HTTPException(status_code=422, detail={"code": "unknown_push_service"}) from e
    return _section(request, conn)


@router.delete("/notifications/devices/{device_id}", response_model=NotificationsOut)
def remove_push_device(
    device_id: int, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> NotificationsOut:
    """That device receives no more. 404 `device_not_found`: for a phone, another's too."""
    if device_id not in {d.id for d in _devices(request, conn)}:
        raise HTTPException(status_code=404, detail={"code": "device_not_found"})
    with transaction(conn):
        devices.remove(conn, device_id)
    return _section(request, conn)


@router.post("/notifications/test", response_model=TryOut)
def try_notifications(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> TryOut:
    """A notification to every device of `GET /notifications`, now. One its service no longer knows
    is taken off."""
    key, said = devices.private_key(conn), words.trial(config.read(conn).language)
    message = push.Message(*said, path="/impostazioni/notifiche", tag="try", lasts_s=_TRY_LASTS_S)
    tried = [(d.id, push.send(d, key, message)) for d in _devices(request, conn)]
    with transaction(conn):
        for device_id, outcome in tried:
            if outcome == push.Outcome.GONE:
                devices.remove(conn, device_id)
    return TryOut(tried=[Tried(id=device_id, outcome=outcome) for device_id, outcome in tried])
