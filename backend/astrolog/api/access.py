"""Who enters (ADR 0002, 0055). On the desktop this machine enters with the start-up key; another
PC only on the plugin's routes, from home, with its computer's key. On the NAS there is no key."""

import secrets

from fastapi import Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.types import Receive, Scope, Send

from .. import home_net
from ..db.connect import connect
from ..spine import nina_computers
from . import page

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
    """Why a request with the key `given` does not enter, or None; a plugin's computer is left in
    `request.state.computer_id`. 401 `token_required`; 403 `outside_home`, `plugin_only`."""
    token = request.app.state.token
    path = request.scope["path"]  # what the router matches; `request.url` drops tabs, trusts Host
    plugin = (request.method, path) in PLUGIN_ROUTES
    peer = _peer(request.scope)
    if not token:
        if not (plugin and given):  # no key needed on the NAS, but a wrong one is said
            return None
    elif home_net.is_this_machine(peer):
        if _is_open(path) or secrets.compare_digest(given.encode(), token.encode()):
            return None
    elif not home_net.is_home(peer):
        return _refused(403, "outside_home")
    elif not plugin:  # not even the page: it carries the start-up key
        return _refused(403, "plugin_only")
    if given:
        computer = await run_in_threadpool(_computer, request, given)
        if computer is not None and not plugin:  # a 401 would stop the plugin's whole queue
            return _refused(403, "plugin_only")
        request.state.computer_id = computer
        if computer is not None:
            return None
    return _refused(401, "token_required")


def _computer(request: Request, key: str) -> int | None:
    """The living computer of a key, on a connection of its own: the route has not opened one."""
    conn = connect(request.app.state.db_path)
    conn.execute("PRAGMA busy_timeout = 200")  # a scan writing: the date of the call is let go
    try:
        return nina_computers.of_key(conn, key)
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
