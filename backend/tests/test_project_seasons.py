"""I mesi buoni di un progetto (planner.md, "Le soglie dell'utente"; Impostazioni › Planner).

Il 15 di ogni mese, al sito di casa: le ore sopra l'altezza minima nel buio ammesso. Buono se
regge le ore del mese e la quota del mese migliore. Li scrive chi scrive, Progetti li legge.
"""

import datetime as dt

from astrolog.clock import now_iso
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.spine import project_seasons
from conftest import rows

M42 = (83.8221, -5.3911)  # centro di catalogo, J2000
POLARIS = (37.9546, 89.2641)
OGGI = dt.date(2026, 12, 6)


def _casa(conn, lat=45.0, lon=11.0, tz="Europe/Rome"):
    return conn.execute(
        "INSERT INTO sites(name, latitude, longitude, timezone, is_default, created_at)"
        " VALUES ('Casa', ?, ?, ?, 1, ?)",
        (lat, lon, tz, now_iso()),
    ).lastrowid


def _progetto(conn, centro, slug="m-42"):
    return conn.execute(
        "INSERT INTO projects (catalog_slug, rig_key, ra_deg, dec_deg, rotation_deg, created_at)"
        " VALUES (?, 'o|c|500.0', ?, ?, 0, ?)",
        (slug, *centro, now_iso()),
    ).lastrowid


def _filtro(conn, nome, banda):
    conn.execute(
        "INSERT INTO filters(name, passband, created_at) VALUES (?, ?, ?)",
        (nome, banda, now_iso()),
    )


def _obiettivo(conn, progetto, filtro):
    conn.execute(
        "INSERT INTO project_goals(project_id, panel, filter_key, goal_s) VALUES (?, 0, ?, 3600)",
        (progetto, filtro),
    )


def _mesi(conn, progetto):
    return {
        r["month"]: (r["visible_s"], bool(r["good"]))
        for r in rows(conn, "SELECT * FROM project_seasons WHERE project_id = ?", (progetto,))
    }


def test_an_orion_project_is_good_in_winter_and_not_in_summer(conn):
    """Da 45° Nord M42 sale di notte d'inverno; a giugno e' sotto l'orizzonte nel buio."""
    _casa(conn)
    p = _progetto(conn, M42)
    project_seasons.refresh(conn, OGGI)
    mesi = _mesi(conn, p)
    assert sorted(mesi) == list(range(1, 13))
    assert mesi[12][1] and mesi[1][1]
    assert mesi[6] == (0, False)
    assert mesi[12][0] > 3 * 3600


def test_without_a_home_site_no_month_is_written(conn):
    """Senza sito di casa i mesi buoni non si sanno (planner.md, «Sito mancante»)."""
    p = _progetto(conn, M42)
    project_seasons.refresh(conn, OGGI)
    assert _mesi(conn, p) == {}


def test_a_month_must_reach_the_hours_of_the_settings(conn):
    """Ore del mese oltre quelle di qualunque notte: nessun mese buono."""
    _casa(conn)
    p = _progetto(conn, M42)
    config.write(conn, "planner_month_min", 720)
    project_seasons.refresh(conn, OGGI)
    assert not any(buono for _, buono in _mesi(conn, p).values())


def test_a_month_must_reach_the_share_of_the_best_month(conn):
    """La quota al 100%: buono solo il mese migliore (o i pari)."""
    _casa(conn)
    p = _progetto(conn, M42)
    config.write(conn, "planner_season_pct", 100)
    project_seasons.refresh(conn, OGGI)
    mesi = _mesi(conn, p)
    migliore = max(s for s, _ in mesi.values())
    assert {m for m, (s, b) in mesi.items() if b} == {
        m for m, (s, _) in mesi.items() if s == migliore
    }


def test_a_narrowband_project_counts_the_nautical_twilight_when_allowed(conn):
    """Crepuscolo nautico ammesso: vale solo se tutti i filtri del progetto sono stretti. La
    Polare sta a 45 gradi tutta la notte: il crepuscolo in piu' e' tutto visibile."""
    _casa(conn)
    stretto = _progetto(conn, POLARIS, slug="polaris")
    _filtro(conn, "Ha", "HA")
    _obiettivo(conn, stretto, "ha")
    project_seasons.refresh(conn, OGGI)
    prima = _mesi(conn, stretto)[1][0]
    config.write(conn, "planner_twilight", "nautical")
    project_seasons.refresh(conn, OGGI)
    assert _mesi(conn, stretto)[1][0] > prima


def test_a_broadband_project_keeps_the_astronomical_dark(conn):
    _casa(conn)
    p = _progetto(conn, M42)
    _filtro(conn, "Ha", "HA")
    _filtro(conn, "L", "L")
    _obiettivo(conn, p, "ha")
    _obiettivo(conn, p, "l")
    project_seasons.refresh(conn, OGGI)
    prima = _mesi(conn, p)
    config.write(conn, "planner_twilight", "nautical")
    project_seasons.refresh(conn, OGGI)
    assert _mesi(conn, p) == prima


def test_only_stale_projects_are_rewritten(conn):
    """Niente di cambiato costa una lettura; l'altezza minima, l'anno o il sito rifanno."""
    _casa(conn)
    _progetto(conn, M42)
    assert project_seasons.refresh(conn, OGGI) == 1
    assert project_seasons.refresh(conn, OGGI) == 0
    config.write(conn, "planner_alt_deg", 40)
    assert project_seasons.refresh(conn, OGGI) == 1
    assert project_seasons.refresh(conn, dt.date(2027, 1, 2)) == 1
    conn.execute("UPDATE sites SET latitude = 44.0")
    assert project_seasons.refresh(conn, dt.date(2027, 1, 2)) == 1


def test_a_higher_minimum_altitude_gives_fewer_hours(conn):
    _casa(conn)
    p = _progetto(conn, M42)
    project_seasons.refresh(conn, OGGI)
    prima = _mesi(conn, p)[12][0]
    config.write(conn, "planner_alt_deg", 35)  # M42 culmina a 39,6 gradi da 45 Nord
    project_seasons.refresh(conn, OGGI)
    assert 0 < _mesi(conn, p)[12][0] < prima


def test_a_project_without_framing_takes_the_catalog_centre(archivio):
    _casa(archivio)
    p = archivio.execute(
        "INSERT INTO projects (catalog_slug, rig_key, created_at) VALUES ('m-42', 'o|c|1', ?)",
        (now_iso(),),
    ).lastrowid
    project_seasons.refresh(archivio, OGGI)
    assert _mesi(archivio, p)[12][1]


def test_a_threshold_saved_in_settings_rewrites_the_months_at_once(client_vuoto, db_path):
    """Impostazioni › Planner: chi scrive la soglia riscrive i mesi, la pagina non calcola."""
    c = connect(db_path)
    _casa(c)
    p = _progetto(c, M42)
    c.commit()
    project_seasons.refresh(c, OGGI)
    c.commit()
    risposta = client_vuoto.patch("/api/v1/settings", json={"values": {"planner_month_min": 720}})
    assert risposta.status_code == 200
    assert not any(buono for _, buono in _mesi(c, p).values())
    c.close()


def test_a_twilight_outside_the_two_choices_is_refused(client_vuoto):
    risposta = client_vuoto.patch(
        "/api/v1/settings", json={"values": {"planner_twilight": "civil"}}
    )
    assert risposta.status_code == 422


def test_the_months_are_nights_of_the_sites_own_zone(conn, monkeypatch):
    chiesti = []
    vera = project_seasons.night_window

    def finestra(giorno, fuso):
        chiesti.append((giorno, fuso))
        return vera(giorno, fuso)

    monkeypatch.setattr(project_seasons, "night_window", finestra)
    _casa(conn, lat=-36.8, lon=174.7, tz="Pacific/Auckland")
    _progetto(conn, (83.8221, -5.3911))
    project_seasons.refresh(conn, dt.date(2026, 12, 6))
    assert chiesti == [(f"2026-{m:02}-15", "Pacific/Auckland") for m in range(1, 13)]


def test_a_removed_home_site_takes_the_months_away(conn):
    _casa(conn)
    p = _progetto(conn, M42)
    project_seasons.refresh(conn, OGGI)
    conn.execute("UPDATE sites SET is_default = 0")
    project_seasons.refresh(conn, OGGI)
    assert _mesi(conn, p) == {}
