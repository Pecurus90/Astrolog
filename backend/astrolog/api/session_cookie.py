"""The cookie of a device that entered with the password (ADR 0058), and whether a call comes from
AstroLog's own page: a cookie goes with a foreign page's calls too."""

from fastapi import Request, Response
from starlette.datastructures import Headers

from ..login.account import Account
from ..login.sessions import STAYS_S

# Only https sets it, for this host alone. [C RFC 6265bis 4.1.3.2: the `__Host-` prefix]
_SECURE = "__Host-"
# Methods that change nothing. [C RFC 9110 9.2.1]
_SAFE = frozenset({"GET", "HEAD", "OPTIONS"})
# What a browser says of a call from the page's own origin, or typed by the user.
_OURS = ("same-origin", "none")  # [C W3C Fetch Metadata 2.2, Sec-Fetch-Site]
# Where a call says it comes from, and what it asks for.
_SITE, _ORIGIN, _HOSTS = "sec-fetch-site", "origin", ("host", "x-forwarded-host")


def _name(account: Account) -> str:
    """Cookies do not tell ports apart: two AstroLogs on one NAS need two names."""
    return f"astrolog-{account.id}"


def key_of(request: Request, account: Account) -> tuple[str, bool]:
    """The key the browser sent, '' for none, and whether it was set on https."""
    name = _name(account)
    secure = request.cookies.get(_SECURE + name)
    return (secure, True) if secure else (request.cookies.get(name) or "", False)


def give(response: Response, account: Account, key: str, *, stays: bool, https: bool) -> None:
    """Never readable by a script, never sent from another site's page [C OWASP Session
    Management]. Without `stays` it goes with the browser."""
    response.set_cookie(
        (_SECURE if https else "") + _name(account),
        key,
        max_age=STAYS_S if stays else None,
        secure=https,
        httponly=True,
        samesite="strict",
    )


def take_back(response: Response, account: Account) -> None:
    """The browser forgets it, however it was set."""
    for https in (True, False):
        name = (_SECURE if https else "") + _name(account)
        response.delete_cookie(name, secure=https, httponly=True, samesite="strict")


def is_https(headers: Headers) -> bool:
    """Whether the page was opened on https: `Origin` says it, whatever the proxy does."""
    return (headers.get(_ORIGIN) or "").startswith("https://")


def is_foreign(method: str, headers: Headers) -> bool:
    """Whether a call that writes may come from another site's page [C OWASP CSRF Prevention:
    Fetch Metadata, then `Origin`; neither, refused]."""
    if method in _SAFE:
        return False
    site = headers.get(_SITE)
    if site is not None:
        return site not in _OURS
    origin = (headers.get(_ORIGIN) or "").partition("://")[2].lower()
    return not origin or origin not in {h.lower() for h in map(headers.get, _HOSTS) if h}
