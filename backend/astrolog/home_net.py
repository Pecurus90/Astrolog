"""Who is at home (ADR 0055): this machine, the home network, Tailscale. Everyone else is the
Internet."""

import ipaddress
import socket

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

_Address = ipaddress.IPv4Address | ipaddress.IPv6Address


def _address(text: str) -> _Address | None:
    """The address, an IPv4 written inside an IPv6 as the IPv4 it is; None when it is none."""
    try:
        a = ipaddress.ip_address(text)
    except ValueError:
        return None
    return getattr(a, "ipv4_mapped", None) or a


def is_this_machine(peer: str) -> bool:
    """Whether a caller's address is the loopback."""
    a = _address(peer)
    return a is not None and a.is_loopback


def is_home(peer: str) -> bool:
    """Whether a caller's address is on the home network or on Tailscale."""
    a = _address(peer)
    return a is not None and any(a in net for net in HOME)


def addresses() -> list[tuple[str, bool]]:
    """This machine's IPv4 addresses to write in the plugin, and whether each is Tailscale's: the
    one it goes out with first (a VPN may be it: the others stay), then Tailscale's."""
    found = [x for x in _all() if is_home(x) and ":" not in x]
    way_out = _way_out()
    tail = [x for x in found if ipaddress.ip_address(x) in TAILSCALE]
    home = sorted((x for x in found if x not in tail), key=lambda x: x != way_out)
    return [*((x, False) for x in home), *((x, True) for x in tail)]


def _way_out() -> str | None:
    """The address the system goes out with: a UDP connect picks the route, nothing is sent."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(_FAR)
            return s.getsockname()[0]
        except OSError:
            return None


def _all() -> list[str]:
    """Every IPv4 address the machine's own name answers with, the way out's included."""
    try:
        infos = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET, socket.SOCK_STREAM)
    except OSError:
        infos = []
    way_out = _way_out()
    named = [str(i[4][0]) for i in infos]
    return list(dict.fromkeys([*([way_out] if way_out else []), *named]))
