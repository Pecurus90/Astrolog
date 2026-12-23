"""Il cielo dei progetti di un setup in una notte, ogni 5 minuti (piano-della-notte.md, "Il piano
automatico"; notte-col-plugin.md par. 2-3): ore da riprendere col margine, pavimento con
l'orizzonte, crepuscolo per banda, Luna ora per ora."""

from dataclasses import replace
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import numpy as np
import pytest

from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.site_of import Site
from astrolog.spine import gear_numbers, night_frame, night_sky
from astrolog.spine.night_setup import NightSetup
from astrolog.spine.planner_setups import NoFieldError, rig_setup
from astrolog.vocab.filters import MoonBand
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


@pytest.mark.parametrize(
    ("righe", "ore"),
    [
        ([(0, 10.0)], 10.0),  # the field's goal, not divided
        ([(0, 10.0), (1, 2.0), (2, 3.0)], 5.0),  # the panels' own goals win, as with the field
    ],
)
def test_a_mosaic_without_the_setup_s_field_is_one_field_with_all_its_hours(db, righe, ore):
    """Issue #167: un candidato solo, le ore fatte di ogni pannello, e cosa manca al campo."""
    _, key = setup(db, campo=False)
    p = progetto(db, key, M31, cols=2)
    for pannello, obiettivo in righe:
        riga(db, p, "l", obiettivo, pannello=pannello)
    fatte(db, p, "l", 1, pannello=1)
    fatte(db, p, "l", 0.5, pannello=2)
    cand = _cielo(db, key)[1]
    assert set(cand) == {(p, 0)}
    c = cand[(p, 0)]
    (riga_l,) = c.lines
    assert (riga_l.goal_s, riga_l.done_s) == (ore * 3600, 5400.0)
    assert (c.panel_count, c.ra_deg, c.dec_deg) == (1, *M31)
    assert c.field_gap == night_sky.FieldGap("pixel_size_um", "ASI2600MM")


def test_a_setup_without_field_names_the_first_missing_datum(db):
    rig, _ = setup(db)
    db.execute("UPDATE instruments SET width_px = NULL WHERE kind = 'camera'")
    gear_numbers.write(db)
    with pytest.raises(NoFieldError) as e:
        rig_setup(db, rig)
    assert e.value.missing == "width_px"
    db.execute("UPDATE rigs SET focal_mm = NULL")
    with pytest.raises(NoFieldError) as e:
        rig_setup(db, rig)
    assert e.value.missing == "focal_mm"
    db.execute("UPDATE rigs SET focal_mm = 550, camera_id = NULL")
    gear_numbers.write(db)
    with pytest.raises(NoFieldError) as e:
        rig_setup(db, rig)
    assert (e.value.missing, e.value.args) == ("camera", (rig,))


def test_one_field_on_a_setup_without_its_own_lacks_nothing(db):
    _, key = setup(db, campo=False)
    p = progetto(db, key, M31)
    riga(db, p, "l", 5)
    (c,) = _cielo(db, key)[1].values()
    assert (c.panel, c.field_gap) == (0, None)


def test_a_mosaic_as_one_field_keeps_a_row_per_filter(db):
    _, key = setup(db, campo=False)
    p = progetto(db, key, M31, cols=2)
    for f, ore in (("l", 4), ("ha", 6)):
        riga(db, p, f, ore)
    (c,) = _cielo(db, key)[1].values()
    assert {ln.filter_key: ln.goal_s for ln in c.lines} == {"l": 4 * 3600, "ha": 6 * 3600}


def test_a_project_of_a_setup_not_in_gear_is_no_candidate(db):
    p = progetto(db, "Mai vista|Mai vista|100.0", M31)
    riga(db, p, "l", 5)
    assert _cielo(db, "Mai vista|Mai vista|100.0")[1] == {}


def test_a_mosaic_waits_for_the_setup_s_numbers_as_one_field(db):
    _, key = setup(db)
    progetto(db, key, M31, cols=2)
    riga(db, 1, "l", 5)
    assert all(c.field_gap is None for c in _cielo(db, key)[1].values())
    db.execute("DELETE FROM gear_numbers")
    (c,) = _cielo(db, key)[1].values()
    assert c.field_gap == night_sky.FieldGap(None, "ASI2600MM")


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


def _slot(
    panel,
    key,
    goal_s=None,
    done_s=0.0,
    *,
    passband="L",
    exposure_s=None,
    binning=None,
    annunciate=0.0,
):
    return {
        "provisional_s": annunciate,
        "panel": panel,
        "filter_key": key,
        "filter_name": key.upper(),
        "passband": passband,
        "goal_s": goal_s,
        "done_s": done_s,
        "exposure_s": exposure_s,
        "binning": binning,
    }


def test_a_row_carries_every_field_its_order_and_the_band_s_start_exposure(db):
    prefs = config.read(db)
    righe = night_sky._lines(
        [
            _slot(0, "ha", 3600.0, 600.0, passband="HA", exposure_s=300.0, binning=2),
            _slot(0, "l", 7200.0, passband="L"),
        ],
        0,
        1,
        prefs,
    )
    margine = 1 + prefs.planner_margin_pct / 100
    assert righe == (
        night_sky.Line(
            "l", "L", MoonBand.BROAD, float(prefs.planner_broad_s), 1, 7200.0, 0.0,
            7200.0 * margine, 0, "L",
        ),
        night_sky.Line(
            "ha", "HA", MoonBand.NARROW, 300.0, 2, 3600.0, 600.0, 3000.0 * margine, 4, "HA",
        ),
    )  # fmt: skip


def test_a_single_field_counts_frames_read_on_any_panel(db):
    """Campo unico: le ore fatte di un filtro contano su ogni pannello dove sono state lette."""
    slots = [_slot(0, "l", 7200.0, 600.0), _slot(1, "l", None, 300.0)]
    (riga_l,) = night_sky._lines(slots, 0, 1, config.read(db))
    assert riga_l.done_s == 900.0


def test_the_announced_hours_leave_what_is_to_shoot_after_the_margin(db):
    """10 h, 4 h fatte, 2 h annunciate, 25%: (10 - 4) x 1,25 - 2 = 5 h 30 (contratto, par. 2);
    un campo unico le conta su ogni pannello, un mosaico pannello per pannello."""
    prefs = config.read(db)
    ore = 3600.0
    slots = [
        _slot(0, "l", 10 * ore, 4 * ore, annunciate=ore),
        _slot(1, "l", None, annunciate=ore),
        _slot(1, "r", None, annunciate=9 * ore),
    ]
    (riga_l,) = night_sky._lines(slots, 0, 1, prefs)
    assert (riga_l.done_s, riga_l.to_shoot_s) == (4 * ore, 5.5 * ore)
    mosaico = [
        _slot(0, "l", 4 * ore),
        _slot(1, "l", None, annunciate=ore),
        _slot(2, "l", None, annunciate=9 * ore),
    ]
    resta = [night_sky._lines(mosaico, n, 2, prefs)[0].to_shoot_s for n in (1, 2)]
    assert resta == [2 * ore * 1.25 - ore, 0.0]


def test_a_mosaic_planned_as_one_field_counts_the_announced_hours_once():
    ore = 3600.0
    slots = [_slot(1, "l", 4 * ore, annunciate=ore), _slot(2, "l", 4 * ore, annunciate=ore)]
    assert sum(s["provisional_s"] for s in night_sky._whole(slots)) == 2 * ore


def test_a_mosaic_sharing_the_field_splits_its_goal_and_counts_each_panel_alone(db):
    prefs = config.read(db)
    slots = [
        _slot(0, "l", 7200.0),
        _slot(0, "r", None, 100.0),  # frames without a goal: no row
        _slot(1, "l", None, 300.0),
        _slot(2, "l", None, 0.0),
    ]
    (riga_l,) = night_sky._lines(slots, 1, 2, prefs)
    assert (riga_l.goal_s, riga_l.done_s) == (3600.0, 300.0)


def test_star_rows_carry_name_band_exposure_binning_and_frames(db):
    prefs = config.read(db)
    _, key = setup(db)
    p = progetto(db, key, M31)
    riga(db, p, "ha", None, 20.0, ruolo="stars", binning=2)  # no goal: the frames of Impostazioni
    riga(db, p, "l", 0.5, None, ruolo="stars")  # no exposure: the one of Impostazioni
    riga(db, p, "z", 0.5, 10.0, ruolo="stars")  # a key Gear does not know: no name, broadband
    stelle = night_sky._stars(db, prefs)[p]
    tutte = prefs.planner_stars_frames * 20.0
    ogni = float(prefs.planner_stars_s)
    assert sorted(stelle, key=lambda x: x.filter_key) == [
        night_sky.Line("ha", "Ha", MoonBand.NARROW, 20.0, 2, tutte, 0.0, tutte, 4, "HA"),
        night_sky.Line("l", "L", MoonBand.BROAD, ogni, 1, 1800.0, 0.0, 1800.0, 0, "L"),
        night_sky.Line("z", None, MoonBand.BROAD, 10.0, 1, 1800.0, 0.0, 1800.0, 16),
    ]


_L = night_sky.Line("l", "L", MoonBand.BROAD, 300.0, 1, 3600.0, 0.0, 3600.0)


def _candidato(db, cielo, sito=CASA, chiude=False):
    dove = night_sky._Where(cielo, sito, config.read(db))
    return night_sky._candidate(dove, (1, 0, 1, "M 42", *M42), (_L,), (), chiude)


def test_a_candidate_says_whether_it_closes_and_its_rows_allowed_as_truths(db):
    cielo = night_sky.night_sky(CASA, night_frame.frame(CASA, "2026-12-12", NightSetup()))
    c = _candidato(db, cielo, chiude=True)
    assert c.closes is True
    assert c.allowed.dtype == np.bool_ and c.allowed.any()


def test_a_horizon_exactly_at_the_floor_is_no_wall(db):
    piatto = Site(
        1, "Casa", 45.5455, 11.5354, "Europe/Rome", None, horizon=((0.0, 30.0), (360.0, 30.0))
    )
    cielo = night_sky.night_sky(piatto, night_frame.frame(piatto, "2026-12-12", NightSetup()))
    assert config.read(db).planner_alt_deg == 30
    assert not _candidato(db, cielo, piatto).walled.any()


def test_the_floor_and_the_moon_distance_count_from_their_exact_value(db, monkeypatch):
    """Su a pavimento escluso; la Luna al suo pavimento non conta; alla distanza giusta basta."""
    cielo = night_sky.night_sky(CASA, night_frame.frame(CASA, "2026-12-12", NightSetup()))
    prefs = config.read(db)
    vero = night_sky.many.fixed_altaz_many

    def al_pavimento(*a):
        s = vero(*a)
        return SimpleNamespace(alt=np.full_like(s.alt, 30.0), az=s.az, ha=s.ha)

    with monkeypatch.context() as m:
        m.setattr(night_sky.many, "fixed_altaz_many", al_pavimento)
        assert not _candidato(db, cielo).up.any()
    pavimento = config.moon_rule(prefs).floor_deg
    sotto = replace(cielo, moon_alt=np.full_like(cielo.moon_alt, pavimento))
    monkeypatch.setattr(night_sky, "angular_separations_deg", lambda *a: np.zeros(len(a[0])))
    assert _candidato(db, sotto).allowed.any()
    lontano = night_sky.moon.avoidance_deg(*config.moon_avoidance(prefs, "broad"), cielo.moon_age)
    alta = replace(cielo, moon_alt=np.full_like(cielo.moon_alt, 45.0))
    monkeypatch.setattr(
        night_sky, "angular_separations_deg", lambda *a: np.full(len(a[0]), lontano)
    )
    assert _candidato(db, alta).allowed.any()
