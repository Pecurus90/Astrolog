"""Il cielo dei progetti di un setup in una notte, ogni 5 minuti (piano-della-notte.md, "Il piano
automatico"; notte-col-plugin.md par. 2-3): ore da riprendere col margine, pavimento con
l'orizzonte, crepuscolo per banda, Luna ora per ora."""

from zoneinfo import ZoneInfo

import numpy as np
import pytest

from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.site_of import Site
from astrolog.spine import night_frame, night_sky
from astrolog.spine.night_setup import NightSetup
from night_bench import M31, M42, fatte, progetto, riga, setup

CASA = Site(1, "Casa", 45.5455, 11.5354, "Europe/Rome", None)
# Un muro di 70 gradi a est e a sud-est: M42 sale dietro.
MURO = Site(
    1,
    "Casa",
    45.5455,
    11.5354,
    "Europe/Rome",
    None,
    horizon=((0.0, 0.0), (60.0, 0.0), (61.0, 70.0), (200.0, 70.0), (201.0, 0.0), (360.0, 0.0)),
)


@pytest.fixture
def db(db_path):
    conn = connect(db_path)
    for nome, banda in (("L", "L"), ("R", "R"), ("Ha", "HA"), ("OIII", "OIII")):
        conn.execute(
            "INSERT INTO filters(name, passband, created_at) VALUES(?, ?, 'ora')", (nome, banda)
        )
    yield conn
    conn.close()


def _cielo(db, key, giorno="2026-12-12", sito=CASA):
    frame = night_frame.frame(sito, giorno, NightSetup())
    ns = night_sky.night_sky(sito, frame)
    return ns, {(c.project_id, c.panel): c for c in night_sky.candidates(db, ns, sito, key)}


def test_hours_to_shoot_carry_the_margin_and_never_go_below_zero(db):
    _, key = setup(db)
    p = progetto(db, key, M31)
    riga(db, p, "l", 10)
    riga(db, p, "r", 2)
    fatte(db, p, "l", 4)
    fatte(db, p, "r", 3)
    _, cand = _cielo(db, key)
    righe = {ln.filter_key: ln.to_shoot_s for ln in cand[(p, 0)].lines}
    assert righe == {"l": 6 * 3600 * 1.25, "r": 0.0}


def test_the_margin_is_a_setting(db):
    _, key = setup(db)
    config.write(db, "planner_margin_pct", 0)
    p = progetto(db, key, M31)
    riga(db, p, "l", 10)
    _, cand = _cielo(db, key)
    assert cand[(p, 0)].lines[0].to_shoot_s == 10 * 3600


def test_finished_projects_and_other_setups_stay_out(db):
    _, key = setup(db)
    _, altra = setup(db, ottica="RedCat 51", camera="ASI533MC", focale=250.0)
    fuori = progetto(db, key, M31, finito="2026-12-01T10:00:00Z")
    riga(db, fuori, "l", 10)
    altro = progetto(db, altra, M31)
    riga(db, altro, "l", 10)
    assert _cielo(db, key)[1] == {}


def test_a_project_with_everything_done_stays_out(db):
    _, key = setup(db)
    p = progetto(db, key, M31)
    riga(db, p, "l", 2)
    fatte(db, p, "l", 3)
    assert _cielo(db, key)[1] == {}


def test_a_row_without_pose_or_binning_takes_crea_s_start_and_one(db):
    _, key = setup(db)
    p = progetto(db, key, M31)
    riga(db, p, "ha", 4, posa=None)
    (ln,) = _cielo(db, key)[1][(p, 0)].lines
    assert (ln.exposure_s, ln.binning) == (300.0, 1)


def test_the_floor_is_the_minimum_or_the_horizon_where_higher(db):
    _, key = setup(db)
    p = progetto(db, key, M42, slug="m-42")
    riga(db, p, "l", 4)
    ns, aperto = _cielo(db, key)
    _, murato = _cielo(db, key, sito=MURO)
    assert aperto[(p, 0)].up.sum() > murato[(p, 0)].up.sum()
    assert murato[(p, 0)].walled.any()
    assert not aperto[(p, 0)].walled.any()


def test_narrowband_shoots_in_nautical_twilight_broadband_does_not(db):
    _, key = setup(db)
    config.write(db, "planner_twilight", "nautical")
    p = progetto(db, key, M31)
    riga(db, p, "l", 4)
    riga(db, p, "ha", 4)
    ns, cand = _cielo(db, key)
    c = cand[(p, 0)]
    nautico = np.array([k.value == "nautical" for k in ns.sky])
    j = {ln.filter_key: k for k, ln in enumerate(c.lines)}
    assert c.allowed[nautico & c.up, j["ha"]].any()
    assert not c.allowed[nautico, j["l"]].any()


def test_the_moon_closes_broadband_hours_by_the_hour(db):
    """24/12/2026, Luna piena accanto a M42: la banda larga non passa mentre la Luna e' su."""
    _, key = setup(db)
    p = progetto(db, key, M42, slug="m-42")
    riga(db, p, "l", 4)
    ns, cand = _cielo(db, key, giorno="2026-12-24")
    c = cand[(p, 0)]
    su = ns.moon_alt > 0
    assert not c.allowed[su & c.up, 0].any()
    _, nuova = _cielo(db, key, giorno="2026-12-12")
    assert nuova[(p, 0)].allowed[:, 0].any()


def test_a_mosaic_is_one_candidate_per_panel_each_with_its_share(db):
    _, key = setup(db)
    p = progetto(db, key, M31, cols=2)
    riga(db, p, "l", 10)
    fatte(db, p, "l", 4, pannello=1)
    cand = _cielo(db, key)[1]
    assert set(cand) == {(p, 1), (p, 2)}
    assert cand[(p, 1)].lines[0].to_shoot_s == (5 - 4) * 3600 * 1.25
    assert cand[(p, 2)].lines[0].to_shoot_s == 5 * 3600 * 1.25


def test_a_panel_without_goals_beside_one_with_them_has_none_as_in_projects(db):
    _, key = setup(db)
    p = progetto(db, key, M31, cols=2)
    riga(db, p, "l", 8)
    riga(db, p, "l", 2, pannello=1)
    cand = _cielo(db, key)[1]
    assert set(cand) == {(p, 1)}
    assert cand[(p, 1)].lines[0].to_shoot_s == 2 * 3600 * 1.25


def test_star_rows_come_with_the_whole_field(db):
    _, key = setup(db)
    p = progetto(db, key, M31)
    riga(db, p, "l", 10)
    riga(db, p, "r", None, posa=30.0, ruolo="stars")
    (stelle,) = _cielo(db, key)[1][(p, 0)].stars
    assert (stelle.filter_key, stelle.exposure_s, stelle.to_shoot_s) == ("r", 30.0, 20 * 30.0)


def test_the_transit_is_on_the_night(db):
    _, key = setup(db)
    p = progetto(db, key, M42, slug="m-42")
    riga(db, p, "l", 4)
    c = _cielo(db, key)[1][(p, 0)]
    # M42 transita verso l'1 di notte a meta' dicembre (RA 5h35, ora siderale locale)
    assert c.transit is not None
    assert c.transit.astimezone(ZoneInfo("Europe/Rome")).strftime("%H:%M") < "01:30"
    assert c.transit.astimezone(ZoneInfo("Europe/Rome")).hour in (0, 1)
