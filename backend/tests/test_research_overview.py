"""La Panoramica della Ricerca (passo 44.6.1.6, ricerca-registro.md): conti, novita' degli enti,
ultime notti, oggetti da osservare. Righe inventate."""

import pytest

from astrolog.api import research_overview
from astrolog.db.connect import connect
from astrolog.research import objects, overview, register
from astrolog.research.objects import Words
from astrolog.research.overview import MeasuredNight, RegisterCounts
from group_bench import luogo
from test_research_reports import COLONNE, STELLA, aavso

ROTTA = "/api/v1/research/register"
SERA, DOPO = "2026-12-20T07:00:00.000Z", "2026-12-21T07:00:00.000Z"


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    c.commit()
    yield c
    c.close()


def _ades(tre, *ore, giorno=9, stazione="X99"):
    righe = [f"{tre} |{stazione} |2026-12-{giorno:02}T{o}:00Z |30 |0 |18.2 |0.12 |G" for o in ore]
    return "\n".join([COLONNE, *righe])


def _detto(db, dove, stato, quando, circolare=None):
    db.execute(
        f"UPDATE register_measures SET state = ?, state_at = ?, published_in = ?, unread = 1"  # noqa: S608
        f" WHERE {dove}",
        (stato, quando, circolare),
    )


def test_how_much_was_measured_and_what_became_of_it(db):
    register.put(db, "a", _ades("3202 | |", "20:00", "21:00", "22:00"))
    register.put(db, "b", _ades("1 | |", "21:00", giorno=11))
    register.put(db, "c", aavso(STELLA))
    _detto(db, "id = 1", "confirmed", SERA, "MPEC 2026-X1")
    _detto(db, "id = 2", "confirmed", SERA, "MPS 145016")
    _detto(db, "id = 3", "rejected", SERA)
    _detto(db, "id = 4", "confirmed", SERA, "MPEC 2026-X1")
    assert overview.overview(db).counts == RegisterCounts(5, 3, 1, 1, 3, 3, 1)
    assert overview.overview(db, "X99").counts == RegisterCounts(4, 3, 0, 1, 2, 2, 1)
    assert overview.overview(db, "nessuna").counts == RegisterCounts(0, 0, 0, 0, 0, 0, 0)


def test_what_is_out_of_the_counts_is_in_none_of_them(db):
    register.put(db, "a", _ades("3202 | |", "20:00"))
    register.put(db, "b", _ades("1 | |", "21:00", giorno=11))
    _detto(db, "1", "confirmed", SERA, "MPEC 2026-X1")
    objects.write(db, 2, Words(uncounted=True, watched=True))
    o = overview.overview(db)
    assert o.counts == RegisterCounts(1, 1, 0, 0, 1, 1, 1)
    assert [n.name for n in o.news] == ["(3202)"] and len(o.nights) == 1
    assert [x.name for x in o.watched] == ["(1)"]  # ma da osservare resta


def test_the_news_of_an_object_come_together_the_last_first(db):
    register.put(db, "a", _ades("3202 | |", "20:00", "21:00", "22:00", "23:00"))
    register.put(db, "b", _ades("1 | |", "21:00", giorno=11))
    _detto(db, "id <= 2", "confirmed", SERA, "MPEC 2026-X1")
    _detto(db, "id = 3", "rejected", SERA)
    _detto(db, "id = 5", "confirmed", DOPO, "MPS 1")

    def dette():
        return [(n.name, n.state, n.published_in, n.count, n.at, n.fresh)
                for n in overview.overview(db).news]  # fmt: skip

    prime = dette()
    assert prime[0] == ("(1)", "confirmed", "MPS 1", 1, DOPO, True)
    assert sorted(prime[1:], key=lambda n: n[1]) == [
        ("(3202)", "confirmed", "MPEC 2026-X1", 2, SERA, True),
        ("(3202)", "rejected", None, 1, SERA, True),
    ]
    overview.news_read(db, SERA)
    assert [n[5] for n in dette()] == [True, False, False]
    overview.news_read(db, DOPO)
    assert [n[5] for n in dette()] == [False] * 3


def test_the_last_said_come_first_then_the_last_objects(db):
    for k in range(1, 5):
        register.put(db, str(k), _ades(f"{k} | |", "20:00", "21:00", giorno=k))
    _detto(db, "object_id = 1", "confirmed", DOPO, "MPS 1")
    _detto(db, "object_id = 2", "rejected", SERA)
    _detto(db, "object_id = 3", "confirmed", SERA, "MPS 1")
    _detto(db, "object_id = 4", "rejected", SERA)
    _detto(db, "id = 8", "rejected", SERA, "MPEC 2026-Y1")
    assert [n.object_id for n in overview.overview(db).news] == [1, 4, 4, 3, 2]


def test_a_star_s_night_is_home_s(db):
    """Le 11:31 di Greenwich a casa sono gia' passato mezzogiorno."""
    register.put(db, "a", aavso(STELLA.replace("2461383.589", "2461384.98")))
    assert [n.night for n in overview.overview(db).nights] == ["2026-12-10"]


def test_the_news_of_another_station_stay_new(db):
    register.put(db, "a", _ades("3202 | |", "20:00"))
    register.put(db, "b", _ades("1 | |", "20:00", stazione="Y88"))
    _detto(db, "1", "confirmed", SERA, "MPS 1")
    overview.news_read(db, SERA, "X99")
    assert {n.name: n.fresh for n in overview.overview(db).news} == {"(3202)": False, "(1)": True}


def test_a_circular_counts_only_for_what_it_confirms(db):
    register.put(db, "a", _ades("3202 | |", "20:00", "21:00"))
    _detto(db, "id = 1", "rejected", SERA, "MPEC 2026-Y1")
    assert overview.overview(db).counts.circulars == 0
    _detto(db, "id = 2", "confirmed", SERA, "MPEC 2026-Y1")
    assert overview.overview(db).counts.circulars == 1


def test_only_the_last_news_and_nights(db, monkeypatch):
    for giorno in range(1, 6):
        register.put(db, str(giorno), _ades(f"{giorno} | |", "21:00", giorno=giorno))
        _detto(db, f"id = {giorno}", "confirmed", f"2026-12-1{giorno}", "MPS 1")
    monkeypatch.setattr(overview, "NEWS_MOST", 2)
    monkeypatch.setattr(overview, "NIGHTS_MOST", 3)
    o = overview.overview(db)
    assert [n.name for n in o.news] == ["(5)", "(4)"]
    assert [n.night[-2:] for n in o.nights] == ["05", "04", "03"]


def test_a_night_a_row_a_station(db):
    register.put(db, "a", _ades("3202 | |", "20:00", "22:00"))
    register.put(db, "b", _ades("1 | |", "21:00"))
    register.put(db, "c", _ades("1 | |", "21:00", stazione="Y88"))
    db.execute("INSERT INTO register_objects (kind, name) VALUES ('star', 'x')")
    assert overview.overview(db).nights == [
        MeasuredNight("2026-12-09", "Y88", ["(1)"], 1),
        MeasuredNight("2026-12-09", "X99", ["(3202)", "(1)"], 3),
    ]  # fmt: skip
    db.execute("UPDATE register_measures SET at_utc = '0001-01-01T05:00:00.000Z'")
    o = overview.overview(db)
    assert list(o.nights) == [] and (o.counts.measures, o.counts.nights) == (4, 0)


def test_the_pressing_ones_are_watched_first_and_the_archived_not_at_all(db):
    for k in range(1, 5):
        register.put(db, str(k), _ades(f"{k} | |", "21:00", giorno=k))
    objects.write(db, 1, Words(watched=True))
    objects.write(db, 2, Words(watched=True, priority=True))
    objects.write(db, 3, Words(watched=True, archived=True))
    objects.write(db, 4, Words(priority=True))
    assert [o.name for o in overview.overview(db).watched] == ["(2)", "(1)"]


def test_the_marks_are_kept_and_joined(db):
    register.put(db, "a", _ades("3202 | |", "21:00"))
    register.put(db, "b", _ades("1 | |", "21:00", giorno=11))
    objects.write(db, 1, Words("", "", watched=True, uncounted=True))
    objects.write(db, 2, Words("nota", "", priority=True))
    assert objects.join(db, 1, 2) == 1
    (o,) = objects.listed(db)
    assert o.words == Words("nota", "", watched=True, priority=True, uncounted=True)
    objects.write(db, 1, Words())
    assert db.execute("SELECT COUNT(*) FROM register_notes").fetchone()[0] == 0


def test_the_watched_say_how_good_their_places_are(client_vuoto, db):
    register.put(db, "a", _ades("3202 | |", "20:00", "20:10", "20:20"))
    objects.write(db, 1, Words(watched=True))
    db.execute(
        "INSERT INTO register_orbits SELECT m.id, m.at_utc, s.ra_deg, s.dec_deg, 9, 0, 0, 0, 40, ''"
        " FROM register_measures m JOIN register_sources s ON s.measure_id = m.id"
    )
    db.commit()
    (o,) = client_vuoto.get("/api/v1/research/register/overview").json()["watched"]
    assert (o["quality"]["count"], o["quality"]["grade"]) == (3, "good")


def test_a_star_marked_by_hand_is_news_of_when_it_was(db):
    a = register.put(db, "a", aavso(STELLA))
    register.mark(db, a.file_id, SERA)
    (n,) = overview.overview(db).news
    assert (n.name, n.published_in, n.at) == ("SS CYG", "AAVSO", SERA)
    assert not n.fresh  # l'ha detto lui
    register.mark(db, a.file_id, None)
    assert list(overview.overview(db).news) == []


def test_the_routes(client_vuoto, db):
    register.put(db, "a", _ades("3202 | |", "21:00"))
    _detto(db, "id = 1", "confirmed", SERA, "MPEC 2026-X1")
    db.commit()
    marks = {"watched": True, "priority": True, "archived": False, "uncounted": False}
    r = client_vuoto.put(
        f"{ROTTA}/objects/1/words", json={"note": "", "own_names": "", "marks": marks}
    ).json()
    assert r["object"]["marks"] == marks
    r = client_vuoto.get(f"{ROTTA}/overview").json()
    assert r["counts"] == {
        "measures": 1, "confirmed": 1, "provisional": 0, "rejected": 0, "objects": 1, "nights": 1,
        "circulars": 1,
    }  # fmt: skip
    assert (r["checked_at"], [o["name"] for o in r["watched"]]) == (None, ["(3202)"])
    assert [(n["fresh"], n["state"]) for n in r["news"]] == [(True, "confirmed")]
    assert r["nights"] == [
        {"night": "2026-12-09", "station": "X99", "objects": ["(3202)"], "count": 1}
    ]
    letto = {"up_to": "2026-12-19T07:00:00.000Z", "station": None}
    for fino, nuova in ((letto["up_to"], True), (SERA, False)):
        assert (
            client_vuoto.put(f"{ROTTA}/news/read", json=letto | {"up_to": fino}).status_code == 204
        )
        r = client_vuoto.get(f"{ROTTA}/overview").json()
        assert [n["fresh"] for n in r["news"]] == [nuova]
    r = client_vuoto.get(f"{ROTTA}/overview", params={"station": "Y88"}).json()
    assert (r["counts"]["measures"], r["watched"]) == (0, [])
    assert research_overview.router.prefix == ROTTA
