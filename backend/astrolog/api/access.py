"""Who enters (ADR 0002, 0055, 0056, 0058): this machine with the start-up key, the plugin on its
routes from any network, a paired phone on its own, any device with name and password."""

import re
import secrets
import sqlite3
from collections.abc import Callable
from enum import StrEnum

from fastapi import Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from starlette.datastructures import Headers
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.types import Receive, Scope, Send

from .. import home_net
from ..clock import kept, now_iso
from ..db.connect import connect
from ..login import sessions
from ..spine import nina_computers, phones
from ..startup import LOCAL_HOSTS
from . import page, session_cookie
from .sky import TILES_PATH

OPEN_PATHS = ("/docs", "/redoc", "/openapi.json")  # API docs paths served without the token
# All a N.I.N.A. computer's key opens (notte-col-plugin.md par. 6, 8).
PLUGIN_ROUTES = frozenset(
    {
        ("GET", "/api/v1/stanotte/setup"),
        ("POST", "/api/v1/stanotte/piano"),
        ("POST", "/api/v1/stanotte/pose"),  # glossario-ok: the route agreed with the plugin
        ("POST", "/api/v1/stanotte/stato"),  # glossario-ok: the route agreed with the plugin
        ("POST", "/api/v1/stanotte/vivo"),
        ("POST", "/api/v1/stanotte/miniatura"),
    }
)


# All a phone's key opens: the tower, only to look at, and its own notifications (ADR 0056).
PHONE_ROUTES = (
    ("GET", re.compile(r"/api/v1/tower(/head|/\d+/(charts|picture))?")),
    ("GET", re.compile(r"/api/v1/(notifications|phones/home)")),
    ("POST", re.compile(r"/api/v1/notifications/(devices|test)")),
    ("DELETE", re.compile(r"/api/v1/notifications/devices/\d+")),
)
# Where a phone without a key asks for one, with the code.
PAIR_ROUTE = ("POST", "/api/v1/phones/pair")
# Where a device without a session asks for one, with name and password (ADR 0058).
LOGIN_ROUTES = frozenset(
    {("GET", "/api/v1/login"), ("POST", "/api/v1/login"), ("POST", "/api/v1/logout")}
)


# How a request says how long its body is, or that it does not know.
_LENGTH, _CHUNKED = "content-length", "transfer-encoding"
# The longest body of a login: a name and a password, with room.
_LOGIN_BYTES = 8192  # [T] 512 characters of a password, up to 12 bytes each in JSON


class Door(StrEnum):
    """What the page shows instead of the app to who has not entered."""

    LOGIN = "login"  # name and password
    CLOSED = page.CLOSED  # no password set yet: where to set it


class Caller(StrEnum):
    """From where a request comes, on the desktop."""

    HERE = "here"  # this machine's own browser
    PHONE = "phone"  # through the https proxy of this machine, whoever is behind it
    HOME = "home"  # another PC, straight
    OUTSIDE = "outside"


def caller(scope: Scope) -> Caller:
    """Who calls. The server gives the address a proxy of this machine says it calls for."""
    peer, headers = _peer(scope), Headers(scope=scope)
    if home_net.is_this_machine(peer):
        # its own port tells the proxy even when it says nothing; the rest is for one sent astray
        port = scope["app"].state.proxy_port
        proxied = port is not None and (scope.get("server") or (None, None))[1] == port
        proxied = proxied or home_net.is_proxied(headers, LOCAL_HOSTS)
        return Caller.PHONE if proxied else Caller.HERE
    # a proxy elsewhere at home (a container): the server does not read for whom it calls
    behind = [a.strip() for v in headers.getlist("x-forwarded-for") for a in v.split(",")]
    if not all(home_net.is_home(a) for a in (peer, *behind)):
        return Caller.OUTSIDE
    return Caller.PHONE if behind else Caller.HOME


def _is_phones(method: str, path: str) -> bool:
    """A route a phone's key opens."""
    return any(method == m and p.fullmatch(path) for m, p in PHONE_ROUTES)


def _is_open(path: str) -> bool:
    """Docs, pages and the page's files are public artefacts, not data."""
    # The trailing slash keeps `/assets-other/x.js` closed while `/assets/x.js` is open.
    ours = path.startswith((*OPEN_PATHS, page.ASSETS_PATH + "/")) or path in page.ROOT_FILES
    return ours or page.is_page(path)


def _peer(scope: Scope) -> str | None:
    """The caller's address, None when the server does not know it."""
    client = scope.get("client")
    return client[0] if client else None


def _refused(status: int, code: str) -> JSONResponse:
    """A refusal with its code, as every other error of the API."""
    return JSONResponse(status_code=status, content={"detail": {"code": code}})


async def refusal(request: Request, given: str) -> JSONResponse | None:
    """Why a request with the key `given` does not enter, or None: 401 for a key or a login missing,
    403 for the rest. Whose it is, and the `door` its page must show, stay in `request.state`."""
    path = request.scope["path"]  # what the router matches; `request.url` drops tabs, trusts Host
    state = request.app.state
    origin = caller(request.scope)
    # its page may carry the start-up key; on the NAS nobody is: a silent proxy would look so
    request.state.is_here = bool(state.token) and origin == Caller.HERE
    request.state.pairs = bool(state.token) and origin == Caller.PHONE  # its page may pair
    request.state.door = None
    if (request.method, path) in PLUGIN_ROUTES:
        return await _plugin_refusal(request, origin, given)
    if _is_free(request, path, given, origin):
        return None
    if request.state.is_here:
        return await _keyless(request, given, "token_required")
    if state.account is not None:
        return await _outsider_refusal(request, path, given)
    if request.state.pairs:
        return await _phone_refusal(request, path, given)
    if _is_shown(path):  # a page that says how to open it; it carries no key
        request.state.door = Door.CLOSED
        return None
    return _refused(403, "plugin_only" if origin == Caller.HOME else "outside_home")


async def _plugin_refusal(request: Request, origin: Caller, given: str) -> JSONResponse | None:
    """The plugin's routes, from any network: a computer's key; the start-up key, a device that
    entered; nothing on a NAS without a password, but a wrong key there is said."""
    if given:
        if request.state.is_here and _is_start_key(request, given):
            return None
        computer = await run_in_threadpool(_computer, request, given)
        request.state.computer_id = computer
        return None if computer is not None else _refused(401, "token_required")
    if _is_house_open(request, origin):
        return None
    if request.app.state.account is not None and await _entered(request):
        return _refused(403, "foreign_page") if _is_foreign(request) else None
    return _refused(401, "token_required")


async def _outsider_refusal(request: Request, path: str, given: str) -> JSONResponse | None:
    """With a password set, whoever is not at this machine: in with the cookie, or the page that
    asks for name and password; a paired phone's key still opens its routes."""
    route = (request.method, path)
    if route == ("POST", "/api/v1/login") and not _is_short(request):
        return _refused(413, "too_long")
    if await _entered(request) or route in LOGIN_ROUTES:
        return _refused(403, "foreign_page") if _is_foreign(request) else None
    if _is_shown(path):
        request.state.door = Door.LOGIN
        return None
    if request.state.pairs:
        if route == PAIR_ROUTE or (given and _is_phones(*route)):
            return await _phone_refusal(request, path, given)
        if given and await run_in_threadpool(_phone, request, given) is not None:
            return _refused(403, "phone_only")
    return await _keyless(request, given, "login_required")


def _is_short(request: Request) -> bool:
    """Whether a body open to all says its length, and it is a form's: it is read whole."""
    length = request.headers.get(_LENGTH) or ""
    if _CHUNKED in request.headers:  # it wins over the length, and has no end
        return False
    return length.isdecimal() and int(length) <= _LOGIN_BYTES


async def _keyless(request: Request, given: str, code: str) -> JSONResponse:
    """A 401, but 403 for a computer's good key: a 401 would stop the plugin's whole queue."""
    if given and await run_in_threadpool(_computer, request, given) is not None:
        return _refused(403, "plugin_only")
    return _refused(401, code)


def _is_house_open(request: Request, origin: Caller) -> bool:
    """A NAS with no password, from the house: the whole app (ADR 0002)."""
    state = request.app.state
    return not state.token and state.account is None and origin != Caller.OUTSIDE


def _is_start_key(request: Request, given: str) -> bool:
    """Whether that is this start's key."""
    return secrets.compare_digest(given.encode(), request.app.state.token.encode())


def _is_free(request: Request, path: str, given: str, origin: Caller) -> bool:
    """No key to look up: this machine with the start-up key or on what is open; the open NAS."""
    if not request.state.is_here:
        return _is_house_open(request, origin)
    # Aladin asks the sky's tiles with no header: public pictures, only to this machine
    return _is_open(path) or path.startswith(TILES_PATH) or _is_start_key(request, given)


def _is_shown(path: str) -> bool:
    """The page and its files, that say how to enter; the API's docs are not for an outsider."""
    return path not in OPEN_PATHS and _is_open(path)


def _is_foreign(request: Request) -> bool:
    """A write a foreign page may have sent with our cookie."""
    return session_cookie.is_foreign(request.method, request.headers)


async def _entered(request: Request) -> bool:
    """Whether its cookie is of a device that entered; who, in `request.state.entered`."""
    key, _ = session_cookie.key_of(request, request.app.state.account)
    if not key:
        return False
    request.state.entered = await run_in_threadpool(_looked_up, request, key, _session_of(request))
    if request.state.entered is None:
        return False
    request.state.pairs = False  # the whole app, not the paired phone's
    return True


def _session_of(request: Request) -> Callable[[sqlite3.Connection, str], sessions.Entered | None]:
    """The search of a session by its key, for the account in force now."""
    account, now = request.app.state.account, kept(now_iso())
    return lambda conn, key: sessions.of_key(conn, account.id, key, now)


async def _phone_refusal(request: Request, path: str, given: str) -> JSONResponse | None:
    """Why a phone does not enter, or None. The page it gets has no key: it asks for the code."""
    if _is_shown(path) or (request.method, path) == PAIR_ROUTE:
        return None
    if not _is_phones(request.method, path):
        return _refused(403, "phone_only")
    phone = await run_in_threadpool(_phone, request, given)
    request.state.phone_id = phone
    return _refused(401, "token_required") if phone is None else None


def _computer(request: Request, key: str) -> int | None:
    """The living computer of a key."""
    return _looked_up(request, key, nina_computers.of_key)


def _phone(request: Request, key: str) -> int | None:
    """The paired phone of a key."""
    return _looked_up(request, key, phones.of_key)


def _looked_up[T](
    request: Request, key: str, of_key: Callable[[sqlite3.Connection, str], T | None]
) -> T | None:
    """On a connection of its own: the route has not opened one."""
    conn = connect(request.app.state.db_path)
    conn.execute("PRAGMA busy_timeout = 200")  # a scan writing: the date of the call is let go
    try:
        return of_key(conn, key)
    finally:
        conn.close()


class TrustedNames(TrustedHostMiddleware):
    """The host's name is checked where a foreign page could call through the browser (DNS
    rebinding): from this machine and on the NAS. Another PC has shown its key already."""

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Another PC may call this one by any name or address."""
        app = scope.get("app")
        if app is not None and app.state.token and not home_net.is_this_machine(_peer(scope)):
            await self.app(scope, receive, send)
            return
        await super().__call__(scope, receive, send)
