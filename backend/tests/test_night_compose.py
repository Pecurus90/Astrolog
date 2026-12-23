"""Il piano automatico di una notte Deep sky (piano-della-notte.md, "Il piano automatico"; tavola
v97 `riempi`): chi scende prima fra chi e' su, mai sotto il tempo minimo, poi verso il transito;
pose per giro dalle ore da riprendere (D11)."""

import datetime as dt
from dataclasses import replace
from zoneinfo import ZoneInfo

import numpy as np
import pytest

from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.site_of import Site
from astrolog.spine import night_compose, night_frame, night_light, night_sky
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


def test_a_panel_longer_than_its_night_is_shot_over_more_nights(db):
    """Un pannello che nessuna notte tiene intero si riprende come un campo solo, dal tempo minimo;
    quello che stanotte ci starebbe intero, ma non trova posto, aspetta (Issue #177)."""
    _, key = setup(db)
    p = progetto(db, key, M31, cols=2)
    riga(db, p, "l", 40)
    _, piano = _piano(db, key)
    (lungo,) = piano
    assert lungo.end - lungo.start >= dt.timedelta(hours=6)


@pytest.mark.parametrize(("cols", "in_piu", "entra"), [(2, 0, False), (2, 1, True), (1, 0, True)])
def test_a_panel_as_long_as_its_night_waits_for_a_free_one(db, cols, in_piu, entra):
    """Al limite: il pannello lungo quanto il suo tratto e' intero, e con due ore gia' prese
    aspetta; uno slot in piu', o un campo solo, e prende le ore libere."""
    _, key = setup(db)
    riga(db, progetto(db, key, M31, cols=cols), "l", 40)
    sky = _cielo()
    c = min(night_sky.candidates(db, sky, CASA, key), key=lambda c: c.allowed.sum())
    rules = night_compose.Rules.of(TEMPI, config.read(db))
    t0, t1 = night_compose.bounds(sky, rules.timing)
    su = [i for i in range(t0, t1) if c.allowed[i].any()]
    assert su == list(range(su[0], su[-1] + 1))  # one stretch
    ore = (len(su) + in_piu) * night_sky.STEP_MIN / 60 / 1.25 * cols  # the 25% margin aside
    db.execute("UPDATE project_goals SET goal_s = ?", (round(ore * 3600),))
    prese = Block("mano", "oggetto", 999, 0, sky.at(su[0]), sky.at(su[0] + 24), True)
    _, piano = _piano(db, key, kept=[prese])
    assert (len(piano) > 1) is entra


@pytest.mark.parametrize(
    ("ok", "lungo"), [("", 0), ("000", 0), ("1", 1), ("1101110", 3), ("111011", 3), ("01111", 4)]
)
def test_the_longest_stretch(ok, lungo):
    assert night_compose._longest(np.array([x == "1" for x in ok])) == lungo


def test_a_night_without_start_has_no_blocks(db):
    tromso = Site(4, "Tromso", 69.65, 18.96, "Europe/Oslo", None)
    _, key = setup(db)
    p = progetto(db, key, M31)
    riga(db, p, "l", 40)
    _, piano = _piano(db, key, sito=tromso, giorno="2026-06-21")
    assert piano == []


def _meteo(sky, parola=lambda ora: "go", luce=lambda ora: 100.0):
    """La previsione della notte: ogni ora con la sua luce e la sua parola, per ora locale."""
    ore = []
    for k in range(25):
        at = sky.frame.window_start + dt.timedelta(hours=k)
        ora = at.astimezone(ROMA).hour
        ore.append({"at": at.isoformat(), "transparency": luce(ora), "verdict": parola(ora)})
    return replace(sky, weather=night_light.of(ore, sky.instants))


def _fill(db, key, sky):
    cands = night_sky.candidates(db, sky, CASA, key)
    rules = night_compose.Rules.of(TEMPI, config.read(db))
    return night_compose.fill(sky, cands, [], rules)


def _cielo():
    return night_sky.night_sky(CASA, night_frame.frame(CASA, "2026-12-12", TEMPI))


def _cattive(sky, b):
    return sky.weather.poor[sky.index(b.start) : sky.index(b.end)].any()


def test_hours_of_exposure_weigh_each_cell_by_its_light(db):
    """Ore di posa (ADR 0034): i secondi usabili per la trasparenza; senza previsione nessuna."""
    _, key = setup(db)
    p = progetto(db, key, M42, slug="m-42")
    riga(db, p, "l", 10)
    sky = _cielo()
    (c,) = night_sky.candidates(db, sky, CASA, key)
    assert night_compose.exposure_s(c, sky) is None
    pieno = night_compose.exposure_s(c, _meteo(sky))
    assert pieno and pieno > 3600
    assert night_compose.exposure_s(c, _meteo(sky, luce=lambda ora: 50.0)) == pieno / 2


def test_an_unknown_hour_where_it_shoots_makes_its_exposure_unknown(db):
    _, key = setup(db)
    p = progetto(db, key, M42, slug="m-42")
    riga(db, p, "l", 10)
    sky = _meteo(_cielo(), luce=lambda ora: None if ora == 1 else 80.0)
    (c,) = night_sky.candidates(db, sky, CASA, key)
    assert night_compose.exposure_s(c, sky) is None


def test_proposals_order_by_the_weighed_hours(db):
    """Chi ha le ore serene passa davanti a chi e' su piu' a lungo ma sotto le nubi."""
    _, key = setup(db)
    lungo = progetto(db, key, M31, slug="m-31")
    corto = progetto(db, key, M42, slug="m-42")
    for p in (lungo, corto):
        riga(db, p, "l", 20)
    sky = _cielo()
    cands = night_sky.candidates(db, sky, CASA, key)
    assert [c.project_id for c in night_compose.ordered(cands, sky)] == [lungo, corto]
    sera = _meteo(sky, luce=lambda ora: 0.0 if 17 <= ora <= 23 else 100.0)
    cands = night_sky.candidates(db, sera, CASA, key)
    assert [c.project_id for c in night_compose.ordered(cands, sera)] == [corto, lungo]


def test_poor_hours_are_avoided_while_there_is_room_elsewhere(db):
    """Regola 6: le ore non adatte si evitano finche' c'e' altro posto, non sono un conflitto."""
    _, key = setup(db)
    p = progetto(db, key, M42, slug="m-42")
    riga(db, p, "l", 1)
    sky = _meteo(_cielo(), parola=lambda ora: "nogo" if ora in (0, 1) else "go")
    (b,) = _fill(db, key, sky)
    assert not _cattive(sky, b)
    (prima,) = _fill(db, key, _cielo())
    assert _cattive(sky, prima)  # senza la regola sarebbe caduto nelle ore non adatte


def test_a_poor_hour_at_the_transit_does_not_pull_the_block_into_it(db):
    _, key = setup(db)
    p = progetto(db, key, M42, slug="m-42")
    riga(db, p, "l", 1)
    sky = _meteo(_cielo(), parola=lambda ora: "nogo" if ora == 1 else "go")
    (b,) = _fill(db, key, sky)
    assert not _cattive(sky, b)


def test_who_leaves_first_is_read_on_the_real_sky_not_on_the_poor_hours(db):
    """Chi resta su oltre le ore non adatte non 'scende' quando cominciano: chi tramonta davvero
    prende la sua sola finestra buona."""
    _, key = setup(db)
    ngc = progetto(db, key, NGC7000, slug="ngc-7000")
    m31 = progetto(db, key, M31)
    for p in (ngc, m31):
        riga(db, p, "l", 40)
    sky = _meteo(_cielo(), parola=lambda ora: "nogo" if ora in (20, 21, 22) else "go")
    # M31 (su fino all'01:15) davanti nelle proposte; NGC 7000 tramonta alle 21:45
    cands = sorted(night_sky.candidates(db, sky, CASA, key), key=lambda c: c.project_id != m31)
    piano = night_compose.fill(sky, cands, [], night_compose.Rules.of(TEMPI, config.read(db)))
    assert ngc in [b.project_id for b in piano]
    assert not any(_cattive(sky, b) for b in piano)


def test_without_other_room_the_poor_hours_are_used(db):
    _, key = setup(db)
    p = progetto(db, key, M42, slug="m-42")
    riga(db, p, "l", 1)
    assert len(_fill(db, key, _meteo(_cielo(), parola=lambda ora: "nogo"))) == 1


def test_an_object_shot_in_good_hours_gets_no_second_block_in_poor_ones(db):
    _, key = setup(db)
    p = progetto(db, key, M42, slug="m-42")
    riga(db, p, "l", 40)
    sky = _meteo(_cielo(), parola=lambda ora: "nogo" if ora in (2, 3, 4, 5, 6) else "go")
    (b,) = _fill(db, key, sky)
    assert not _cattive(sky, b)


def test_an_unknown_hour_is_not_avoided(db):
    _, key = setup(db)
    p = progetto(db, key, M42, slug="m-42")
    riga(db, p, "l", 40)
    senza = _fill(db, key, _cielo())
    ignote = _meteo(_cielo(), parola=lambda ora: None, luce=lambda ora: None)
    assert _fill(db, key, ignote) == senza


def _finto(cielo, da, a, pid=7):
    """Un candidato che puo' riprendere solo nelle celle [da, a), senza transito."""
    usabile = np.zeros(len(cielo.instants), dtype=bool)
    usabile[da:a] = True
    riga_l = _linea("l", 1)
    return night_sky.Candidate(
        pid,
        0,
        1,
        "finto",
        0.0,
        0.0,
        (riga_l,),
        (),
        usabile,
        usabile,
        ~usabile,
        usabile[:, None],
        None,
        False,
    )


def _giro(cielo, c, need, *, taken=(), gap=0, t0=100, t1=200, minimum=4):
    run = night_compose._Run(cielo, t0, t1, gap, list(taken), minimum)
    run.usable[c.project_id, c.panel] = c.allowed.any(axis=1)
    run.need[c.project_id, c.panel] = need
    return run


def test_a_busy_start_moves_on_by_one_slot():
    cielo = _cielo()
    c = _finto(cielo, 0, 300)
    run = _giro(cielo, c, 20, taken=[(101, 110)], minimum=1)  # one slot would fit at 100
    assert night_compose._place(run, [c], 100) == 101
    assert run.placed == []


def test_one_usable_to_the_last_cell_leaves_past_the_grid():
    cielo = _cielo()
    fine = len(cielo.instants)
    c = _finto(cielo, fine - 5, fine)
    assert _giro(cielo, c, 5).leaves(c, fine - 5) == fine


def test_a_block_ends_a_change_before_the_next_and_the_next_tick_follows_it():
    cielo = _cielo()
    c = _finto(cielo, 0, 300)
    run = _giro(cielo, c, 50, taken=[(120, 130)], gap=2)
    resto = [c]
    assert night_compose._place(run, resto, 100) == 120
    (b,) = run.placed
    assert (cielo.index(b.start), cielo.index(b.end), b.id) == (100, 118, "7.0.0")
    assert run.need[7, 0] == 32
    assert resto == []  # cut by the next block: no second block of its own


def test_a_block_ends_at_the_night_s_last_slot():
    cielo = _cielo()
    c = _finto(cielo, 0, 300)
    run = _giro(cielo, c, 50, t1=112)
    night_compose._place(run, [c], 100)
    assert cielo.index(run.placed[0].end) == 112


@pytest.mark.parametrize(
    ("bisogno", "resta", "dentro"), [(15, 5, True), (11, 1, True), (10, 0, False)]
)
def test_a_candidate_that_leaves_keeps_what_it_still_needs(bisogno, resta, dentro):
    cielo = _cielo()
    c = _finto(cielo, 102, 112)
    run = _giro(cielo, c, bisogno)
    resto = [c]
    night_compose._place(run, resto, 102)
    (b,) = run.placed
    assert (cielo.index(b.start), cielo.index(b.end)) == (102, 112)
    assert run.need[7, 0] == resta
    assert (c in resto) is dentro


def test_nobody_up_moves_on_by_one_slot():
    cielo = _cielo()
    c = _finto(cielo, 150, 160)
    assert night_compose._place(_giro(cielo, c, 5), [c], 100) == 101


def test_a_pass_reaches_a_block_that_fits_the_last_slots_exactly():
    cielo = _cielo()
    c = _finto(cielo, 109, 112)
    run = _giro(cielo, c, 3, t1=112, minimum=3)
    (b,) = night_compose._pass(run, [c], [c], None)
    assert (cielo.index(b.start), cielo.index(b.end)) == (109, 112)


def test_without_poor_hours_one_pass_as_the_board_room_freed_by_the_transit_stays_free(db):
    """La tavola riempie in un giro solo: il posto lasciato da un blocco spostato verso il
    transito non si riempie di nuovo senza ore non adatte (la seconda passata e' della regola 6)."""
    cielo = _cielo()
    t0, _ = night_compose.bounds(cielo, night_compose.timing(TEMPI)) or (0, 0)
    a = replace(_finto(cielo, t0, t0 + 100, pid=1), transit=cielo.at(t0 + 85))
    a = replace(a, lines=(_linea("l", 1.5),))
    b = replace(_finto(cielo, t0 + 5, t0 + 22, pid=2), lines=(_linea("l", 0.75),))
    piano = night_compose.fill(cielo, [a, b], [], night_compose.Rules.of(TEMPI, config.read(db)))
    assert [x.project_id for x in piano] == [1]
    assert cielo.index(piano[0].start) > t0 + 22


def test_weighed_seconds_without_a_forecast_are_the_cells_inside_the_night():
    cielo = _cielo()
    f = cielo.frame
    lo, hi = cielo.index(f.start.at), cielo.index(f.end.at)
    tutte = np.ones(len(cielo.instants), dtype=bool)
    assert night_compose.weighed_s(tutte, cielo) == ((hi - lo) * 300, False)
    ignote = _meteo(cielo, luce=lambda ora: None)
    assert night_compose.weighed_s(tutte, ignote) == ((hi - lo) * 300, False)


def test_a_night_without_dark_weighs_nothing_and_says_whether_it_had_a_forecast():
    tromso = Site(4, "Tromso", 69.65, 18.96, "Europe/Oslo", None)
    cielo = night_sky.night_sky(tromso, night_frame.frame(tromso, "2026-06-21", TEMPI))
    tutte = np.ones(len(cielo.instants), dtype=bool)
    assert night_compose.weighed_s(tutte, cielo) == (0, False)
    assert night_compose.weighed_s(tutte, _meteo(cielo)) == (0, True)


@pytest.mark.parametrize(
    ("flat_on", "flat_min", "manca"),
    [(True, None, True), (None, None, True), (False, None, False), (True, 5.0, False)],
)
def test_flat_minutes_are_missing_only_when_flats_may_be_taken(flat_on, flat_min, manca):
    t = night_compose.timing(NightSetup(flat_on=flat_on, flat_min=flat_min))
    assert ("flat_min" in t.missing) is manca
