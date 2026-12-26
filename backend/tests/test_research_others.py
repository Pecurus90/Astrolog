"""Il confronto con gli altri osservatori (ricerca-registro.md): servizi finti nella forma vera
della risposta, oggetti, stazioni e misure inventati."""

import datetime as dt
import math
import urllib.error
import urllib.parse

import numpy as np
import pytest

from astrolog.api import orbits
from astrolog.clock import instant, iso_z
from astrolog.db.connect import connect
from astrolog.ephemeris.stations import Observatory, seen_from
from astrolog.research import by_measure, checks, others, register, residuals
from astrolog.research.others import Seen
from group_bench import luogo
from test_research_reports import COLONNE

ORA = dt.datetime(2026, 12, 20, 7, 0, tzinfo=dt.UTC)
GIORNO = dt.timedelta(days=1)
SECONDO = 1 / 3600
# Lontano: da ogni punto della Terra si vede nello stesso posto.
LONTANO = 1e6


def _riga(stazione, giorno, ar=30.0, dec=0.0):
    """Una riga a 80 colonne del numero 3202, a mezzanotte e un po'."""
    ore, resto = divmod(ar / 15, 1)
    minuti, resto = divmod(resto * 60, 1)
    segno, dec = "-" if dec < 0 else "+", abs(dec)
    gradi, dopo = divmod(dec, 1)
    primi, dopo = divmod(dopo * 60, 1)
    testo = (
        f"03202         C2026 12 {giorno:09.6f}{int(ore):02} {int(minuti):02} {resto * 60:06.3f}"
        f"{segno}{int(gradi):02} {int(primi):02} {dopo * 60:05.2f}         18.2 G      {stazione}"
    )
    assert len(testo) == 80
    return testo


def _codici(*codici):
    dove = {"longitude": "11.5", "rhocosphi": "0.7", "rhosinphi": "0.71"}
    return {"C57": {"longitude": None}} | {c: dove | {"name": c} for c in codici}


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    c.execute("UPDATE sites SET mpc_code = 'X99'")
    c.commit()
    yield c
    c.close()


@pytest.fixture
def enti(monkeypatch):
    """L'MPC e il JPL finti: `righe` di tutti, dove sta l'`orbita`, i `codici`."""
    stato = {
        "righe": [], "orbita": (30.0, 0.0), "codici": _codici("X99", "A11", "B22", "C33"),
        "chiesti": [],
    }  # fmt: skip

    def risponde(url, *, payload=None, timeout_s=15):
        base, _, resto = url.partition("?")
        stato["chiesti"].append((base.rsplit("/", 1)[1], payload))
        assert timeout_s == (15 if base == residuals.URL else 60)  # Eros: due megabyte, 9 s
        if base == others.PLACES_URL:
            risposta = stato["codici"]
        elif base == others.OBSERVED_URL:
            risposta = [{"OBS80": "\n".join(stato["righe"]), "ADES_DF": None}]
        else:
            q = {k: v[0].strip("'") for k, v in urllib.parse.parse_qs(resto).items()}
            stato["ultima"] = q
            ar, dec = stato["orbita"]
            righe = "".join(f" x,,, {ar}, {dec}, {LONTANO}, 0.1,\n" for _ in q["TLIST"].split())
            risposta = {"result": f"***\n$$SOE\n{righe}$$EOE\n"}
        guasto = stato.get("guasto", {}).get(base.rsplit("/", 1)[1])
        if isinstance(guasto, Exception):
            raise guasto
        return risposta if guasto is None else guasto

    monkeypatch.setattr(others, "_fetch", risponde)
    return stato


def _mie(db, *ore, ar=30.0, giorno=9, tre="3202"):
    righe = [f"{tre} | | |X99 |2026-12-{giorno:02}T{o}:00:00Z |{ar} |0 |18.2 |0.12 |G" for o in ore]
    register.put(db, f"{tre}-{giorno}-{ore}", "\n".join([COLONNE, *righe]))
    _orbite(db)


def _orbite(db, ar=30.0):
    """L'orbita sta gia' accanto a ogni misura."""
    db.execute(
        "INSERT OR IGNORE INTO register_orbits SELECT id, at_utc, ?, 0, 3600, 0, 0, 0, 45,"
        " '2026-12-19T00:00:00.000Z' FROM register_measures",
        (ar,),
    )
    db.commit()


def _scritti(db):
    return [
        (None if r[0] is None else round(r[0], 2), r[1], r[2])
        for r in db.execute(
            "SELECT ra_arcsec, measures, stations FROM register_others ORDER BY measure_id"
        )
    ]


def test_an_orbit_that_is_off_puts_everybody_off_and_the_measure_is_good(db, enti):
    """Due secondi dall'orbita, come tutti; dagli altri un decimo."""
    _mie(db, "02", ar=30 + 2.1 * SECONDO)
    enti["righe"] = [
        _riga(s, 9 + k / 10, 30 + 2 * SECONDO) for k, s in enumerate(("A11", "B22", "B22"))
    ]
    assert others.step(db, ORA) == "ok"
    ((ar, misure, stazioni),) = _scritti(db)
    assert (ar, misure, stazioni) == (pytest.approx(0.1, abs=0.02), 3, 2)
    ((r, x),) = by_measure.places(db, by_measure.Asked())
    assert by_measure.from_orbit(r).size == pytest.approx(2.1, abs=0.01)
    assert x.size == pytest.approx(0.1, abs=0.02) and (x.others, x.unsure) == (3, 0)
    assert not by_measure.far(x)


def test_a_measure_that_is_off_alone_shows(db, enti):
    _mie(db, "02", ar=30 + 2 * SECONDO)
    enti["righe"] = [_riga(s, 9.1) for s in ("A11", "B22", "C33")]
    others.step(db, ORA)
    ((_, x),) = by_measure.places(db, by_measure.Asked())
    assert by_measure.far(x) and x.size == pytest.approx(2.0, abs=0.02)


def test_what_is_asked_and_of_whom(db, enti):
    """All'MPC il solo nome ufficiale; al JPL una domanda sola, dal centro della Terra."""
    _mie(db, "02", "03")
    enti["righe"] = [_riga(s, 9.1) for s in ("A11", "B22", "C33", "X99")]
    others.step(db, ORA)
    assert enti["chiesti"] == [
        ("obscodes", {}),
        ("get-obs", {"desigs": ["3202"], "output_format": ["OBS80"]}),
        ("horizons.api", None),
    ]
    q = enti["ultima"]
    assert (q["COMMAND"], q["CENTER"], q["QUANTITIES"]) == ("3202;", "500@399", "1,20")
    quando = [instant(float(x)) for x in q["TLIST"].split()]
    assert len(quando) == 3 and quando == sorted(quando)  # le mie due e quella degli altri
    assert [x[1:] for x in _scritti(db)] == [(3, 3), (3, 3)]  # la mia stazione non conta


@pytest.mark.parametrize(
    "righe",
    [
        [("A11", 9.1), ("A11", 9.2), ("A11", 9.3)],  # un osservatorio solo
        [("A11", 9.1), ("B22", 9.2)],  # due misure
        [("A11", 9.1), ("B22", 9.2), ("B22", 11.2)],  # la terza e' oltre due giorni
        [("A11", 9.1), ("B22", 9.2), ("Z99", 9.2)],  # non si sa dove sta
        [],
    ],
)
def test_too_few_others_say_nothing_and_the_orbit_stays(db, enti, righe):
    _mie(db, "02", ar=30 + 0.3 * SECONDO)
    enti["righe"] = [_riga(*r) for r in righe]
    assert others.step(db, ORA) == "ok"
    assert _scritti(db) == [(None, 0, 0)]
    ((_, x),) = by_measure.places(db, by_measure.Asked())
    assert (x.others, round(x.size, 1)) == (0, 0.3)


def test_two_days_are_in_and_no_more():
    mia = Seen("X99", ORA, 0, 0, 1)
    altri = [(Seen(s, ORA + d, 0, 0), (1.0, 2.0)) for s, d in (
        ("A", 2 * GIORNO), ("B", -2 * GIORNO), ("B", 0 * GIORNO),
    )]  # fmt: skip
    c = others.compared(mia, (1.5, 1.0), altri)
    assert (c.ra, c.dec, c.measures, c.stations) == (0.5, -1.0, 3, 2)
    fuori = (Seen("C", ORA + 2 * GIORNO + dt.timedelta(seconds=1), 0, 0), (9.0, 9.0))
    assert others.compared(mia, (1.5, 1.0), [*altri, fuori]) == c


def test_one_with_many_measures_or_a_bad_one_does_not_rule():
    """Conta il mezzo di ogni osservatorio, poi il mezzo degli osservatori."""
    mia = Seen("X99", ORA, 0, 0, 1)
    altri = [(Seen(s, ORA, 0, 0), (x, -x)) for s, x in [("A", 5.0)] * 9 + [("B", 1.0), ("C", 1.2)]]
    c = others.compared(mia, (1.2, 0.0), altri)
    assert (c.ra, c.dec) == pytest.approx((0.0, 1.2))


def test_from_each_place_the_parallax_of_a_near_object():
    """A un centesimo di unita' dalla Terra, allo zenit di un punto dell'equatore: chi sta un
    raggio piu' in la' lo vede spostato di quel raggio."""
    raggio = 6378.137 / 149_597_870.7
    quando = [ORA, ORA]
    qui, polo = Observatory(0.0, 1.0, 0.0), Observatory(0.0, 0.0, 1.0)
    centro = np.array([[80.0, 0.0, 0.01]] * 2)
    dal_centro = seen_from(centro, quando, [Observatory(0.0, 0.0, 0.0)] * 2)
    assert dal_centro == pytest.approx(centro[:, :2])
    _, dec = seen_from(centro, quando, [polo, polo])[0]
    # il polo di oggi e quello del 2000 distano un decimo di grado
    assert dec == pytest.approx(-math.degrees(math.atan(raggio / 0.01)), abs=0.001)
    a, b = seen_from(np.array([[80.0, 20.0, 0.01], [80.0, 20.0, 1000.0]]), quando, [qui, qui])
    assert math.dist(a, (80, 20)) > 0.01 and b == pytest.approx((80, 20), abs=1e-5)


def test_it_goes_back_each_week_until_the_season_is_over(db, enti):
    _mie(db, "02")
    enti["righe"] = [_riga(s, 9.1) for s in ("A11", "B22")]
    others.step(db, ORA)
    assert _scritti(db) == [(None, 0, 0)]
    enti["righe"].append(_riga("C33", 9.2))
    enti["chiesti"].clear()
    others.step(db, ORA + 2 * GIORNO)
    assert enti["chiesti"] == [] and _scritti(db) == [(None, 0, 0)]
    others.step(db, ORA + 7 * GIORNO)
    assert [x[1:] for x in _scritti(db)] == [(3, 3)]
    assert [c for c, _ in enti["chiesti"]] == [
        "get-obs",
        "horizons.api",
    ]  # i codici: un mese
    others.step(db, ORA + 95 * GIORNO)
    enti["chiesti"].clear()
    others.step(db, ORA + 200 * GIORNO)
    assert enti["chiesti"] == []


def test_a_new_measure_of_an_object_waits_a_day(db, enti):
    _mie(db, "02")
    enti["righe"] = [_riga(s, 9.1) for s in ("A11", "B22", "C33")]
    others.step(db, ORA)
    _mie(db, "05")
    others.step(db, ORA + GIORNO - dt.timedelta(minutes=1))
    assert len(_scritti(db)) == 1
    others.step(db, ORA + GIORNO)
    assert len(_scritti(db)) == 2


def test_only_with_a_station_an_orbit_and_an_official_name(db, enti):
    _mie(db, "02")
    db.execute("DELETE FROM register_orbits")
    register.put(
        db, "mio", "\n".join([COLONNE, " | |AL01 |X99 |2026-12-09T03:00:00Z |30 |0 |18 |0.1 |G"])
    )
    assert others.step(db, ORA) == "ok"
    assert (enti["chiesti"], _scritti(db)) == ([], [])
    db.execute(
        "INSERT INTO register_orbits SELECT id, at_utc, 30, 0, 0, 0, 0, 0, 45, 'x'"
        " FROM register_measures WHERE substr(at_utc, 12, 2) = '03'"
    )
    others.step(db, ORA + GIORNO)
    assert [c for c, _ in enti["chiesti"]] == ["obscodes"]  # il nome dell'osservatore non parte
    assert _scritti(db) == [(None, 0, 0)]
    db.execute("UPDATE sites SET mpc_code = NULL")
    assert others.step(db, ORA + 2 * GIORNO) is None


def _http(codice):
    return urllib.error.HTTPError("https://x", codice, "no", {}, None)


@pytest.mark.parametrize(
    "chi, guasto, detto",
    [
        ("obscodes", _http(503), "unreachable"),
        ("obscodes", {"messaggio": "x"}, "bad_answer"),
        ("obscodes", "<html>", "bad_answer"),
        ("get-obs", _http(429), "limited"),
        ("get-obs", _http(403), "refused"),
        ("horizons.api", _http(503), "unreachable"),
    ],
)
def test_when_one_does_not_answer_the_round_stops_and_waits(db, enti, chi, guasto, detto):
    _mie(db, "02")
    enti["righe"] = [_riga(s, 9.1) for s in ("A11", "B22", "C33")]
    enti["guasto"] = {chi: guasto}
    assert others.step(db, ORA) == detto
    assert _scritti(db) == []
    stato = checks.state(db, "others")
    assert (stato["status"], stato["next_at"]) == (detto, "2026-12-20T13:00:00.000Z")
    enti["guasto"] = {}
    assert others.step(db, ORA + dt.timedelta(hours=6)) == "ok"
    assert len(_scritti(db)) == 1


@pytest.mark.parametrize("guasto", [_http(500), "<html>", [], [{"OBS80": None}]])
def test_an_object_that_does_not_read_does_not_stop_the_others(db, enti, guasto):
    """Di un oggetto che non conosce l'MPC risponde 500: due di fila e il giro si ferma."""
    _mie(db, "02", giorno=9)
    _mie(db, "02", giorno=8, tre="3203")
    _mie(db, "02", giorno=7, tre="3204")
    enti["guasto"] = {"get-obs": guasto}
    assert others.step(db, ORA) == "bad_answer"
    assert [c for c, _ in enti["chiesti"]] == ["obscodes", "get-obs", "get-obs"]
    enti["guasto"], enti["chiesti"][:] = {}, []
    others.step(db, ORA + dt.timedelta(hours=6))  # i due di prima aspettano domani
    assert [p["desigs"] for c, p in enti["chiesti"] if c == "get-obs"] == [["3204"]]


def test_the_list_of_the_stations_lasts_a_month_and_the_old_one_does_meanwhile(db, enti):
    _mie(db, "02")
    enti["righe"] = [_riga(s, 9.1) for s in ("A11", "B22", "C33")]
    others.step(db, ORA)
    assert [r[0] for r in db.execute("SELECT code FROM observatories")] == [
        "A11",
        "B22",
        "C33",
        "X99",
    ]
    enti["codici"] = _codici("X99", "A11", "B22")
    enti["guasto"] = {"obscodes": _http(503)}
    assert others.step(db, ORA + 30 * GIORNO) == "ok"
    assert [x[1:] for x in _scritti(db)] == [(3, 3)]
    assert [c for c, _ in enti["chiesti"]].count("obscodes") == 2
    enti["guasto"] = {}
    others.step(db, ORA + 37 * GIORNO)
    assert _scritti(db) == [(None, 0, 0)]


def test_many_measures_and_many_objects_take_their_turn(db, enti, monkeypatch):
    monkeypatch.setattr(others, "MINE_MOST", 2)
    monkeypatch.setattr(others, "QUESTIONS_MOST", 1)
    monkeypatch.setattr(others, "ROUND_MOST", 1)
    _mie(db, "02", "03", "04")
    _mie(db, "02", giorno=5, tre="3203")
    enti["righe"] = [_riga(s, 9.1 + k / 100) for k, s in enumerate(("A11", "B22", "C33") * 2)]
    others.step(db, ORA)
    assert len(_scritti(db)) == 2 and len(enti["ultima"]["TLIST"].split()) == 8
    assert checks.state(db, "others")["next_at"] == "2026-12-20T07:00:00.000Z"
    others.step(db, ORA)
    assert len(_scritti(db)) == 3
    others.step(db, ORA)
    assert len(_scritti(db)) == 4
    assert checks.state(db, "others")["next_at"] == "2026-12-21T07:00:00.000Z"


def test_an_object_the_jpl_does_not_know_keeps_no_comparison(db, enti):
    _mie(db, "02")
    enti["righe"] = [_riga(s, 9.1) for s in ("A11", "B22", "C33")]
    enti["guasto"] = {
        "horizons.api": {"result": " Matching small-bodies: \n    No matches found.\n"}
    }
    assert others.step(db, ORA) == "ok"
    assert _scritti(db) == [(None, 0, 0)]


def test_an_unsure_orbit_no_longer_leaves_out_who_is_compared(db, enti):
    _mie(db, "02", "03", "04", ar=30 + 2 * SECONDO)
    db.execute("UPDATE register_orbits SET ra_unsure = 5")
    db.commit()
    righe = by_measure.places(db, by_measure.Asked())
    assert by_measure.judged(righe) == []
    enti["righe"] = [_riga(s, 9.1, 30 + 2 * SECONDO) for s in ("A11", "B22", "C33")]
    others.step(db, ORA)
    buone = by_measure.judged(by_measure.places(db, by_measure.Asked()))
    s = residuals.summary([x for _, x in buone])
    assert (s.count, s.others, s.grade) == (3, 3, "good")
    assert s.rms == pytest.approx(0, abs=0.02)


def test_a_measure_corrected_is_judged_anew(db, enti):
    """Il file nuovo la sposta: il confronto di prima parlava del posto vecchio, e di un archivio
    vecchio non si rileggerebbe mai."""
    tardi = ORA + 400 * GIORNO
    _mie(db, "02", ar=30 + 5 * SECONDO)
    enti["righe"] = [_riga(s, 9.1) for s in ("A11", "B22", "C33")]
    others.step(db, tardi)
    riga = f"3202 | | |X99 |2026-12-09T02:00:00Z |{30 + 0.1 * SECONDO} |0 |18.2 |0.12 |G"
    register.put(db, "corretto", "\n".join([COLONNE, riga]))
    ((r, x),) = by_measure.places(db, by_measure.Asked())
    assert (x.others, r["their_measures"], round(x.size, 1)) == (0, 0, 0.1)  # intanto, l'orbita
    others.step(db, tardi + GIORNO)
    ((_, x),) = by_measure.places(db, by_measure.Asked())
    assert (x.others, round(x.size, 1)) == (3, 0.1)


def test_one_that_measures_all_night_does_not_push_the_others_out(db, enti):
    _mie(db, "02")
    fitte = [_riga("A11", 9.08 + k / 2000, 30 + 9 * SECONDO) for k in range(300)]
    enti["righe"] = [*fitte, _riga("B22", 8.9), _riga("C33", 8.8), _riga("C33", 8.7)]
    others.step(db, ORA)
    ((ar, misure, stazioni),) = _scritti(db)
    assert (misure, stazioni) == (6, 3) and ar == pytest.approx(0, abs=0.02)


def test_every_night_has_its_others(db, enti):
    """Le notti fitte non tolgono il posto a quelle dove gli altri sono passati piu' tardi."""
    for giorno in range(1, 17):
        _mie(db, "02", giorno=giorno)
    enti["codici"] = _codici("X99", *(f"A{k:02}" for k in range(20)))
    enti["righe"] = [_riga(f"A{k:02}", g + 0.3) for g in range(1, 17) for k in range(20)]
    assert others.step(db, ORA) == "ok"
    assert all(stazioni >= 12 for _, _, stazioni in _scritti(db))
    finite = len(_scritti(db)) == 16
    assert finite or checks.state(db, "others")["next_at"] == iso_z(ORA)
    while len(_scritti(db)) < 16:
        assert others.step(db, ORA) == "ok"
    assert all(stazioni >= 12 for _, _, stazioni in _scritti(db))


def test_the_end_of_a_night_and_the_start_of_the_next_are_two(db, enti):
    """Lo stesso giorno UTC, ventidue ore dopo: ognuna ha gli altri dalla sua parte."""
    _mie(db, "00", "22", giorno=10)
    enti["righe"] = [_riga(s, g) for s in ("A11", "B22") for g in (8.3, 8.31, 12.3, 12.31)]
    others.step(db, ORA)
    assert [x[1:] for x in _scritti(db)] == [(4, 2), (4, 2)]


def test_a_night_breaks_after_six_hours_without_a_measure():
    ore = [Seen("X99", ORA - dt.timedelta(hours=h), 0, 0) for h in (0, 6, 12.01, 13)]
    assert [len(n) for n in others._nights(ore)] == [2, 2]


def test_without_a_network_it_is_not_the_object_s_fault(db, enti):
    _mie(db, "02")
    enti["righe"] = [_riga(s, 9.1) for s in ("A11", "B22", "C33")]
    enti["guasto"] = {"get-obs": urllib.error.URLError("spenta")}
    assert others.step(db, ORA) == "unreachable"
    assert db.execute("SELECT COUNT(*) FROM register_other_asks").fetchone()[0] == 0


def test_a_round_says_how_many_it_compared_and_waits_its_time(db, enti, monkeypatch):
    monkeypatch.setattr(others, "MINE_MOST", 2)
    _mie(db, "02", "03", "04")
    _mie(db, "02", giorno=5, tre="3203")
    enti["righe"] = [_riga(s, 9.1) for s in ("A11", "B22", "C33")]
    assert others.step(db, ORA) == "ok"
    stato = checks.state(db, "others")
    assert (stato["changed"], stato["next_at"]) == (3, "2026-12-21T07:00:00.000Z")
    chiesti = db.execute("SELECT object_id FROM register_other_asks ORDER BY 1").fetchall()
    assert [r[0] for r in chiesti] == [1, 2]
    assert others.step(db, ORA + GIORNO - dt.timedelta(seconds=1)) is None


def test_one_that_reads_between_two_that_do_not_keeps_the_round_going(db, enti, monkeypatch):
    for giorno, tre in ((9, "3202"), (8, "3203"), (7, "3204")):
        _mie(db, "02", giorno=giorno, tre=tre)
    risposte = iter([ValueError, [], ValueError])

    def risponde(*_):
        cosa = next(risposte)
        if cosa is ValueError:
            raise ValueError
        return cosa

    monkeypatch.setattr(others, "_everybody", risponde)
    assert others.step(db, ORA) == "ok"
    assert len(_scritti(db)) == 1


def _viste(stazione, *ore):
    return [Seen(stazione, ORA + dt.timedelta(hours=h), h, 0) for h in ore]


def test_of_each_the_nearest_to_the_night_from_its_edges():
    """Dentro la notte sono tutte alla stessa distanza, in ordine; due giorni dal bordo sono in."""
    notte = _viste("X99", 5, 0)
    dentro = _viste("A11", 1, 4, 2, 3)
    assert others._near(notte, dentro) == dentro[:3]
    fuori = _viste("B22", -48, 53, 53.001)
    assert others._near(notte, fuori) == fuori[:2]
    tanti = [o for k in range(13) for o in _viste(f"A{k:02}", 6 + k / 10)]
    assert [o.station for o in others._near(notte, tanti)] == [f"A{k:02}" for k in range(12)]


def test_a_question_carries_the_nights_that_fit_and_no_more(monkeypatch):
    monkeypatch.setattr(others, "MINE_MOST", 4)
    monkeypatch.setattr(others, "OTHERS_MOST", 6)
    notti = [m for g in range(3) for m in _viste("X99", -200 * g, -200 * g - 1)]
    loro = [o for g in range(3) for o in _viste("A11", *(-200 * g - k / 10 for k in range(3)))]
    assert [len(x) for x in others.batch(notti, loro)] == [4, 6]  # le misure proprie, al limite
    monkeypatch.setattr(others, "MINE_MOST", 6)
    assert [len(x) for x in others.batch(notti, loro)] == [4, 6]  # quelle degli altri, al limite
    monkeypatch.setattr(others, "OTHERS_MOST", 5)
    assert [len(x) for x in others.batch(notti, loro)] == [2, 3]
    monkeypatch.setattr(others, "OTHERS_MOST", 2)
    assert [len(x) for x in others.batch(notti, loro)] == [2, 3]  # una notte almeno
    assert others.batch([], loro) == ([], [])


def test_the_parallax_turns_with_the_longitude_and_the_ascension_goes_round():
    """Due punti dell'equatore a sessanta gradi distano un raggio: visti da li', l'oggetto si
    sposta di quell'angolo; oltre i 180 gradi l'ascensione resta fra 0 e 360."""
    centro = np.array([[300.0, 90.0, 0.01]] * 2)  # dal polo del cielo si vedono di faccia
    a, b = seen_from(centro, [ORA] * 2, [Observatory(x, 1.0, 0.0) for x in (60.0, 120.0)])
    lontani = [
        np.array([math.cos(math.radians(r)), math.sin(math.radians(r))]) * math.radians(90 - d)
        for r, d in (a, b)
    ]
    raggio = 6378.137 / 149_597_870.7 / 0.01
    assert math.dist(*lontani) == pytest.approx(raggio, rel=0.001)
    ((ar, _),) = seen_from(np.array([[300.0, 0.0, 1000.0]]), [ORA], [Observatory(0.0, 1.0, 0.0)])
    assert ar == pytest.approx(300, abs=1e-5)


def test_an_object_not_finished_goes_on_in_the_next_round(db, enti, monkeypatch):
    monkeypatch.setattr(others, "MINE_MOST", 2)
    monkeypatch.setattr(others, "QUESTIONS_MOST", 1)
    _mie(db, "02", "03", "04")
    others.step(db, ORA)
    assert (len(_scritti(db)), checks.state(db, "others")["next_at"]) == (2, iso_z(ORA))
    others.step(db, ORA)
    assert len(_scritti(db)) == 3


def test_the_hourly_round_compares_too(db, db_path, monkeypatch):
    fatti = []
    monkeypatch.setattr(orbits.others, "step", lambda c, ora: fatti.append(ora))
    for modulo in ("lists", "moving", "published", "residuals", "ranking", "elements", "fetch"):
        monkeypatch.setattr(getattr(orbits, modulo), "step", lambda *a, **k: None)
    orbits.round_once(type("S", (), {"db_path": db_path})())
    assert len(fatti) == 1


def test_a_measure_gone_while_it_answers_writes_nothing(db, enti, monkeypatch):
    _mie(db, "02")
    enti["righe"] = [_riga(s, 9.1) for s in ("A11", "B22", "C33")]
    vero = others._against

    def intanto(*a):
        db.execute("DELETE FROM register_files")
        db.execute("DELETE FROM register_measures")
        db.execute("DELETE FROM register_objects")
        db.commit()
        return vero(*a)

    monkeypatch.setattr(others, "_against", intanto)
    assert others.step(db, ORA) == "ok"
    assert _scritti(db) == []
