"""How far this computer's clock is from the true time (eventi.md): one SNTP question to a public
server, only when the user asks. A transit lasts a second: a clock a second off misses it."""

import logging
import socket
import struct
import threading
import time
from dataclasses import dataclass

log = logging.getLogger(__name__)

# In turn, the first that answers. [C developers.cloudflare.com/time-services/ntp/usage: "offers its
# version of NTP for free"; tf.nist.gov/tf-cgi/servers.cgi: public, not more than once in 4 s]
SERVERS = ("time.cloudflare.com", "time.nist.gov")
# Where a time server listens.
_PORT = 123  # [C RFC 5905 7.2]
_WAIT_S = 3.0  # [T] of each server: someone is watching
# An answer holds this long: who presses twice asks nobody.
_HOLDS_S = 60.0  # [T] a computer's clock drifts by milliseconds in a minute
# Unless the clock was set since: it moved by more than this against the one nobody sets.
_SET_S = 0.1  # [T] over the ticks of both, 16 ms each on Windows
# The header of a question and of an answer, bytes.
_LENGTH = 48  # [C RFC 5905 7.3]
# A question's first byte: no warning, version 4, mode 3, client.
_ASK = 0x23  # [C RFC 5905 7.3]
# The mode of a server's answer.
_SERVER = 4  # [C RFC 5905 7.3]
# The leap indicator of a clock not set.
_UNSET = 3  # [C RFC 5905 7.3]
# How far from an atomic clock an answer still counts: 0 is a refusal, 16 a clock not set.
_LAST_STRATUM = 15  # [C RFC 5905 7.3]
# From 1900, where NTP counts from, to 1970.
_TO_UNIX_S = 2_208_988_800  # [C RFC 5905 6]
# The count starts again after these seconds: the first time in 2036.
_WRAP_S = 1 << 32  # [C RFC 5905 6]
# The parts a second is written in.
_FRACTION = 1 << 32  # [C RFC 5905 6]

# The doors to the network and to the clock, that the tests replace.
_socket = socket.socket
_clock = time.time


@dataclass(frozen=True, slots=True)
class Reading:
    """What to add to this computer's clock to have the true time, and who said it."""

    offset_s: float
    server: str


def _stamp(at: float) -> bytes:
    """An instant as NTP writes it."""
    whole = int(at)
    return struct.pack("!II", (whole + _TO_UNIX_S) % _WRAP_S, int((at - whole) * _FRACTION))


def _instant(answer: bytes, start: int, near: float) -> float:
    """The instant at a byte of the answer, in the era nearest to this clock."""
    whole, part = struct.unpack("!II", answer[start : start + 8])
    at = whole - _TO_UNIX_S + part / _FRACTION
    return at + round((near - at) / _WRAP_S) * _WRAP_S


def _ask(server: str) -> float:
    """The offset one server says. `OSError`: no answer; `ValueError`: not a true time."""
    with _socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(_WAIT_S)
        sent = _clock()
        mine = _stamp(sent)
        s.sendto(bytes([_ASK]) + bytes(_LENGTH - 9) + mine, (server, _PORT))
        answer, _ = s.recvfrom(512)
        back = _clock()
    # the question's own stamp comes back: another's answer does not have it
    if len(answer) < _LENGTH or answer[0] & 7 != _SERVER or answer[24:32] != mine:
        raise ValueError
    if answer[0] >> 6 == _UNSET or not 1 <= answer[1] <= _LAST_STRATUM:
        raise ValueError
    received, replied = _instant(answer, 32, sent), _instant(answer, 40, sent)
    # [C RFC 5905 8: theta = 1/2 [(T2 - T1) + (T3 - T4)]]
    return ((received - sent) + (replied - back)) / 2


class TrueTime:
    """The last reading, asked again when it is a minute old. Or when the clock was set since."""

    def __init__(self) -> None:
        """Nobody is asked until the first reading."""
        self._lock = threading.Lock()
        self._last: tuple[float, float, Reading] | None = None  # when, by both clocks

    def read(self) -> Reading | None:
        """The offset of this computer's clock; None when no server answers."""
        with self._lock:
            if self._last is not None:
                steady, clock, last = self._last
                passed = time.monotonic() - steady
                if passed < _HOLDS_S and abs(_clock() - clock - passed) < _SET_S:
                    return last
            for server in SERVERS:
                try:
                    reading = Reading(_ask(server), server)
                except (OSError, ValueError) as err:
                    log.info("ora: il server non risponde",
                             extra={"service": server, "error": type(err).__name__})  # fmt: skip
                    continue
                self._last = (time.monotonic(), _clock(), reading)
                return reading
            return None
