"""One notification to one browser: encrypted for it (RFC 8291), signed by AstroLog (RFC 8292),
handed to its maker's push service (RFC 8030)."""

import json
import logging
from dataclasses import dataclass
from enum import StrEnum

from .. import net
from .devices import Device

log = logging.getLogger(__name__)

# Who sends, as VAPID wants it: a service with a complaint writes there.
_CONTACT = "https://github.com"  # [C RFC 8292 2.1; Apple refuses one with a path]
# The subscription is no longer there.
_GONE = frozenset({404, 410})  # [C RFC 8030 7.3]
# Too many: a later try passes.
_LATER = 429  # [C RFC 8030 8.4]
# From here on the service's own trouble.
_SERVER = 500  # [C RFC 9110 15.6]


class Outcome(StrEnum):
    """How a sending went. `sent` is the service's word: whether the device shows it, nobody
    says."""

    SENT = "sent"
    GONE = "gone"
    REFUSED = "refused"
    UNREACHABLE = "unreachable"  # or busy: a later try may pass


@dataclass(frozen=True, slots=True)
class Message:
    """What a device shows, and the page a tap opens."""

    title: str
    body: str
    path: str
    tag: str  # a second one with the same tag takes the first one's place
    lasts_s: int  # how long the service keeps it for a device that is off
    urgent: bool = False  # wakes a phone that is saving its battery


def _fetch(device: Device, data: str, key: str, message: Message) -> int:
    """The service's status. The library comes in here: it is heavy, and most starts never send."""
    import requests
    from pywebpush import WebPushException, webpush

    with requests.Session() as session:
        session.max_redirects = 0  # the address was checked, another one was not
        try:
            answer = webpush(
                {
                    "endpoint": device.endpoint,
                    "keys": {"p256dh": device.p256dh, "auth": device.auth},
                },
                data,
                vapid_private_key=key,
                vapid_claims={"sub": _CONTACT},
                timeout=net.WATCHED_TIMEOUT_S,
                ttl=message.lasts_s,
                headers={"Urgency": "high" if message.urgent else "normal"},
                requests_session=session,
            )
        except WebPushException as e:
            if e.status_code is None:
                raise
            return e.status_code
    return answer.status_code  # pyright: ignore[reportAttributeAccessIssue] - str only for curl


def payload(message: Message) -> str:
    """What the service worker reads, letters as they are: escaped they would weigh three times."""
    said = {"title": message.title, "body": message.body, "path": message.path, "tag": message.tag}
    return json.dumps(said, ensure_ascii=False)


def send(device: Device, key: str, message: Message) -> Outcome:
    """One try. The log says the service and the status, never the device's address."""
    try:
        status = _fetch(device, payload(message), key, message)
    except Exception as e:  # noqa: BLE001 - no network, a broken key: this device alone
        log.info("notifiche: invio non riuscito", extra={"error": type(e).__name__})
        return Outcome.UNREACHABLE
    outcome = _outcome(status)
    if outcome != Outcome.SENT:
        log.info("notifiche: il servizio non l'ha presa", extra={"code": status})
    return outcome


def _outcome(status: int) -> Outcome:
    """What a service's status means."""
    if status in _GONE:
        return Outcome.GONE
    if status == _LATER or status >= _SERVER:
        return Outcome.UNREACHABLE
    return Outcome.REFUSED if status >= 400 else Outcome.SENT
