"""The satellites' orbits from CelesTrak (eventi.md): when they are asked for, what stays."""

import datetime as dt
import urllib.error
from email.message import Message

import pytest

from astrolog.db.connect import connect
from astrolog.ephemeris.satellites import Satellite
from astrolog.orbits import satellites

NOW = dt.datetime(2026, 12, 29, 18, tzinfo=dt.UTC)
HEADER = (
    "OBJECT_NAME,OBJECT_ID,EPOCH,MEAN_MOTION,ECCENTRICITY,INCLINATION,RA_OF_ASC_NODE,"
    "ARG_OF_PERICENTER,MEAN_ANOMALY,EPHEMERIS_TYPE,CLASSIFICATION_TYPE,NORAD_CAT_ID,"
    "ELEMENT_SET_NO,REV_AT_EPOCH,BSTAR,MEAN_MOTION_DOT,MEAN_MOTION_DDOT\r\n"
)
# As CelesTrak answered on 29/12/2026.
ISS = (
    HEADER + "ISS (ZARYA),1998-067A,2026-12-29T10:36:28.315296,15.50043346,.0006433,51.6327,"
    "53.6515,180.3438,179.7547,0,U,25544,999,60202,.10797E-3,.5721E-4,0\r\n"
)


def _refused(url: str):
    """As when they put us aside."""
    raise urllib.error.HTTPError(url, 403, "Forbidden", Message(), None)


class Service:
    """CelesTrak: what it answers, and every address asked."""

    def __init__(self) -> None:
        self.asked: list[str] = []
        self.answer = lambda url: ISS

    def __call__(self, url: str) -> str:
        self.asked.append(url)
        return self.answer(url)


@pytest.fixture
def service(monkeypatch):
    found = Service()
    monkeypatch.setattr(satellites, "_fetch", found)
    return found


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    yield c
    c.close()


def _hours(n: float) -> dt.datetime:
    """So many hours after the first round."""
    return NOW + dt.timedelta(hours=n)


def test_each_satellite_is_asked_once_in_the_form_they_want(conn, service):
    assert satellites.last_round(conn) == (None, False)
    assert satellites.step(conn, NOW) is True
    base = "https://celestrak.org/NORAD/elements/gp.php?CATNR={}&FORMAT=csv"
    assert service.asked == [base.format(n) for n in ("25544", "48274", "20580")]
    kept = satellites.kept(conn)
    assert set(kept) == set(Satellite)
    assert kept[Satellite.ISS].epoch == "2026-12-29T10:36:28Z"
    assert kept[Satellite.ISS].omm["MEAN_MOTION"] == "15.50043346"
    assert satellites.last_round(conn) == ("ok", True)


def test_not_again_before_six_hours(conn, service):
    satellites.step(conn, NOW)
    assert satellites.step(conn, _hours(5.9)) is False
    assert len(service.asked) == 3
    assert satellites.step(conn, _hours(6)) is True
    assert len(service.asked) == 6


def test_a_person_may_ask_again_after_two_hours_not_before(conn, service):
    satellites.step(conn, NOW)
    assert satellites.step(conn, _hours(1.9), forced=True) is False
    assert len(service.asked) == 3
    assert satellites.step(conn, _hours(2), forced=True) is True


def test_who_is_refused_stops_asking_and_keeps_what_there_was(conn, service):
    """They ask it: the other two are not asked, and the round comes back in two hours."""
    satellites.step(conn, NOW)
    service.answer = _refused
    assert satellites.step(conn, _hours(6)) is False
    assert len(service.asked) == 4
    assert satellites.last_round(conn) == ("refused", True)
    assert len(satellites.kept(conn)) == 3
    assert satellites.step(conn, _hours(7.9)) is False
    assert len(service.asked) == 4
    service.answer = lambda url: ISS
    assert satellites.step(conn, _hours(8)) is True
    assert satellites.last_round(conn) == ("ok", True)


def test_a_first_round_that_fails_leaves_no_orbit(conn, service):
    service.answer = _refused
    assert satellites.step(conn, NOW) is False
    assert satellites.kept(conn) == {}
    assert satellites.last_round(conn) == ("refused", False)


@pytest.mark.parametrize("answer", ["No GP data found", HEADER, ISS + ISS.splitlines()[1],
                                    ISS.replace("51.6327", "alto"), ISS[:-40]])  # fmt: skip
def test_an_answer_that_is_no_orbit_is_said_and_the_others_still_asked(conn, service, answer):
    service.answer = lambda url: answer if "48274" in url else ISS
    assert satellites.step(conn, NOW) is True
    assert set(satellites.kept(conn)) == {Satellite.ISS, Satellite.HUBBLE}
    # one missing does not deny the passages of the others
    assert satellites.last_round(conn) == ("bad_answer", True)
    # the one that failed brings the round back sooner
    assert satellites.step(conn, _hours(2)) is True
