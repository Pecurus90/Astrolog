"""Who is at home (ADR 0055): this machine, the home network, Tailscale. Everyone else is the
Internet."""

import ipaddress
import socket
from collections.abc import Iterable, Mapping

# Tailscale's IPv4 addresses. [C tailscale.com/docs/concepts/tailscale-ip-addresses: 100.64.0.0/10]
TAILSCALE = ipaddress.ip_network("100.64.0.0/10")
# Tailscale's IPv6 (fd7a:115c:a1e0::/48, tailscale.com/kb/1033) is inside fc00::/7.
# [C RFC 1918 par. 3; RFC 3927 par. 2.1 link-local; RFC 4193 par. 3.1; RFC 4291 par. 2.4]
HOME = (
    TAILSCALE,
    *map(
        ipaddress.ip_network,
        (
            "10.0.0.0/8",
            "172.16.0.0/12",
            "192.168.0.0/16",
            "169.254.0.0/16",
            "fc00::/7",
            "fe80::/10",
        ),
    ),
)
# Names every machine of a tailnet answers to. [C tailscale.com/kb/1081/magicdns: ".ts.net"]
TAILSCALE_NAMES = "*.ts.net"
# An address to route towards, never sent anything. [C RFC 5737 par. 3: TEST-NET-1, documentation]
_FAR = ("192.0.2.1", 9)

# What a proxy on this machine adds for whom it calls. [C MDN X-Forwarded-For, -Proto, -Host;
# RFC 7239 Forwarded; tailscale.com/kb/1312/serve, Tailscale-User-Login]
_PROXIED = ("x-forwarded-for", "x-forwarded-proto", "x-forwarded-host", "forwarded",
            "tailscale-user-login")  # fmt: skip

_Address = ipaddress.IPv4Address | ipaddress.IPv6Address


def _address(text: str | None) -> _Address | None:
    """The address, an IPv4 written inside an IPv6 as the IPv4 it is; None when it is none."""
    try:
        a = ipaddress.ip_address(str(text))
    except ValueError:
        return None
    return getattr(a, "ipv4_mapped", None) or a


def is_this_machine(peer: str | None) -> bool:
    """Whether a caller's address is the loopback."""
    a = _address(peer)
    return a is not None and a.is_loopback


def is_home(peer: str | None) -> bool:
    """Whether a caller's address is on the home network or on Tailscale."""
    a = _address(peer)
    return a is not None and any(a in net for net in HOME)


def is_proxied(headers: Mapping[str, str], local_names: Iterable[str]) -> bool:
    """The request came through a proxy on this machine, https in front: it says so, or it was
    called by a name that is not this machine's own. What it asks for is not asked from here."""
    names = tuple(local_names)
    host, origin = headers.get("host"), headers.get("origin")
    ours = host is not None and host.partition(":")[0].lower() in names
    # a proxy that hides both: the page that writes still says at which name it was opened
    ours = ours and (origin is None or _name_in(origin) in names)
    return any(h in headers for h in _PROXIED) or not ours


def _name_in(origin: str) -> str:
    """The host's name in an `Origin` header, without scheme and port."""
    return origin.partition("://")[2].partition(":")[0].lower()


def asker(peer: str | None, forwarded: Iterable[str]) -> str:
    """Whom a call is counted for: the address the nearest proxy at home says it calls for, the
    last it added, or the peer's; an IPv6 by its /64, one house's [C RFC 6177 par. 2]."""
    chain = [a.strip() for v in forwarded for a in v.split(",") if a.strip()]
    asking = _address(chain[-1]) if chain and is_home(peer) else None
    asking = asking or _address(peer)
    if isinstance(asking, ipaddress.IPv6Address):
        return str(ipaddress.IPv6Interface((asking, 64)).network)
    return str(asking)


def addresses() -> list[tuple[str, bool]]:
    """This machine's IPv4 addresses to write in the plugin, and whether each is Tailscale's: the
    one it goes out with first (a VPN may be it: the others stay), then Tailscale's."""
    found = dict.fromkeys(x for x in (_way_out(), *_named()) if x and is_home(x))  # each once
    marked = [(x, ipaddress.ip_address(x) in TAILSCALE) for x in found]
    return sorted(marked, key=lambda m: m[1])


def _way_out() -> str | None:
    """The address the system goes out with: a UDP connect picks the route, nothing is sent."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(_FAR)
            return s.getsockname()[0]
        except OSError:
            return None


def _named() -> list[str]:
    """The IPv4 addresses the machine's own name answers with."""
    try:
        infos = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
    except OSError:
        return []
    return [str(i[4][0]) for i in infos]
