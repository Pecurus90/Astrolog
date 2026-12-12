"""Il piano automatico di una notte Deep sky (piano-della-notte.md, "Il piano automatico"; tavola
v97 `riempi`): chi scende prima fra chi e' su, mai sotto il tempo minimo, poi verso il transito;
pose per giro dalle ore da riprendere (D11)."""

import datetime as dt
from zoneinfo import ZoneInfo

import pytest

from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.site_of import Site
from astrolog.spine import night_compose, night_frame, night_sky
from astrolog.spine.night_compose import Block
from astrolog.spine.night_setup import NightSetup
from astrolog.spine.night_sky import Line
from astrolog.vocab.filters import MoonBand
from night_bench import M31, M42, NGC7000, progetto, riga, setup

ROMA = ZoneInfo("Europe/Rome")
CASA = Site(1, "Casa", 45.5455, 11.5354, "Europe/Rome", None)
TEMPI = NightSetup(slew_min=5.0, focus_min=3.0, cool_min=10.0, unpark_min=1.0, open_min=0.0)


@pytest.fixture
def db(db_path):
    conn = connect(db_path)
    for nome, banda in (("L", "L"), ("R", "R"), ("G", "G"), ("B", "B"), ("Ha", "HA")):
        conn.execute(
            "INSERT INTO filters(name, passband, created_at) VALUES(?, ?, 'ora')", (nome, banda)
        )
    yield conn
    conn.close()


def _piano(db, key, kept=(), sito=CASA, giorno="2026-12-12", tempi=TEMPI):
    frame = night_frame.frame(sito, giorno, tempi)
    sky = night_sky.night_sky(sito, frame)
    cands = night_sky.candidates(db, sky, sito, key)
    prefs = config.read(db)
    return sky, night_compose.fill(sky, cands, list(kept), night_compose.Rules.of(tempi, prefs))


def _ora(t):
    return t.astimezone(ROMA).strftime("%H:%M")


def _linea(chiave, da_riprendere_h, posa=300.0, obiettivo_h=10.0):
    return Line(
        chiave,
        chiave.upper(),
        MoonBand.BROAD,
        posa,
        1,
        obiettivo_h * 3600,
        0.0,
        da_riprendere_h * 3600,
    )


def test_frames_per_round_from_hours_to_shoot_reduced_to_whole_numbers():
    righe = [_linea("l", 30), _linea("r", 10), _linea("g", 10), _linea("b", 10)]
    assert night_compose.per_round(righe) == {"l": 3, "r": 1, "g": 1, "b": 1}


def test_a_filter_further_behind_takes_more_frames():
    assert night_compose.per_round([_linea("ha", 6), _linea("oiii", 2)]) == {"ha": 3, "oiii": 1}


def test_a_row_with_nothing_left_sits_out_and_a_done_project_keeps_its_goals_ratio():
    assert night_compose.per_round([_linea("l", 3), _linea("r", 0)]) == {"l": 1}
    done = [_linea("l", 0, obiettivo_h=30), _linea("r", 0, obiettivo_h=10)]
    assert night_compose.per_round(done) == {"l": 3, "r": 1}


def test_the_frames_count_not_the_hours_when_poses_differ():
    assert night_compose.per_round([_linea("l", 2, posa=60.0), _linea("ha", 2, posa=300.0)]) == {
        "l": 5,
        "ha": 1,
    }


def test_one_object_starts_after_the_start_steps_and_a_change(db):
    _, key = setup(db)
    p = progetto(db, key, M31)
    riga(db, p, "l", 40)
    sky, piano = _piano(db, key)
    (b,) = piano
    primo = sky.frame.start.at + dt.timedelta(minutes=10 + 1 + 0 + 5 + 3)
    assert b.start >= primo
    assert b.end - b.start >= dt.timedelta(hours=1)


def test_broadband_waits_for_the_dark_narrowband_starts_in_nautical_twilight(db):
    _, key = setup(db)
    config.write(db, "planner_twilight", "nautical")
    p = progetto(db, key, M31)
    riga(db, p, "l", 40)
    sky, (larga,) = _piano(db, key)
    db.execute("UPDATE project_goals SET filter_key = 'ha'")
    _, (stretta,) = _piano(db, key)
    buio = sky.frame.bands
    astro = next(b.starts_at for b in buio if b.kind.value == "dark")
    assert larga.start >= astro
    assert larga.start - astro < dt.timedelta(minutes=night_sky.STEP_MIN)
    assert stretta.start < astro


def test_the_last_block_ends_two_minutes_before_the_end(db):
    _, key = setup(db)
    p = progetto(db, key, M42, slug="m-42")
    riga(db, p, "l", 40)
    sky, piano = _piano(db, key)
    assert piano[-1].end <= sky.frame.end.at - dt.timedelta(minutes=2)


def test_who_leaves_first_goes_first_and_blocks_keep_the_change_apart(db):
    _, key = setup(db)
    ngc = progetto(db, key, NGC7000, slug="ngc-7000")
    m42 = progetto(db, key, M42, slug="m-42")
    m31 = progetto(db, key, M31)
    for p in (ngc, m42, m31):
        riga(db, p, "l", 40)
    _, piano = _piano(db, key)
    assert [b.project_id for b in piano][:1] == [ngc]
    assert m42 in [b.project_id for b in piano]
    for a, b in zip(piano, piano[1:], strict=False):
        assert b.start - a.end >= dt.timedelta(minutes=8)


def test_a_block_with_few_hours_left_slides_to_its_transit(db):
    _, key = setup(db)
    p = progetto(db, key, M42, slug="m-42")
    riga(db, p, "l", 1)
    _, (b,) = _piano(db, key)
    meta = b.start + (b.end - b.start) / 2
    assert "00:15" <= _ora(meta) <= "01:15" or _ora(meta) < "01:15"
    assert b.start.astimezone(ROMA).hour in (23, 0)


def test_complete_keeps_the_hand_blocks_and_fills_around_them(db):
    _, key = setup(db)
    m31 = progetto(db, key, M31)
    m42 = progetto(db, key, M42, slug="m-42")
    riga(db, m31, "l", 40)
    riga(db, m42, "l", 40)
    mano = Block(
        "mano",
        "oggetto",
        m42,
        0,
        dt.datetime(2026, 12, 12, 23, 0, tzinfo=ROMA),
        dt.datetime(2026, 12, 13, 1, 0, tzinfo=ROMA),
        by_hand=True,
    )
    _, piano = _piano(db, key, kept=[mano])
    assert mano in piano
    assert sum(1 for b in piano if b.project_id == m42) == 1
    altri = [b for b in piano if b is not mano]
    assert all(b.end <= mano.start or b.start >= mano.end for b in altri)


def test_never_under_the_minimum_time_unless_less_is_left(db):
    _, key = setup(db)
    config.write(db, "planner_min_min", 120)
    p = progetto(db, key, M31)
    riga(db, p, "l", 40)
    _, piano = _piano(db, key)
    assert all(b.end - b.start >= dt.timedelta(hours=2) for b in piano)


def test_an_obstacle_mid_night_closes_the_block_and_a_second_one_follows(db):
    """Un muro a sud copre M42 intorno al transito: due finestre, due blocchi."""
    muro = Site(
        1,
        "Casa",
        45.5455,
        11.5354,
        "Europe/Rome",
        None,
        horizon=(
            (0.0, 0.0),
            (165.0, 0.0),
            (166.0, 80.0),
            (195.0, 80.0),
            (196.0, 0.0),
            (360.0, 0.0),
        ),
    )
    _, key = setup(db)
    p = progetto(db, key, M42, slug="m-42")
    riga(db, p, "l", 40)
    _, piano = _piano(db, key, sito=muro)
    assert [b.project_id for b in piano] == [p, p]


def test_proposals_order_closing_then_exposure_then_fewest_hours_left(db):
    _, key = setup(db)
    poco = progetto(db, key, M42, slug="m-42")
    tanto = progetto(db, key, M42, slug="m-43")
    chiude = progetto(db, key, M42, slug="m-78")
    riga(db, poco, "l", 2)
    riga(db, tanto, "l", 20)
    riga(db, chiude, "l", 20)
    frame = night_frame.frame(CASA, "2026-12-12", TEMPI)
    sky = night_sky.night_sky(CASA, frame)
    cands = night_sky.candidates(db, sky, CASA, key)
    cands = [c if c.project_id != chiude else _chiude(c) for c in cands]
    assert [c.project_id for c in night_compose.ordered(cands, sky)] == [chiude, poco, tanto]


def _chiude(c):
    from dataclasses import replace

    return replace(c, closes=True)


def test_a_mosaic_starts_from_the_panel_furthest_behind(db):
    _, key = setup(db)
    p = progetto(db, key, M31, cols=2)
    riga(db, p, "l", 10)
    db.execute("INSERT INTO project_hours VALUES (?, 1, 'l', 1, ?, 0)", (p, 3 * 3600))
    frame = night_frame.frame(CASA, "2026-12-12", TEMPI)
    sky = night_sky.night_sky(CASA, frame)
    cands = night_compose.ordered(night_sky.candidates(db, sky, CASA, key), sky)
    assert [c.panel for c in cands] == [2, 1]


def test_stars_go_in_the_twilight_for_the_projects_that_ask(db):
    _, key = setup(db)
    p = progetto(db, key, M31)
    riga(db, p, "l", 40)
    for f in ("r", "g", "b"):
        riga(db, p, f, None, posa=30.0, ruolo="stars")
    sky, piano = _piano(db, key)
    (stelle,) = [b for b in piano if b.kind == "stelle"]
    buio = next(b.starts_at for b in sky.frame.bands if b.kind.value == "dark")
    assert stelle.end <= buio + dt.timedelta(minutes=night_sky.STEP_MIN)
    assert stelle.end - stelle.start >= dt.timedelta(minutes=30)  # 3 x 20 x 30 s
    altro = progetto(db, key, M42, slug="m-42")
    riga(db, altro, "l", 1)
    _, piano = _piano(db, key)
    assert {b.project_id for b in piano if b.kind == "stelle"} == {p}


def test_on_a_short_night_a_mosaic_shoots_only_whole_panels(db):
    """D9: un pannello che non sta intero nella notte non si comincia; un campo intero si'."""
    _, key = setup(db)
    p = progetto(db, key, M31, cols=2)
    riga(db, p, "l", 3)  # 1,5 h a pannello, col margine meno di 2 h: stanno
    _, piano = _piano(db, key)
    assert sorted(b.panel for b in piano) == [1, 2]
    assert all(b.end - b.start >= dt.timedelta(hours=1, minutes=50) for b in piano)
    db.execute("UPDATE project_goals SET goal_s = ?", (40 * 3600,))
    _, piano = _piano(db, key)
    assert piano == []


def test_a_night_without_start_has_no_blocks(db):
    tromso = Site(4, "Tromso", 69.65, 18.96, "Europe/Oslo", None)
    _, key = setup(db)
    p = progetto(db, key, M31)
    riga(db, p, "l", 40)
    _, piano = _piano(db, key, sito=tromso, giorno="2026-06-21")
    assert piano == []
