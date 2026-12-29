"""Il gruppo di un progetto e la sua prossima notte (planner.md, "La pagina Progetti").

In corso nel mese buono, in attesa fuori («torna buono a»), fermo se una corsa intera di mesi
buoni e' passata senza frame, finito quando l'utente lo segna. La prossima notte: la prima da
stanotte con le ore minime sopra l'altezza, nel buio ammesso e con la Luna lontana abbastanza
per la banda dei filtri (lorentziana di Target Scheduler). Li scrive chi scrive, una volta al
giorno o a un gesto; Progetti li legge.
"""

import datetime as dt

import pytest

from astrolog.api import settings
from astrolog.clock import now_iso
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.ephemeris import moon
from astrolog.spine import project_ahead
from astrolog.spine.project_ahead import Group, group_of, whole_months
from conftest import rows

M42 = (83.8221, -5.3911)
OGGI = dt.date(2026, 12, 6)
INVERNO = [m in (11, 12, 1) for m in range(1, 13)]  # i mesi buoni di M42 da 45 Nord


def _casa(conn):
    conn.execute(
        "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', 45.0, 11.0, 'Europe/Rome', 1, ?)",
        (now_iso(),),
    )


def _progetto(conn, centro=M42, creato="2026-01-10T12:00:00+00:00", finito=None):
    return conn.execute(
        "INSERT INTO projects (catalog_slug, rig_key, ra_deg, dec_deg, rotation_deg, created_at,"
        " finished_at) VALUES ('m-42', 'o|c|500.0', ?, ?, 0, ?, ?)",
        (*centro, creato, finito),
    ).lastrowid


def _riga(conn, progetto):
    (riga,) = rows(conn, "SELECT * FROM project_ahead WHERE project_id = ?", (progetto,))
    return riga


# -- il gruppo, dai mesi buoni ----------------------------------------------------------------


def test_a_project_in_a_good_month_is_running():
    assert group_of(INVERNO, OGGI, dt.date(2026, 11, 20), finished=False).group == Group.RUNNING


def test_out_of_its_months_it_waits_and_says_when_it_comes_back():
    g = group_of(INVERNO, dt.date(2026, 6, 10), dt.date(2026, 1, 20), finished=False)
    assert (g.group, g.back_month) == (Group.WAITING, 11)


def test_a_whole_run_of_good_months_without_frames_stalls_it():
    """Ultima notte a marzo 2025: la corsa nov 2025 - gen 2026 e' passata intera senza frame."""
    g = group_of(INVERNO, dt.date(2026, 6, 10), dt.date(2025, 3, 2), finished=False)
    assert (g.group, g.stalled_since, g.stalled_months) == (
        Group.STALLED,
        dt.date(2025, 3, 2),
        ("2025-11", "2026-01"),
    )
    assert g.stalled_for_months == 15  # «fermo da 1 anno e 3 mesi»: mesi interi fino a oggi


@pytest.mark.parametrize(
    ("da", "oggi", "mesi"),
    [
        (dt.date(2025, 3, 2), dt.date(2025, 4, 1), 0),  # meno di un mese intero
        (dt.date(2025, 3, 2), dt.date(2025, 4, 2), 1),
        (dt.date(2025, 1, 31), dt.date(2025, 2, 28), 0),  # febbraio non arriva al 31
        (dt.date(2024, 12, 20), dt.date(2026, 6, 10), 17),
    ],
)
def test_whole_months_count_like_a_calendar(da, oggi, mesi):
    assert whole_months(da, oggi) == mesi


def test_a_run_only_partly_after_the_last_night_does_not_stall_it():
    """Ultima notte a dicembre 2025: la corsa e' cominciata prima, quindi aspetta la prossima."""
    g = group_of(INVERNO, dt.date(2026, 6, 10), dt.date(2025, 12, 20), finished=False)
    assert g.group == Group.WAITING


def _mesi(*buoni: int) -> list[bool]:
    return [m in buoni for m in range(1, 13)]


@pytest.mark.parametrize(
    ("buoni", "atteso"),
    [
        (_mesi(*range(1, 13)), None),  # «Tutto l'anno»
        (_mesi(), None),  # «Nessun mese con 3 ore»
        (_mesi(10), (10, 10)),  # «A ottobre»
        (_mesi(11, 12, 1, 2), (11, 2)),  # dicembre e gennaio si toccano
        (_mesi(3, 7, 8, 9), (7, 9)),  # il tratto piu' lungo
        (_mesi(2, 3, 8, 9), (2, 3)),  # a pari lunghezza il primo
    ],
)
def test_the_best_period_is_the_longest_run_of_good_months(buoni, atteso):
    assert project_ahead.best_run(buoni) == atteso


def test_a_circumpolar_project_never_waits():
    sempre = [True] * 12
    g = group_of(sempre, dt.date(2026, 6, 10), dt.date(2020, 1, 1), finished=False)
    assert g.group == Group.RUNNING


def test_finished_wins_over_the_months():
    assert group_of(INVERNO, OGGI, OGGI, finished=True).group == Group.FINISHED


def test_without_months_it_is_running_or_finished_only():
    """Senza sito di casa i mesi non si sanno: solo In corso e Finiti (planner.md)."""
    assert group_of(None, OGGI, dt.date(2020, 1, 1), finished=False).group == Group.RUNNING


def test_an_object_never_good_waits_without_a_month():
    g = group_of([False] * 12, OGGI, OGGI, finished=False)
    assert (g.group, g.back_month) == (Group.WAITING, None)


# -- la Luna per banda --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("distanza", "giorni", "eta", "attesa"),
    [
        (120, 10, moon.SYNODIC_MONTH_DAYS / 2, 120),  # piena: la distanza intera
        (120, 10, moon.SYNODIC_MONTH_DAYS / 2 - 10, 60),  # a W giorni: la meta'
        (60, 7, moon.SYNODIC_MONTH_DAYS / 2 + 7, 30),
    ],
)
def test_the_moon_distance_follows_target_scheduler(distanza, giorni, eta, attesa):
    assert moon.avoidance_deg(distanza, giorni, eta) == pytest.approx(attesa)


# -- scritto dalla porta ------------------------------------------------------------------------


def test_a_running_project_gets_its_next_night(conn):
    _casa(conn)
    p = _progetto(conn)
    project_ahead.follow(conn, OGGI)
    r = _riga(conn, p)
    assert r["grp"] == "running"
    notte = dt.date.fromisoformat(r["next_night"])
    assert OGGI <= notte < OGGI + dt.timedelta(days=30)
    assert r["next_visible_s"] >= 3600


def test_the_full_moon_pushes_the_broadband_night_away(conn):
    """Luna piena il 24/12/2026, a 38 gradi da M42: in banda larga (120) quella notte conta solo
    il buio senza Luna, che non c'e'; la prossima notte cade dopo."""
    _casa(conn)
    p = _progetto(conn)
    config.write(conn, "planner_min_min", 240)
    project_ahead.follow(conn, dt.date(2026, 12, 22))
    notte = dt.date.fromisoformat(_riga(conn, p)["next_night"])
    assert notte > dt.date(2026, 12, 26)


def test_a_narrowband_project_shoots_closer_to_the_moon(conn):
    _casa(conn)
    p = _progetto(conn)
    conn.execute(
        "INSERT INTO filters(name, passband, created_at) VALUES ('Ha', 'HA', ?)", (now_iso(),)
    )
    conn.execute(
        "INSERT INTO project_goals(project_id, panel, filter_key, goal_s)"
        " VALUES (?, 0, 'ha', 3600)",
        (p,),
    )
    config.write(conn, "planner_min_min", 240)
    project_ahead.follow(conn, dt.date(2026, 12, 22))
    larga = config.read(conn).moon_narrow_deg
    assert larga == 60
    notte = dt.date.fromisoformat(_riga(conn, p)["next_night"])
    assert notte < dt.date(2026, 12, 27)


def test_a_waiting_project_has_no_next_night(conn):
    _casa(conn)
    p = _progetto(conn)
    project_ahead.follow(conn, dt.date(2026, 6, 10))
    r = _riga(conn, p)
    assert (r["grp"], r["back_month"], r["next_night"]) == ("waiting", 11, None)


def test_without_frames_it_is_stalled_from_its_creation(conn):
    """Creato a gennaio 2025, nessun frame: la corsa nov 2025 - gen 2026 e' passata vuota."""
    _casa(conn)
    p = _progetto(conn, creato="2025-01-10T12:00:00+00:00")
    project_ahead.follow(conn, dt.date(2026, 6, 10))
    assert _riga(conn, p)["grp"] == "stalled"
    assert _riga(conn, p)["stalled_since"] == "2025-01-10"
    assert _riga(conn, p)["stalled_for_months"] == 17


def test_nothing_changed_costs_no_search(conn):
    _casa(conn)
    _progetto(conn)
    assert project_ahead.follow(conn, OGGI) == 2  # il gruppo e stanotte
    assert project_ahead.follow(conn, OGGI) == 0
    assert project_ahead.follow(conn, OGGI + dt.timedelta(days=1)) == 2


def test_a_moon_distance_saved_in_settings_moves_the_night_at_once(
    client_vuoto, db_path, monkeypatch
):
    """Banda larga a 0 gradi: la Luna non allontana piu' nulla, la notte torna a prima di Natale."""
    oggi = dt.date(2026, 12, 22)  # anche per la rotta: l'orologio vero passa oltre quella notte
    monkeypatch.setattr(settings, "home_tonight", lambda _conn: oggi)
    c = connect(db_path)
    _casa(c)
    p = _progetto(c)
    config.write(c, "planner_min_min", 240)
    project_ahead.follow(c, oggi)
    c.commit()
    prima = _riga(c, p)["next_night"]
    risposta = client_vuoto.patch("/api/v1/settings", json={"values": {"moon_broad_deg": 0}})
    assert risposta.status_code == 200
    assert _riga(c, p)["next_night"] < prima
    c.close()


def test_without_home_the_rows_say_running_without_a_night(conn):
    p = _progetto(conn)
    project_ahead.follow(conn, OGGI)
    r = _riga(conn, p)
    assert (r["grp"], r["next_night"]) == ("running", None)
    assert rows(conn, "SELECT * FROM project_seasons") == []
