"""Le raffiche per setup scritte (passo 40.7, ADR 0039): ogni ora dello storico meteo con la sua
raffica, la mediana della FWHM dei frame originali del setup in quell'ora, il fit di setup_rules."""

import json
import math
import sqlite3
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from astrolog.pipeline import behind, setup_gusts
from astrolog.spine import gone_frames
from conftest import insert_frame, one

CALM, C = 2.0, 4e-5
GUSTS = [float(v) for v in range(0, 60, 4)]  # 15 ore, fino a 56 km/h
NIGHT = "2024-05-17"
# le 21 UTC della notte, ora per ora: il servizio risponde in UTC, l'ora scritta e' del sito
FIRST = datetime(2024, 5, 17, 21, tzinfo=UTC)
ROME = ZoneInfo("Europe/Rome")


def _fwhm(gust: float) -> float:
    return math.sqrt(CALM**2 + C * gust**4)


def _site(conn, name="casa"):
    conn.execute(
        "INSERT INTO sites (name, latitude, longitude, timezone, created_at)"
        " VALUES (?, 45.0, 11.0, 'Europe/Rome', 'ora')",
        (name,),
    )
    return one(conn, "SELECT MAX(id) FROM sites")


def _night(conn, site_id, night=NIGHT):
    conn.execute(
        "INSERT INTO nights (site_id, night_date, created_at) VALUES (?, ?, 'ora')",
        (site_id, night),
    )
    return one(conn, "SELECT MAX(id) FROM nights")


def _weather(conn, site_id, gusts, *, night=NIGHT, kind="observed", source="archive"):
    hours = [
        {"at": (FIRST + timedelta(hours=i)).astimezone(ROME).isoformat(), "wind_gust_kmh": g}
        for i, g in enumerate(gusts)
    ]
    conn.execute(
        "INSERT INTO weather_nights (site_id, night_date, kind, source, fetched_at, hourly_json)"
        " VALUES (?, ?, ?, ?, 'ora', ?)",
        (site_id, night, kind, source, json.dumps(hours)),
    )


def _rig(conn, focal=560.0):
    conn.execute("INSERT INTO rigs (focal_mm, detected, created_at) VALUES (?, 1, 'ora')", (focal,))
    return one(conn, "SELECT MAX(id) FROM rigs")


_count = iter(range(1_000_000))


def _frame(
    conn: sqlite3.Connection,
    rig_id: int | None,
    night_id: int | None,
    mid: datetime,
    fwhm: float | None,
    *,
    copy: int | None = None,
) -> int:
    frame_id = insert_frame(
        conn, f"h{next(_count)}", rig_id=rig_id, night_id=night_id, copy_of=copy
    )
    conn.execute(
        "INSERT INTO pipeline_measures (frame_id, outcome, measured_at, version)"
        " VALUES (?, 'unreadable', 'ora', 1)",
        (frame_id,),
    )
    conn.execute(
        "INSERT INTO pipeline_sky (frame_id, solved, mid_utc, fwhm_arcsec, computed_at)"
        " VALUES (?, ?, ?, ?, 'ora')",
        (frame_id, int(fwhm is not None), mid.isoformat(timespec="microseconds"), fwhm),
    )
    return frame_id


def _hourly(conn, rig_id, night_id, gusts=GUSTS, minute=10):
    for i, g in enumerate(gusts):
        _frame(conn, rig_id, night_id, FIRST + timedelta(hours=i, minutes=minute), _fwhm(g))


def _rows(conn):
    return {r[0]: tuple(r[1:]) for r in conn.execute("SELECT * FROM pipeline_setup_gusts")}


def _expected():
    return (
        pytest.approx(CALM),
        pytest.approx((CALM**2 / C) ** 0.25),
        pytest.approx((3 * CALM**2 / C) ** 0.25),
    )


def test_the_setup_gets_its_limits_from_the_hours_of_the_history(conn):
    site = _site(conn)
    night = _night(conn, site)
    _weather(conn, site, GUSTS)
    rig = _rig(conn)
    _hourly(conn, rig, night)
    setup_gusts.rebuild(conn)
    assert _rows(conn) == {rig: (*_expected(), 15)}


def test_a_frame_out_of_focus_on_purpose_is_no_blurred_hour(conn):
    site = _site(conn)
    night = _night(conn, site)
    _weather(conn, site, GUSTS)
    rig = _rig(conn)
    _hourly(conn, rig, night)
    for i in range(3):
        larga = _frame(conn, rig, night, FIRST + timedelta(minutes=i), 9.0)
        ora = f"2024-05-17T21:0{i}:00.000"
        conn.execute("UPDATE frames SET date_obs = ?, exposure_s = 9 WHERE id = ?", (ora, larga))
        conn.execute(
            "INSERT INTO announced_frames (id, filter_key, exposure_s, start_utc, defocused,"
            " arrived_at) VALUES (?, '', 9, ?, 1, 'x')",
            (f"a{i}", f"{ora}Z"),
        )
    setup_gusts.rebuild(conn)
    assert _rows(conn) == {rig: (*_expected(), 15)}


def test_a_frame_belongs_to_the_nearest_hour(conn):
    """L'archivio da' la raffica all'istante dell'ora (Open-Meteo, "Instant"): alle 21:40 vale
    quella delle 22."""
    site = _site(conn)
    night = _night(conn, site)
    _weather(conn, site, [0.0, *GUSTS])
    rig = _rig(conn)
    _hourly(conn, rig, night, minute=40)
    setup_gusts.rebuild(conn)
    assert _rows(conn) == {rig: (*_expected(), 15)}


def test_an_hour_counts_once_with_the_median_of_its_frames(conn):
    """Tre frame nella stessa ora sono un punto, la loro mediana: un frame storto non lo sposta."""
    site = _site(conn)
    night = _night(conn, site)
    _weather(conn, site, GUSTS)
    rig = _rig(conn)
    _hourly(conn, rig, night)
    _frame(conn, rig, night, FIRST + timedelta(minutes=20), 9.0)
    _frame(conn, rig, night, FIRST + timedelta(minutes=25), CALM)
    setup_gusts.rebuild(conn)
    assert _rows(conn) == {rig: (*_expected(), 15)}


def test_copies_unsolved_frames_and_other_setups_stay_out(conn):
    site = _site(conn)
    night = _night(conn, site)
    _weather(conn, site, GUSTS)
    rig, other = _rig(conn), _rig(conn, focal=1000.0)
    _hourly(conn, rig, night)
    for i in range(5):  # cinque ore storte dalle copie: se contassero, la mediana cambierebbe
        mid = FIRST + timedelta(hours=i, minutes=5)
        original = _frame(conn, other, night, mid, CALM)
        for _ in range(2):
            _frame(conn, rig, night, mid, 9.0, copy=original)
            _frame(conn, rig, night, mid, None)
    setup_gusts.rebuild(conn)
    assert _rows(conn) == {rig: (*_expected(), 15)}


def test_only_the_history_counts_not_the_forecast(conn):
    site = _site(conn)
    night = _night(conn, site)
    _weather(conn, site, GUSTS, kind="forecast", source="best_match")
    _hourly(conn, _rig(conn), night)
    setup_gusts.rebuild(conn)
    assert _rows(conn) == {}


def test_an_hour_without_gust_is_no_point_and_ten_points_are_needed(conn):
    site = _site(conn)
    night = _night(conn, site)
    _weather(conn, site, [*GUSTS[:9], *[None] * 6])
    _hourly(conn, _rig(conn), night)
    setup_gusts.rebuild(conn)
    assert _rows(conn) == {}


def test_the_first_source_of_the_history_wins_an_hour(conn):
    site = _site(conn)
    night = _night(conn, site)
    _weather(conn, site, GUSTS, source="a")
    _weather(conn, site, [g + 30 for g in GUSTS], source="b")
    rig = _rig(conn)
    _hourly(conn, rig, night)
    setup_gusts.rebuild(conn)
    assert _rows(conn) == {rig: (*_expected(), 15)}


def test_each_site_reads_its_own_history(conn):
    """Lo stesso setup in due siti: ogni frame prende la raffica del suo, ore insieme."""
    home, away = _site(conn), _site(conn, "via")
    rig = _rig(conn)
    _weather(conn, home, GUSTS[:8])
    _weather(conn, away, [*GUSTS[8:], 99.0])
    _hourly(conn, rig, _night(conn, home), GUSTS[:8])
    _hourly(conn, rig, _night(conn, away), GUSTS[8:])
    setup_gusts.rebuild(conn)
    assert _rows(conn) == {rig: (*_expected(), 15)}


def test_a_setup_no_longer_known_loses_its_row(conn):
    site = _site(conn)
    night = _night(conn, site)
    _weather(conn, site, GUSTS)
    rig = _rig(conn)
    _hourly(conn, rig, night)
    setup_gusts.rebuild(conn)
    conn.execute("DELETE FROM weather_nights")
    setup_gusts.rebuild(conn)
    assert _rows(conn) == {}


def test_the_limits_past_the_strongest_gust_stay_unsaid(conn):
    site = _site(conn)
    night = _night(conn, site)
    gusts = [float(v) for v in range(0, 20, 2)]
    _weather(conn, site, gusts)
    rig = _rig(conn)
    _hourly(conn, rig, night, gusts)
    setup_gusts.rebuild(conn)
    calm, uncertain, unusable, hours = _rows(conn)[rig]
    assert (calm, uncertain, unusable, hours) == (pytest.approx(CALM), _expected()[1], None, 10)


def test_behinds_round_rebuilds_the_gusts_even_when_the_work_before_falls(conn, monkeypatch):
    """A fine giro di Behind, dopo i frame senza file; una caduta di quelli non le ferma."""

    def falls(_conn):
        raise RuntimeError

    monkeypatch.setattr(gone_frames, "rewrite", falls)
    site = _site(conn)
    _weather(conn, site, GUSTS)
    rig = _rig(conn)
    _hourly(conn, rig, _night(conn, site))
    behind._end_of_round(conn, "2026-01-01T00:00:00Z")
    assert _rows(conn) == {rig: (*_expected(), 15)}
