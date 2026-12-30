"""NOAA's files on the Sun (sole.md): when they are asked for, what is read of them, what stays."""

import datetime as dt
import urllib.error

import pytest

from astrolog import solar_activity
from astrolog.db.connect import connect
from astrolog.solar_activity import Source

NOW = dt.datetime(2026, 12, 30, 10, 55, tzinfo=dt.UTC)
HOST = "https://services.swpc.noaa.gov/"
# As NOAA answered on 30/12/2026, cut short.
DAYS = """:Product: Daily Solar Data            DSD.txt
:Issued: 0825 UT 30 Dec 2026
#  Date     10.7cm Number  Hemis. Regions Field  Flux   C  M  X  S  1  2  3
2026 12 25   96     24      100      0    -999      *   0  0  0  0  0  0  0
2026 12 26   92     52      180      3    -999      *   4  0  0  1  0  0  0
2026 12 27  103     61      260      1    -999      *   4  0  0  0  0  0  0
2026 12 28  105     72      230      1    -999      *   3  0  0  1  0  0  0
2026 12 29  111     86      240      1    -999      *   1  0  0  1  0  0  0
"""


def _row(region: int, **said) -> dict:
    """A region as NOAA writes it."""
    return {
        "observed_date": "2026-12-29", "region": region, "latitude": -10, "longitude": -3,
        "carrington_longitude": 191, "area": 30, "mag_class": "B", "number_spots": 6,
        "status": "f", "first_date": "2026-12-24T05:06:27",
    } | said  # fmt: skip


def _flare(max_class: object, at: str = "2026-12-30T02:17:00Z") -> dict:
    return {"max_class": max_class, "max_time": at}


ANSWERS = {
    "text/daily-solar-indices.txt": DAYS,
    "json/solar_regions.json": [_row(4597)],
    "json/goes/primary/xray-flares-7-day.json": [_flare("C3.7")],
    "json/goes/primary/xray-flares-latest.json": [{"time_tag": "2026-12-30T10:48:00Z"}],
    "products/noaa-planetary-k-index-forecast.json": [
        {"time_tag": "2026-12-30T09:00:00", "kp": 2.33, "observed": "estimated"},
        {"time_tag": "2026-12-30T12:00:00", "kp": 4.67, "observed": "predicted"},
    ],
}


class Service:
    """NOAA: what each file answers, and every address asked."""

    def __init__(self) -> None:
        self.asked: list[str] = []
        self.answers: dict[str, object] = dict(ANSWERS)

    def __call__(self, url: str) -> object:
        assert url.startswith(HOST)
        path = url.removeprefix(HOST)
        self.asked.append(path)
        if self.answers[path] is None:
            raise urllib.error.URLError("no network")
        return self.answers[path]


@pytest.fixture
def service(monkeypatch):
    found = Service()
    monkeypatch.setattr(solar_activity, "_fetch", found)
    return found


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    yield c
    c.close()


def _after(**span: float) -> dt.datetime:
    """So long after the first round."""
    return NOW + dt.timedelta(**span)


def _read(conn, source: Source):
    """What is kept of a source."""
    return solar_activity.kept(conn)[source][0]


def test_every_file_is_asked_once_and_what_it_says_is_kept(conn, service):
    assert solar_activity.last_round(conn) is None
    assert solar_activity.kept(conn) == {}
    assert solar_activity.step(conn, NOW) is True
    assert sorted(service.asked) == sorted(ANSWERS)
    assert solar_activity.last_round(conn) == "ok"
    kept = solar_activity.kept(conn)
    assert set(kept) == set(Source)
    assert {at for _, at in kept.values()} == {"2026-12-30T10:55:00.000Z"}
    assert _read(conn, Source.FLARES) == [{"class": "C3.7", "at": "2026-12-30T02:17:00.000Z"}]
    assert _read(conn, Source.WATCHING) == "2026-12-30T10:48:00.000Z"
    assert _read(conn, Source.KP) == {
        "2026-12-30T09:00:00.000Z": 2.33,
        "2026-12-30T12:00:00.000Z": 4.67,
    }


def test_the_last_four_days_with_the_latest_at_the_end(conn, service):
    solar_activity.step(conn, NOW)
    days = _read(conn, Source.DAYS)
    assert [d["day"][-2:] for d in days] == ["26", "27", "28", "29"]
    assert days[-1] == {"day": "2026-12-29", "flux": 111, "wolf": 86}


def test_a_number_not_measured_is_not_a_number(conn, service):
    line = "2026 12 29    0     -1      240      1    -999      *   1\n"
    service.answers["text/daily-solar-indices.txt"] = line
    solar_activity.step(conn, NOW)
    assert _read(conn, Source.DAYS) == [{"day": "2026-12-29", "flux": None, "wolf": None}]
    service.answers["text/daily-solar-indices.txt"] = line.replace("-1 ", " 0 ")
    solar_activity.step(conn, _after(hours=1))
    assert _read(conn, Source.DAYS)[0]["wolf"] == 0


def test_one_file_that_arrives_is_enough_to_say_so(conn, service):
    path = "text/daily-solar-indices.txt"
    service.answers[path] = None
    solar_activity.step(conn, NOW)
    # a flux of one is a measure, of zero is not
    service.answers[path] = "2026 12 29    1     86      240      1    -999      *   1\n"
    assert solar_activity.step(conn, _after(minutes=30)) is True
    assert _read(conn, Source.DAYS) == [{"day": "2026-12-29", "flux": 1, "wolf": 86}]


def test_a_region_as_the_card_wants_it(conn, service):
    solar_activity.step(conn, NOW)
    assert _read(conn, Source.REGIONS) == [
        {
            "day": "2026-12-29", "number": 4597, "spots": 6, "area": 30, "complex": False,
            "new": False, "latitude": -10.0, "longitude": 191.0,
        }
    ]  # fmt: skip


@pytest.mark.parametrize(
    ("magnetic", "is_complex"),
    [("A", False), ("B", False), ("BG", True), ("BD", True), ("G", True), (None, None), ("", None)],
)
def test_a_region_is_complex_with_gamma_or_delta(conn, service, magnetic, is_complex):
    service.answers["json/solar_regions.json"] = [_row(4597, mag_class=magnetic, area=None)]
    solar_activity.step(conn, NOW)
    (found,) = _read(conn, Source.REGIONS)
    assert (found["complex"], found["area"]) == (is_complex, 0)


def test_only_regions_with_spots_not_gone_and_of_the_last_days(conn, service):
    service.answers["json/solar_regions.json"] = [
        _row(1, observed_date="2026-12-25"),
        _row(2, observed_date="2026-12-26"),
        _row(3, observed_date="2026-12-27", number_spots=None),
        _row(4, observed_date="2026-12-28", status="d"),
        _row(5, first_date="2026-12-29T17:35:34"),
        _row(6, status=None),
    ]
    solar_activity.step(conn, NOW)
    found = _read(conn, Source.REGIONS)
    assert [(r["number"], r["new"]) for r in found] == [(2, False), (5, True), (6, False)]


def test_a_flare_still_growing_has_no_class(conn, service):
    service.answers["json/goes/primary/xray-flares-7-day.json"] = [
        _flare(None, "Unk"), _flare("Unk"), _flare("X12.5"), _flare("M1"),
    ]  # fmt: skip
    solar_activity.step(conn, NOW)
    assert [f["class"] for f in _read(conn, Source.FLARES)] == ["X12.5", "M1"]


def test_three_hours_that_the_file_skips_keep_what_was_foreseen(conn, service):
    path = "products/noaa-planetary-k-index-forecast.json"

    def said(*hours: int, kp: float) -> list[dict]:
        return [{"time_tag": f"2026-12-30T{h:02}:00:00", "kp": kp} for h in hours]

    service.answers[path] = said(6, 9, 12, 15, 18, kp=2)
    solar_activity.step(conn, NOW)
    # 12 is over and not yet measured; 6 and 18 are outside the file, not skipped by it
    service.answers[path] = said(9, 15, kp=3)
    solar_activity.step(conn, _after(hours=1))
    kept = {at[11:13]: kp for at, kp in _read(conn, Source.KP).items()}
    assert kept == {"09": 3, "12": 2, "15": 3}


def test_asked_again_after_an_hour_or_half_an_hour_if_it_failed(conn, service):
    service.answers["json/solar_regions.json"] = None
    assert solar_activity.step(conn, NOW) is True
    assert solar_activity.last_round(conn) == "unreachable"
    assert Source.REGIONS not in solar_activity.kept(conn)
    service.asked.clear()
    assert solar_activity.step(conn, _after(minutes=29)) is False
    assert service.asked == []
    assert solar_activity.step(conn, _after(minutes=30)) is False
    assert service.asked == ["json/solar_regions.json"]
    service.answers["json/solar_regions.json"] = [_row(4597)]
    assert solar_activity.step(conn, _after(minutes=60)) is True
    assert len(service.asked) == 1 + len(ANSWERS)
    assert solar_activity.last_round(conn) == "ok"


@pytest.mark.parametrize(
    ("path", "answer"),
    [
        ("text/daily-solar-indices.txt", "<html>maintenance</html>"),
        ("text/daily-solar-indices.txt", "2026 13 29  111     86      240 "),
        ("json/solar_regions.json", [{"region": 1}]),
        ("json/solar_regions.json", None.__class__),
        ("json/goes/primary/xray-flares-7-day.json", 3),
        ("json/goes/primary/xray-flares-latest.json", []),
        ("products/noaa-planetary-k-index-forecast.json", []),
        ("products/noaa-planetary-k-index-forecast.json", "<html>"),
    ],
)
def test_an_answer_that_is_not_theirs_leaves_what_there_was(conn, service, path, answer):
    solar_activity.step(conn, NOW)
    before = solar_activity.kept(conn)
    service.answers[path] = answer
    assert solar_activity.step(conn, _after(hours=1)) is True  # the others arrived
    after = solar_activity.kept(conn)
    changed = [s for s in Source if after[s][1] != before[s][1]]
    assert len(changed) == len(Source) - 1
    assert {s: v[0] for s, v in after.items()} == {s: v[0] for s, v in before.items()}
    assert solar_activity.last_round(conn) == "bad_answer"
