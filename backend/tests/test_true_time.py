"""The true time (eventi.md): one SNTP question, the offset of RFC 5905. The network is
never touched: the socket is a fake that answers as a server would."""

import socket
import struct

import pytest
from fastapi.testclient import TestClient

from astrolog import true_time
from astrolog.api.app import TOKEN_HEADER, create_app
from astrolog.true_time import SERVERS, TrueTime

NOW = 1_798_600_000.25
KEY = "a-key"


class Server:
    """A time server `ahead` seconds from this clock, half of `trip_s` away each way."""

    def __init__(self, ahead=1.4, trip_s=0.1, **odd):
        self.ahead, self.trip_s, self.odd = ahead, trip_s, odd
        self.silent: set[str] = set()
        self.asked: list[tuple[str, int]] = []
        self.clock = NOW

    def now(self):
        return self.clock

    def __call__(self, *how):
        assert how == (socket.AF_INET, socket.SOCK_DGRAM)
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None

    def settimeout(self, seconds):
        assert 0 < seconds < 10  # someone is watching

    def sendto(self, question, where):
        self.asked.append(where)
        assert len(question) == 48
        assert question[0] == 0x23
        self.question = question

    def recvfrom(self, room):
        assert room == 512
        if self.asked[-1][0] in self.silent:
            raise TimeoutError
        here = self.clock + self.trip_s / 2 + self.ahead
        head = bytes([self.odd.get("first", 0x24), self.odd.get("stratum", 1)]) + bytes(22)
        mine = self.odd.get("mine", self.question[40:48])
        self.clock += self.trip_s
        stamps = true_time._stamp(here) * 2
        return (head + mine + stamps)[: self.odd.get("length", 48)], self.asked[-1]


@pytest.fixture
def serve(monkeypatch):
    def go(**how):
        server = Server(**how)
        monkeypatch.setattr(true_time, "_socket", server)
        monkeypatch.setattr(true_time, "_clock", server.now)
        return server

    return go


@pytest.mark.parametrize("ahead", [1.4, -0.35, 0.0])
def test_the_offset_is_what_the_clock_lacks_without_the_trip(serve, ahead):
    server = serve(ahead=ahead, trip_s=0.4)
    reading = TrueTime().read()
    assert reading is not None
    assert reading.offset_s == pytest.approx(ahead, abs=1e-5)
    assert reading.server == SERVERS[0]
    assert server.asked == [(SERVERS[0], 123)]


def test_a_second_question_within_a_minute_asks_nobody(serve, monkeypatch):
    server = serve()
    passed = [1000.0]
    monkeypatch.setattr(true_time.time, "monotonic", lambda: passed[0])
    clock = TrueTime()
    clock.read()
    passed[0] += 59
    server.clock += 59.05  # the two clocks tick apart by some hundredths
    clock.read()
    assert len(server.asked) == 1
    passed[0] += 1
    server.clock += 1
    clock.read()
    assert len(server.asked) == 2


@pytest.mark.parametrize("ahead", [3.0, -3.0])
def test_a_clock_set_since_is_asked_again(serve, monkeypatch, ahead):
    """Slow by three seconds, synchronized, checked at once: it is right."""
    server = serve(ahead=ahead)
    monkeypatch.setattr(true_time.time, "monotonic", lambda: 1000.0)
    clock = TrueTime()
    clock.read()
    server.clock += ahead
    server.ahead = 0.0
    reading = clock.read()
    assert reading is not None
    assert reading.offset_s == pytest.approx(0, abs=1e-5)


def test_when_the_first_is_silent_the_second_is_asked(serve):
    server = serve()
    server.silent = {SERVERS[0]}
    reading = TrueTime().read()
    assert reading is not None
    assert reading.server == SERVERS[1]
    server.silent = set(SERVERS)
    assert TrueTime().read() is None


@pytest.mark.parametrize(
    "odd",
    [
        {"first": 0xE4},  # a clock not set
        {"first": 0x23},  # not a server
        {"stratum": 0},  # a refusal
        {"stratum": 16},
        {"mine": bytes(8)},  # the answer to somebody else
        {"length": 47},
    ],
)
def test_an_answer_that_is_no_true_time_is_not_believed(serve, odd):
    serve(**odd)
    assert TrueTime().read() is None


@pytest.mark.parametrize("odd", [{"stratum": 15}, {"first": 0x64}])
def test_the_last_good_server_and_a_leap_second_are_believed(serve, odd):
    serve(**odd)
    assert TrueTime().read() is not None


def test_after_2036_the_seconds_start_again(serve):
    """7 February 2036, 06:28:16 UTC: NTP's count goes back to zero."""
    server = serve(ahead=5.0)
    server.clock = 2_085_978_494.0
    reading = TrueTime().read()
    assert reading is not None
    assert reading.offset_s == pytest.approx(5, abs=1e-5)


def test_a_stamp_counts_from_1900():
    assert struct.unpack("!II", true_time._stamp(0.5)) == (2_208_988_800, 1 << 31)


def test_the_page_has_the_two_instants_in_true_time(serve, db_path):
    server = serve(ahead=2.0, trip_s=0.0)
    app = create_app(db_path, token=KEY)
    here = {"base_url": "http://localhost", "client": ("127.0.0.1", 50000)}
    with TestClient(app, headers={TOKEN_HEADER: KEY}, **here) as c:
        out = c.post("/api/v1/planner/clock").json()
        assert out["server"] == SERVERS[0]
        assert 0 <= out["replied_ms"] - out["received_ms"] < 5000
        server.silent = set(SERVERS)
        app.state.true_time = TrueTime()
        r = c.post("/api/v1/planner/clock")
        assert (r.status_code, r.json()["detail"]["code"]) == (504, "time_unreachable")
