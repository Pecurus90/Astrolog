"""Who receives the notifications: the key AstroLog signs them with, and the browsers that said
yes, each with the address its maker's push service gave it."""

import base64
import re
import sqlite3
from dataclasses import dataclass

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from ..clock import now_iso

# Bytes of a P-256 private key.
_KEY_BYTES = 32  # [C RFC 8292 3.2: VAPID signs with ES256, on P-256]
# The only services an address may belong to: AstroLog calls no other host for a browser.
_SERVICES = (  # [C Google FCM, Mozilla autopush, Apple and Microsoft: the hosts they document]
    "fcm.googleapis.com", "jmt17.google.com", "push.services.mozilla.com", "push.apple.com",
    "notify.windows.com",
)  # fmt: skip
# An address whose host reads the same to every parser: no user, port or backslash before the path.
_ADDRESS = re.compile(r"https://([a-z0-9.-]+)/[!-~]*")
# How many characters of an address tell a browser which row is its own.
_SHOWN = 16  # [D notifiche.md par. 3: enough to be its own, too few to be called]
# What a user agent says, first match wins: Edge and Opera also say Chrome, Chrome says Safari.
_BROWSERS = (
    ("Edge", re.compile(r"\bEdgA?/|\bEdgiOS/")),
    ("Opera", re.compile(r"\bOPR/")),
    ("Samsung Internet", re.compile(r"\bSamsungBrowser/")),
    ("Firefox", re.compile(r"\bFirefox/|\bFxiOS/")),
    ("Chrome", re.compile(r"\bChrome/|\bCriOS/")),
    ("Safari", re.compile(r"\bSafari/|\biPhone\b|\biPad\b")),
)
# The same for the system: Android also says Linux, an iPhone says "like Mac OS X".
_SYSTEMS = (
    ("iPhone", re.compile(r"\biPhone\b")),
    ("iPad", re.compile(r"\biPad\b")),
    ("Android", re.compile(r"\bAndroid\b")),
    ("Windows", re.compile(r"\bWindows\b")),
    ("Mac", re.compile(r"\bMacintosh\b")),
    ("Linux", re.compile(r"\bLinux\b")),
)
# Every device in order of arrival.
_ALL = (
    "SELECT id, endpoint, p256dh, auth, browser, system, added_at, phone_id"
    " FROM push_devices ORDER BY id"
)
# A browser said yes: again, its keys may be new.
_ADD = """
INSERT INTO push_devices (endpoint, p256dh, auth, browser, system, phone_id, session_id, added_at)
VALUES (?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT (endpoint) DO UPDATE SET p256dh = excluded.p256dh, auth = excluded.auth,
  browser = excluded.browser, system = excluded.system, phone_id = excluded.phone_id,
  session_id = excluded.session_id
"""


class UnknownServiceError(ValueError):
    """The address belongs to no push service AstroLog knows."""


@dataclass(frozen=True, slots=True)
class Device:
    """A browser that receives the notifications."""

    id: int
    endpoint: str  # whoever has it and the key can write to it: it never leaves the API whole
    p256dh: str
    auth: str
    browser: str | None
    system: str | None
    added_at: str
    phone_id: int | None = None  # a paired phone; None: a browser of the computer's, or of the NAS

    @property
    def endpoint_end(self) -> str:
        """How the browser finds itself in the list."""
        return self.endpoint[-_SHOWN:]


def _text(raw: bytes) -> str:
    """Base64url without padding, as every push header wants it (RFC 7515, appendix C)."""
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def ensure_key(conn: sqlite3.Connection) -> None:
    """The key pair, made once: another key and every browser would have to say yes again."""
    if conn.execute("SELECT 1 FROM push_key").fetchone():
        return
    pair = ec.generate_private_key(ec.SECP256R1())
    private = pair.private_numbers().private_value.to_bytes(_KEY_BYTES, "big")
    public = pair.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
    conn.execute(
        "INSERT INTO push_key (id, private_key, public_key) VALUES (1, ?, ?)",
        (_text(private), _text(public)),
    )


def public_key(conn: sqlite3.Connection) -> str:
    """What a browser asks its service with."""
    return conn.execute("SELECT public_key FROM push_key").fetchone()[0]


def private_key(conn: sqlite3.Connection) -> str:
    """What signs: never out of here but to the sender."""
    return conn.execute("SELECT private_key FROM push_key").fetchone()[0]


def every(conn: sqlite3.Connection) -> list[Device]:
    """Every device, in order of arrival."""
    return [Device(**dict(r)) for r in conn.execute(_ALL)]


def add(  # noqa: PLR0913
    conn: sqlite3.Connection,
    endpoint: str,
    p256dh: str,
    auth: str,
    agent: str,
    phone_id: int | None = None,
    session_id: int | None = None,
) -> None:
    """A browser that said yes; the same address again is the same device. `phone_id`, `session_id`:
    the paired phone or the device that entered it goes with."""
    if not known_service(endpoint):
        raise UnknownServiceError(endpoint)
    conn.execute(_ADD, (endpoint, p256dh, auth, *named(agent), phone_id, session_id, now_iso()))


def remove(conn: sqlite3.Connection, device_id: int) -> bool:
    """No more notifications there; False: no such device."""
    return conn.execute("DELETE FROM push_devices WHERE id = ?", (device_id,)).rowcount > 0


def remove_loose(conn: sqlite3.Connection) -> None:
    """The browsers that said yes when nobody had to enter: they say it again once in."""
    conn.execute("DELETE FROM push_devices WHERE session_id IS NULL AND phone_id IS NULL")


def named(agent: str) -> tuple[str | None, str | None]:
    """The browser and the system a user agent says; None: not recognised."""
    return _named(_BROWSERS, agent), _named(_SYSTEMS, agent)


def known_service(endpoint: str) -> bool:
    """An https address of a known push service: the caller of the route chooses it."""
    read = _ADDRESS.fullmatch(endpoint)
    return read is not None and any(("." + read[1]).endswith("." + s) for s in _SERVICES)


def _named(names: tuple[tuple[str, re.Pattern[str]], ...], agent: str) -> str | None:
    """The first name the user agent matches; None: none."""
    return next((name for name, said in names if said.search(agent)), None)
