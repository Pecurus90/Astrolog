"""La scheda Misure (ricerca-registro.md): i posti misurati coi residui, le luminosita' per
serie. Righe e orbite inventate."""

import pytest

from astrolog.api import research_measures
from astrolog.db.connect import connect
from astrolog.research import by_measure, register, residuals
from astrolog.research.by_measure import Asked, LightSeries, TargetDot
from group_bench import luogo
from test_research_reports import COLONNE, STELLA, aavso

ROTTA = "/api/v1/research/register/measures"
ARCSEC = 1 / 3600


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    c.commit()
    yield c
    c.close()


def _ades(tre, *ore, giorno=9, stazione="X99", anno=2026):
    righe = [f"{tre} |{stazione} |{anno}-12-{giorno:02}T{o}Z |30 |0 |18.2 |0.12 |G" for o in ore]
    return "\n".join([COLONNE, *righe])


def _orbita(db, ora, ar=0.0, dec=0.0, incerta=0.0):
    """L'orbita mette l'oggetto cosi' lontano, in secondi d'arco: il residuo e' ar, dec."""
    db.execute(
        "INSERT INTO register_orbits SELECT id, at_utc, 30 - ?, 0 - ?, 3600, 0, ?, 0, 45,"
        " '2026-12-20' FROM register_measures WHERE substr(at_utc, 12, 2) = ?",
        (ar * ARCSEC, dec * ARCSEC, incerta, ora),
    )


def _ore(righe):
    return [r["at_utc"][11:13] for r, _ in righe]


def test_the_places_the_newest_first_with_their_residual(db, monkeypatch):
    register.put(db, "a", _ades("3202 | |", "02:00:00", "03:00:00", "04:00:00"))
    register.put(db, "b", aavso(STELLA))
    _orbita(db, "03", 0.3, 0.4)
    righe = by_measure.places(db, Asked())
    assert _ore(righe) == ["04", "03", "02"]
    (r, x) = righe[1]
    assert (r["name"], r["station"], r["mag"], r["band"], r["state"]) == (
        "(3202)", "X99", 18.2, "G", "provisional",
    )  # fmt: skip
    assert x is not None and (x.ra, x.dec, x.size) == pytest.approx((0.3, 0.4, 0.5), abs=1e-6)
    assert [righe[0][1], righe[2][1]] == [None, None]
    monkeypatch.setattr(by_measure.objects, "MEASURES_MOST", 2)
    assert _ore(by_measure.places(db, Asked())) == ["04", "03"]
    assert len(by_measure.places(db, Asked(), every=True)) == 3


def test_the_place_of_the_orbit_at_another_instant_is_not_looked_at(db):
    register.put(db, "a", _ades("3202 | |", "02:00:00"))
    _orbita(db, "02", 0.3, 0.4)
    db.execute("UPDATE register_orbits SET at_utc = '2026-12-09T02:00:00.400Z'")
    assert by_measure.places(db, Asked())[0][1] is None


def test_a_measure_in_two_files_says_the_newest(db):
    register.put(db, "a", _ades("3202 | |", "02:00:00"))
    register.put(db, "b", _ades("3202 | |", "02:00:00").replace("|18.2", "|17.1"))
    ((r, _),) = by_measure.places(db, Asked())
    assert r["mag"] == 17.1


@pytest.mark.parametrize(
    "chiesto, ore",
    [
        (Asked(), ["05", "04", "03", "02"]),
        (Asked(station="Y88"), ["03"]),
        (Asked(object_id=2), ["04"]),
        (Asked(year=2025), ["02"]),
        (Asked("X99", 1, 2026), ["05"]),
        (Asked(year=1999), []),
    ],
)
def test_a_station_an_object_a_year(db, chiesto, ore):
    register.put(db, "a", _ades("3202 | |", "02:00:00", anno=2025))
    register.put(db, "b", _ades("3202 | |", "03:00:00", stazione="Y88"))
    register.put(db, "c", _ades("1 | |", "04:00:00"))
    register.put(db, "d", _ades("3202 | |", "05:00:00"))
    assert _ore(by_measure.places(db, chiesto)) == ore
    assert by_measure.years(db) == [2026, 2025]


def test_only_what_tells_of_the_measures_is_judged_and_drawn(db):
    """Le rifiutate e quelle con l'orbita incerta fuori; oltre il bordo, sul bordo."""
    register.put(db, "a", _ades("3202 | |", *(f"0{h}:00:00" for h in range(1, 8))))
    _orbita(db, "01", 0.6, -0.8)
    _orbita(db, "07", 0, 0, incerta=1.0)
    _orbita(db, "02", 5, -7)
    _orbita(db, "03", 0.1, 0.1)
    _orbita(db, "04", 0.2, 0, incerta=1.01)
    _orbita(db, "05", -9, 1.2)
    db.execute("UPDATE register_measures SET state = 'rejected' WHERE at_utc LIKE '%T03%'")
    punti = by_measure.target(by_measure.judged(by_measure.places(db, Asked())))
    assert [(p.x, p.y, p.far) for p in punti] == [
        (0, 0, False),
        (-1.6, pytest.approx(1.2, abs=1e-6), True),
        (1.6, -1.6, True),
        (pytest.approx(0.6, abs=1e-6), pytest.approx(-0.8, abs=1e-6), punti[3].far),
    ]
    limite = residuals.Residual(0.6, 0.8, 0, 0, 0), residuals.Residual(0.61, 0.8, 0, 0, 1)
    assert [p.far for p in by_measure.target([({"id": 1}, x) for x in limite])] == [False, True]
    assert by_measure.target([({"id": 7}, limite[0])]) == [TargetDot(7, 0.6, 0.8, False)]


def _serie(db, **campi):
    return by_measure.series(db, Asked(**campi))


def test_a_series_for_each_object_night_and_band(db):
    """La notte dell'8 dicembre, quella dopo un'altra serie; il B una serie sua."""
    base = STELLA.replace("2461383.589", "{}").replace("11.135,0.003,V", "{},{},{}")
    righe = [
        base.format("2461383.40", "11.2", "0.004", "V"),
        base.format("2461383.45", "11.6", "0.010", "V"),
        base.format("2461383.50", "<14.5", "na", "V"),
        base.format("2461383.51", "12.1", "0.002", "B"),
        base.format("2461384.40", "<13.9", "na", "V"),
    ]
    register.put(db, "a", aavso(*righe))
    register.put(
        db, "b", aavso(base.format("2461383.40", "9.1", "0.01", "V").replace("SS CYG", "V1"))
    )
    register.put(db, "c", _ades("3202 | |", "02:00:00"))
    db.execute("UPDATE register_measures SET state = 'confirmed', published_in = 'x' WHERE id < 3")
    db.execute("UPDATE register_measures SET state = 'confirmed', published_in = 'x' WHERE id = 6")
    n, dopo = "2026-12-08", "2026-12-09"
    assert _serie(db) == [
        LightSeries(1, "SS CYG", dopo, "V", 1, None, None, None, "provisional"),
        LightSeries(2, "V1", n, "V", 1, 0.01, 9.1, 9.1, "confirmed"),
        LightSeries(1, "SS CYG", n, "V", 3, pytest.approx(0.007), 11.2, 11.6, "provisional"),  # pyright: ignore
        LightSeries(1, "SS CYG", n, "B", 1, 0.002, 12.1, 12.1, "provisional"),
    ]
    assert [s.object_id for s in _serie(db, object_id=2)] == [2]
    assert _serie(db, station="X99") == [] and _serie(db, year=2020) == []
    assert len(_serie(db, station="XYZ", year=2026)) == 4


def test_a_star_s_night_is_home_s_and_one_out_of_the_calendar_comes_last(db):
    """Le 11:31 di Greenwich a casa sono gia' passato mezzogiorno."""
    register.put(db, "a", aavso(STELLA.replace("2461383.589", "2461384.98")))
    register.put(db, "b", aavso(STELLA.replace("SS CYG", "V1")))
    db.execute("UPDATE register_measures SET at_utc = '0001-01-01T05:00:00.000Z' WHERE id = 2")
    assert [(s.name, s.night) for s in by_measure.series(db, Asked())] == [
        ("SS CYG", "2026-12-10"), ("V1", None),
    ]  # fmt: skip


def test_the_routes(client_vuoto, db):
    register.put(db, "a", _ades("3202 | |", *(f"0{h}:00:00" for h in range(1, 6))))
    register.put(db, "b", aavso(STELLA))
    _orbita(db, "01", 0.3, 0.4)
    _orbita(db, "02", 0.6, 0.9)
    _orbita(db, "03", -0.3, 0.4)
    _orbita(db, "04", 0, 0, incerta=2)
    db.commit()
    r = client_vuoto.get(f"{ROTTA}/places").json()
    assert (r["years"], len(r["places"]), r["unsure"], r["shown_arcsec"]) == ([2026], 5, 1, 1.6)
    assert r["check"] == {"attempted_at": None, "status": None}
    assert len(r["dots"]) == 3 and set(r["dots"][0]) == {"id", "x", "y", "far"}
    assert (r["summary"]["count"], r["summary"]["ra"]) == (3, pytest.approx(0.2, abs=1e-6))
    uno, due, *_, ultimo = r["places"][::-1]
    assert uno == {
        "id": uno["id"], "object_id": 1, "name": "(3202)", "station": "X99",
        "at_utc": "2026-12-09T01:00:00.000Z", "ra_deg": 30, "dec_deg": 0, "mag": 18.2, "band": "G",
        "state": "provisional", "published_in": None, "far": False,
        "residual_arcsec": pytest.approx(0.5, abs=1e-6),
        "residual_ra": pytest.approx(0.3, abs=1e-6), "residual_dec": pytest.approx(0.4, abs=1e-6),
        "others_arcsec": None, "their_measures": 0, "their_stations": 0,
    }  # fmt: skip
    assert due["far"] is True
    assert [ultimo[k] for k in ("residual_arcsec", "residual_ra", "residual_dec", "far")] == [
        None, None, None, False,
    ]  # fmt: skip
    db.execute(
        "INSERT INTO register_others SELECT id, at_utc, 30, 0, 0.3, -0.4, 12, 5, 'x'"
        " FROM register_measures WHERE substr(at_utc, 12, 2) = '02'"
    )
    db.commit()
    due = client_vuoto.get(f"{ROTTA}/places").json()["places"][3]
    assert (due["far"], due["residual_arcsec"] > 1, due["others_arcsec"]) == (
        False, True, pytest.approx(0.5),
    )  # fmt: skip
    assert (due["their_measures"], due["their_stations"]) == (12, 5)
    for dove in ({"station": "Y88"}, {"object_id": 2}, {"year": 2025}):
        r = client_vuoto.get(f"{ROTTA}/places", params=dove).json()
        assert (r["places"], r["summary"], r["years"]) == ([], None, [2026])
    r = client_vuoto.get(f"{ROTTA}/series").json()
    assert (r["years"], [s["name"] for s in r["series"]]) == ([2026], ["SS CYG"])
    assert client_vuoto.get(f"{ROTTA}/series", params={"year": 0}).status_code == 422


def test_the_residuals_are_asked_on_request(client_vuoto, monkeypatch):
    chiesto = []

    def giro(conn, now):
        chiesto.append(now.tzinfo)
        research_measures.checks.record(
            conn, "jpl", now, research_measures.checks.Round("limited", 0, residuals.BACK_OFF)
        )

    monkeypatch.setattr(research_measures.residuals, "ask_now", giro)
    r = client_vuoto.post(f"{ROTTA}/residuals").json()
    assert r["status"] == "limited" and r["attempted_at"] is not None
    assert len(chiesto) == 1 and chiesto[0] is not None
