"""Le Statistiche della Ricerca (passo 44.6.1.6, ricerca-registro.md): per mese, per tipo, da cosa
dipendono i residui, quanto sono buone le misure di un oggetto. Righe e orbite inventate."""

import datetime as dt

import pytest

from astrolog.api import research_statistics
from astrolog.db.connect import connect
from astrolog.research import objects, register, statistics
from astrolog.research.objects import Words
from astrolog.research.residuals import Residual
from astrolog.research.statistics import Band, Factor, KindCount, MonthCount, When
from group_bench import luogo
from test_research_reports import COLONNE, STELLA, aavso

ROTTA = "/api/v1/research/register"
ARCSEC = 1 / 3600


@pytest.fixture
def db(db_path, monkeypatch):
    c = connect(db_path)
    luogo(c)
    monkeypatch.setattr(statistics, "home_tonight", lambda conn: conn and dt.date(2026, 12, 26))
    c.commit()
    yield c
    c.close()


def _ades(tre, *quando, stazione="X99", mag="18.2"):
    righe = [f"{tre} |{stazione} |{q}:00Z |30 |0 |{mag} |0.12 |G" for q in quando]
    return "\n".join([COLONNE, *righe])


def _orbita(db, dove, residuo, altezza=45.0, moto=3600.0):
    """L'orbita mette ogni misura cosi' lontano in declinazione, in secondi d'arco."""
    db.execute(
        "INSERT INTO register_orbits SELECT id, at_utc, 30, 0 - ?, ?, 0, 0, 0, ?, '2026-12-20'"  # noqa: S608
        f" FROM register_measures m WHERE {dove}",
        (residuo * ARCSEC, moto, altezza),
    )


def _notte(giorno, quante):
    return [f"2026-12-{giorno:02}T21:{m:02}" for m in range(quante)]


def _x(misura):
    return Residual(misura, 0, 0, 0, 0)


def test_the_months_beside_those_of_the_year_before(db):
    register.put(db, "a", _ades("3202 | |", "2026-01-10T21:00", "2026-01-10T22:00"))
    register.put(db, "b", _ades("3202 | |", "2026-12-10T21:00", "2025-01-10T21:00"))
    register.put(db, "c", _ades("1 | |", *(f"2025-12-10T2{h}:00" for h in range(4))))
    s = statistics.statistics(db)
    assert (s.years, s.year, s.measures, s.measures_before) == ([2026, 2025], 2026, 3, 5)
    assert len(s.months) == 12
    assert (s.months[0], s.months[1], s.months[11]) == (
        MonthCount(2, 1, 0.5, 0.25, When.PAST), MonthCount(0, 0, 0, 0, When.PAST),
        MonthCount(1, 4, 0.25, 1, When.CURRENT),
    )  # fmt: skip
    prima = statistics.statistics(db, year=2025)
    assert (prima.year, prima.measures, prima.measures_before) == (2025, 5, 0)
    assert prima.months[11] == MonthCount(4, 0, 1, 0, When.PAST)


def test_a_month_to_come_is_not_an_empty_one(db, monkeypatch):
    monkeypatch.setattr(statistics, "home_tonight", lambda conn: dt.date(2026, 3, 1))
    register.put(db, "a", _ades("3202 | |", "2026-01-10T21:00"))
    quando = [m.when for m in statistics.statistics(db).months]
    assert quando == [When.PAST] * 2 + [When.CURRENT] + [When.FUTURE] * 9
    assert {m.when for m in statistics.statistics(db, year=2025).months} == {When.PAST}
    assert {m.when for m in statistics.statistics(db, year=2027).months} == {When.FUTURE}


def test_the_kinds_of_the_year_the_most_measured_first(db):
    register.put(db, "a", _ades("3202 | |", "2026-01-10T21:00", "2025-01-10T21:00"))
    register.put(db, "b", _ades("1 | |", "2026-01-11T21:00"))
    register.put(db, "c", aavso(*(STELLA.replace(".589", f".{k}89") for k in range(1, 5))))
    s = statistics.statistics(db)
    assert s.kinds == [KindCount("star", 1, 4, 1), KindCount("asteroid", 2, 2, 0.5)]
    assert statistics.statistics(db, year=2025).kinds == [KindCount("asteroid", 1, 1, 1)]


def test_two_objects_of_a_month_add_up(db):
    register.put(db, "a", _ades("3202 | |", "2026-01-10T21:00", "2026-01-10T22:00"))
    register.put(db, "b", _ades("1 | |", "2026-01-11T21:00"))
    assert statistics.statistics(db).months[0].count == 3


def test_the_residuals_are_of_that_year_only(db):
    register.put(db, "a", _ades("3202 | |", *_notte(9, 4)))
    altri = [q.replace("2026", "2025") for q in _notte(9, 4)]
    register.put(db, "b", _ades("1 | |", *altri))
    _orbita(db, "1", 0.3)
    assert statistics.statistics(db).quality == []


def test_a_night_of_an_unknown_station_is_the_one_at_home(db):
    """Le 11:30 di Greenwich: a casa mezzogiorno e' passato, ed e' gia' la notte dopo."""
    quando = [f"2026-12-10T11:{m}" for m in range(30, 34)]
    register.put(db, "a", _ades("3202 | |", *quando, *_notte(9, 4), stazione="Y88"))
    _orbita(db, "1", 0.3)
    (d,) = statistics.statistics(db).quality
    assert [(b.night, b.count) for b in d.bands] == [("2026-12-09", 4), ("2026-12-10", 4)]


def test_a_station_alone_and_none_at_all(db):
    vuoto = statistics.statistics(db)
    assert (vuoto.years, vuoto.year, vuoto.measures, vuoto.kinds, vuoto.quality) == (
        [], None, 0, [], [],
    )  # fmt: skip
    assert {(m.count, m.share, m.when) for m in vuoto.months[:11]} == {(0, 0, When.PAST)}
    register.put(db, "a", _ades("3202 | |", *_notte(9, 4), stazione="Y88"))
    register.put(db, "b", _ades("1 | |", *_notte(10, 4), *_notte(11, 4)))
    _orbita(db, "1", 0.3)
    assert statistics.statistics(db, "Y88").measures == 4
    assert statistics.statistics(db, "Y88").quality == []  # una notte sola non si confronta
    assert [len(d.bands) for d in statistics.statistics(db, "X99").quality] == [2]


def test_one_out_of_the_counts_is_in_none(db):
    register.put(db, "a", _ades("3202 | |", *_notte(9, 4), *_notte(10, 4)))
    register.put(db, "b", _ades("1 | |", *_notte(11, 4), *_notte(12, 4)))
    register.put(db, "c", _ades("1 | |", "2024-12-10T21:00"))
    _orbita(db, "1", 0.3)
    objects.write(db, 2, Words(uncounted=True))
    s = statistics.statistics(db)
    assert (s.years, s.measures, [k.objects for k in s.kinds]) == ([2026], 8, [1])
    assert [[b.night for b in d.bands] for d in s.quality] == [["2026-12-09", "2026-12-10"]]


def test_the_bands_are_of_the_user_s_own_values(db):
    """Trentadue misure in quattro fasce di otto, ai valori che ci sono."""
    fasce = statistics._split([(float(v), _x(1 + v // 8)) for v in range(31, -1, -1)])
    assert [(b.low, b.high, b.count, b.rms, b.share, b.night) for b in fasce] == [
        (0, 7, 8, 1, 0.25, None), (8, 15, 8, 2, 0.5, None), (16, 23, 8, 3, 0.75, None),
        (24, 31, 8, 4, 1, None),
    ]  # fmt: skip
    assert [b.count for b in statistics._split([(float(v), _x(1)) for v in range(23)])] == [12, 11]
    assert [b.count for b in statistics._split([(float(v), _x(1)) for v in range(15)])] == [15]
    assert len(statistics._split([(float(v), _x(1)) for v in range(80)])) == 4
    assert statistics._split([]) == []


@pytest.mark.parametrize(
    "valori, fasce",
    [
        ([18.2] * 15 + [19.0], [16]),  # una sola sopra il confine non fa fascia
        ([18.2] * 20 + [19.0] * 3, [23]),
        ([18.2] * 20 + [18.3] * 3 + [18.5] * 8 + [19.0], [20, 12]),
        ([18.2] * 8 + [19.0] * 8, [8, 8]),
        ([17.0] * 7 + [18.2] * 9, [16]),
        ([17.0] * 3 + [18.2] * 20 + [19.0] * 8, [23, 8]),
    ],
)
def test_no_band_has_fewer_than_eight(valori, fasce):
    assert [b.count for b in statistics._split([(v, _x(1)) for v in valori])] == fasce


def test_one_lucky_measure_is_not_the_best(db):
    register.put(db, "a", _ades("3202 | |", *_notte(9, 15), mag="18.2"))
    register.put(db, "b", _ades("3202 | |", "2026-12-09T22:00", mag="19"))
    _orbita(db, "id <= 15", 0.3)
    _orbita(db, "id > 15", 0.02)
    assert statistics.statistics(db).quality == []


def test_the_counts_have_no_limit_of_a_screen(db, monkeypatch):
    """Chi e' stato misurato prima di altri tanti ha la sua qualita' lo stesso."""
    monkeypatch.setattr(objects, "MEASURES_MOST", 4)
    register.put(db, "a", _ades("3202 | |", *_notte(9, 4)))
    register.put(db, "b", _ades("1 | |", *_notte(10, 4)))
    _orbita(db, "1", 0.3)
    assert sorted(statistics.qualities(db)) == [1, 2]
    assert [b.count for b in statistics.statistics(db).quality[0].bands] == [4, 4]


def test_a_year_still_going_is_beside_the_same_part_of_the_one_before(db, monkeypatch):
    monkeypatch.setattr(statistics, "home_tonight", lambda conn: dt.date(2026, 3, 10))
    register.put(db, "a", _ades("3202 | |", "2026-01-10T21:00", "2026-02-10T21:00"))
    prima = ("2025-01-10T21:00", "2025-03-10T21:00", "2025-03-11T21:00", "2025-11-10T21:00")
    register.put(db, "b", _ades("1 | |", *prima, "2024-01-10T21:00", "2024-11-10T21:00"))
    s = statistics.statistics(db)
    assert (s.measures, s.measures_before, s.measures_same_period, s.change) == (2, 4, 2, 0)
    s = statistics.statistics(db, year=2025)  # finito: l'anno prima intero
    assert (s.measures, s.measures_before, s.measures_same_period, s.change) == (4, 2, 2, 2)


def test_equal_values_stay_in_one_band(db):
    """Una magnitudine sola per tutte: non si spezza a caso."""
    fasce = statistics._split([(18.0, _x(0))] * 40)
    assert [(b.low, b.high, b.count, b.share) for b in fasce] == [(18, 18, 40, 0)]


def _banda(rms, quante=8):
    return Band(0, 1, None, quante, rms, 1)


@pytest.mark.parametrize(
    "scarti, meglio, peggio",
    [
        ([0.2, 0.3, 0.6], 0, 2),
        ([0.6, 0.3, 0.2], 2, 0),
        ([0.3, 0.32], None, None),
        ([0.4, 0.4], None, None),
        ([0.0, 0.0], None, None),
    ],
)
def test_a_difference_is_told_only_when_it_is_sure(scarti, meglio, peggio):
    d = statistics._dependence(Factor.SPEED, [_banda(s) for s in scarti])
    assert d is not None and (d.best, d.worst) == (meglio, peggio)


def test_how_sure_is_two_sigmas():
    """Di otto misure uno scarto e' sicuro a un quarto di se': il confine sopra 0,4 e' 0,886."""

    def peggio(scarto, quante):
        d = statistics._dependence(Factor.SPEED, [_banda(0.4, quante), _banda(scarto, quante)])
        assert d is not None
        return d.worst

    assert (peggio(0.88, 8), peggio(0.89, 8), peggio(0.55, 80)) == (None, 1, 1)
    assert statistics._dependence(Factor.SPEED, [_banda(1)]) is None


def test_what_the_residuals_go_with(db):
    """Deboli e basse vanno peggio; la velocita' e' di tutte la stessa."""
    register.put(db, "a", _ades("3202 | |", *_notte(9, 10), mag="17"))
    register.put(db, "b", _ades("3202 | |", *_notte(10, 10), mag="19"))
    _orbita(db, "at_utc < '2026-12-10'", 0.2, 70, 1800)
    _orbita(db, "at_utc > '2026-12-10'", 0.8, 25, 1800)
    d = {x.factor: x for x in statistics.statistics(db).quality}
    assert list(d) == ["magnitude", "altitude", "night"]
    mag, alt, notte = d.values()
    assert [(b.low, b.high, round(b.rms, 3), b.share) for b in mag.bands] == [
        (17, 17, 0.2, pytest.approx(0.25)), (19, 19, 0.8, 1),
    ]  # fmt: skip
    assert (mag.best, mag.worst) == (0, 1)
    assert [(b.low, b.high) for b in alt.bands] == [(25, 25), (70, 70)]
    assert (alt.best, alt.worst) == (1, 0)
    assert [(b.night, b.count, b.low, b.high) for b in notte.bands] == [
        ("2026-12-09", 10, None, None), ("2026-12-10", 10, None, None),
    ]  # fmt: skip


def test_the_speed_is_in_arcseconds_a_minute(db):
    register.put(db, "a", _ades("3202 | |", *_notte(9, 16)))
    _orbita(db, "id <= 8", 0.2, moto=600)
    _orbita(db, "id > 8", 0.2, moto=1200)
    (d,) = statistics.statistics(db).quality
    assert d.factor == "speed"
    assert [(b.low, b.high) for b in d.bands] == [
        (pytest.approx(10), pytest.approx(10)), (pytest.approx(20), pytest.approx(20)),
    ]  # fmt: skip


def test_the_last_nights_with_enough_measures(db):
    for giorno in range(1, 9):
        register.put(db, str(giorno), _ades("3202 | |", *_notte(giorno, 2 if giorno == 7 else 3)))
    _orbita(db, "1", 0.3)
    (d,) = [x for x in statistics.statistics(db).quality if x.factor == "night"]
    assert [b.night and b.night[-2:] for b in d.bands] == ["02", "03", "04", "05", "06", "08"]


def test_how_good_the_places_of_each_object_are(db):
    register.put(db, "a", _ades("3202 | |", *_notte(9, 4)))
    register.put(db, "b", _ades("1 | |", *_notte(10, 2)))
    register.put(db, "c", _ades("2 | |", *_notte(11, 3), stazione="Y88"))
    _orbita(db, "1", 0.3)
    tutte = statistics.qualities(db)
    assert {i: (q.count, round(q.rms, 6)) for i, q in tutte.items()} == {1: (4, 0.3), 3: (3, 0.3)}
    assert list(statistics.qualities(db, "Y88")) == [3]
    assert list(statistics.qualities(db, object_id=1)) == [1]


def test_the_routes(client_vuoto, db):
    register.put(db, "a", _ades("3202 | |", *_notte(9, 4), *_notte(10, 4)))
    _orbita(db, "1", 0.3)
    db.commit()
    r = client_vuoto.get(f"{ROTTA}/statistics").json()
    assert (r["year"], r["years"], r["measures"], len(r["months"])) == (2026, [2026], 8, 12)
    assert r["kinds"] == [{"kind": "asteroid", "objects": 1, "measures": 8, "share": 1}]
    assert [(d["factor"], d["best"], len(d["bands"])) for d in r["quality"]] == [("night", None, 2)]
    r = client_vuoto.get(f"{ROTTA}/statistics", params={"year": 2020, "station": "X99"}).json()
    assert (r["year"], r["measures"], r["years"]) == (2020, 0, [2026])
    assert client_vuoto.get(f"{ROTTA}/statistics", params={"year": 0}).status_code == 422
    (o,) = client_vuoto.get(f"{ROTTA}/objects").json()["objects"]
    assert (o["quality"]["count"], round(o["quality"]["rms"], 6)) == (8, 0.3)
    assert client_vuoto.get(f"{ROTTA}/objects/1").json()["object"]["quality"] == o["quality"]
    assert research_statistics.router.prefix == ROTTA
