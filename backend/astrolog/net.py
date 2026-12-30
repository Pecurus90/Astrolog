"""The network towards outside services. A silent service returns `None` and tells the log: for
the caller it means "unknown", never an error in the user's face."""

import base64
import json
import logging
import shutil
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping
from enum import StrEnum
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

# The network call each caller receives, so tests pass a fake and never leave the machine.
type Fetch = Callable[[str], Any]

# The services' policy demands that the caller name itself, and blocks it otherwise.
USER_AGENT = "AstroLog/0.1 (https://github.com/Pecurus90/Astrolog)"
TIMEOUT_S = 15  # [P ADR 0038] rounds nobody watches
# A call someone watches: Nielsen, *Response Times: The 3 Important Limits*, 1993.
WATCHED_TIMEOUT_S = 10  # [C Nielsen 1993: 10 s attention limit]


class Failure(StrEnum):
    """How a network call failed: refused, rate limited, or the service unreachable."""

    REFUSED = "refused"
    LIMITED = "limited"
    UNREACHABLE = "unreachable"


# What a service answers when the request is not valid, the key first. The rest (a 500, a 503)
# is the service down, and says nothing about the key.
_REFUSALS = frozenset({400, 401, 403})  # [C RFC 9110 15.5.1-15.5.4]
# Of those, the ones that speak of the key alone.
_KEY_REFUSED = frozenset({401, 403})  # [C RFC 9110 15.5.2, 15.5.4]
# Too many requests or credits run out: the key holds, a later try may pass.
_LIMIT = 429  # [C RFC 6585 4]

# Log line of each failure kind.
_SAID = {
    Failure.REFUSED: "rete: il servizio rifiuta",
    Failure.LIMITED: "rete: il servizio chiede di aspettare",
    Failure.UNREACHABLE: "rete: servizio non raggiungibile",
}


def service_of(url: str) -> str:
    """The query may carry the user's personal key, and the log is the file attached to a report."""
    return url.split("?", 1)[0]


def fetch(
    url: str,
    form: Mapping[str, str] | None = None,
    *,
    timeout_s: float = TIMEOUT_S,
    auth: tuple[str, str] | None = None,
    payload: object = None,
) -> Any:
    """GET, or POST of a `form`, with the app's User-Agent: the body as JSON, or as text when not.
    `auth`: user and password, never in the address. `payload`: a GET that carries JSON."""
    data = None if form is None else urllib.parse.urlencode(form).encode()
    # S310: https only, and the URLs are the callers' constants.
    req = urllib.request.Request(url, data, headers={"User-Agent": USER_AGENT})  # noqa: S310
    if payload is not None:
        req.data, req.method = json.dumps(payload).encode(), "GET"
        req.add_header("Content-Type", "application/json")
    if auth is not None:  # [C RFC 7617: Basic]; unredirected: another host never gets it
        said = base64.b64encode(":".join(auth).encode()).decode()
        req.add_unredirected_header("Authorization", f"Basic {said}")
    with urllib.request.urlopen(req, timeout=timeout_s) as r:  # noqa: S310 - same as above
        body = r.read().decode("utf-8", "replace")
    try:
        return json.loads(body)
    except ValueError:
        return body  # some services answer a bare number, not JSON


def download(url: str, dest: Path, *, timeout_s: float = TIMEOUT_S) -> Path:
    """To a file, in chunks: the MPC's 95 MB of orbits never pass through memory. The timeout is
    per socket read, not for the whole file."""
    # S310: https only, and the URLs are the callers' constants.
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})  # noqa: S310
    with urllib.request.urlopen(req, timeout=timeout_s) as r, dest.open("wb") as out:  # noqa: S310
        shutil.copyfileobj(r, out)
    return dest


def ask_why(fetch_: Fetch, url: str) -> tuple[Any, Failure | None]:
    """A service's answer, or how it failed."""
    return ask_told(fetch_, url)[:2]


def ask_told(fetch_: Fetch, url: str, named: str | None = None) -> tuple[Any, Failure | None, bool]:
    """The same, and whether the key itself was refused: a 400 may be our question's fault. Of a
    refusal only the code is logged: the service's text may repeat the request, key inside."""
    # `named`: how the log calls the service, when its address says where the user lives
    service = service_of(url) if named is None else named
    try:
        return fetch_(url), None, False
    except urllib.error.HTTPError as err:
        failure = Failure.UNREACHABLE
        if err.code in _REFUSALS:
            failure = Failure.REFUSED
        elif err.code == _LIMIT:
            failure = Failure.LIMITED
        log.info(_SAID[failure], extra={"service": service, "code": err.code})
        return None, failure, err.code in _KEY_REFUSED
    except Exception as err:  # noqa: BLE001 - any network failure is "unknown"
        # The socket's reason (an unresolved name, an invalid certificate) is the diagnosis
        # needed, and does not carry the request.
        cause = err.reason if isinstance(err, urllib.error.URLError) else err
        log.info(
            "rete: servizio non raggiungibile",
            extra={
                "service": service,
                "error": type(err).__name__,
                "reason": f"{type(cause).__name__}: {cause}"
                if isinstance(err, urllib.error.URLError)
                else type(cause).__name__,
            },
        )
        return None, Failure.UNREACHABLE, False


def ask(fetch_: Fetch, url: str, named: str | None = None) -> Any:
    """A service's answer; None when it fails, the reason only in the log; `named` as above."""
    return ask_told(fetch_, url, named)[0]
