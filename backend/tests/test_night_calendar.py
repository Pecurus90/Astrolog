"""Il calendario delle notti chiamato diretto: le rotte girano in un altro filo, e mutmut non le
lega alla funzione (Nightly 48778550796, Issue #148)."""

import datetime as dt

import pytest

from astrolog.db.connect import connect
from astrolog.spine import night_calendar
from astrolog.weather import history
from group_bench import ROMA, corri, luogo, posa, prepara

STASERA = dt.date(2026, 12, 12)


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    prepara(c)
    luogo(c, ROMA)
    yield c
    c.close()


def test_without_nights_the_newest_month_is_tonight_s(conn):
    assert night_calendar.newest_month(conn, STASERA) == dt.date(2026, 12, 1)


def test_a_month_ends_on_its_last_night_and_the_first_of_the_next_is_not_in_it(conn):
    posa(conn, quando="2024-04-30T22:00:00Z", esposizione=60.0, hash_="a")
    posa(conn, quando="2024-05-01T22:00:00Z", esposizione=60.0, hash_="b")
    corri(conn)
    aprile = night_calendar.month(conn, dt.date(2024, 4, 1), history.KIND, STASERA)
    notte = aprile["days"][0]["nights"][0]["id"]
    assert aprile == {
        "month": "2024-04",
        "days": [{"day": 30, "verdict": None, "nights": [
            {"id": notte, "site": ROMA[0], "verdict": None},
        ]}],
        "nights": 1,
        "good": 0,
        "integration_s": 60.0,
        "untimed": 0,
        "first_month": "2024-04",
        "last_month": "2026-12",
        "tonight": "2026-12-12",
    }  # fmt: skip
    assert night_calendar.newest_month(conn, STASERA) == dt.date(2024, 5, 1)


def test_february_has_its_month_too(conn):
    febbraio = night_calendar.month(conn, dt.date(2026, 2, 1), history.KIND, STASERA)
    assert (febbraio["month"], febbraio["nights"]) == ("2026-02", 0)
