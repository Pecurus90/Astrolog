"""L'orbita di un oggetto del registro (passo 44.6.1.7, ricerca-registro.md): gli elementi dal JPL
SBDB, il Sistema solare visto dall'alto. Le distanze vere sono di JPL Horizons."""

import datetime as dt
import math
import urllib.parse
from types import SimpleNamespace

import numpy as np
import pytest

from astrolog.api import orbits, research_orbit
from astrolog.db.connect import connect
from astrolog.ephemeris import bodies, from_above, minor
from astrolog.ephemeris.mpc import Kind, Orbit
from astrolog.research import checks, elements, register
from astrolog.research.elements import OrbitState
from group_bench import luogo
from test_research_binaries import _http
from test_research_reports import COLONNE, STELLA, aavso

ORA = dt.datetime(2026, 12, 26, 23, 58, 50, 880000, tzinfo=dt.UTC)
ROTTA = "/api/v1/research/register/objects"
NON_C_E = {"message": "specified object was not found", "code": "200"}
# Gli elementi del JPL SBDB, com'erano il 26/12/2026.
EROS = {
    "epoch": "2461200.5", "moid": ".148798", "class": "AMO", "e": ".2228779627700761",
    "q": "1.133233327946397", "i": "10.82854410314273", "om": "304.2679713350896",
    "w": "178.9181319135911", "tp": "2461088.813494039683", "H": "10.40", "diameter": "16.84",
}  # fmt: skip
TSUCHINSHAN = {
    "epoch": "2460448.5", "moid": ".275055", "class": "HYP", "e": "1.000095368540586",
    "q": ".3914300748355564", "i": "139.112109080566", "om": "21.55947897244586",
    "w": "308.4917649633916", "tp": "2460581.240845175775",
}  # fmt: skip
YR4 = {
    "epoch": "2461200.5", "moid": ".00274808", "class": "APO", "e": ".6613330031901985",
    "q": ".8520824530171806", "i": "3.408056116054586", "om": "271.3669515560151",
    "w": "134.3664504369954", "tp": "2460636.816608526811", "H": "23.93",
}  # fmt: skip


def _detto(o, pha=False):
    """La risposta di SBDB."""
    nomi = ("e", "q", "i", "om", "w", "tp")
    return {
        "object": {"orbit_class": {"code": o["class"], "name": "x"}, "pha": pha},
        "orbit": {
            "epoch": o["epoch"], "moid": o["moid"],
            "elements": [{"name": n, "value": o[n]} for n in nomi],
        },
        "phys_par": [{"name": n, "value": o[n]} for n in ("H", "diameter") if n in o],
    }  # fmt: skip


def _orbita(o):
    e = elements.read(_detto(o))
    assert e is not None
    return Orbit(
        "x", "", Kind.ASTEROID, e.q_au, e.e, e.perihelion_arg_deg, e.node_deg, e.incl_deg,
        e.perihelion_jd, e.epoch_jd, True, None, None,
    )  # fmt: skip


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    c.commit()
    yield c
    c.close()


@pytest.fixture
def jpl(monkeypatch):
    """I nomi chiesti; `dice` cambia la risposta."""
    stato = {"chiesti": [], "dice": lambda nome: _detto(EROS)}

    def risponde(url):
        base, _, resto = url.partition("?")
        assert base == "https://ssd-api.jpl.nasa.gov/sbdb.api"
        q = dict(urllib.parse.parse_qsl(resto))
        assert (q["phys-par"], q["full-prec"]) == ("1", "1")
        stato["chiesti"].append(q["des"])
        detto = stato["dice"](q["des"])
        if isinstance(detto, Exception):
            raise detto
        return detto

    monkeypatch.setattr(elements, "_fetch", risponde)
    return stato


def _messo(db, *nomi, giorno=9):
    """Un oggetto per nome ufficiale, il primo misurato per primo."""
    for k, n in enumerate(nomi):
        riga = f"{n} |X99 |2026-12-{giorno + k:02}T21:00:00Z |30 |0 |18.2 |0.12 |G"
        register.put(db, f"{n}{k}", f"{COLONNE}\n{riga}")
    db.commit()


# --- dall'alto


@pytest.mark.parametrize(
    "o, sole, terra, moto",
    [
        (EROS, 1.782426509370, 2.70504359375261, math.hypot(86.31159, 20.69961) / 60),
        (TSUCHINSHAN, 9.268617434858, 10.0487055206523, math.hypot(13.52890, 0.759172) / 60),
    ],
)
def test_the_distances_and_the_motion_are_jpl_horizons_own(o, sole, terra, moto):
    visto = from_above.seen(_orbita(o), float(bodies.as_times([ORA]).tt[0]))
    # Horizons guarda il corpo quando la luce e' partita, un'ora e mezza prima a 10 au
    assert visto.sun_au == pytest.approx(sole, abs=5e-4)
    assert visto.earth_au == pytest.approx(terra, abs=5e-4)
    assert visto.sky_arcsec_min == pytest.approx(moto, rel=2e-3)


def test_the_earth_stands_at_its_longitude():
    """All'equinozio di marzo la Terra ha il Sole a 0 gradi: lei sta a 180, a un raggio di 1 au."""
    equinozio = dt.datetime(2026, 3, 20, 14, 46, tzinfo=dt.UTC)
    visto = from_above.seen(_orbita(EROS), float(bodies.as_times([equinozio]).tt[0]))
    terra = next(p for p in visto.planets if p.key == "earth")
    # la precessione dal 2000 sposta l'equinozio di 0,37 gradi
    assert math.degrees(math.atan2(terra.y, terra.x)) % 360 == pytest.approx(179.63, abs=0.03)
    assert math.hypot(terra.x, terra.y) * visto.half_au == pytest.approx(0.996, abs=1e-3)


def test_the_frame_and_who_is_in_it():
    jd = float(bodies.as_times([ORA]).tt[0])
    eros, cometa = from_above.seen(_orbita(EROS), jd), from_above.seen(_orbita(TSUCHINSHAN), jd)
    assert eros.half_au == pytest.approx(1.9 * 1.08)
    assert [p.key for p in eros.planets] == ["mercury", "venus", "earth", "mars"]
    assert cometa.half_au == pytest.approx(9.2686 * 1.08, abs=1e-3)
    assert [p.key for p in cometa.planets][-2:] == ["jupiter", "saturn"]
    assert [p.key for p in cometa.planets if p.named] == ["jupiter", "saturn"]
    assert from_above.seen(_orbita(YR4), jd).half_au == pytest.approx(4.179896 * 1.08, abs=1e-4)


def test_each_stands_on_its_own_path():
    visto = from_above.seen(_orbita(EROS), float(bodies.as_times([ORA]).tt[0]))
    for c in (visto.body, *visto.planets):
        punti = np.array(c.path)
        # fra due punti vicini c'e' al massimo un ventesimo di riquadro
        assert np.hypot(*(punti - [c.x, c.y]).T).min() < 0.03
        assert np.array_equal(punti, np.round(punti, 4))
        assert not np.array_equal(punti, np.round(punti, 3))
    terra = np.hypot(*np.array(next(p for p in visto.planets if p.key == "earth").path).T)
    assert terra.max() * visto.half_au == pytest.approx(1.0167, abs=3e-3)  # la Luna la sposta


@pytest.mark.parametrize("corpo", ["earth", "mars", "jupiter"])
def test_a_planet_s_speed_is_how_its_place_changes(corpo):
    jd = 2461401.5
    (prima, _), (dopo, _) = (bodies.heliocentric(corpo, jd + d) for d in (-0.05, 0.05))
    assert bodies.heliocentric(corpo, jd)[1] == pytest.approx((dopo - prima) / 0.1, abs=1e-7)


def test_a_closed_orbit_is_whole_and_an_open_one_is_cut():
    jd = float(bodies.as_times([ORA]).tt[0])
    eros, cometa = from_above.seen(_orbita(EROS), jd), from_above.seen(_orbita(TSUCHINSHAN), jd)
    assert (eros.body.closed, cometa.body.closed) == (True, False)
    assert len(eros.body.path) == len(cometa.body.path) == from_above.POINTS
    assert all(p.closed for p in eros.planets)


@pytest.mark.parametrize("reach", [99.0, 1.5])
@pytest.mark.parametrize("o", [EROS, YR4, TSUCHINSHAN])
def test_every_point_is_on_the_orbit(o, reach):
    """Oracolo: l'equazione della conica dagli elementi, e il piano dall'inclinazione."""
    r, v = minor.heliocentric(_orbita(o), float(o["epoch"]))
    punti, intera = from_above.conic(r, v, reach)
    e, q = float(o["e"]), float(o["q"])
    lontani = np.linalg.norm(punti, axis=1)
    assert lontani.min() == pytest.approx(q, abs=2e-3)
    if not intera:  # tagliata alla stessa distanza da tutte e due le parti
        assert (lontani[0], lontani[-1]) == (pytest.approx(reach), pytest.approx(reach))
        assert lontani.argmin() in (from_above.POINTS // 2 - 1, from_above.POINTS // 2)
    if intera:
        assert lontani.max() == pytest.approx(q * (1 + e) / (1 - e), abs=2e-3)
    piano = np.cross(r, v)
    assert np.abs(punti @ piano / np.linalg.norm(piano)).max() < 1e-9
    verso = np.cross(v, piano)  # verso il perielio, con la parte del Sole tolta
    perielio = verso / from_above.kepler.MU_SUN - r / np.linalg.norm(r)
    seno = punti @ perielio / np.linalg.norm(perielio)
    assert np.allclose(lontani + e * seno, q * (1 + e), atol=1e-6)


def test_an_orbit_goes_round_once_as_the_body_does():
    """Dal perielio, nel verso del moto, un giro solo e senza ripetere il primo punto."""
    for o, reach in ((EROS, 99.0), (TSUCHINSHAN, 5.0)):
        orbita = _orbita(o)
        r, v = minor.heliocentric(orbita, orbita.epoch_jd)
        punti, intera = from_above.conic(r, v, reach)
        giro = np.cross(punti[:-1], punti[1:]) @ np.cross(r, v)
        assert (giro > 0).all()
        if intera:
            assert np.linalg.norm(punti[0]) == pytest.approx(orbita.q_au, abs=1e-6)
            passi = np.linalg.norm(np.diff(punti, axis=0, append=punti[:1]), axis=1)
            assert passi.min() > 0.04 and passi.max() < 0.08  # 9 ua di giro in 120 passi
            assert passi[-1] == pytest.approx(passi[0], rel=1e-6)


@pytest.mark.parametrize("parte, intera", [(0.999, False), (1.001, True)])
def test_an_orbit_is_whole_when_its_farthest_point_is_reached(parte, intera):
    o = _orbita(YR4)
    r, v = minor.heliocentric(o, o.epoch_jd)
    assert from_above.conic(r, v, 4.179896 * parte)[1] is intera


@pytest.mark.parametrize("e", ["1.000095", "1", "0.99999"])
def test_a_comet_at_the_sun_is_seen_as_far_as_jupiter(e):
    o = _orbita(TSUCHINSHAN | {"e": e})
    visto = from_above.seen(o, o.perihelion_jd)
    assert visto.half_au == pytest.approx(5.6 * 1.08)
    assert (visto.body.key, visto.body.closed) == ("x", False)
    assert visto.sun_au == pytest.approx(o.q_au, abs=1e-3)


def test_what_the_planets_cannot_follow_goes_alone():
    """Un'epoca fuori da DE421, o un perielio troppo stretto in mezzo: due corpi, non un errore."""
    antica = _orbita(EROS | {"epoch": "2300000.5", "tp": "2299888.8"})
    radente = _orbita(TSUCHINSHAN | {"q": "0.01"})
    for o in (antica, radente):
        r, _ = minor.heliocentric(o, 2461401.5)
        assert np.isfinite(r).all()


@pytest.mark.parametrize("anni, da_soli", [(2, False), (6, True), (-3, False), (-6, True)])
def test_a_close_perihelion_of_another_turn_is_not_stepped_over(anni, da_soli):
    """Una come 322P, 4 anni di periodo: chi ripassa a 0,05 ua dal Sole a passi di un giorno ne
    esce lanciato a centinaia di ua. Passaggi a 2457270 e ogni 1456 giorni."""
    o = Orbit(
        "x", "", Kind.COMET, 0.0536, 0.9787, 49, 359.5, 12.7, 2457270, 2457400.5, True, None, None
    )  # fmt: skip
    if anni < 0:
        o = minor.replace(o, epoch_jd=2457200.5 + 1456)
    quando = o.epoch_jd + anni * 365.25
    r, v = minor.heliocentric(o, quando)
    a = 1 / (2 / np.linalg.norm(r) - v @ v / from_above.kepler.MU_SUN)
    assert a == pytest.approx(0.0536 / (1 - 0.9787), rel=0.1)
    solo, _ = minor.heliocentric(minor.replace(o, perturbed=False), quando)
    assert np.allclose(r, solo, atol=1e-12) is da_soli


@pytest.mark.parametrize("giorni, da_solo", [(0.3, True), (2.9, True), (3.1, False)])
def test_an_epoch_just_after_a_close_perihelion_goes_alone(giorni, da_solo):
    o = _orbita(TSUCHINSHAN | {"q": "0.0125", "e": "1"})
    o = minor.replace(o, epoch_jd=o.perihelion_jd + giorni)
    r, _ = minor.heliocentric(o, o.epoch_jd + 90)
    solo, _ = minor.heliocentric(minor.replace(o, perturbed=False), o.epoch_jd + 90)
    assert np.allclose(r, solo, atol=1e-12) is da_solo
    assert np.allclose(r, solo, atol=1e-2)


def test_an_instant_just_before_a_close_perihelion_goes_alone():
    o = _orbita(TSUCHINSHAN | {"q": "0.0125", "e": "1"})
    o = minor.replace(o, epoch_jd=o.perihelion_jd - 40)
    for prima, da_solo in ((1, True), (4, False)):
        r, _ = minor.heliocentric(o, o.perihelion_jd - prima)
        solo, _ = minor.heliocentric(minor.replace(o, perturbed=False), o.perihelion_jd - prima)
        assert np.allclose(r, solo, atol=1e-12) is da_solo


def test_far_from_its_epoch_a_body_goes_alone():
    o = _orbita(EROS)
    for anni, da_solo in ((-29, False), (-31, True)):
        r, _ = minor.heliocentric(o, o.epoch_jd + anni * 365.25)
        solo, _ = minor.heliocentric(minor.replace(o, perturbed=False), o.epoch_jd + anni * 365.25)
        assert np.allclose(r, solo, atol=1e-12) is da_solo


# --- dal JPL


def test_an_answer_is_read():
    e = elements.read(_detto(YR4, pha=True))
    assert e is not None
    assert (e.orbit_class, e.hazardous, e.moid_au, e.h, e.diameter_km) == (
        "APO", True, 0.00274808, 23.93, None,
    )  # fmt: skip
    assert (e.epoch_jd, e.q_au, e.e, e.incl_deg) == (
        2461200.5, 0.8520824530171806, 0.6613330031901985, 3.408056116054586,
    )  # fmt: skip
    assert (e.node_deg, e.perihelion_arg_deg, e.perihelion_jd) == (
        271.3669515560151, 134.3664504369954, 2460636.816608526811,
    )  # fmt: skip
    assert elements.read(NON_C_E) is None
    muta = _detto(YR4)
    del muta["phys_par"]
    e = elements.read(muta)
    assert e is not None and (e.h, e.diameter_km) == (None, None)


@pytest.mark.parametrize(
    "risposta",
    [
        "ci scusiamo", None, {}, {"message": "altro"}, _detto(EROS | {"q": None}),
        _detto(EROS | {"tp": "domani"}), {"list": [{"pdes": "73P"}]},
    ],
)  # fmt: skip
def test_what_is_not_an_orbit_is_refused(risposta):
    with pytest.raises(ValueError):
        elements.read(risposta)


def _nomi(db):
    return {r["name"]: r["id"] for r in db.execute("SELECT id, name FROM register_objects")}


def test_a_round_asks_who_has_a_name_the_last_measured_first(db, jpl):
    _messo(db, "433 | |", " |1998 SQ108 |", " | |mio1")
    register.put(db, "stella", aavso(STELLA))
    db.commit()
    assert elements.step(db, ORA) == "ok"
    assert jpl["chiesti"] == ["1998 SQ108", "433"]
    assert elements.step(db, ORA + dt.timedelta(days=6, hours=23)) is None
    assert elements.step(db, ORA + dt.timedelta(days=7)) == "ok"
    assert len(jpl["chiesti"]) == 4


def test_one_not_known_is_asked_again_the_day_after(db, jpl):
    jpl["dice"] = lambda nome: NON_C_E
    _messo(db, "433 | |")
    elements.step(db, ORA)
    assert elements.of(db, 1, ORA).state == OrbitState.UNKNOWN
    assert elements.step(db, ORA + dt.timedelta(hours=23)) is None
    jpl["dice"] = lambda nome: _detto(EROS)
    assert elements.step(db, ORA + dt.timedelta(days=1)) == "ok"
    assert elements.of(db, 1, ORA).state == OrbitState.READ


def test_the_never_asked_come_before_the_old_ones(db, jpl):
    _messo(db, "433 | |", "1 | |")
    elements.step(db, ORA)
    _messo(db, "2 | |", giorno=1)
    db.execute("UPDATE register_elements SET asked_at = '2026-11-01T00:00Z' WHERE object_id = 1")
    assert [n for _, n in elements._due(db, ORA + dt.timedelta(days=8))] == ["2", "433", "1"]


def test_a_round_has_an_end(db, jpl, monkeypatch):
    monkeypatch.setattr(elements.residuals, "ROUND_MOST", 2)
    _messo(db, "1 | |", "2 | |", "3 | |")
    elements.step(db, ORA)
    assert jpl["chiesti"] == ["3", "2"]
    assert elements.step(db, ORA + dt.timedelta(minutes=59)) is None
    elements.step(db, ORA + dt.timedelta(hours=1))
    assert jpl["chiesti"] == ["3", "2", "1"]


def test_a_refusal_stops_the_round_and_waits(db, jpl):
    jpl["dice"] = lambda nome: _http(503)
    _messo(db, "1 | |", "2 | |")
    assert elements.step(db, ORA) == "unreachable"
    assert jpl["chiesti"] == ["2"]
    assert elements.step(db, ORA + dt.timedelta(hours=5)) is None
    assert elements.step(db, ORA + dt.timedelta(hours=6)) == "unreachable"
    assert checks.state(db, "sbdb")["changed"] == 0


def test_one_answer_that_does_not_read_is_that_object_s(db, jpl):
    jpl["dice"] = lambda nome: "??" if nome == "2" else _detto(EROS)
    _messo(db, "1 | |", "2 | |", "3 | |")
    assert elements.step(db, ORA) == "ok"
    assert jpl["chiesti"] == ["3", "2", "1"]
    due = _nomi(db)["(2)"]
    assert elements.of(db, due, ORA).state == OrbitState.UNREAD
    assert elements.step(db, ORA + dt.timedelta(hours=23)) is None  # non a ogni giro
    assert elements.ask_now(db, due, ORA) == "bad_answer"
    assert elements.step(db, ORA + dt.timedelta(days=1)) == "ok"
    assert jpl["chiesti"][3:] == ["2"]


def test_two_that_do_not_read_leave_the_turn_to_the_others(db, jpl):
    jpl["dice"] = lambda nome: "??" if nome in ("4", "5") else _detto(EROS)
    _messo(db, "1 | |", "2 | |", "3 | |", "4 | |", "5 | |")
    assert elements.step(db, ORA) == "bad_answer"
    assert jpl["chiesti"] == ["5", "4"]
    assert elements.step(db, ORA + dt.timedelta(hours=6)) == "ok"
    assert jpl["chiesti"] == ["5", "4", "3", "2", "1"]


def test_an_answer_that_does_not_read_leaves_the_orbit_there(db, jpl):
    _messo(db, "433 | |")
    elements.step(db, ORA)
    jpl["dice"] = lambda nome: "??"
    elements.step(db, ORA + dt.timedelta(days=7))
    assert elements.of(db, 1, ORA).state == OrbitState.READ
    elements.step(db, ORA + dt.timedelta(days=8))
    assert len(jpl["chiesti"]) == 3


def test_after_a_refusal_the_window_waits_too(db, jpl):
    jpl["dice"] = lambda nome: _http(429)
    _messo(db, "433 | |")
    for minuti in range(3):
        assert elements.ask_now(db, 1, ORA + dt.timedelta(minutes=minuti)) == "limited"
    assert checks.state(db, "sbdb")["changed"] == 0
    assert jpl["chiesti"] == ["433"]
    jpl["dice"] = lambda nome: _detto(EROS)
    assert elements.ask_now(db, 1, ORA + dt.timedelta(hours=6)) == "ok"


def test_a_failure_leaves_the_orbit_as_it_was(db, jpl):
    _messo(db, "433 | |")
    elements.step(db, ORA)
    jpl["dice"] = lambda nome: _http(503)
    elements.step(db, ORA + dt.timedelta(days=7))
    assert _vista(db).read_at == "2026-12-26T23:58:50.880Z"


def test_two_rounds_do_not_ask_together(db, jpl):
    _messo(db, "433 | |")
    with elements.residuals.ASKING:
        assert elements.step(db, ORA) is None
        assert elements.ask_now(db, 1, ORA) == "busy"
    assert jpl["chiesti"] == []
    assert elements.ask_now(db, 1, ORA) == "ok"
    assert elements.ask_now(db, 1, ORA) == "ok"  # gia' chiesta: non si richiede
    assert jpl["chiesti"] == ["433"]


# --- cosa se ne dice


def _vista(db, quando=ORA):
    o = elements.of(db, 1, quando)
    assert o.state == OrbitState.READ and o.orbit is not None
    return o.orbit


def test_the_orbit_of_an_object(db, jpl):
    _messo(db, "433 | |")
    elements.step(db, ORA)
    o = _vista(db)
    assert o.read_at == o.at == "2026-12-26T23:58:50.880Z"
    assert o.view is not None and o.view.earth_au == pytest.approx(2.70504, abs=5e-5)
    assert (o.orbit_class, o.hazardous, o.h, o.diameter_km, o.likely_to_km) == (
        "AMO", False, 10.4, 16.84, None,
    )  # fmt: skip
    assert o.period_y == pytest.approx(643.1963890927677 / 365.25, abs=1e-6)
    # il perielio dopo: 2461088,8135 + 643,1964 = 2461732,0099, il 22 novembre 2027
    assert o.perihelion_at is not None and o.perihelion_at.startswith("2027-11-22T")
    assert (o.perihelion_au, o.incl_deg, o.e, o.moid_au) == (
        1.133233327946397, 10.82854410314273, 0.2228779627700761, 0.148798,
    )  # fmt: skip


def test_an_open_orbit_does_not_come_back(db, jpl):
    jpl["dice"] = lambda nome: _detto(TSUCHINSHAN)
    _messo(db, " |C/2023 A3 |")
    elements.step(db, ORA)
    o = _vista(db)
    assert jpl["chiesti"] == ["C/2023 A3"]
    assert (o.period_y, o.h, o.likely_from_km) == (None, None, None)
    assert o.perihelion_at is not None and o.perihelion_at.startswith("2024-09-27T")


def test_a_parabola_does_not_come_back(db, jpl):
    jpl["dice"] = lambda nome: _detto(TSUCHINSHAN | {"e": "1"})
    _messo(db, " |C/2023 A3 |")
    elements.step(db, ORA)
    assert _vista(db).period_y is None


def test_years_later_the_planets_have_pulled_it(db, jpl):
    """Vent'anni dopo: il perielio e' un altro, il posto quello dell'integrazione coi pianeti."""
    _messo(db, "433 | |")
    elements.step(db, ORA)
    dopo = ORA + dt.timedelta(days=20 * 365.25)
    o = _vista(db, dopo)
    r, _ = minor.heliocentric(_orbita(EROS), float(bodies.as_times([dopo]).tt[0]))
    assert o.view is not None and o.view.body.key == "body"
    assert o.view.sun_au == pytest.approx(float(np.linalg.norm(r)), abs=1e-9)
    # 2461088,8135 + 12 x 643,1964 = 2468807,17: il 9 aprile 2047
    assert o.perihelion_at is not None and o.perihelion_at.startswith("2047-04-0")


def test_how_large_one_never_measured_may_be(db, jpl):
    """H 22: 140 metri con l'albedo 0,14; da 106 a 237 con 0,25 e 0,05 (JPL CNEOS)."""
    meno, piu = elements.likely_km(22)
    assert (meno, piu) == (pytest.approx(0.1058, abs=1e-4), pytest.approx(0.2367, abs=1e-4))
    jpl["dice"] = lambda nome: _detto(YR4, pha=True)
    _messo(db, " |2024 YR4 |")
    elements.step(db, ORA)
    o = _vista(db)
    assert o.hazardous and (o.likely_from_km, o.likely_to_km) == elements.likely_km(23.93)


def test_a_day_the_planets_do_not_reach_has_no_place(db, jpl):
    _messo(db, "433 | |")
    elements.step(db, ORA)
    o = _vista(db, dt.datetime(2099, 1, 1, tzinfo=dt.UTC))
    assert (o.at, o.view, o.orbit_class) == (None, None, "AMO")


def test_a_return_out_of_the_calendar_has_no_date(db, jpl):
    lenta = TSUCHINSHAN | {"e": "0.99999"}
    jpl["dice"] = lambda nome: _detto(lenta)
    _messo(db, " |C/2023 A3 |")
    elements.step(db, ORA)
    o = _vista(db)
    assert o.perihelion_at is None and o.period_y is not None and o.period_y > 1e6


def test_who_has_no_name_or_was_not_asked(db):
    _messo(db, " | |mio1", "433 | |")
    assert elements.of(db, 1, ORA).state == OrbitState.UNNAMED
    assert elements.of(db, 2, ORA).state == OrbitState.UNREAD


def test_the_hourly_round_asks_too(db, db_path, monkeypatch):
    chiesto = []
    monkeypatch.setattr(orbits.elements, "step", lambda conn, now: chiesto.append(now.tzinfo))
    monkeypatch.setattr(orbits.fetch, "step", lambda *a, **k: False)
    for altro in ("residuals", "published", "ranking"):
        monkeypatch.setattr(getattr(orbits, altro), "step", lambda *a: None)
    orbits.round_once(SimpleNamespace(db_path=db_path))  # pyright: ignore[reportArgumentType]
    assert chiesto == [dt.UTC]


def test_the_routes(client_vuoto, db, jpl):
    _messo(db, "433 | |")
    assert client_vuoto.get(f"{ROTTA}/1/orbit").json()["state"] == "unread"
    r = client_vuoto.post(f"{ROTTA}/1/orbit").json()
    prima = r["orbit"]
    assert (r["state"], prima["orbit_class"]) == ("read", "AMO")
    assert prima["view"]["body"]["closed"]
    dopo = client_vuoto.get(f"{ROTTA}/1/orbit", params={"months": 2}).json()["orbit"]
    giorni = dt.datetime.fromisoformat(dopo["at"]) - dt.datetime.fromisoformat(prima["at"])
    assert abs(giorni - dt.timedelta(days=60)) < dt.timedelta(minutes=1)
    assert client_vuoto.get(f"{ROTTA}/1/orbit", params={"months": 601}).status_code == 422
    for chiama in (client_vuoto.get, client_vuoto.post):
        assert chiama(f"{ROTTA}/99/orbit").json()["detail"]["code"] == "object_not_found"
    jpl["dice"] = lambda nome: _http(503)
    _messo(db, "1 | |")
    r = client_vuoto.post(f"{ROTTA}/2/orbit")
    assert (r.status_code, r.json()["detail"]["code"]) == (503, "unreachable")
    assert research_orbit.router.prefix == "/api/v1/research/register"
