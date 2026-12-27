"""I residui delle misure (ricerca-registro.md, "Misure"): Horizons finto nella forma vera
della risposta, stazione X99 e misure inventate."""

import datetime as dt
import math
import urllib.parse
from types import SimpleNamespace

import pytest

from astrolog.api import orbits
from astrolog.clock import instant
from astrolog.db.connect import connect
from astrolog.research import checks, register, residuals
from astrolog.research.residuals import Residual
from group_bench import luogo
from test_research_binaries import _http
from test_research_reports import COLONNE

ORA = dt.datetime(2026, 12, 20, 7, 0, tzinfo=dt.UTC)
GIORNO = dt.timedelta(days=1)
NON_TROVATO = " Matching small-bodies: \n    No matches found.\n"
TANTI = " Matching small-bodies: \n    Record #  Epoch-yr\n    90000744    2006    73P-B\n"


def _testo(istanti, ar=157.5, dec=-0.5, incerto="0.009"):
    """Le righe di Horizons: 84,69131 e 30,94969 secondi d'arco all'ora."""
    righe = "".join(
        f" 2026-Dec-09 02:08:09.600,*, , {ar},  {dec},  84.69131,  30.94969,  111.07,  50.3,"
        f"  {incerto},  0.011,\n"
        for _ in istanti
    )
    return f"Target\n***\n$$SOE\n{righe}$$EOE\n***\nColumn meaning"


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    c.execute("UPDATE sites SET mpc_code = 'X99'")
    c.commit()
    yield c
    c.close()


@pytest.fixture
def jpl(monkeypatch):
    """Le domande arrivate, lette; `dice` cambia la risposta."""
    stato = {"chiesti": [], "dice": lambda q, istanti: {"result": _testo(istanti)}}

    def risponde(url):
        base, _, resto = url.partition("?")
        assert base == "https://ssd.jpl.nasa.gov/api/horizons.api"
        q = {k: v[0].strip("'") for k, v in urllib.parse.parse_qs(resto).items()}
        istanti = [instant(float(x)) for x in q["TLIST"].split()]
        stato["chiesti"].append((q["COMMAND"], q["CENTER"], istanti))
        stato["ultima"] = q
        return stato["dice"](q, istanti)

    monkeypatch.setattr(residuals, "_fetch", risponde)
    return stato


def _ades(tre, *ore, giorno=9, stazione="X99", ar="157.5"):
    righe = [f"{tre} |{stazione} |2026-12-{giorno:02}T{o}Z |{ar} |-0.5 |18.2 |0.12 |G" for o in ore]
    return "\n".join([COLONNE, *righe])


def _messi(db):
    return [
        tuple(r)
        for r in db.execute(
            "SELECT measure_id, ra_deg, ra_unsure, read_at FROM register_orbits ORDER BY measure_id"
        )
    ]


def test_it_asks_of_a_station_at_the_instants_measured(db, jpl):
    register.put(db, "a", _ades("3202 | |mio", "03:00:00", "02:08:09.6", "02:08:09.6"))
    assert residuals.check(db, ORA) == "ok"
    ((nome, da, istanti),) = jpl["chiesti"]
    assert (nome, da, len(istanti)) == ("3202;", "X99@399", 2)
    vero = dt.datetime(2026, 12, 9, 2, 8, 9, 600000, dt.UTC)
    assert abs(istanti[0] - vero) < dt.timedelta(milliseconds=2)
    assert {k: v for k, v in jpl["ultima"].items() if k not in ("COMMAND", "CENTER", "TLIST")} == {
        "format": "json", "EPHEM_TYPE": "OBSERVER", "TLIST_TYPE": "JD", "TIME_TYPE": "UT",
        "QUANTITIES": "1,3,4,36", "ANG_FORMAT": "DEG", "EXTRA_PREC": "YES", "CSV_FORMAT": "YES",
        "OBJ_DATA": "NO",
    }  # fmt: skip
    assert [(r[1], r[2], r[3]) for r in _messi(db)] == [
        (157.5, 0.009, "2026-12-20T07:00:00.000Z")
    ] * 2
    assert checks.state(db, "jpl") == {
        "attempted_at": "2026-12-20T07:00:00.000Z", "status": "ok",
        "succeeded_at": "2026-12-20T07:00:00.000Z", "changed": 2,
        "next_at": "2026-12-21T07:00:00.000Z",
    }  # fmt: skip


def test_each_instant_keeps_its_own_place(db, jpl):
    """Le risposte sono in ordine di tempo, le misure no."""
    register.put(db, "a", _ades("3202 | |", "05:00:00", "02:00:00", "03:00:00"))

    def ora(t):  # un giorno giuliano arrotonda al millesimo di secondo
        return (t + dt.timedelta(seconds=1)).hour

    jpl["dice"] = lambda q, istanti: {
        "result": "$$SOE\n" + "".join(
            f" x,*, , {ora(t)}.5, -0.5, 1, 1, 200, 4{ora(t)}, n.a., 0.0{ora(t)},\n"
            for t in istanti) + "$$EOE"
    }  # fmt: skip
    residuals.check(db, ORA)
    detto = db.execute(
        "SELECT m.at_utc, p.at_utc, p.ra_deg, p.dec_deg, p.ra_rate, p.dec_rate, p.dec_unsure,"
        " p.altitude_deg"
        " FROM register_orbits p JOIN register_measures m ON m.id = p.measure_id ORDER BY 1"
    ).fetchall()
    assert [(r[0][11:13], r[1] == r[0], *tuple(r)[2:]) for r in detto] == [
        (f"0{h}", True, h + 0.5, -0.5, 1, 1, h / 100, 40 + h) for h in (2, 3, 5)
    ]


@pytest.mark.parametrize(
    "nomi, chiesto",
    [
        (["2015 TQ990", "(3202)"], "3202;"),
        (["2026 XA91"], "DES=2026 XA91;"),
        (["2040 P-L"], "DES=2040 P-L;"),
        (["3138 T-1"], "DES=3138 T-1;"),
        (["C/2024 S1"], "DES=C/2024 S1;CAP;NOFRAG;"),
        (["P/1812 O1", "12P"], "DES=12P;CAP;NOFRAG;"),
        (["73P-B"], "DES=73P-B;CAP;"),
        (["C/2019 Y4-B"], "DES=C/2019 Y4-B;CAP;"),
        (["mio1"], None),
        (["2026 XA91; LIST"], None),
        (["(3202) x"], None),
        ([], None),
    ],
)
def test_how_each_is_called(nomi, chiesto):
    """«DES=433;» sarebbe la cometa 433P: un numerato va col solo numero."""
    assert residuals.asked_as(nomi) == chiesto


def test_only_the_user_s_stations_and_official_names_are_asked(db, jpl):
    register.put(db, "a", _ades(" | |mio1", "02:00:00"))
    register.put(db, "b", _ades("3202 | |", "02:00:00", stazione="Y88"))
    assert residuals.check(db, ORA) == "ok"
    assert jpl["chiesti"] == [] and _messi(db) == []


def test_what_is_known_is_not_asked_again_until_the_orbit_settles(db, jpl):
    """Un'orbita giovane si rilegge ogni mese, per tre mesi dalla misura."""
    register.put(db, "a", _ades("3202 | |", "02:00:00"))
    for giorni in range(0, 200, 2):
        residuals.check(db, ORA + giorni * GIORNO)
    lette = [ORA + g * GIORNO for g in (0, 30, 60, 90)]
    assert len(jpl["chiesti"]) == len(lette)
    assert _messi(db)[0][3] == "2027-03-20T07:00:00.000Z"


def test_who_is_not_known_is_asked_once_a_day(db, jpl):
    register.put(db, "a", _ades(" |2026 XA91 |", "02:00:00"))
    for testo in (NON_TROVATO, TANTI):
        jpl["dice"] = lambda q, istanti, testo=testo: {"result": testo}
        for ore in (0, 23, 24):
            jpl["chiesti"].clear()
            db.execute("DELETE FROM register_orbit_asks") if ore == 0 else None
            assert residuals.check(db, ORA + dt.timedelta(hours=ore)) == "ok"
            assert len(jpl["chiesti"]) == (ore != 23)
    assert _messi(db) == [] and checks.state(db, "jpl")["changed"] == 0


def test_a_measure_moved_in_time_is_asked_again(db, jpl):
    """Un file nuovo corregge l'istante di meno di mezzo secondo: il posto di prima non vale."""
    register.put(db, "a", _ades("3202 | |", "02:00:00"))
    residuals.check(db, ORA)
    register.put(db, "b", _ades("3202 | |", "02:00:00.4"))
    residuals.check(db, ORA + GIORNO)
    assert len(jpl["chiesti"]) == 2
    (r,) = db.execute("SELECT at_utc FROM register_orbits").fetchall()
    assert r[0] == "2026-12-09T02:00:00.400Z"


def test_many_instants_and_many_objects_take_their_turn(db, jpl, monkeypatch):
    """Due per domanda, tre domande per giro: chi non ci sta aspetta il giro dopo."""
    monkeypatch.setattr(residuals, "AT_A_TIME", 2)
    monkeypatch.setattr(residuals, "ROUND_MOST", 3)
    register.put(db, "a", _ades("1 | |", "02:00:00", giorno=12))
    register.put(db, "b", _ades("2 | |", "02:00:00", "03:00:00", "04:00:00", giorno=11))
    register.put(db, "c", _ades("3 | |", "02:00:00", giorno=10))
    residuals.check(db, ORA)
    assert [(n, len(i)) for n, _, i in jpl["chiesti"]] == [("1;", 1), ("2;", 2), ("2;", 1)]
    assert checks.state(db, "jpl")["next_at"] == "2026-12-20T07:00:00.000Z"
    assert checks.state(db, "jpl")["changed"] == 4
    assert residuals.step(db, ORA) == "ok"
    assert [n for n, *_ in jpl["chiesti"]] == ["1;", "2;", "2;", "3;"]
    assert residuals.step(db, ORA + dt.timedelta(hours=23)) is None
    assert len(_messi(db)) == 5


def test_a_station_it_does_not_know_is_asked_once_a_round(db, jpl):
    db.execute(
        "INSERT INTO sites (name, latitude, longitude, coords_source, timezone, mpc_code,"
        " created_at) VALUES ('due', 45, 11, 'declared', 'UTC', 'Y88', '2026-01-01')"
    )
    register.put(db, "a", _ades("1 | |", "02:00:00", giorno=12))
    register.put(db, "b", _ades("2 | |", "02:00:00", giorno=11))
    register.put(db, "c", _ades("3 | |", "02:00:00", giorno=10, stazione="Y88"))
    vero = jpl["dice"]
    jpl["dice"] = lambda q, istanti: (
        {"result": "\nNo site matches. Use", "error": "x"}
        if "X99" in q["CENTER"]
        else vero(q, istanti)
    )
    assert residuals.check(db, ORA) == "ok"
    assert [(n, c) for n, c, _ in jpl["chiesti"]] == [("1;", "X99@399"), ("3;", "Y88@399")]
    assert len(_messi(db)) == 1
    residuals.check(db, ORA)  # chi si e' chiesto oggi non si richiede
    assert [n for n, *_ in jpl["chiesti"]] == ["1;", "3;", "2;"]


def _risponde(dice):
    def risponde(q, istanti):
        if isinstance(dice, int):
            raise _http(dice)
        return dice

    return risponde


@pytest.mark.parametrize("dice, detto", [(429, "limited"), (503, "unreachable"), (400, "refused")])
def test_when_it_does_not_answer_the_round_stops_and_waits(db, jpl, dice, detto):
    register.put(db, "a", _ades("1 | |", "02:00:00", giorno=12))
    register.put(db, "b", _ades("2 | |", "02:00:00", giorno=11))
    jpl["dice"] = _risponde(dice)
    assert residuals.check(db, ORA) == detto
    assert len(jpl["chiesti"]) == 1 and _messi(db) == []
    stato = checks.state(db, "jpl")
    assert (stato["next_at"], stato["succeeded_at"]) == ("2026-12-20T13:00:00.000Z", None)
    assert db.execute("SELECT COUNT(*) FROM register_orbit_asks").fetchone()[0] == 0
    # chi preme il pulsante aspetta anche lui
    for ore in (0, 5):
        assert residuals.ask_now(db, ORA + dt.timedelta(hours=ore)) is None
    assert len(jpl["chiesti"]) == 1
    assert residuals.ask_now(db, ORA + dt.timedelta(hours=6)) == detto


@pytest.mark.parametrize(
    "dice",
    [
        {"result": "Horizons e' in manutenzione"},
        {"altro": 1},
        "una pagina",
        {"result": _testo([1, 2, 3])},
        {"result": "$$SOE\n a,b\n$$EOE"},
    ],
)
def test_two_answers_that_do_not_read_stop_the_round(db, jpl, dice):
    for k in range(1, 5):
        register.put(db, str(k), _ades(f"{k} | |", "02:00:00", giorno=20 - k))
    jpl["dice"] = _risponde(dice)
    assert residuals.check(db, ORA) == "bad_answer"
    assert [n for n, *_ in jpl["chiesti"]] == ["1;", "2;"]
    assert checks.state(db, "jpl")["next_at"] == "2026-12-20T13:00:00.000Z"


def test_an_object_whose_answer_does_not_read_does_not_stop_the_others(db, jpl):
    for k in range(1, 5):
        register.put(db, str(k), _ades(f"{k} | |", "02:00:00", giorno=20 - k))
    vero = jpl["dice"]
    jpl["dice"] = lambda q, i: {"result": "?"} if q["COMMAND"] in ("1;", "3;") else vero(q, i)
    assert residuals.check(db, ORA) == "ok"
    assert len(jpl["chiesti"]) == 4 and len(_messi(db)) == 2
    residuals.check(db, ORA + dt.timedelta(hours=1))
    assert len(jpl["chiesti"]) == 4  # nemmeno lui, fino a domani


def test_who_presses_asks_what_is_new_once(db, jpl):
    register.put(db, "a", _ades("1 | |", "02:00:00"))
    assert [residuals.ask_now(db, ORA) for _ in range(3)] == ["ok"] * 3
    assert len(jpl["chiesti"]) == 1
    register.put(db, "b", _ades("2 | |", "02:00:00"))
    residuals.ask_now(db, ORA)
    assert [n for n, *_ in jpl["chiesti"]] == ["1;", "2;"]


def test_two_rounds_never_go_together(db, jpl):
    register.put(db, "a", _ades("1 | |", "02:00:00"))
    vero, dentro = jpl["dice"], []

    def risponde(q, istanti):
        dentro.append(residuals.check(db, ORA))
        return vero(q, istanti)

    jpl["dice"] = risponde
    assert residuals.check(db, ORA) == "ok"
    assert dentro == [None] and len(jpl["chiesti"]) == 1
    assert residuals.check(db, ORA) == "ok"  # finito uno, l'altro puo'


@pytest.mark.parametrize("dice", [NON_TROVATO, "?", "No site matches"])
def test_one_too_big_and_not_answered_does_not_stop_the_others(db, jpl, monkeypatch, dice):
    """Piu' grande di un giro, ma il JPL non la conosce: una volta al giorno anche lei."""
    db.execute(
        "INSERT INTO sites (name, latitude, longitude, coords_source, timezone, mpc_code,"
        " created_at) VALUES ('due', 45, 11, 'declared', 'UTC', 'Y88', '2026-01-01')"
    )
    monkeypatch.setattr(residuals, "AT_A_TIME", 1)
    monkeypatch.setattr(residuals, "ROUND_MOST", 2)
    register.put(db, "a", _ades("1 | |", "02:00:00", "03:00:00", "04:00:00"))
    register.put(db, "b", _ades("2 | |", "02:00:00", giorno=8, stazione="Y88"))
    vero = jpl["dice"]
    jpl["dice"] = lambda q, i: {"result": dice} if q["COMMAND"] == "1;" else vero(q, i)
    for ora in range(5):
        residuals.step(db, ORA + dt.timedelta(hours=ora))
    assert [n for n, *_ in jpl["chiesti"]] == ["1;", "2;"] and len(_messi(db)) == 1


def test_the_last_question_of_a_round_is_asked(db, jpl, monkeypatch):
    monkeypatch.setattr(residuals, "ROUND_MOST", 2)
    register.put(db, "a", _ades("1 | |", "02:00:00"))
    register.put(db, "b", _ades("2 | |", "02:00:00", giorno=8))
    residuals.check(db, ORA)
    assert [n for n, *_ in jpl["chiesti"]] == ["1;", "2;"]
    assert checks.state(db, "jpl")["next_at"] == "2026-12-21T07:00:00.000Z"


def test_one_with_more_than_a_round_goes_on_in_the_next(db, jpl, monkeypatch):
    monkeypatch.setattr(residuals, "AT_A_TIME", 1)
    register.put(
        db, "a", _ades("1 | |", *(f"{h:02}:00:00" for h in range(residuals.ROUND_MOST // 2)))
    )
    register.put(
        db, "c", _ades("1 | |", *(f"{h:02}:30:00" for h in range(residuals.ROUND_MOST // 2 + 1)))
    )
    register.put(db, "b", _ades("2 | |", "02:00:00", giorno=8))
    residuals.step(db, ORA)
    assert len(jpl["chiesti"]) == residuals.ROUND_MOST == len(_messi(db))
    residuals.step(db, ORA)
    assert [n for n, *_ in jpl["chiesti"][residuals.ROUND_MOST :]] == ["1;", "2;"]
    assert checks.state(db, "jpl")["next_at"] == "2026-12-21T07:00:00.000Z"


def test_a_measure_gone_while_it_answers_writes_nothing(db, jpl):
    a = register.put(db, "a", _ades("3202 | |", "02:00:00"))
    vero = jpl["dice"]

    def risponde(q, istanti):
        register.take_out(db, a.file_id)
        return vero(q, istanti)

    jpl["dice"] = risponde
    assert residuals.check(db, ORA) == "ok"
    assert _messi(db) == []


def test_without_a_station_of_the_user_s_nothing_is_asked(db, jpl, db_path, monkeypatch):
    register.put(db, "a", _ades("3202 | |", "02:00:00"))
    db.execute("UPDATE sites SET mpc_code = NULL")
    db.commit()
    assert residuals.step(db, ORA) is None
    assert checks.state(db, "jpl") == {
        "attempted_at": None, "status": None, "succeeded_at": None, "next_at": None, "changed": 0,
    }  # fmt: skip


def _posto(ar=157.5, dec=-0.5, vx=3600.0, vy=0.0, ex: float | None = 0.0, ey: float | None = 0.0):
    return {
        "ra_deg": ar,
        "dec_deg": dec,
        "ra_rate": vx,
        "dec_rate": vy,
        "ra_unsure": ex,
        "dec_unsure": ey,
    }


def test_a_residual_is_along_the_sky():
    """A 60 gradi di declinazione un secondo di ascensione retta vale la meta'."""
    r = residuals.of((10 + 2 / 3600, 60 + 1 / 3600), _posto(10, 60, 0, 7200, 0.3, 0.4))
    assert (r.ra, r.dec, r.speed, r.along, r.unsure) == pytest.approx((1, 1, 2, 1, 0.5), abs=1e-6)
    assert r.size == pytest.approx(math.sqrt(2))
    r = residuals.of((359.9999, 0), _posto(0.0001, 0, -3, -4, None, None))
    assert (r.ra, r.dec, r.along, r.unsure) == pytest.approx((-0.72, 0, 0.432, 0), abs=1e-6)
    r = residuals.of((0.0001, 0), _posto(359.9999, 0, 0, 0))
    assert (r.ra, r.speed, r.along) == pytest.approx((0.72, 0, 0), abs=1e-6)


def _r(ra, dec, speed=0.0, along=0.0, unsure=0.0):
    return Residual(ra, dec, speed, along, unsure)


def test_the_averages_leave_out_where_the_orbit_is_not_sure():
    tre = [_r(0.3, 0.4), _r(-0.3, 0.4), _r(0.6, 0.8, unsure=1.0)]
    s = residuals.summary([*tre, _r(50, 50, unsure=1.01)])
    assert s is not None
    assert (s.count, s.rms, s.ra, s.dec) == pytest.approx((3, math.sqrt(0.5), 0.2, 1.6 / 3))
    assert (s.clock_s, s.clock_unsure_s) == (None, None)  # ferme: l'orologio non si vede
    assert residuals.summary(tre[:2]) is None


@pytest.mark.parametrize(
    "scarto, voto", [(0.2, "good"), (0.5, "good"), (0.51, "fair"), (1, "fair"), (1.01, "poor")]
)
def test_how_good_they_are_by_the_rings(scarto, voto):
    s = residuals.summary([_r(scarto, 0)] * 4)
    assert s is not None and s.grade == voto


def test_the_averages_count_who_is_told_by_the_others():
    r = Residual(0.1, 0.1, 0, 0, 0)
    s = residuals.summary([r, r, Residual(0.1, 0.1, 0, 0, 0, 1), Residual(0.1, 0.1, 0, 0, 0, 9)])
    assert (s.count, s.others) == (4, 2)


@pytest.mark.parametrize("detto", [NON_TROVATO, TANTI])
def test_an_object_not_known_or_not_one_has_no_places(detto):
    assert residuals.read({"result": detto}, 1) == []


def test_a_station_without_horizon_has_no_altitude():
    """Il centro della Terra: azimut e altezza «n.a.», il resto c'e'."""
    riga = "$$SOE\n x,*, , 10.5, -0.5, 1, 1, n.a., n.a., 0.1, 0.1,\n$$EOE"
    (p,) = residuals.read({"result": riga}, 1)
    assert (p.ra_deg, p.altitude_deg, p.ra_unsure) == (10.5, None, 0.1)


def test_a_late_clock_shows_on_the_fast_ones():
    """Due secondi avanti lungo il moto; il lento, fuori posto per altro, non pesa."""
    veloci = [_r(0, 0, v, 2 * v) for v in (0.5, 1.0, 2.0)]
    s = residuals.summary([*veloci, _r(0, 0, 0.0001, 0.05)])
    assert s is not None
    assert (s.clock_s, s.clock_unsure_s) == pytest.approx(
        (2, math.sqrt(0.0025 / 3 / 5.25)), abs=1e-3
    )
    assert s.clock_off
    s = residuals.summary([_r(0, 0, 0.1, x) for x in (0.2, -0.2, 0.2)])
    assert s is not None and s.clock_s is None and not s.clock_off  # incerto di piu' di un secondo


@pytest.mark.parametrize(
    "ritardo, incerto, fuori",
    [
        (0.5, 0.2, True), (-0.5, 0.2, True), (0.49, 0.01, False), (0.8, 0.4, False),
        (0.81, 0.4, True), (None, None, False), (0.8, None, False),
    ],
)  # fmt: skip
def test_a_clock_is_off_when_surely_and_by_enough(ritardo, incerto, fuori):
    assert residuals._is_off(ritardo, incerto) is fuori


def test_the_hourly_round_asks_too(db, db_path, jpl, monkeypatch):
    register.put(db, "a", _ades("3202 | |", "02:00:00"))
    db.commit()
    chiesto = []
    monkeypatch.setattr(orbits.residuals, "step", lambda conn, now: chiesto.append(now.tzinfo))
    monkeypatch.setattr(orbits.ranking, "step", lambda *a: None)
    monkeypatch.setattr(orbits.elements, "step", lambda *a: None)
    monkeypatch.setattr(orbits.circulars, "step", lambda conn, now: chiesto.append(now.tzinfo))
    monkeypatch.setattr(orbits.fetch, "step", lambda *a, **k: False)
    orbits.round_once(SimpleNamespace(db_path=db_path))  # pyright: ignore[reportArgumentType]
    assert chiesto == [dt.UTC, dt.UTC]  # i residui e le circolari
