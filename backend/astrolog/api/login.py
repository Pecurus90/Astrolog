"""Name and password from another device (ADR 0058): the way in and out, and Impostazioni > Accesso,
where they are set and the devices that entered are listed."""

import asyncio
import datetime as dt
import sqlite3
from collections import Counter
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, StringConstraints

from .. import home_net
from ..clock import kept, now_iso
from ..db import config
from ..db.transaction import transaction
from ..login import account as accounts
from ..login import sessions, tries
from ..login.account import Account
from ..notify import devices
from ..spine import nina_computers
from . import session_cookie
from .deps import get_db

router = APIRouter(prefix="/api/v1", tags=["settings"])

# How many may wait for their password to be looked at, in all and from one address.
_QUEUE, _FROM_ONE = 32, 8  # [T] some seconds of a PC's work; behind Docker the house is one address

# The headers read and written here.
_FORWARDED, _AGENT, _RETRY = "x-forwarded-for", "user-agent", "Retry-After"

# A name as typed, and a password: longer than any taken, so the reason is told, not endless.
type UserName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=accounts.USER_MAX)
]
type Password = Annotated[str, StringConstraints(max_length=4 * accounts.PASSWORD_MAX)]  # [T]


class LoginOut(BaseModel):
    """Whether this device is in, and what the page that asks dresses with."""

    entered: bool
    language: str
    theme_accent: str


class LoginIn(BaseModel):
    """What the page that asks sends."""

    user: UserName
    password: Password
    stays: bool = Field(description="Known until a month without use; false: this visit alone.")


class EnteredDevice(BaseModel):
    """A device that entered with the password."""

    id: int
    browser: str | None = Field(description="Its browser's name; null: not recognised.")
    system: str | None = Field(description="Windows, iPhone...; null: not recognised.")
    entered_at: str
    used_at: str = Field(description="Its last call, to the minute.")
    is_this: bool = Field(description="The one that asks.")


class AccessOut(BaseModel):
    """The section "Accesso"."""

    on: bool = Field(description="Whether name and password are set.")
    user: str = Field(description="Empty when they are not.")
    asks_current: bool = Field(description="Whether a change wants the password of now.")
    everywhere: bool = Field(description="The NAS: asked at home too.")
    plugin_needs_key: bool = Field(description="N.I.N.A.'s plugin wants a key, and none is made.")
    closed: bool = Field(description="Too many wrong tries: no new device until a new password.")
    devices: list[EnteredDevice] = Field(description="The last used first.")


class AccessIn(BaseModel):
    """The new name and password."""

    user: UserName
    password: Password
    current: Password = Field("", description="The password of now, where it is asked.")


class AccessOffIn(BaseModel):
    """No password any more."""

    current: Password = ""


class Turns:
    """One password looked at at a time, the others wait: whoever tries many at once fills its own
    address's places, not everybody's."""

    def __init__(self) -> None:
        """Nobody waits yet."""
        self._one = asyncio.Lock()
        self._waiting: Counter[str] = Counter()

    @asynccontextmanager
    async def take(self, address: str) -> AsyncIterator[None]:
        """The address's turn. 429 `busy` when too many already wait."""
        if self._waiting[address] >= _FROM_ONE or self._waiting.total() >= _QUEUE:
            raise HTTPException(status_code=429, detail={"code": "busy"})
        self._waiting[address] += 1
        try:
            async with self._one:
                yield
        finally:
            self._waiting[address] -= 1
            self._waiting += Counter()  # the addresses with nobody left go


def _turn(request: Request) -> Any:
    """The turn of whoever calls."""
    client = request.client
    forwarded = request.headers.getlist(_FORWARDED)
    return request.app.state.turns.take(home_net.asker(client and client.host, forwarded))


def _turn_inside(request: Request) -> Any:
    """The turn of a device that may change the account: whoever is out cannot fill it."""
    entered = _entered(request)
    return request.app.state.turns_inside.take(str(entered and entered.id))


def _entered(request: Request) -> sessions.Entered | None:
    """The device that calls, as `access` found it."""
    return getattr(request.state, "entered", None)


def _look(conn: sqlite3.Connection, account: Account, user: str, password: str) -> bool:
    """Whether name and password are right, counted when they are not; the same work for a name
    that is not there. 429 `too_many_tries` with the seconds to wait, 403 `login_closed`."""
    key, now, is_account = tries.of_user(user), kept(now_iso()), account.is_user(user)
    _wait(conn, key, now)
    if is_account and tries.is_closed(conn):  # its own count was let go
        raise _shut()
    right = account.takes(password) and is_account
    with transaction(conn):
        if right:
            tries.right_name(conn, key)
        else:
            tries.wrong_name(conn, key, now, is_account=is_account)
    return right


def _look_again(conn: sqlite3.Connection, account: Account, session_id: int, password: str) -> bool:
    """The same for the password of now, asked to a device already in: a count of its own."""
    key, now = tries.of_session(session_id), kept(now_iso())
    _wait(conn, key, now)
    right = account.takes(password)
    with transaction(conn):
        if right:
            tries.right(conn, key)
        else:
            tries.wrong(conn, key, now)
    return right


def _shut() -> HTTPException:
    """Too many wrong tries in a row."""
    return HTTPException(status_code=403, detail={"code": "login_closed"})


def _wait(conn: sqlite3.Connection, key: str, now: dt.datetime) -> None:
    """Nothing when a try may be looked at, else its refusal."""
    try:
        wait = tries.wait_s(conn, key, now)
    except tries.ClosedError as e:
        raise _shut() from e
    if wait:
        raise HTTPException(
            status_code=429,
            detail={"code": "too_many_tries", "wait_s": wait},
            headers={_RETRY: str(wait)},
        )


async def _check_current(request: Request, conn: sqlite3.Connection, current: str) -> None:
    """The password of now, except at this machine and where none is set. 403 `wrong_password`. In
    turn: one just set by another device is asked too."""
    entered, account = _entered(request), request.app.state.account
    if request.state.is_here or (entered is None and account is None):
        return
    if entered is None or account is None:  # set, or taken off, by another while this one waited
        raise HTTPException(status_code=401, detail={"code": "login_required"})
    if not await run_in_threadpool(_look_again, conn, account, entered.id, current):
        raise HTTPException(status_code=403, detail={"code": "wrong_password"})


def _asks_current(request: Request) -> bool:
    """Not at this machine: there a forgotten password is set again."""
    return request.app.state.account is not None and not request.state.is_here


def _section(request: Request, conn: sqlite3.Connection) -> AccessOut:
    """The whole section, after a read or a write."""
    state, entered = request.app.state, _entered(request)
    account: Account | None = state.account
    nas = not state.token
    return AccessOut(
        on=account is not None,
        user=account.user if account else "",
        asks_current=_asks_current(request),
        everywhere=nas,
        plugin_needs_key=nas and account is not None and not nina_computers.every(conn),
        closed=account is not None and tries.is_closed(conn),
        devices=[
            EnteredDevice(**d, is_this=entered is not None and d["id"] == entered.id)
            for d in sessions.every(conn, kept(now_iso()))
        ],
    )


def _home(conn: sqlite3.Connection, *, entered: bool) -> LoginOut:
    """What the page that asks needs."""
    prefs = config.read(conn)
    return LoginOut(entered=entered, language=prefs.language, theme_accent=prefs.theme_accent)


@router.get("/login", response_model=LoginOut)
def login_state(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> LoginOut:
    """Whether this device is in; open to all, it says nothing of the account."""
    free = request.state.is_here or request.app.state.account is None
    return _home(conn, entered=free or _entered(request) is not None)


@router.post("/login", response_model=LoginOut)
async def log_in(
    body: LoginIn, request: Request, response: Response, conn: sqlite3.Connection = Depends(get_db)
) -> LoginOut:
    """In with name and password; the device's key goes in its cookie. 401 `wrong_login`, whichever
    was wrong; 429 `too_many_tries` with `wait_s`, or `busy`; 403 `login_closed`; 409 `no_login`."""
    async with _turn(request):
        account: Account | None = request.app.state.account  # read in turn: it may have changed
        if account is None:
            raise HTTPException(status_code=409, detail={"code": "no_login"})
        if not await run_in_threadpool(_look, conn, account, body.user, body.password):
            raise HTTPException(status_code=401, detail={"code": "wrong_login"})
    key = await run_in_threadpool(_enter, request, conn, account, body.stays)
    https = session_cookie.is_https(request.headers)
    session_cookie.give(response, account, key, stays=body.stays, https=https)
    return await run_in_threadpool(_home, conn, entered=True)


def _enter(request: Request, conn: sqlite3.Connection, account: Account, stays: bool) -> str:
    """The key of the device that calls, now on the list."""
    with transaction(conn):
        return sessions.enter(conn, account.id, _agent(request), stays, kept(now_iso()))


def _agent(request: Request) -> str:
    """What the browser says it is."""
    return request.headers.get(_AGENT) or ""


@router.post("/logout", status_code=204)  # [C RFC 9110 15.3.5: done, nothing to say]
def log_out(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> Response:
    """This device is out: its key is dead, its cookie and its notifications gone."""
    response, account = Response(status_code=204), request.app.state.account
    entered = _entered(request)
    if entered is not None:
        with transaction(conn):
            sessions.remove(conn, entered.id)
    if account is not None:
        session_cookie.take_back(response, account)
    return response


@router.get("/settings/access", response_model=AccessOut)
def access_settings(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> AccessOut:
    """Whether a password is set, and the devices that entered with it."""
    return _section(request, conn)


@router.put("/settings/access", response_model=AccessOut)
async def set_access(
    body: AccessIn, request: Request, response: Response, conn: sqlite3.Connection = Depends(get_db)
) -> AccessOut:
    """A new name and password: every other device is out, this one stays. 422 `password_short`,
    `password_long`, `password_common`; 403 `wrong_password`, `login_closed`; 429 as `/login`."""
    refused = accounts.refusal(body.user, body.password)
    if refused is not None:
        raise HTTPException(status_code=422, detail={"code": refused})
    async with _turn_inside(request):
        await _check_current(request, conn, body.current)
        account, given = await run_in_threadpool(_renew, request, conn, body)
    if given is not None:
        https = session_cookie.is_https(request.headers)
        session_cookie.give(response, account, given[0], stays=given[1], https=https)
    return await run_in_threadpool(_section, request, conn)


def _renew(
    request: Request, conn: sqlite3.Connection, body: AccessIn
) -> tuple[Account, tuple[str, bool] | None]:
    """The new account in force, and the key of the device that made it and whether it stays; None
    at this machine. The file first: if the rest fails, the old devices are out, never in."""
    state, entered = request.app.state, _entered(request)
    account = accounts.made(body.user, body.password)
    accounts.save(state.db_path, account)
    state.account = account
    with transaction(conn):
        tries.forget(conn)
        _others_out(request, conn)
        if entered is not None:
            return account, (sessions.rekey(conn, entered.id, account.id), entered.stays)
        if request.state.is_here:
            return account, None
        now = kept(now_iso())  # and who sets the first one is in
        key = sessions.enter(conn, account.id, _agent(request), True, now)
        request.state.entered = sessions.of_key(conn, account.id, key, now)
        return account, (key, True)


@router.post("/settings/access/off", response_model=AccessOut)
async def access_off(
    body: AccessOffIn, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> AccessOut:
    """No password any more: every device is out, and from outside nobody enters. 403
    `wrong_password`, `login_closed`; 429 as `/login`."""
    async with _turn_inside(request):
        await _check_current(request, conn, body.current)
        return await run_in_threadpool(_forget, request, conn)


def _others_out(request: Request, conn: sqlite3.Connection) -> None:
    """Every device but the one that asks. On the NAS untied notifications go too: of who came
    in without a password, or is over; a PC's own browser is untied as well, and keeps them."""
    entered = _entered(request)
    sessions.remove_others(conn, entered and entered.id)
    if not request.app.state.token:
        devices.remove_loose(conn)


def _forget(request: Request, conn: sqlite3.Connection) -> AccessOut:
    """The account gone, with its devices."""
    accounts.forget(request.app.state.db_path)
    request.app.state.account = None
    with transaction(conn):
        tries.forget(conn)
        sessions.remove_others(conn, None)
    return _section(request, conn)


@router.delete("/settings/access/devices/{device_id}", response_model=AccessOut)
def remove_entered_device(
    device_id: int, request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> AccessOut:
    """That device is out at once, its notifications too. 404 `device_not_found`."""
    with transaction(conn):
        found = sessions.remove(conn, device_id)
    if not found:
        raise HTTPException(status_code=404, detail={"code": "device_not_found"})
    return _section(request, conn)


@router.post("/settings/access/devices/clear", response_model=AccessOut)
def clear_entered_devices(
    request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> AccessOut:
    """Every device is out but the one that asks."""
    with transaction(conn):
        _others_out(request, conn)
    return _section(request, conn)
