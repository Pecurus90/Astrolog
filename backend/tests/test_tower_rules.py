"""Le regole della Torre su oggetti fatti a mano: gli orli delle ore, i conti, i posti sui grafici e
la risposta intera di una scheda."""

import datetime as dt
from dataclasses import replace

import pytest
from fastapi.encoders import jsonable_encoder

from astrolog.api import night_plan as api_night_plan
from astrolog.api import tower as api_tower
from astrolog.api.models_live import SentStatus
from astrolog.clock import iso_z
from astrolog.db.connect import connect
from astrolog.site_of import Site, home_site
from astrolog.spine import (
    asked_plan,
    night_answer,
    night_plan,
    night_setup,
    night_timeline,
    tower,
    tower_charts,
)
from astrolog.spine.asked_plan import AskedBlock, AskedPlan, AskedRow
from astrolog.spine.tower import Card, Entry, Frame, State
from group_bench import luogo
from night_bench import M31, NGC7000, progetto, riga, setup

ROMA = "Europe/Rome"


def _t(ore, minuti=0, secondi=0):
    """Un'ora UTC della notte del 12 dicembre: dalle 24 in poi e' il 13."""
    zero = dt.datetime(2026, 12, 12, tzinfo=dt.UTC)
    return zero + dt.timedelta(hours=ore, minutes=minuti, seconds=secondi)


def _posa(quando, **campi):
    base = {"at": iso_z(quando), "arrived_at": iso_z(quando + dt.timedelta(minutes=5)),
            "block": "oggetto", "object_name": "M 31", "filter_name": "Lum", "passband": None,
            "exposure_s": 300.0, "hfr_px": None, "star_count": None, "guide_rms_arcsec": None,
            "guide_ra_arcsec": None, "guide_dec_arcsec": None, "sensor_temp_c": None}  # fmt: skip
    return Frame(**{**base, **campi})


def _evento(quando, kind, **campi):
    return Entry(iso_z(quando), iso_z(quando), kind, **campi)


RIGHE = (AskedRow("Lum", "L", 300.0, 10), AskedRow("Halfa", "HA", 600.0, 5))
BLOCCO = AskedBlock(
    kind="oggetto",
    name="M 31",
    start=iso_z(_t(20)),
    end=iso_z(_t(23)),
    flip_at=iso_z(_t(22)),
    rows=RIGHE,
    curve=((iso_z(_t(16)), -3.0), (iso_z(_t(20)), 40.0), (iso_z(_t(22)), 60.0)),
)
PIANO = AskedPlan(
    setup_id=1,
    site="Casa",
    timezone=ROMA,
    night_date="2026-12-12",
    ends_at=iso_z(_t(29)),
    axis=(iso_z(_t(16)), iso_z(_t(30))),
    min_altitude_deg=30.0,
    blocks=(BLOCCO,),
    asked_at=iso_z(_t(15)),
)


def _carta(adesso, frames=(), events=(), plan=PIANO, tonight=True):
    stato, da = tower._state(frames, events, plan, adesso, tonight)
    return Card(1, "FRA400", "2026-12-12", tonight, plan, frames, events, stato, da, adesso,
                tower._diary(frames, events))  # fmt: skip


@pytest.mark.parametrize(
    ("ora", "dentro"), [(_t(19, 59), False), (_t(20), True), (_t(22, 59), True), (_t(23), False)]
)
def test_a_block_holds_its_start_and_not_its_end(ora, dentro):
    assert tower._in(BLOCCO, ora) is dentro


@pytest.mark.parametrize(
    ("campi", "suo"),
    [({}, True), ({"object_name": "M 42"}, False), ({"block": "stelle"}, False),
     ({"at": iso_z(_t(19))}, False)],
)  # fmt: skip
def test_a_frame_is_of_a_block_by_object_kind_and_hour_all_three(campi, suo):
    assert tower._of(BLOCCO, _posa(_t(21), **campi)) is suo


def test_a_row_without_filter_far_down_the_list_takes_its_frames():
    righe = (AskedRow("L", None, 300.0, 1), AskedRow("R", None, 300.0, 1),
             AskedRow("G", None, 300.0, 1), AskedRow(None, None, 60.0, 9))  # fmt: skip
    pose = [_posa(_t(21), filter_name="B", exposure_s=60.0)] * 2
    assert [r.done for r in tower._tally(righe, pose)] == [0, 0, 0, 2]


@pytest.mark.parametrize(
    ("ora", "gradi"),
    [(_t(16), -3.0), (_t(20), 40.0), (_t(20, 30), 45.0), (_t(21, 30), 55.0), (_t(22), 60.0),
     (_t(22, 1), None), (_t(15, 59), None)],
)  # fmt: skip
def test_the_altitude_goes_straight_between_two_points(ora, gradi):
    trovata = tower._altitude(BLOCCO.curve, ora)
    assert trovata == (None if gradi is None else pytest.approx(gradi))


def test_a_frame_begun_as_the_sequence_ends_is_not_another_start():
    fine = _evento(_t(22), "sequenza_finita", outcome="completata")
    assert _carta(_t(22, 10), [_posa(_t(22))], [fine]).state == State.FINISHED
    dopo = [_posa(_t(22, 0, 1))]
    assert _carta(_t(22, 10), dopo, [fine]).state == State.SHOOTING


def test_not_safe_without_a_start_told_is_a_pause_too():
    nuvole = _evento(_t(21), "non_sicuro")
    assert _carta(_t(21, 5), [_posa(_t(20, 50))], [nuvole]).state == State.PAUSED


def test_the_silence_without_an_exposure_is_a_quarter_of_an_hour():
    avvio = _evento(_t(20), "sequenza_avviata")
    assert _carta(_t(20, 15), (), [avvio]).state == State.SHOOTING
    assert _carta(_t(20, 15, 1), (), [avvio]).state == State.SILENT


def test_a_card_alone_shows_the_round_mark(client_vuoto, db_path):
    conn = connect(db_path)
    assert tower.connected(conn, [_carta(_t(21))]) is True
    assert tower.connected(conn, []) is False
    conn.close()


def test_the_whole_card_in_the_site_s_zone():
    """Ogni campo della risposta: un'ora in UTC o un dato perso si vede qui."""
    errore = _evento(_t(20, 30), "dispositivo_scollegato", level="errore", object_name="M 31",
                     instruction="Centra", reason="cavo", device="camera",
                     outcome="boh")  # fmt: skip
    avviso = _evento(_t(20, 40), "di_domani", level="avviso")
    pose = [_posa(_t(20, 10), filter_name="Halfa", exposure_s=600.0),
            _posa(_t(21), hfr_px=2.0, star_count=900, guide_rms_arcsec=0.5, guide_ra_arcsec=0.4,
                  guide_dec_arcsec=0.3, sensor_temp_c=-10.0)]  # fmt: skip
    carta = jsonable_encoder(api_tower._card(_carta(_t(21, 21, 59), pose, [errore, avviso]), None))
    niente = dict.fromkeys(
        (
            "object",
            "instruction",
            "reason",
            "device",
            "outcome",
            "hfr_px",
            "position",
            "clock_error_s",
            "clock_precision_s",
            "clock_vote",
        )
    )
    assert carta == {
        "setup_id": 1, "name": "FRA400", "site": "Casa", "night": "2026-12-12", "tonight": True,
        "state": "silent", "since": None, "heard_at": "2026-12-12T22:05:00+01:00",
        "silent_min": 16, "kind": "oggetto", "object": "M 31",
        "plan": {
            "ends_at": "2026-12-13T00:00:00+01:00",
            "rows": [
                {"filter": "Lum", "passband": "L", "exposure_s": 300, "done": 1, "frames": 10,
                 "percent": 10},
                {"filter": "Halfa", "passband": "HA", "exposure_s": 600, "done": 1, "frames": 5,
                 "percent": 20},
            ],
            "done_s": 900, "planned_s": 6000, "percent": 15,
        },
        "altitude_deg": pytest.approx(53.664, abs=0.001), "flip_at": "2026-12-12T23:00:00+01:00",
        "frames": 2,
        "last_frame": {
            "at": "2026-12-12T22:00:00+01:00", "filter": "Lum", "passband": "L",
            "exposure_s": 300, "hfr_px": 2, "star_count": 900, "guide_rms_arcsec": 0.5,
            "guide_ra_arcsec": 0.4, "guide_dec_arcsec": 0.3, "sensor_temp_c": -10,
            "background_adu": None,
        },
        "next": [
            {"at": "2026-12-12T23:00:00+01:00", "kind": "flip", "object": None},
            {"at": "2026-12-13T06:00:00+01:00", "kind": "end", "object": None},
        ],
        "objects": [{"name": "M 31", "frames": 2, "exposure_s": 900}], "exposure_s": 900,
        "last_error": {
            "at": "2026-12-12T21:30:00+01:00", "kind": "dispositivo_scollegato",
            "level": "errore", "object": "M 31", "instruction": "Centra", "reason": "cavo",
            "device": "camera", "outcome": "boh", "hfr_px": None, "position": None,
            "clock_error_s": None,
            "clock_precision_s": None, "clock_vote": None, "clock_unreliable": [],
        },
        "live": False,
        **dict.fromkeys(("closed_at", "waits_until", "star_lost_at", "exposure", "guide", "focus",
                         "gear", "gear_at", "picture")),
        "last_warning": {**niente, "at": "2026-12-12T21:40:00+01:00", "kind": "di_domani",
                         "clock_unreliable": [],
                         "level": "avviso"},
    }  # fmt: skip


def test_since_when_it_paused_is_in_the_site_s_zone_and_nothing_is_silent():
    carta = api_tower._card(
        _carta(_t(21, 5), [_posa(_t(20, 50))], [_evento(_t(21), "non_sicuro")]), None
    )
    assert (carta.since, carta.silent_min) == ("2026-12-12T22:00:00+01:00", None)


def test_without_a_plan_the_zone_is_home_s_and_the_band_the_filter_s_own():
    c = _carta(_t(21, 6), [_posa(_t(21), passband="L")], plan=None)
    carta = api_tower._card(c, "America/Phoenix")
    assert carta.last_frame and carta.site is None and carta.kind is None
    assert (carta.last_frame.at, carta.last_frame.passband) == ("2026-12-12T14:00:00-07:00", "L")
    assert carta.plan is None


def test_a_filter_the_plan_does_not_name_keeps_its_own_band():
    c = _carta(_t(21, 6), [_posa(_t(21), filter_name="Verde", passband="G")])
    assert api_tower._frame(c, c.frames[0], ROMA).passband == "G"


@pytest.mark.parametrize(("fatti", "percento"), [(0, 0), (99, 99), (120, 100)])
def test_the_block_s_percent_stays_between_nothing_and_all(fatti, percento):
    solo = replace(PIANO, blocks=(replace(BLOCCO, rows=(AskedRow("Lum", "L", 300.0, 100),)),))
    piano = api_tower._plan(_carta(_t(21), [_posa(_t(20, 30))] * fatti, plan=solo), ROMA)
    assert piano is not None and piano.percent == percento


def test_a_block_where_no_frame_fits_is_at_nothing():
    vuoto = replace(PIANO, blocks=(replace(BLOCCO, rows=(AskedRow("Lum", "L", 300.0, 0),)),))
    piano = api_tower._plan(_carta(_t(21), plan=vuoto), ROMA)
    assert piano is not None and (piano.percent, piano.rows[0].percent) == (0, 0)


def test_tonight_is_the_home_s(client_vuoto, db_path, monkeypatch):
    """Le 3 UTC a Roma sono ancora la notte prima; in Nuova Zelanda e' gia' quella dopo."""
    viste = []
    monkeypatch.setattr(tower, "cards", lambda _c, when: viste.append(when.tonight) or [])
    for lat, lon, fuso in ((45.5, 11.5, ROMA), (-36.8, 174.8, "Pacific/Auckland")):
        casa = Site(1, "Casa", lat, lon, fuso, None)
        api_tower._cards(None, "2026-12-12T03:00:00.000Z", casa)  # type: ignore[arg-type]
    assert viste == ["2026-12-11", "2026-12-12"]


def test_the_charts_of_a_block_are_placed_on_the_plan_s_night():
    pose = [_posa(_t(20, 30), hfr_px=2.0, guide_ra_arcsec=0.4), _posa(_t(21), guide_dec_arcsec=0.8)]
    g = tower_charts.charts(_carta(_t(21, 6), pose), ROMA)
    assert g.altitude is not None
    assert [(p.at, p.x, p.value) for p in g.altitude.points] == [
        (iso_z(_t(16)), 0.0, 0.0), (iso_z(_t(20)), pytest.approx(4 / 14), 40.0),
        (iso_z(_t(22)), pytest.approx(6 / 14), 60.0)]  # fmt: skip
    assert (g.altitude.points[1].y, g.altitude.last) == (pytest.approx(50 / 90), None)
    assert (g.limit_y, g.limit_deg) == (pytest.approx(2 / 3), 30.0)
    assert (g.shot_from, g.shot_to) == (pytest.approx(4 / 14), pytest.approx(5.1 / 14))
    assert (g.now_x, g.flip_x) == (pytest.approx(5.1 / 14), pytest.approx(6 / 14))
    # one axis told alone is enough to leave the total out, and the scale is of both
    assert g.guide is None and g.guide_ra is not None and g.guide_dec is not None
    assert g.guide_ra.top == g.guide_dec.top == pytest.approx(0.8 * 1.15)
    assert [p.at for p in g.guide_ra.points] == [f.at for f in pose]


def test_a_block_longer_than_the_night_drawn_stays_inside_it():
    lungo = replace(BLOCCO, start=iso_z(_t(15)), end=iso_z(_t(31)))
    piano = replace(PIANO, blocks=(lungo,))
    g = tower_charts.charts(_carta(_t(30, 30), [_posa(_t(30))], plan=piano), ROMA)
    assert (g.shot_from, g.shot_to, g.now_x) == (0.0, 1.0, None)


def test_out_of_a_block_only_the_frames_are_drawn_and_a_night_over_has_no_now():
    fine = _evento(_t(24), "sequenza_finita", outcome="completata")
    pose = [_posa(_t(21), guide_rms_arcsec=0.5), _posa(_t(22), guide_rms_arcsec=1.0)]
    g = tower_charts.charts(_carta(_t(24, 5), pose, [fine]), ROMA)
    assert (g.altitude, g.limit_y, g.limit_deg, g.shot_from, g.shot_to, g.flip_x, g.now_x) == (
        None,) * 7  # fmt: skip
    assert g.guide is not None
    assert (g.guide.bottom, g.guide.top) == (0.0, pytest.approx(1.15))


@pytest.mark.parametrize(
    ("valori", "zero", "fondo", "cima"),
    [([2.0, 4.0], False, 1.7, 4.3), ([2.0, 4.0], True, 0.0, 4.6), ([2.0], False, 1.7, 2.3),
     ([0.0], True, 0.0, 0.15)],
)  # fmt: skip
def test_a_scale_has_room_over_and_under_and_is_never_flat(valori, zero, fondo, cima):
    g = tower_charts._chart([("a", 0.5, v) for v in valori], zero=zero)
    assert g is not None
    assert (g.bottom, g.top) == (pytest.approx(fondo), pytest.approx(cima))


def test_without_a_plan_the_axis_runs_from_hour_to_hour_inside_the_night():
    """Dalle 12 alle 12 di casa: la mezza ora prima e' della notte prima."""
    dentro = [_posa(_t(11)), _posa(_t(19, 30, 12) + dt.timedelta(milliseconds=345)),
              _posa(_t(21, 59, 59) + dt.timedelta(milliseconds=999))]  # fmt: skip
    fuori = [_posa(_t(10, 59)), _posa(_t(35))]
    asse = tower_charts._axis(_carta(_t(22), [*dentro, *fuori], plan=None), ROMA)
    assert (asse.start, asse.span) == (_t(11), dt.timedelta(hours=11))
    asse = tower_charts._axis(_carta(_t(22), dentro[1:], plan=None), ROMA)
    assert (asse.start, asse.span) == (_t(19), dt.timedelta(hours=3))


def test_the_charts_read_the_night_in_the_site_s_zone():
    """Le 11:30 UTC sono dopo mezzogiorno a Roma: un frame di questa notte."""
    c = _carta(_t(22), [_posa(_t(11, 30), hfr_px=2.0), _posa(_t(12), hfr_px=3.0)], plan=None)
    g = tower_charts.charts(c, ROMA)
    assert g.hfr is not None and [p.x for p in g.hfr.points] == [0.25, 0.5]


def test_one_axis_alone_leaves_the_total_out():
    c = _carta(_t(21, 6), [_posa(_t(21), guide_rms_arcsec=0.5, guide_ra_arcsec=0.4)])
    g = tower_charts.charts(c, ROMA)
    assert (g.guide, g.guide_dec) == (None, None) and g.guide_ra is not None


def test_when_the_last_block_ends_the_night_closes():
    pose = [_posa(_t(22, 50))]
    assert _carta(_t(22, 59, 59), pose).state == State.SHOOTING
    assert _carta(_t(23), pose).state == State.CLOSING


def test_the_diary_dates_an_object_from_its_first_frame():
    pose = [_posa(_t(20)), _posa(_t(21)), _posa(_t(22), object_name=None)]
    prima = Entry(pose[0].at, pose[0].arrived_at, tower.OBJECT, object_name="M 31")
    assert tower._diary(pose, []) == [prima]


def test_a_night_without_frames_is_drawn_from_noon_to_noon():
    asse = tower_charts._axis(_carta(_t(22), plan=None), ROMA)
    assert (asse.start, asse.span) == (_t(11), dt.timedelta(hours=24))


def test_the_hours_are_whole_on_the_clock_of_a_half_hour_zone():
    asse = tower_charts._Axis(_t(12, 10, 7), _t(18))
    ore = tower_charts._hours(asse, "Asia/Kolkata")
    assert [h.at for h in ore] == ["2026-12-12T19:00:00+05:30", "2026-12-12T21:00:00+05:30",
                                   "2026-12-12T23:00:00+05:30"]  # fmt: skip


def test_the_hours_follow_the_clock_the_night_it_changes():
    """25 ottobre 2026, Roma: le 03 tornano 02."""
    inizio = dt.datetime(2026, 10, 24, 20, tzinfo=dt.UTC)
    asse = tower_charts._Axis(inizio, inizio + dt.timedelta(hours=8))
    assert [h.at[11:] for h in tower_charts._hours(asse, ROMA)] == [
        "23:00:00+02:00", "01:00:00+02:00", "03:00:00+01:00", "05:00:00+01:00"]  # fmt: skip


@pytest.fixture
def notte(client_vuoto, db_path, monkeypatch):
    """Una notte vera del piano, coi tempi del setup scritti."""
    for modulo in ("api", "spine"):
        monkeypatch.setattr(f"astrolog.{modulo}.night_plan.now_iso", lambda: iso_z(_t(15)))
    conn = connect(db_path)
    for nome, banda in (("L", "L"), ("Ha", "HA")):
        conn.execute(
            "INSERT INTO filters(name, passband, created_at) VALUES(?, ?, 'ora')", (nome, banda)
        )
    luogo(conn)
    rig, key = setup(conn)
    tempi = {"slew_s": 180, "focus_s": 60, "filter_s": 60, "download_s": 3, "dither_s": 20}

    def fa(**altri):
        night_setup.write(conn, key, {**tempi, **altri})
        site = home_site(conn)
        assert site is not None
        n, _ = api_night_plan.asked_night(conn, key, site, None)
        return n, night_plan.for_plugin(conn, n)

    yield conn, rig, key, fa
    conn.close()


def _congela(conn, rig, n, salvato, *, ruota=True):
    asked_plan.write(conn, rig, n, salvato, None, ruota, iso_z(_t(15)))
    piano = asked_plan.of(conn, rig, "2026-12-12")
    assert piano is not None
    return piano


def test_the_plan_kept_is_the_night_s_own(notte):
    conn, rig, key, fa = notte
    p = progetto(conn, key, M31, slug="m-31")
    riga(conn, p, "l", 20)
    riga(conn, p, "ha", 10)
    n, salvato = fa(flip_pause_min=0, flip_after_min=0, flip_max_min=5)
    piano = _congela(conn, rig, n, salvato)
    assert (piano.setup_id, piano.site, piano.timezone, piano.night_date, piano.asked_at) == (
        rig, n.site.name, ROMA, "2026-12-12", iso_z(_t(15)))  # fmt: skip
    asse = night_timeline.axis(n)
    assert asse is not None and piano.axis == (iso_z(asse[0]), iso_z(asse[1]))
    (b,) = piano.blocks
    assert (b.curve[0][0], b.curve[-1][0]) == piano.axis
    assert all(round(gradi, 1) == gradi for _, gradi in b.curve)
    assert any(gradi % 1 for _, gradi in b.curve)
    assert [r.passband for r in b.rows] == ["L", "HA"]
    # senza minuti dopo il meridiano il flip e' al transito
    (c,) = n.candidates
    assert c.transit is not None and b.flip_at == iso_z(c.transit)


@pytest.mark.parametrize("ruota", [True, False])
def test_the_frames_kept_are_those_the_page_counts(notte, ruota):
    """Il cambio filtro costa tempo solo con la ruota; senza, una riga per posa."""
    conn, rig, key, fa = notte
    p = progetto(conn, key, NGC7000, slug="ngc-7000")
    riga(conn, p, "l", 20, 120.0)
    riga(conn, p, "r", 20, 120.0)
    riga(conn, p, "ha", 10, 300.0)
    n, salvato = fa()
    vista = _righe_della_pagina(n, salvato, ruota)
    (b,) = _congela(conn, rig, n, salvato, ruota=ruota).blocks
    contati = [(r["exposure_s"], r["frames"]) for r in vista]
    if ruota:
        assert [(r.exposure_s, r.frames) for r in b.rows] == contati
        return
    per_posa = {s: sum(k for t, k in contati if t == s) for s, _ in contati}
    assert [(r.filter, r.passband, r.exposure_s, r.frames) for r in b.rows] == [
        (None, None, s, k) for s, k in per_posa.items()]  # fmt: skip


def _righe_della_pagina(n, salvato, ruota):
    """Le righe contate del solo blocco, come le mostra la pagina del piano."""
    (b,) = night_answer.page(n, salvato, ruota)["blocks"]
    return b["count"]["rows"]


def test_a_night_with_nothing_to_draw_is_kept_without_curves(notte, monkeypatch):
    conn, rig, key, fa = notte
    p = progetto(conn, key, M31, slug="m-31")
    riga(conn, p, "l", 20)
    n, salvato = fa()
    monkeypatch.setattr(night_timeline, "axis", lambda _n: None)
    piano = _congela(conn, rig, n, salvato)
    assert piano.axis is None and [b.curve for b in piano.blocks] == [()]


def test_a_night_without_dark_is_kept_without_its_end(notte):
    conn, rig, _, fa = notte
    n, _ = fa()
    senza = replace(n, sky=replace(n.sky, frame=replace(n.sky.frame, start=None, end=None)))
    piano = _congela(conn, rig, senza, night_plan.Saved((), None, iso_z(_t(15)), None))
    assert (piano.ends_at, piano.blocks) == (None, ())


def _stato(quando, **campi):
    return SentStatus.model_validate(campi).status(1, iso_z(quando))


CHIUSO = "nina_chiuso"


@pytest.mark.parametrize(
    ("pose", "altri", "piano", "vivo", "chiuso"),
    [((), (), None, None, True), ((), (), PIANO, None, True),
     ((), (), replace(PIANO, asked_at=iso_z(_t(22, 1))), None, False),
     ([_posa(_t(22, 1))], (), None, None, False),
     ([_posa(_t(22, 1))], (), None, _t(21), False),
     ([_posa(_t(22))], (), None, _t(22), True),
     ((), [_evento(_t(22, 1), "sequenza_avviata")], None, None, False),
     ((), (), None, _t(22, 1), False)],
)  # fmt: skip
def test_nina_is_closed_until_something_comes_after(pose, altri, piano, vivo, chiuso):
    eventi = [_evento(_t(22), CHIUSO), *altri]
    trovato = tower._closing(pose, eventi, piano, _stato(vivo) if vivo else None)
    assert (trovato is not None) is chiuso


@pytest.mark.parametrize(
    ("campi", "pose", "piano", "stato"),
    [({"fase": "in_corso", "oggetto": "M 31"}, (), None, State.SHOOTING),
     ({"fase": "in_corso"}, (), None, None), ({"fase": "attesa"}, (), None, State.WAITING),
     ({"fase": "ferma"}, (), PIANO, State.READY), ({"fase": "ferma"}, (), None, State.IDLE),
     ({"fase": "ferma"}, [_posa(_t(21))], None, None),
     ({"fase": "ferma"}, [_posa(_t(20, 59))], None, State.STOPPED),
     ({"fase": "di_domani"}, [_posa(_t(20, 59))], None, None)],
)  # fmt: skip
def test_what_a_status_says_by_itself(campi, pose, piano, stato):
    assert tower._live_state(pose, (), piano, _stato(_t(21), **campi)) == stato
