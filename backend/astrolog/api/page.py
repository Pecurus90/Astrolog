"""The page and its files are served without the key, or nobody could open the app; what is open
is decided in `app.py`. The built page ships inside the package: after an install no `frontend/`."""

import mimetypes
import stat
from collections.abc import Callable
from html import escape
from pathlib import Path

from anyio import to_thread
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import Headers
from starlette.responses import Response
from starlette.types import Scope

WEB_DIR = Path(__file__).resolve().parent.parent / "web"  # the built frontend, default
PAGE_PATH = "/"  # where the app's single page is served
ASSETS_PATH = "/assets"  # the files the build emits next to the page, with their hashed names
# Hash in the name: new content, new name, so kept for good (RFC 9111 max-age, RFC 8246 immutable).
ASSETS_CACHE = "public, max-age=31536000, immutable"
# Copies written by the build (vite.config.ts), best first: brotli is smaller than gzip.
PRECOMPRESSED = (("br", ".br"), ("gzip", ".gz"))
# Fonts already compressed inside (W3C WOFF2 5.2): never gzipped again. Types per RFC 8081.
FONT_TYPES = {".woff2": "font/woff2", ".woff": "font/woff"}
# Windows mimetypes reads the registry, each machine its own: .js as text/plain blocks the module.
# JS per RFC 9239, CSS per RFC 2318.
ASSET_TYPES = {".js": "text/javascript", ".css": "text/css", **FONT_TYPES}
SKY_PATH = "/cielo.html"  # Aladin Lite's own page, in a frame of the Planner (ADR 0057)
# Files a browser asks at the root, without the key: the service worker, whose place is its reach
# (W3C Service Workers, scope), the manifest (W3C Web App Manifest) and the icons it names.
ROOT_FILES = {
    SKY_PATH: "text/html",
    "/sw.js": "text/javascript",
    "/manifest.webmanifest": "application/manifest+json",
    "/icona-180.png": "image/png",
    "/icona-192.png": "image/png",
    "/icona-512.png": "image/png",
    "/icona-piena.png": "image/png",
}
# Meta tag that hands the API token to the page, the key filled in.
TOKEN_META = '<meta name="astrolog-token" content="{key}">'  # noqa: S105 - template, not a key
# Tells the page it is on a phone, that pairs and sees the tower alone (ADR 0056).
PHONE_META = '<meta name="astrolog-phone" content="1">'
# Tells the page what to ask before the app: `access.Door` (ADR 0058).
DOOR_META = '<meta name="astrolog-door" content="{door}">'
CLOSED = "closed"  # the door of a page with no password to ask for: a 403
API_PATH = "/api/"  # URL prefix of the API: paths under it never get the page.
# The page carries the key: only the backend's own files load and run, nothing inline (MDN, CSP).
# blob: for the previews, read with the key and shown from memory: an <img> sends no header.
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:;"
    " font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none';"
    " form-action 'self'; frame-ancestors 'none'"
)
# Aladin Lite brings its WebAssembly and pictures as data: and writes its own styles: allowed in
# its page alone, that carries no key and only ours may frame (W3C CSP 3, wasm-unsafe-eval).
SKY_CSP = (
    "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline';"
    " worker-src blob:; img-src 'self' blob: data:; connect-src 'self' data:; base-uri 'none';"
    " form-action 'none'; frame-ancestors 'self'"
)

# The page carries the key: kept out of the browser's disk cache.
_PAGE_HEADERS = {"Cache-Control": "no-store", "Content-Security-Policy": CSP}


def is_page(path: str) -> bool:
    """A rule, not a list: the addresses belong to the frontend router, and a copy here would
    answer 404 to the next page. Not the API and not a file, so no extra file becomes readable."""
    # `/api` without the slash too, or it would get the app page with a 200.
    if path == API_PATH.rstrip("/") or path.startswith(API_PATH):
        return False
    return "." not in path.rpartition("/")[2]


def with_key(html: str, token: str) -> str:
    """Injected per request, never written into the built file: the key is born with each start,
    and a file on disk would be a secret in a distributed package."""
    return _with_meta(html, TOKEN_META.format(key=escape(token, quote=True)))


def _with_meta(html: str, meta: str) -> str:
    """The page with one more tag at the head's start."""
    return html.replace("<head>", "<head>" + meta, 1) if "<head>" in html else meta + html


def mount(app: FastAPI) -> None:
    """Assets are mounted only if the folder exists: a missing one would crash the start."""

    @app.get(PAGE_PATH, include_in_schema=False, response_class=HTMLResponse)
    def page(request: Request) -> HTMLResponse:
        """Outside the OpenAPI: the frontend types are generated from it, and an HTML page there
        would be a type describing nothing."""
        return _served(app, request)

    for path, mime in ROOT_FILES.items():
        app.add_api_route(path, _root_file(app, path, mime), include_in_schema=False)
    for suffix, mime in ASSET_TYPES.items():  # after the registry was read, so ours wins
        mimetypes.add_type(mime, suffix)
    assets = app.state.web_dir / ASSETS_PATH.lstrip("/")
    if assets.is_dir():
        app.mount(ASSETS_PATH, Assets(directory=assets), name="assets")


def _root_file(app: FastAPI, path: str, mime: str) -> Callable[[], FileResponse]:
    """The route of one file: no hash in its name, so the browser asks again every time."""

    def root_file() -> FileResponse:
        file = app.state.web_dir / path.lstrip("/")
        if not file.is_file():
            raise HTTPException(status_code=404, detail={"code": "page_not_built"})
        headers = {"Cache-Control": "no-cache"}
        if path == SKY_PATH:
            headers["Content-Security-Policy"] = SKY_CSP
        return FileResponse(file, media_type=mime, headers=headers)

    return root_file


def accepted(accept_encoding: str) -> list[str]:
    """Codings the browser takes, q=0 excluded (RFC 9110 12.5.3)."""
    taken = []
    for part in accept_encoding.split(","):
        name, _, params = part.partition(";")
        q = params.strip().lower().removeprefix("q=").strip()
        try:
            refused = bool(q) and float(q) == 0
        except ValueError:
            refused = False
        if name.strip() and not refused:
            taken.append(name.strip().lower())
    return taken


class Assets(StaticFiles):
    """Serves the build's .br or .gz copy as it is: compressed once, not at every request.
    Content-Encoding set, so GZipMiddleware lets it pass."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        """The asset, precompressed when the client takes it, always with the long cache header."""
        # the original goes through StaticFiles first: method, bad path, 404
        plain = await super().get_response(path, scope)
        compressed = (
            await self._compressed(path, scope, plain.headers["content-type"])
            if plain.status_code == 200
            else None
        )
        response = compressed or plain
        response.headers["Cache-Control"] = ASSETS_CACHE
        return response

    async def _compressed(self, path: str, scope: Scope, content_type: str) -> Response | None:
        """The first .br or .gz copy the client accepts and the build has; None when none fits."""
        taken = accepted(Headers(scope=scope).get("accept-encoding", ""))
        for coding, suffix in PRECOMPRESSED:
            if coding not in taken:
                continue
            full, found = await to_thread.run_sync(self.lookup_path, path + suffix)
            if found and stat.S_ISREG(found.st_mode):
                response = self.file_response(full, found, scope)  # 304 on a matching ETag
                # GZipMiddleware skips an encoded response, Vary included
                response.headers["Content-Encoding"] = coding
                response.headers["Vary"] = "Accept-Encoding"
                if response.status_code == 200:
                    response.headers["Content-Type"] = content_type  # the original's, charset too
                return response
        return None


def mount_fallback(app: FastAPI) -> None:
    """Registered last, since FastAPI matches in order: earlier it would answer HTML to the API.
    It makes reload, bookmarks and cold-opened addresses work."""

    @app.get("/{page_path:path}", include_in_schema=False, response_class=HTMLResponse)
    def router_page(page_path: str, request: Request) -> HTMLResponse:
        if not is_page("/" + page_path):
            raise HTTPException(status_code=404, detail={"code": "not_found"})
        return _served(app, request)


def _served(app: FastAPI, request: Request) -> HTMLResponse:
    """One home for both routes, so they cannot disagree on the key or on the unbuilt page. A phone
    gets a page that says so, never the start-up key."""
    index = app.state.web_dir / "index.html"
    if not index.is_file():
        raise HTTPException(status_code=404, detail={"code": "page_not_built"})
    html = index.read_bytes().decode()
    state = request.state  # what `access` knows of the caller
    if state.is_here:  # the start-up key only to this machine
        html = with_key(html, app.state.token)
    if state.pairs:
        html = _with_meta(html, PHONE_META)
    if state.door:
        html = _with_meta(html, DOOR_META.format(door=state.door))
    status = 403 if state.door == CLOSED else 200
    return HTMLResponse(html, status_code=status, headers=_PAGE_HEADERS)
