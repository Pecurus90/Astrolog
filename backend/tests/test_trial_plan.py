"""Il piano della prova dei tempi (notte-col-plugin.md par. 8, 44.5.2.4): `notte: prova` sulla rotta
del piano; dove punta, quando comincia, il flip, e perche' a volte non c'e' niente da fare."""

import datetime as dt
import json

import numpy as np
import pytest

from astrolog.api import night_plan as api_night_plan
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.ephemeris import bodies
from astrolog.ephemeris.many import fixed_altaz_many
from astrolog.ephemeris.sun import Sky, SkyBand
from astrolog.site_of import home_site
from astrolog.spine import night_frame, night_setup, night_sky, trial_plan
from astrolog.spine.night_plan import NightKind
from astrolog.spine.night_setup import NightSetup
from astrolog.units import angular_separations_deg
from conftest import one
from group_bench import luogo
from night_bench import nella_ruota, setup

PIANO = "/api/v1/stanotte/piano"
QUI = (45.5455, 11.5354)
FLIP = {"flip_pausa_prima_min": 2, "flip_minuti_dopo": 5, "flip_minuti_max": 10}
RUOTA = nella_ruota("L", "R", "G", "B", "Ha", "OIII", "SII")


class Banco:
    """La rotta all'ora che si vuole."""

    def __init__(self, client, conn, monkeypatch):
        self.client, self.conn = client, conn
        self.monkeypatch = monkeypatch
        self.rig, self.key = setup(conn)
        conn.commit()

    def muro(self, punti):
        """Il bordo basso del sito, [azimut, altezza]."""
        bordi = json.dumps({"floor": punti, "ceiling": None})
        self.conn.execute("UPDATE sites SET horizon_window_json = ?", (bordi,))

    def chiedi(self, adesso="2026-12-12T15:00:00.000Z", nina=None, **corpo):
        self.monkeypatch.setattr("astrolog.api.night_plan.now_iso", lambda: adesso)
        nina = {"filtri": RUOTA, **FLIP} if nina is None else nina
        nina = {"lat": QUI[0], "lon": QUI[1], **nina}
        chiesto = {"notte": "prova", "setup_id": self.rig, "nina": nina, **corpo}
        r = self.client.post(PIANO, json=chiesto)
        assert r.status_code == 200, r.text
        return r.json()


@pytest.fixture
def banco(client_vuoto, db_path, monkeypatch):
    conn = connect(db_path)
    luogo(conn)
    yield Banco(client_vuoto, conn, monkeypatch)
    conn.close()


def _t(testo):
    t = dt.datetime.fromisoformat(testo)
    assert t.utcoffset() is not None  # senza fuso il plugin rifiuta il piano
    return t


def _cielo(blocco, istanti, qui=QUI):
    return fixed_altaz_many(
        np.array([blocco["ra_deg"]]), np.array([blocco["dec_deg"]]), istanti, *qui
    )


def _minuti(blocco):
    a, z = _t(blocco["inizio"]), _t(blocco["fine"])
    return [a + dt.timedelta(minutes=k) for k in range(int((z - a).total_seconds() // 60) + 1)]


def _sole(istante, qui=QUI):
    return bodies.body_altitudes("sun", [istante], *qui)[0]


def test_the_shape_is_the_one_agreed_with_the_plugin(banco):
    """Senza progetti aperti: la prova si fa prima di tutto il resto."""
    piano = banco.chiedi()
    assert set(piano) == {"notte", "blocchi", "flat", "flat_cielo", "avvisi"}
    notte = piano["notte"]
    assert set(notte) == {
        "tipo", "night_id", "inizio", "fine", "sole_max_deg", "dither_n", "camera", "limite_guida",
    }  # fmt: skip
    assert (notte["tipo"], notte["night_id"], notte["dither_n"]) == ("prova", "2026-12-12", 5)
    assert notte["sole_max_deg"] == -12
    assert (notte["camera"], notte["limite_guida"], piano["flat_cielo"]) == (None, None, None)
    assert piano["flat"] is False
    assert piano["avvisi"] == []
    assert [(b["tipo"], b["nome"], b["progetto_id"], b["flip"]) for b in piano["blocchi"]] == [
        ("prova", "Prova 1", None, False),
        ("prova", "Prova 2", None, False),
        ("prova", "Prova 3", None, True),
    ]
    assert set(piano["blocchi"][0]) == {
        "tipo", "progetto_id", "nome", "ra_deg", "dec_deg", "inizio", "fine", "flip",
    }  # fmt: skip


def test_it_starts_in_the_dark_and_its_blocks_follow_each_other(banco):
    piano = banco.chiedi()
    notte, blocchi = piano["notte"], piano["blocchi"]
    inizio = _t(notte["inizio"])
    assert -12.6 < _sole(inizio) < -12
    ore = [inizio, *(_t(b[k]) for b in blocchi for k in ("inizio", "fine")), _t(notte["fine"])]
    assert ore == sorted(ore)
    assert ore[-1] == ore[-2]
    assert ore[1] - ore[0] == dt.timedelta(seconds=150)  # tetto e unpark
    assert dt.timedelta(minutes=25) < ore[-1] - ore[0] < dt.timedelta(minutes=45)


def test_asked_in_the_night_it_starts_in_a_few_minutes(banco):
    notte = banco.chiedi("2026-12-12T21:30:20.000Z")["notte"]
    assert _t(notte["inizio"]) == _t("2026-12-12T21:36:00Z")
    domani = banco.chiedi("2026-12-12T21:30:20.000Z", night_id="2026-12-13")["notte"]
    assert domani["night_id"] == "2026-12-13"
    assert _t(domani["inizio"]) > _t("2026-12-13T16:00:00Z")


def test_every_pointing_stays_above_the_minimum_and_inside_the_site_s_edges(banco):
    muro = [[az, 50 if 60 <= az <= 170 else 0] for az in range(0, 361, 10)]
    banco.muro(muro)
    banco.conn.commit()
    blocchi = banco.chiedi()["blocchi"]
    assert len(blocchi) == 3
    for b in blocchi:
        cielo = _cielo(b, _minuti(b))
        assert cielo.alt.min() > 30
        assert cielo.alt.max() < 80
        dietro = (cielo.az >= 60) & (cielo.az <= 170)
        assert not (dietro & (cielo.alt <= 50)).any()


def test_the_last_one_meets_its_real_flip_minutes_after_the_slew(banco):
    ultimo = banco.chiedi()["blocchi"][-1]
    inizio, fine = _t(ultimo["inizio"]), _t(ultimo["fine"])
    # 3 min di puntamento e 2 di margine, poi la pausa: al meridiano
    transito = inizio + dt.timedelta(minutes=7)
    assert abs(float(_cielo(ultimo, [transito]).ha[0, 0])) < 0.02
    # N.I.N.A. gira 5 min dopo; restano i 5 del flip e 2 di margine
    assert fine == transito + dt.timedelta(minutes=12)


def test_the_first_pointings_never_come_near_a_flip(banco):
    for b in banco.chiedi()["blocchi"][:2]:
        assert np.abs(_cielo(b, _minuti(b)).ha).min() > 20


def test_the_slews_are_real_ones_of_two_lengths(banco):
    a, b, c = banco.chiedi()["blocchi"]
    corto, lungo = (
        float(angular_separations_deg(x["ra_deg"], x["dec_deg"], y["ra_deg"], y["dec_deg"]))
        for x, y in ((a, b), (b, c))
    )
    assert 15 <= corto < lungo - 10


def test_times_longer_than_usual_make_room(banco):
    """Un numero scritto o misurato piu' lungo della partenza vince; il tetto a 0 non c'e'."""
    corta = banco.chiedi()
    banco.conn.execute(
        "INSERT INTO rig_night (rig_key, slew_s, open_s, flip_s) VALUES (?, 300, 0, 900)"
        " ON CONFLICT (rig_key) DO UPDATE SET slew_s = 300, open_s = 0, flip_s = 900",
        (banco.key,),
    )
    banco.conn.commit()
    lunga = banco.chiedi()
    notte, blocchi = lunga["notte"], lunga["blocchi"]
    assert _t(blocchi[0]["inizio"]) - _t(notte["inizio"]) == dt.timedelta(seconds=30)

    def dura(b):
        return (_t(b["fine"]) - _t(b["inizio"])).total_seconds()

    piu = [dura(b) - dura(a) for a, b in zip(corta["blocchi"], blocchi, strict=True)]
    assert piu == [120, 120, 120 + 600]


def test_each_filter_of_the_wheel_has_its_time(banco):
    def dura(filtri):
        b = banco.chiedi(nina={**FLIP, "filtri": filtri})["blocchi"][0]
        return (_t(b["fine"]) - _t(b["inizio"])).total_seconds()

    assert dura(RUOTA) - dura([]) == 7 * 15


def test_without_the_flip_s_numbers_nothing_flips_and_it_is_said(banco):
    piano = banco.chiedi(nina={"filtri": RUOTA})
    assert [b["flip"] for b in piano["blocchi"]] == [False] * 3
    assert piano["avvisi"] == [trial_plan.Word.FLIP_UNKNOWN]


def test_a_covered_meridian_leaves_the_flip_out(banco):
    """Muro alto a sud e a nord: resta l'est e l'ovest."""
    muro = [[az, 85 if min(az, 360 - az) <= 40 or 140 <= az <= 220 else 0] for az in range(361)]
    banco.muro(muro)
    banco.conn.commit()
    piano = banco.chiedi()
    assert piano["blocchi"]
    assert not any(b["flip"] for b in piano["blocchi"])
    assert piano["avvisi"] == [trial_plan.Word.NO_ROOM_TO_FLIP]


def test_a_sky_all_covered_has_no_trial(banco):
    banco.muro([[0, 85], [360, 85]])
    banco.conn.commit()
    piano = banco.chiedi()
    assert piano["blocchi"] == []
    assert (piano["notte"]["inizio"], piano["notte"]["fine"]) == (None, None)
    assert piano["avvisi"] == [trial_plan.Word.COVERED]


def test_too_near_the_dawn_there_is_no_trial(banco):
    """Alle 6:45 il Sole sta per salire oltre i -6 gradi."""
    piano = banco.chiedi("2026-12-13T05:45:00.000Z")
    assert piano["blocchi"] == []
    assert piano["avvisi"] == [trial_plan.Word.NO_DARK]


def test_a_night_never_dark_uses_the_twilight_it_has(banco):
    """Edimburgo a giugno: il Sole non scende sotto i -12."""
    edimburgo = (55.95, -3.19)
    banco.conn.execute(
        "UPDATE sites SET latitude = ?, longitude = ?, timezone = 'Europe/London'", edimburgo
    )
    banco.conn.commit()
    piano = banco.chiedi("2026-06-21T15:00:00.000Z", {"filtri": RUOTA, **FLIP})
    assert piano["notte"]["sole_max_deg"] == -6
    assert piano["blocchi"]
    for ora in (piano["notte"]["inizio"], piano["notte"]["fine"]):
        assert _sole(_t(ora), edimburgo) < -6


def test_the_midnight_sun_has_no_trial(banco):
    banco.conn.execute("UPDATE sites SET latitude = 69.65, longitude = 18.96")
    banco.conn.commit()
    piano = banco.chiedi("2026-06-21T15:00:00.000Z")
    assert piano["blocchi"] == []
    assert trial_plan.Word.NO_DARK in piano["avvisi"]


def test_the_moon_is_kept_away(banco):
    """Luna piena del 24 dicembre 2026, alta: 60 gradi come la banda stretta. Al meridiano non ci
    sono, e il flip prende il punto piu' lontano."""
    lontane = []
    for b in banco.chiedi("2026-12-24T21:00:00.000Z")["blocchi"]:
        ra, dec, _ = bodies.astrometric("moon", [_t(b["inizio"])], QUI).radec()
        lontana = angular_separations_deg(ra.degrees, dec.degrees, b["ra_deg"], b["dec_deg"])
        lontane.append(float(lontana[0]))
    assert min(lontane[:2]) > 58
    assert lontane[2] > 43
    assert b["flip"]


def test_the_trial_is_no_plan_of_the_night(banco):
    banco.chiedi()
    assert one(banco.conn, "SELECT COUNT(*) FROM night_plans") == 0
    assert one(banco.conn, "SELECT COUNT(*) FROM asked_plans") == 0
    assert one(banco.conn, "SELECT flip_after_min FROM rig_night") == 5  # il profilo si tiene


def test_the_night_plan_keeps_its_own_shape(banco):
    r = banco.client.post(PIANO, json={"notte": "ricerca", "setup_id": banco.rig})
    assert r.status_code == 200, r.text
    assert "avvio" in r.json()["notte"]


@pytest.mark.parametrize("tipo", [NightKind.DEEPSKY, NightKind.RESEARCH])
@pytest.mark.parametrize("al_cielo", [True, False])
def test_both_night_plans_are_told_whether_the_sky_flats_will_run(banco, tipo, al_cielo):
    night_setup.write(banco.conn, banco.key, {"flat_on": True})
    sito = home_site(banco.conn)
    assert sito is not None
    n, _ = api_night_plan.asked_night(banco.conn, banco.key, sito, None, al_cielo, tipo)
    assert (n.kind, n.sky.frame.flats is not None) == (tipo, al_cielo)


@pytest.mark.parametrize(
    "night_id,codice", [("ieri", "notte_non_valida"), ("2026-12-01", "notte_passata")]
)
def test_a_wrong_night_is_refused_as_for_the_plan(banco, night_id, codice):
    banco.monkeypatch.setattr("astrolog.api.night_plan.now_iso", lambda: "2026-12-12T15:00:00.000Z")
    corpo = {"notte": "prova", "setup_id": banco.rig, "night_id": night_id}
    r = banco.client.post(PIANO, json=corpo)
    assert (r.status_code, r.json()["detail"]["code"]) == (422, codice)


def test_the_steps_follow_the_setup_s_numbers():
    """Senza ruota ne' flip: tetto e unpark, il primo blocco, due puntamenti."""
    minuti = [
        tuple(x.total_seconds() for x in span)
        for span in trial_plan.schedule(NightSetup(), 0, flip=False).spans
    ]
    primo = 180 + 300 + 240 + 5 * 45
    assert minuti == [
        (150, 150 + primo),
        (150 + primo, 150 + primo + 240),
        (150 + primo + 240, 150 + primo + 480),
    ]


def test_a_flip_at_once_has_no_minutes_of_its_own():
    """Pausa e minuti dopo a zero: il meridiano, il flip, il margine; poi park e tetto."""
    zero = NightSetup(flip_pause_min=0, flip_after_min=0, flip_max_min=0)
    passi = trial_plan.schedule(zero, 0, flip=True)
    inizio, fine = passi.spans[-1]
    assert passi.transit == inizio + dt.timedelta(seconds=180 + 120)
    assert fine == passi.transit + dt.timedelta(seconds=300 + 120)
    assert passi.closed == fine + dt.timedelta(seconds=60 + 120)


SERA = dt.datetime(2026, 12, 12, 17, 0, 30, 5, dt.timezone(dt.timedelta(hours=1)))
MINUTO = dt.timedelta(minutes=1)


def _notte(ore):
    """Un cielo sotto i -12 gradi dalle 17:00:30 per tante ore."""
    return [SkyBand(SERA, SERA + dt.timedelta(hours=ore), Sky.ASTRONOMICAL)]


def test_it_starts_on_a_whole_minute_and_leaves_one_before_the_sun():
    presto = SERA - dt.timedelta(hours=3)
    inizio, sole = trial_plan._start(_notte(1), presto, 30 * MINUTO)
    assert (inizio.isoformat(), sole) == ("2026-12-12T16:01:00+00:00", -12)
    assert inizio.tzinfo is dt.UTC  # non il fuso del computer, che puo' avere le stesse ore
    alba = SERA + dt.timedelta(hours=1)
    giusta = alba - MINUTO - inizio
    assert trial_plan._start(_notte(1), presto, giusta) == (inizio, -12)
    assert trial_plan._start(_notte(1), presto, giusta + dt.timedelta(seconds=1)) is None


def _dove(banco, adesso):
    """Il sito, le preferenze e il cielo di quella notte."""
    sito = home_site(banco.conn)
    notte = night_frame.frame(sito, "2026-12-24", NightSetup())
    return night_sky.Where(night_sky.night_sky(sito, notte), sito, config.read(banco.conn)), adesso


LUNA_ALTA = dt.datetime(2026, 12, 24, 22, 0, tzinfo=dt.UTC)


def test_the_points_stand_at_their_hour_angle_the_equator_first(banco):
    dove, adesso = _dove(banco, LUNA_ALTA)
    punti = trial_plan._points(dove.site, (-30, 45), (-60, 10, 0), adesso)
    assert punti[1].tolist() == [0, 0, 10, 10, -60, -60]
    ora = fixed_altaz_many(punti[0], punti[1], [adesso], *QUI).ha[0]
    assert ora == pytest.approx([-30, 45] * 3, abs=1e-3)


def test_a_point_that_sets_in_the_last_minute_is_out(banco):
    dove, adesso = _dove(banco, LUNA_ALTA)
    fine = adesso + MINUTO
    griglia = np.stack([np.arange(0, 360, 0.05), np.zeros(7200)])
    alte = fixed_altaz_many(griglia[0], griglia[1], [adesso, fine], *QUI).alt
    scende = (alte[0] > 30) & (alte[1] < 30)
    assert scende.any()
    assert not trial_plan._free(dove, griglia[:, scende], adesso, fine).size
    assert trial_plan._free(dove, griglia[:, scende], adesso - 3 * MINUTO, adesso).size


def test_far_from_the_moon_keeps_the_order_else_the_farthest_first(banco):
    dove, adesso = _dove(banco, LUNA_ALTA)
    i = dove.sky.index(adesso)
    luna = np.array([[dove.sky.moon_ra[i]], [0.0]])
    lontani = luna + np.array([[70.0, 110.0, 5.0], [0.0, 0.0, 0.0]])
    assert (trial_plan._off_the_moon(dove, lontani, adesso) == lontani[:, :2]).all()
    vicini = luna + np.array([[5.0, 25.0, 15.0], [0.0, 0.0, 0.0]])
    assert (trial_plan._off_the_moon(dove, vicini, adesso) == vicini[:, [1, 2, 0]]).all()


@pytest.mark.parametrize(
    "ra,scelto",
    [([40.0, 58.0, 25.0], 25.0), ([10.0, 85.0], None), ([10.0, 45.0], 45.0), ([80.0, 20.0], 20.0)],
)
def test_the_middle_one_is_a_short_slew_then_a_long_one(ra, scelto):
    """Sull'equatore, dal punto 0 al punto 90: 30 gradi e 60, mai sotto 15."""
    punti = np.array([ra, [0.0] * len(ra)])
    primo, ultimo = np.array([[0.0], [0.0]]), np.array([[90.0], [0.0]])
    trovato = trial_plan._between(punti, primo, ultimo)
    assert trovato[0].tolist() == ([] if scelto is None else [scelto])


def test_a_slew_shorter_than_wanted_is_no_better():
    """A 60 gradi dall'ultimo tutti e due: 30 dal primo vince su 16."""
    punti = np.array([[1.333, 5.105], [15.95, 29.6]])
    primo, ultimo = np.array([[0.0], [0.0]]), np.array([[60.0], [0.0]])
    assert trial_plan._between(punti, primo, ultimo)[0].tolist() == [5.105]


def test_only_the_meridian_free_has_no_trial(banco):
    """Il primo blocco non ha posto: nessuna prova, anche se il flip lo avrebbe."""
    muro = [[az, 0 if 165 <= az <= 195 else 85] for az in range(361)]
    banco.muro(muro)
    banco.conn.commit()
    piano = banco.chiedi()
    assert (piano["blocchi"], piano["avvisi"]) == ([], [trial_plan.Word.COVERED])


def test_a_flip_too_long_for_what_is_left_of_the_night_is_left_out(banco):
    """Alle 5 restano meno di due ore di buio: la pausa di un'ora non ci sta, il resto si'."""
    lungo = {"flip_pausa_prima_min": 90, "flip_minuti_dopo": 5, "flip_minuti_max": 10}
    piano = banco.chiedi("2026-12-13T04:00:00.000Z", {"filtri": RUOTA, **lungo})
    assert len(piano["blocchi"]) == 3
    assert piano["avvisi"] == [trial_plan.Word.NO_ROOM_TO_FLIP]


def test_a_wheel_not_said_is_the_setup_s(banco):
    """Senza `nina.filtri` contano i 7 posti della ruota in Attrezzatura; senza ruota, nessuno."""

    def dura(b):
        return (_t(b["fine"]) - _t(b["inizio"])).total_seconds()

    primo = 180 + 300 + 240 + 5 * 45
    assert dura(banco.chiedi(nina=dict(FLIP))["blocchi"][0]) == primo + 7 * 15
    senza, _ = setup(banco.conn, ruota=None, ottica="Askar 103", camera="ASI294MC", colore=True)
    banco.conn.commit()
    assert dura(banco.chiedi(nina=dict(FLIP), setup_id=senza)["blocchi"][0]) == primo


def test_a_trial_asked_before_sunrise_uses_the_dark_that_is_left(banco):
    """Fine un'ora prima dell'alba astronomica: alle 5:30 la notte e' ancora quella."""
    night_setup.write(banco.conn, banco.key, {"end_event": "astronomical", "end_offset_min": -60})
    banco.conn.commit()
    piano = banco.chiedi("2026-12-13T04:30:00.000Z")
    assert (piano["notte"]["night_id"], len(piano["blocchi"])) == ("2026-12-12", 3)


def test_the_coordinates_are_rounded(banco):
    for b in banco.chiedi()["blocchi"]:
        assert b["ra_deg"] == round(b["ra_deg"], 4)
