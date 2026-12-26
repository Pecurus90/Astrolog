"""La scheda Invii (ricerca-registro.md): gli invii all'MPC dal nome che da' lui, i file
dell'AAVSO segnati a mano. Righe inventate."""

import datetime as dt

import pytest

from astrolog.api import research_sent
from astrolog.db.connect import connect
from astrolog.research import checks, objects, register, sent
from astrolog.research.sent import Agency, SendingOutcome, Unsent
from group_bench import luogo
from test_research_reports import COLONNE, STELLA, aavso

ROTTA = "/api/v1/research/register"
PRIMO, DOPO = "2026-12-09T09:00:00.001_0000Abcd", "2026-12-14T09:00:00.001_0000Efgh"
ORA = dt.datetime(2026, 12, 20, 7, 0, tzinfo=dt.UTC)


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    c.execute("UPDATE sites SET mpc_code = 'X99'")
    c.commit()
    yield c
    c.close()


def _ades(tre, *ore, giorno=9, stazione="X99"):
    righe = [f"{tre} |{stazione} |2026-12-{giorno:02}T{o}:00Z |30 |0 |18.2 |0.12 |G" for o in ore]
    return "\n".join([COLONNE, *righe])


def _inviata(db, ora, invio, stato="provisional", dove=None):
    db.execute(
        "UPDATE register_measures SET submission = ?, state = ?, published_in = ?, said = 'x',"
        " said_ra_deg = 30, said_dec_deg = 0 WHERE substr(at_utc, 9, 8) = ?",
        (invio, stato, dove, ora),
    )


def test_a_sending_is_what_the_center_says_it_is(db):
    register.put(db, "a", _ades("3202 | |", "02:00", "03:00", "04:00"))
    register.put(db, "b", _ades("1 | |", "05:00"))
    register.put(db, "c", _ades("1 | |", "02:00", giorno=14))
    _inviata(db, "09T02:00", PRIMO, "confirmed", "MPS 2")
    _inviata(db, "09T03:00", PRIMO, "rejected")
    _inviata(db, "09T05:00", PRIMO, "confirmed", "MPS 1")
    _inviata(db, "14T02:00", DOPO)
    ultimo, primo = sent.sendings(db)
    assert (ultimo.key, ultimo.agency, ultimo.at, ultimo.file, ultimo.by_hand) == (
        DOPO, Agency.MPC, "2026-12-14T09:00:00.001Z", None, False,
    )  # fmt: skip
    assert (list(primo.objects), primo.count, primo.confirmed, primo.rejected) == (
        ["(3202)", "(1)"], 3, 2, 1,
    )  # fmt: skip
    assert (list(primo.published_in), primo.outcome) == (["MPS 2", "MPS 1"], SendingOutcome.PARTIAL)


@pytest.mark.parametrize(
    "stati, esito",
    [
        (("confirmed", "confirmed"), "confirmed"),
        (("confirmed", "rejected"), "partial"),
        (("confirmed", "provisional"), "partial"),
        (("rejected", "rejected"), "rejected"),
        (("rejected", "provisional"), "provisional"),
        (("provisional", "provisional"), "provisional"),
    ],
)
def test_what_became_of_it(db, stati, esito):
    register.put(db, "a", _ades("3202 | |", "02:00", "03:00"))
    for ora, stato in zip(("09T02:00", "09T03:00"), stati, strict=True):
        _inviata(db, ora, PRIMO, stato, "MPS 1" if stato == "confirmed" else None)
    assert [s.outcome for s in sent.sendings(db)] == [esito]


def test_a_station_alone(db):
    register.put(db, "a", _ades("3202 | |", "02:00", "03:00"))
    register.put(db, "b", _ades("1 | |", "02:00", stazione="Y88"))
    register.put(db, "c", aavso(STELLA))
    _inviata(db, "09T02:00", PRIMO)
    assert [(s.agency, s.count) for s in sent.sendings(db, "X99")] == [("mpc", 1)]
    assert [(s.agency, list(s.objects)) for s in sent.sendings(db, "Y88")] == [("mpc", ["(1)"])]
    assert [(s.agency, s.count) for s in sent.sendings(db, "XYZ")] == [("aavso", 1)]


def test_only_what_the_center_does_not_know_is_unsent(db):
    register.put(db, "a", _ades("3202 | |", "02:00"))
    register.put(db, "b", _ades("1 | |", "02:00", "03:00", giorno=14))
    register.put(db, "c", _ades("2 | |", "05:00", stazione="Y88"))
    assert sent.unsent(db) == Unsent(0, [])
    db.execute("UPDATE register_measures SET unknown_at = '2026-12-20'")
    assert sent.unsent(db, "X99") == Unsent(3, ["(1)", "(3202)"])
    assert sent.unsent(db).count == 4


def test_a_name_that_says_no_instant(db):
    register.put(db, "a", _ades("3202 | |", "02:00", "03:00"))
    _inviata(db, "09T02:00", "Abcd")
    _inviata(db, "09T03:00", PRIMO)
    assert [(s.key, s.at is None) for s in sent.sendings(db)] == [(PRIMO, False), ("Abcd", True)]


def _stelle(db):
    return [
        tuple(r)
        for r in db.execute(
            "SELECT o.name, m.state, m.published_in FROM register_measures m"
            " JOIN register_objects o ON o.id = m.object_id ORDER BY m.id"
        )
    ]


SI, NO = ("confirmed", "AAVSO"), ("provisional", None)


def test_a_file_of_stars_is_marked_by_hand_and_back(db):
    a = register.put(db, "ss.txt", aavso(STELLA))
    b = register.put(db, "v1.txt", aavso(STELLA.replace("SS CYG", "V1")))
    c = register.put(db, "neo.psv", _ades("3202 | |", "02:00"))
    assert register.mark(db, a.file_id, "2026-12-20T07:00:00.000Z")
    assert _stelle(db) == [("SS CYG", *SI), ("V1", *NO), ("(3202)", *NO)]
    v1, ss = sent.sendings(db)
    assert (ss.key, ss.file, ss.by_hand, ss.outcome) == (
        str(a.file_id),
        "ss.txt",
        True,
        "confirmed",
    )
    assert (v1.file, v1.by_hand, v1.outcome) == ("v1.txt", False, "provisional")
    assert ss.at is not None and list(ss.published_in) == ["AAVSO"]
    assert register.mark(db, a.file_id, None)
    assert _stelle(db)[0] == ("SS CYG", *NO)
    assert not register.mark(db, c.file_id, "2026-12-20T07:00:00.000Z")  # l'MPC risponde da solo
    assert not register.mark(db, 99, None)
    assert b.file_id != a.file_id


def test_a_measure_in_two_files_is_published_while_a_marked_one_holds_it(db):
    a = register.put(db, "a", aavso(STELLA))
    b = register.put(db, "b", aavso(STELLA, STELLA.replace(".589", ".689")))
    register.mark(db, a.file_id, "2026-12-20T07:00:00.000Z")
    assert _stelle(db) == [("SS CYG", *SI), ("SS CYG", *NO)]
    register.put(db, "c", aavso(STELLA))
    assert _stelle(db)[0] == ("SS CYG", *SI)
    register.take_out(db, a.file_id)
    assert _stelle(db) == [("SS CYG", *NO), ("SS CYG", *NO)]
    register.mark(db, b.file_id, "2026-12-20T07:00:00.000Z")
    assert _stelle(db) == [("SS CYG", *SI)] * 2


def test_a_place_keeps_the_center_s_word_when_stars_are_marked(db):
    a = register.put(db, "a", aavso(STELLA))
    register.put(db, "b", _ades("3202 | |", "02:00"))
    _inviata(db, "09T02:00", PRIMO, "confirmed", "MPS 1")
    register.mark(db, a.file_id, None)
    assert _stelle(db)[1] == ("(3202)", "confirmed", "MPS 1")


def test_two_stars_joined_keep_the_mark(db):
    a = register.put(db, "a", aavso(STELLA))
    register.put(db, "b", aavso(STELLA.replace("SS CYG", "V1")))
    register.mark(db, a.file_id, "2026-12-20T07:00:00.000Z")
    ids = [r[0] for r in db.execute("SELECT id FROM register_objects ORDER BY id")]
    objects.join(db, ids[1], ids[0])
    assert _stelle(db) == [("V1", *SI)]


def test_a_corrected_place_leaves_its_sending(db):
    register.put(db, "a", _ades("3202 | |", "02:00"))
    _inviata(db, "09T02:00", PRIMO)
    register.put(db, "b", _ades("3202 | |", "02:00").replace("|30 |", "|30.01 |"))
    assert sent.sendings(db) == []


def test_a_sending_from_two_stations_is_seen_from_each(db):
    register.put(db, "a", _ades("3202 | |", "02:00"))
    register.put(db, "b", _ades("3202 | |", "03:00", stazione="Y88"))
    _inviata(db, "09T02:00", PRIMO, "confirmed", "MPS 1")
    _inviata(db, "09T03:00", PRIMO, "rejected")
    for stazione, ore, esito in (("X99", ["02"], "confirmed"), ("Y88", ["03"], "rejected"),
                                 (None, ["02", "03"], "partial")):  # fmt: skip
        assert [r["at_utc"][11:13] for r in sent.measures(db, PRIMO, stazione)] == ore
        assert [s.outcome for s in sent.sendings(db, stazione)] == [esito]


def test_two_joined_keep_the_sending_of_the_best_word(db):
    register.put(db, "a", _ades("3202 | |", "02:00"))
    register.put(db, "b", _ades(" |2026 XA912 |", "02:00"))
    db.execute(
        "UPDATE register_measures SET submission = ?, state = 'confirmed', published_in = 'MPS 1',"
        " said = 'x', said_ra_deg = 30, said_dec_deg = 0 WHERE object_id = 2",
        (PRIMO,),
    )
    objects.join(db, 1, 2)
    assert [(s.key, s.count, s.outcome) for s in sent.sendings(db)] == [(PRIMO, 1, "confirmed")]


def test_the_routes(client_vuoto, db):
    a = register.put(db, "a", _ades("3202 | |", "03:00", "02:00", "04:00"))
    b = register.put(db, "b.txt", aavso(STELLA))
    db.execute(
        "INSERT INTO sites (name, latitude, longitude, coords_source, timezone, created_at)"
        " VALUES ('due', 45, 11, 'declared', 'UTC', '2026-01-01')"
    )
    db.commit()
    r = client_vuoto.get(f"{ROTTA}/sent").json()
    assert (r["codes"], r["unsent"]) == (["X99"], {"count": 0, "objects": []})
    assert r["checks"] == [
        {"agency": x, "attempted_at": None, "status": None} for x in ("mpc", "jpl")
    ]
    _inviata(db, "09T02:00", PRIMO, "confirmed", "MPS 1")
    _inviata(db, "09T03:00", PRIMO)
    checks.record(db, "mpc", ORA, checks.Round("ok", 1, dt.timedelta(days=1)))
    db.execute("UPDATE register_measures SET unknown_at = 'x' WHERE at_utc LIKE '%T04%'")
    db.commit()
    r = client_vuoto.get(f"{ROTTA}/sent", params={"station": "X99"}).json()
    assert r["unsent"] == {"count": 1, "objects": ["(3202)"]}
    assert r["checks"][0]["status"] == "ok"
    (s,) = r["sendings"]
    assert s == {
        "key": PRIMO, "agency": "mpc", "at": "2026-12-09T09:00:00.001Z", "file": None,
        "by_hand": False, "objects": ["(3202)"], "count": 2, "confirmed": 1, "rejected": 0,
        "published_in": ["MPS 1"], "outcome": "partial",
    }  # fmt: skip
    r = client_vuoto.get(f"{ROTTA}/sent/measures", params={"submission": PRIMO}).json()
    assert [(m["at_utc"][11:13], m["state"], m["published_in"], m["said"]) for m in r] == [
        ("02", "confirmed", "MPS 1", "x"), ("03", "provisional", None, "x"),
    ]  # fmt: skip
    dove = {"submission": PRIMO, "station": "Y88"}
    assert client_vuoto.get(f"{ROTTA}/sent/measures", params=dove).json() == []
    qui = f"{ROTTA}/files/{b.file_id}/published"
    assert client_vuoto.put(qui, json={"published": True}).status_code == 204
    r = client_vuoto.get(f"{ROTTA}/sent", params={"station": "XYZ"}).json()
    assert [(x["file"], x["by_hand"], x["outcome"]) for x in r["sendings"]] == [
        ("b.txt", True, "confirmed")
    ]
    assert client_vuoto.put(qui, json={"published": False}).status_code == 204
    r = client_vuoto.get(f"{ROTTA}/sent", params={"station": "XYZ"}).json()
    assert [x["by_hand"] for x in r["sendings"]] == [False]
    r = client_vuoto.put(f"{ROTTA}/files/{a.file_id}/published", json={"published": True})
    assert (r.status_code, r.json()["detail"]) == (404, {"code": "file_not_found"})
    assert research_sent.router.prefix == ROTTA
