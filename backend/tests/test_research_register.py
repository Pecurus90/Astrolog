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
    (r,) = register.measures(db)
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
    righe = ["|2026 XA91 |mio1", "3202 |2026 XA91 |mio1", "3202 ||"]
    for k, tre in enumerate(righe):
        register.put(db, str(k), f"{COLONNE}\n{_riga(tre, f'0{k}:00:00')}")
    assert db.execute("SELECT COUNT(*) FROM register_objects").fetchone()[0] == 1
    nomi = db.execute("SELECT key, written FROM register_names ORDER BY key").fetchall()
    assert [r["written"] for r in nomi] == ["(3202)", "2026 XA91", "mio1"]


def _oggetti(db):
    return {
        o["name"]: sorted(
            r[0]
            for r in db.execute(
                "SELECT written FROM register_names WHERE object_id = ?", (o["id"],)
            )
        )
        for o in db.execute("SELECT id, name FROM register_objects")
    }


def _altrove(tre, ora="02:08:09.6"):
    return _riga(tre, ora).replace("|157.5 |", "|20 |")


def test_the_observer_s_name_given_to_another_object_joins_nobody(db):
    """Le sigle provvisorie brevi si riusano: comanda il nome ufficiale."""
    register.put(db, "a", f"{COLONNE}\n{_riga('|2026 XA91 |A1')}")
    assert register.put(db, "b", f"{COLONNE}\n{_altrove('|2026 XB5 |A1')}").new == 1
    assert (
        register.put(db, "c", f"{COLONNE}\n{_riga('3202 || A1')}\n{_altrove('3203 || A1')}").new
        == 2
    )
    assert _oggetti(db) == {
        "2026 XA91": ["2026 XA91", "A1"], "2026 XB5": ["2026 XB5", "A1"],
        "(3202)": ["(3202)", "A1"], "(3203)": ["(3203)", "A1"],
    }  # fmt: skip


def test_an_observer_s_number_is_not_a_minor_planet(db):
    register.put(db, "a", f"{COLONNE}\n{_riga('1 ||')}\n{_altrove('|| 1', '03:00:00')}")
    assert sorted(_oggetti(db)) == ["(1)", "1"]


def test_who_had_only_the_observer_s_name_takes_the_official_one(db):
    """La stessa misura, stesso posto e istante, rimandata dopo la designazione."""
    register.put(db, "a", f"{COLONNE}\n{_riga('|| mio1')}")
    fatto = register.put(db, "b", f"{COLONNE}\n{_riga('|C/2026 X9 |')}")
    assert (fatto.new, _oggetti(db)) == (0, {"C/2026 X9": ["C/2026 X9", "mio1"]})
    assert db.execute("SELECT kind FROM register_objects").fetchone()[0] == "comet"
    assert register.put(db, "c", f"{COLONNE}\n{_riga('|| mio1')}").new == 0


def _giorno(riga, giorno):
    return riga.replace("2026-12-09", giorno)


@pytest.mark.parametrize("ora, oggetti", [("14:08:09.6", 1), ("14:08:09.7", 2)])
def test_an_observer_s_name_lasts_a_night(db, ora, oggetti):
    register.put(db, "a", f"{COLONNE}\n{_riga('|| A1')}")
    register.put(db, "b", f"{COLONNE}\n{_altrove('|| A1', ora)}")
    assert db.execute("SELECT COUNT(*) FROM register_objects").fetchone()[0] == oggetti


def test_in_one_file_the_same_name_is_the_same_object(db):
    """La regola dell'MPC: una sigla, un oggetto, nello stesso invio."""
    register.put(
        db, "a", f"{COLONNE}\n{_riga('|| A1')}\n{_giorno(_altrove('|| A1'), '2026-12-20')}"
    )
    assert db.execute("SELECT COUNT(*) FROM register_objects").fetchone()[0] == 1


def test_a_measure_already_official_stays_so_whatever_it_is_called_later(db):
    register.put(db, "a", f"{COLONNE}\n{_riga('3202 ||')}")
    assert register.put(db, "b", f"{COLONNE}\n{_riga('|| B7')}").new == 0
    assert _oggetti(db) == {"(3202)": ["(3202)", "B7"]}


def test_a_name_given_long_ago_does_not_hold_who_is_still_followed(db):
    register.put(db, "a", f"{COLONNE}\n{_giorno(_riga('3202 || A1'), '2026-01-10')}")
    register.put(db, "b", f"{COLONNE}\n{_giorno(_riga('3202 ||'), '2026-11-10')}")
    register.put(db, "c", f"{COLONNE}\n{_giorno(_altrove('|| A1'), '2026-11-10')}")
    assert [n for n, *_ in _misure(db)] == ["(3202)", "(3202)", "A1"]


def test_of_two_with_the_same_name_the_nearest_in_time(db):
    register.put(db, "a", f"{COLONNE}\n{_riga('|2026 XA91 |A1')}")
    register.put(db, "b", f"{COLONNE}\n{_altrove('|2026 XB5 |A1', '09:00:00')}")
    for ora, chi in (("03:00:00", "2026 XA91"), ("08:00:00", "2026 XB5")):
        register.put(db, ora, f"{COLONNE}\n{_riga('|| A1', ora)}")
        assert _misure(db)[-1][0] == chi


def test_each_night_s_measure_goes_to_its_own_official_name(db):
    """Lo stesso nome a due oggetti in un file; poi arrivano le due designazioni."""
    prima, seconda = _riga("|| A1"), _giorno(_altrove("|| A1"), "2026-12-10")
    register.put(db, "a", f"{COLONNE}\n{prima}\n{seconda}")
    for nome, riga in (("2026 XA91", prima), ("2026 XB5", seconda)):
        fatto = register.put(db, nome, f"{COLONNE}\n{riga.replace('|| A1', f'|{nome} |')}")
        assert (fatto.new, fatto.known) == (0, 1)
    assert [n for n, *_ in _misure(db)] == ["2026 XA91", "2026 XB5"]
    assert _oggetti(db) == {"2026 XA91": ["2026 XA91", "A1"], "2026 XB5": ["2026 XB5", "A1"]}


def test_a_measure_joins_an_official_object_already_there(db):
    register.put(db, "a", f"{COLONNE}\n{_riga('3202 ||')}")
    register.put(db, "b", f"{COLONNE}\n{_riga('|| A1', '03:00:00')}")
    assert register.put(db, "c", f"{COLONNE}\n{_riga('3202 ||', '03:00:00')}").new == 0
    assert _oggetti(db) == {"(3202)": ["(3202)", "A1"]}


def test_the_instant_is_the_newest_file_s(db):
    a = register.put(db, "a", riga80("03202"))
    b = register.put(db, "b", PSV.replace("09.6Z", "10.0Z"))
    assert _misure(db)[0][2] == "2026-12-09T02:08:10.000Z"
    register.take_out(db, b.file_id)
    assert _misure(db)[0][2] == "2026-12-09T02:08:09.600Z"
    register.put(db, "c", PSV.replace("09.6Z", "10.0Z"))
    register.take_out(db, a.file_id)
    assert _misure(db)[0][2] == "2026-12-09T02:08:10.000Z"


def test_a_long_run_on_one_instant_is_known_again(db):
    testo = aavso(*(STELLA.replace("11.135", f"11.{k}") for k in range(100, 190)))
    assert register.put(db, "a", testo).new == 90
    assert register.put(db, "b", testo).new == 0


def test_an_observer_s_name_may_become_the_official_one(db):
    register.put(db, "a", f"{COLONNE}\n{_riga('|| 2026 XA91')}")
    register.put(db, "b", f"{COLONNE}\n{_riga('|2026 XA91 |')}")
    assert register.put(db, "c", f"{COLONNE}\n{_altrove('|2026 xa91 |', '03:00:00')}").new == 1
    assert _oggetti(db) == {"2026 XA91": ["2026 XA91"]}


def test_an_observer_s_name_is_of_its_station(db):
    altra = _altrove("|| A1", "03:00:00").replace("|X99 |", "|X98 |")
    register.put(db, "a", f"{COLONNE}\n{_riga('|| A1')}\n{altra}")
    assert db.execute("SELECT COUNT(*) FROM register_objects").fetchone()[0] == 2


def test_the_provisional_name_then_the_number_with_it_are_one(db):
    register.put(db, "a", f"{COLONNE}\n{_riga('|2026 XA91 |')}")
    assert register.put(db, "b", f"{COLONNE}\n{_riga('3202 |2026 XA91 |')}").new == 0
    assert register.put(db, "c", riga80("03202", "K26X91A")).new == 0
    assert register.put(db, "d", f"{COLONNE}\n{_riga('3I ||')}\n{_riga('73P-B ||')}").new == 2
    assert register.put(db, "e", riga80("0003I") + "\n" + riga80("0073P", "      b")).new == 0


def test_the_pieces_of_a_comet_are_apart(db):
    b, c, d = (
        riga80(n, s) for n, s in (("0073P", "      b"), ("0073P", "      c"), ("0332P", "      b"))
    )
    assert register.put(db, "a", "\n".join((b, c, d))).new == 3
    assert sorted(_oggetti(db)) == ["332P-B", "73P-B", "73P-C"]


def test_a_correction_counts_and_what_a_file_said_goes_with_it(db):
    """Vale il file piu' nuovo; tolto quello, torna cio' che dice l'altro."""
    a = register.put(db, "a", PSV)
    b = register.put(db, "b", PSV.replace("157.5", "157.6").replace("|18.2 |", "|17 |"))
    assert (b.new, b.known) == (0, 1)
    detto = lambda: [(r["ra_deg"], r["mag"], "157.6" in r["raw"]) for r in register.measures(db)]  # noqa: E731
    assert detto() == [(157.6, 17, True)]
    register.take_out(db, a.file_id)
    assert detto() == [(157.6, 17, True)]
    register.put(db, "c", PSV)
    assert detto() == [(157.5, 18.2, False)]
    (nuovo, *_) = register.files(db)
    register.take_out(db, nuovo["id"])
    assert detto() == [(157.6, 17, True)]


def test_a_place_without_a_brightness_takes_it_from_a_newer_file(db):
    register.put(db, "a", riga80("03202", mag="", banda=" "))
    assert register.put(db, "b", PSV).new == 0
    assert [r["mag"] for r in register.measures(db)] == [18.2]


@pytest.mark.parametrize(
    "a, b, vicini",
    [
        ((157.5, 10), (157.5, 10), True), ((359.9999, 0), (0.0001, 0), True),
        ((0.0001, 0), (359.9999, 0), True), ((359.9, 0), (0.1, 0), False),
        ((157.5, 10), (157.5002, 10), True), ((157.5, 10), (157.5003, 10), False),
        ((157.5, 10), (157.5, 10.0002), True), ((157.5, 10), (157.5, 10.0003), False),
        ((90, 0), (270, 0), False), ((0.4, 0), (359.6, 0), False),
    ],
)  # fmt: skip
def test_two_places_are_the_same_within_an_arcsecond(a, b, vicini):
    assert register.near(a, b) is vicini


def test_of_two_at_one_instant_the_nearest_place(db):
    """Due pezzi con lo stesso nome nello stesso frame: ognuno ritrova il suo."""
    altra = _riga("3202 ||").replace("|157.5 |", "|157.6 |")
    register.put(db, "a", f"{COLONNE}\n{_riga('3202 ||')}\n{altra}")
    assert register.put(db, "b", f"{COLONNE}\n{altra}\n{_riga('3202 ||')}").new == 0
    assert [r["ra_deg"] for r in register.measures(db)] == [157.5, 157.6]


@pytest.mark.parametrize("scritto", ["1998 sq108", "1998SQ108", " 1998  SQ108 "])
def test_a_name_is_the_same_however_spaced(scritto):
    assert register.key_of(scritto) == "1998SQ108"


def test_two_brightnesses_a_coarse_clock_puts_together_are_two(db):
    """Quattro decimali di giorno sono 8,6 s: una serie veloce ha istanti uguali."""
    tre = [STELLA.replace("11.135", m) for m in ("11.1", "11.2", "11.3")]
    testo = aavso(*tre, tre[0])
    primo, secondo = (register.put(db, n, testo) for n in "ab")
    assert (primo.new, primo.known, secondo.new, secondo.known) == (3, 1, 0, 4)
    assert [r["mag"] for r in register.measures(db)] == [11.1, 11.2, 11.3]
    corretto = register.put(db, "c", aavso(tre[2].replace("11.3", "11.29")))
    assert (corretto.new, [r["mag"] for r in register.measures(db)]) == (0, [11.1, 11.2, 11.29])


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
