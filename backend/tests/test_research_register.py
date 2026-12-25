"""Il registro delle misure (passo 44.6.1.1, ricerca.md): un file entra ed esce, la stessa misura in
due file e' una, un oggetto ha piu' nomi. Righe inventate."""

import datetime as dt

import pytest

from astrolog.db.connect import connect
from astrolog.research import register, reports
from test_research_reports import COLONNE, PSV, STELLA, aavso, riga80

ROTTA = "/api/v1/research/register/files"


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    yield c
    c.close()


def _misure(db):
    return [
        tuple(r)
        for r in db.execute(
            "SELECT o.name, m.station, m.at_utc FROM register_measures m"
            " JOIN register_objects o ON o.id = m.object_id ORDER BY m.id"
        )
    ]


def _riga(tre, ora="02:08:09.6"):
    return f"{tre} |X99 |2026-12-09T{ora}Z |157.5 |-0.5 |18.2 |0.12 |G"


def test_a_file_enters_with_its_measures(db):
    fatto = register.put(db, "prima.psv", PSV + "riga | rotta")
    assert (fatto.format, fatto.new, fatto.known) == (reports.Format.ADES_PSV, 1, 0)
    assert fatto.unread == ("riga | rotta",)
    assert _misure(db) == [("(3202)", "X99", "2026-12-09T02:08:09.600Z")]
    (f,) = register.files(db)
    assert (f["id"], f["name"], f["format"], f["unread"], f["measures"]) == (
        fatto.file_id, "prima.psv", "ades_psv", 1, 1,
    )  # fmt: skip
    r = db.execute("SELECT * FROM register_measures").fetchone()
    assert (r["ra_deg"], r["dec_deg"], r["mag"], r["mag_err"], r["band"]) == (
        157.5,
        -0.5,
        18.2,
        0.12,
        "G",
    )
    assert (r["fainter"], r["heliocentric"], r["raw"].count("\n")) == (0, 0, 1)


def test_the_same_measure_in_two_formats_is_one_and_stays_while_a_file_holds_it(db):
    """Le 80 colonne arrotondano il giorno: 0,04 s di differenza."""
    a = register.put(db, "a.psv", PSV.replace("09.6Z", "09.643Z"))
    b = register.put(db, "b.txt", riga80("03202") + "\n" + riga80("00001"))
    assert (b.new, b.known, len(_misure(db))) == (1, 1, 2)
    assert [(f["name"], f["measures"]) for f in register.files(db)] == [("b.txt", 2), ("a.psv", 1)]
    assert register.take_out(db, a.file_id)
    assert len(_misure(db)) == 2
    assert register.take_out(db, b.file_id)
    assert _misure(db) == []
    for tabella in ("register_objects", "register_names", "register_sources", "register_files"):
        assert db.execute(f"SELECT COUNT(*) FROM {tabella}").fetchone()[0] == 0  # noqa: S608
    assert not register.take_out(db, b.file_id)


@pytest.mark.parametrize(
    "ora, nuove", [("02:08:10.1", 0), ("02:08:09.1", 0), ("02:08:10.102", 1), ("02:08:09.098", 1)]
)
def test_half_a_second_apart_is_the_same(db, ora, nuove):
    register.put(db, "a", PSV)
    assert register.put(db, "b", f"{COLONNE}\n{_riga('3202 ||', ora)}").new == nuove


def test_another_station_or_another_object_is_another_measure(db):
    register.put(db, "a", PSV)
    assert register.put(db, "b", PSV.replace("|X99 |", "|X98 |")).new == 1
    assert register.put(db, "c", PSV.replace("3202", "3203")).new == 1


def test_two_filters_at_the_same_instant_are_two_brightnesses(db):
    altra = STELLA.replace(",V,", ",B,")
    fatto = register.put(db, "a", aavso(STELLA, altra, STELLA))
    assert (fatto.new, fatto.known) == (2, 1)
    assert (
        register.put(db, "b", aavso(STELLA, data="HJD")).new == 1
    )  # visto dal Sole e' un'altra ora


def test_a_place_is_one_whatever_its_filter(db):
    register.put(db, "a", PSV)
    assert register.put(db, "b", PSV.replace("|G\n", "|V\n")).new == 0


def test_an_object_is_known_by_each_of_its_names(db):
    """La sigla provvisoria, poi il numero con la sigla, poi il numero solo: un oggetto."""
    righe = ["|2026 XA91 |mio1", "3202 ||mio1", "3202 ||"]
    for k, tre in enumerate(righe):
        register.put(db, str(k), f"{COLONNE}\n{_riga(tre, f'0{k}:00:00')}")
    assert db.execute("SELECT COUNT(*) FROM register_objects").fetchone()[0] == 1
    nomi = db.execute("SELECT key, written FROM register_names ORDER BY key").fetchall()
    assert [tuple(r) for r in nomi] == [
        ("2026XA91", "2026 XA91"), ("3202", "(3202)"), ("MIO1", "mio1"),
    ]  # fmt: skip


def test_two_objects_already_apart_are_not_joined_by_a_line(db):
    register.put(db, "a", f"{COLONNE}\n{_riga('3202 ||')}\n{_riga('|| mio1', '03:00:00')}")
    register.put(db, "b", f"{COLONNE}\n{_riga('3202 || mio1', '04:00:00')}")
    assert [n for n, *_ in _misure(db)] == ["(3202)", "mio1", "(3202)"]


@pytest.mark.parametrize(
    "tre, tipo",
    [
        ("3202 ||", "asteroid"),
        ("|2026 XA91 |", "asteroid"),
        ("2P ||", "comet"),
        ("73P-B ||", "comet"),
        ("|C/2026 X9 |", "comet"),
    ],
)
def test_what_an_object_is(db, tre, tipo):
    register.put(db, "a", f"{COLONNE}\n{_riga(tre)}")
    assert db.execute("SELECT kind FROM register_objects").fetchone()[0] == tipo


def test_the_aavso_s_are_stars(db):
    register.put(db, "a", aavso(STELLA))
    assert db.execute("SELECT kind FROM register_objects").fetchone()[0] == "star"


def test_a_file_that_is_no_report_is_refused_and_leaves_nothing(client_vuoto, db):
    for testo in ("una lettera\nqualunque", "<optical>", "#TYPE=Extended\n"):
        r = client_vuoto.post(ROTTA, json={"name": "x", "text": testo})
        assert (r.status_code, r.json()["detail"]) == (422, {"code": "not_measures"})
    assert client_vuoto.get(ROTTA).json() == []


def test_the_routes_import_list_and_take_out(client_vuoto):
    rotte = "\n".join(f"riga {k}" for k in range(25))
    r = client_vuoto.post(
        ROTTA, json={"name": "a.txt", "text": f"{riga80('03202')}\n{rotte}"}
    ).json()
    assert (r["format"], r["new"], r["known"], r["unread"]) == ("mpc80", 1, 0, 25)
    assert r["unread_lines"] == [f"riga {k}" for k in range(12)]
    (f,) = client_vuoto.get(ROTTA).json()
    assert dt.datetime.fromisoformat(f.pop("imported_at")).tzinfo is not None
    assert f == {
        "id": r["file_id"],
        "name": "a.txt",
        "format": "mpc80",
        "measures": 1,
        "unread": 25,
    }
    assert client_vuoto.delete(f"{ROTTA}/{f['id']}").status_code == 204
    r = client_vuoto.delete(f"{ROTTA}/{f['id']}")
    assert (r.status_code, r.json()["detail"]) == (404, {"code": "file_not_found"})
    assert client_vuoto.get(ROTTA).json() == []
