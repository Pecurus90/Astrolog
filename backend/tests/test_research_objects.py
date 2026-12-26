"""Gli oggetti del registro (ricerca-registro.md): quanto, quando e di chi si e' misurato, le
parole dell'utente, due oggetti che sono uno. Righe inventate."""

import pytest

from astrolog.api import research_register
from astrolog.db.connect import connect
from astrolog.research import objects, register
from astrolog.research.objects import Words
from astrolog.spine import backup
from test_research_reports import COLONNE, STELLA, aavso, riga80

ROTTA = "/api/v1/research/register/objects"
SEGNI = {"watched": False, "priority": False, "archived": False, "uncounted": False}


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    yield c
    c.close()


def _sito(db, nome, codice, zona, casa=0):
    db.execute(
        "INSERT INTO sites (name, latitude, longitude, coords_source, timezone, mpc_code,"
        " is_default, created_at) VALUES (?, 45, 11, 'declared', ?, ?, ?, '2026-01-01')",
        (nome, zona, codice, casa),
    )


def _ades(tre, giorno=9, ora="02:08:09.6", ar="157.5", mag="18.2", banda="G", stazione="X99"):
    riga = f"{tre} |{stazione} |2026-12-{giorno:02}T{ora}Z |{ar} |-0.5 |{mag} |0.12 |{banda}"
    return f"# version=2017\n{COLONNE}\n{riga}"


def _suo(nome, **resto):
    """Una misura col solo nome dell'osservatore."""
    return _ades(f" | |{nome}", **resto)


def _id(db, nome):
    return db.execute("SELECT id FROM register_objects WHERE name = ?", (nome,)).fetchone()[0]


def _stato(db, oggetto, stato, *, giorno):
    db.execute(
        "UPDATE register_measures SET state = ?, published_in = 'MPS 1' WHERE object_id = ?"
        " AND at_utc LIKE ?",
        (stato, oggetto, f"2026-12-{giorno:02}%"),
    )


def test_an_object_adds_up_its_measures(db):
    for k, (giorno, mag, banda) in enumerate([(9, 18.2, "G"), (11, 17.9, "G"), (12, 19.5, "V"),
                                              (14, 18.4, "G")]):  # fmt: skip
        register.put(db, str(k), _ades("3202 | |mio", giorno=giorno, mag=mag, banda=banda))
    register.put(db, "altro", _ades(" |2026 XA912 |", giorno=10))
    a, b = objects.listed(db)
    assert (a.name, a.kind, list(a.names), a.measures) == ("(3202)", "asteroid", ["mio"], 4)
    assert (a.nights, a.first_night, a.last_night) == (4, "2026-12-08", "2026-12-13")
    assert (a.mag_min, a.mag_max, a.band) == (17.9, 18.4, "G")  # il V e' un'altra scala
    assert (a.state, dict(a.states), a.words) == ("provisional", {"provisional": 4}, Words("", ""))
    assert (b.name, b.measures) == ("2026 XA912", 1)


def test_one_never_seen_has_no_magnitude(db):
    """«Piu' debole di» non e' una magnitudine misurata; quella prima resta."""
    debole = STELLA.replace("11.135,0.003,V", "<14.5,na,V")
    register.put(db, "a", aavso(debole))
    (o,) = objects.listed(db)
    assert (o.kind, o.mag_min, o.mag_max, o.band) == ("star", None, None, None)
    register.put(db, "b", aavso(STELLA.replace("2461383", "2461380")))
    (o,) = objects.listed(db)
    assert (o.measures, o.mag_min, o.mag_max, o.band) == (2, 11.135, 11.135, "V")


@pytest.mark.parametrize(
    "stati, detto",
    [
        (("confirmed", "provisional"), "provisional"),
        (("confirmed", "rejected"), "confirmed"),
        (("rejected", "rejected"), "rejected"),
        (("rejected", "provisional"), "provisional"),
    ],
)
def test_an_object_waits_while_a_measure_does(db, stati, detto):
    for giorno, stato in zip((9, 11), stati, strict=True):
        register.put(db, str(giorno), _ades("3202 | |", giorno=giorno))
        _stato(db, _id(db, "(3202)"), stato, giorno=giorno)
    assert objects.listed(db)[0].state == detto


def test_a_night_is_the_station_s_from_noon_to_noon(db):
    """Le 12:30 di casa sono gia' la notte nuova; in California le 3:30 sono ancora ieri."""
    _sito(db, "casa", "X99", "Europe/Rome", casa=1)
    _sito(db, "california", "Y88", "America/Los_Angeles")
    for stazione in ("X99", "Y88", "Z77"):
        register.put(db, stazione, _ades(" |2026 XA912 |", ora="11:30:00", stazione=stazione))
    notti = {s: objects.listed(db, s)[0].first_night for s in ("X99", "Y88", "Z77")}
    assert notti == {"X99": "2026-12-09", "Y88": "2026-12-08", "Z77": "2026-12-09"}
    (o,) = objects.listed(db)
    detto = {r["station"]: r["night"] for r in objects.measures(db, o.id)}
    assert detto == notti
    assert (o.nights, o.first_night, o.last_night) == (2, "2026-12-08", "2026-12-09")


def test_a_day_out_of_the_calendar_has_no_night(db):
    register.put(db, "a", _ades("3202 | |"))
    db.execute("UPDATE register_measures SET at_utc = '0001-01-01T05:00:00.000Z'")
    (o,) = objects.listed(db)
    assert (o.measures, o.nights, o.first_night, o.last_night) == (1, 0, None, None)


def test_a_station_alone_counts_its_measures_and_its_objects(db):
    _sito(db, "mio cielo", "X99", "Europe/Rome")
    _sito(db, "copia", "X99", "Asia/Tokyo")
    register.put(db, "a", _ades("3202 | |"))
    register.put(db, "b", _ades("3202 | |", giorno=11, stazione="Y88"))
    register.put(db, "c", _ades("3202 | |", giorno=12, stazione="Y88"))
    register.put(db, "d", _ades("1 | |", giorno=12, stazione="Y88"))
    assert [(o.name, o.measures) for o in objects.listed(db, "X99")] == [("(3202)", 1)]
    assert {(o.name, o.measures) for o in objects.listed(db, "Y88")} == {("(3202)", 2), ("(1)", 1)}
    assert objects.listed(db, "nessuna") == []
    assert [tuple(r) for r in objects.stations(db)] == [
        ("Y88", None, 3),
        ("X99", "mio cielo", 1),
    ]


def test_an_object_reads_only_its_measures_the_newest(db, monkeypatch):
    for giorno in (9, 11, 14):
        register.put(db, str(giorno), _ades("3202 | |", giorno=giorno))
    register.put(db, "altro", _ades("1 | |", giorno=12))
    uno = _id(db, "(3202)")
    assert [r["at_utc"][8:10] for r in objects.measures(db, uno)] == ["09", "11", "14"]
    monkeypatch.setattr(objects, "MEASURES_MOST", 2)
    assert [r["at_utc"][8:10] for r in objects.measures(db, uno)] == ["11", "14"]
    seen = objects.one(db, uno)
    assert seen is not None and (seen.name, seen.measures) == ("(3202)", 3)
    assert objects.one(db, 99) is None


def _curva(*righe):
    return objects.curves(
        [
            {"id": k, "at_utc": f"2026-12-09T{ora}:00:00.000Z", "night": "2026-12-08", "mag": mag,
             "fainter": debole, "band": banda}
            for k, (ora, mag, debole, banda) in enumerate(righe)
        ]
    )  # fmt: skip


def test_a_curve_a_band_the_first_on_the_left_and_the_brightest_on_top():
    v, b = _curva(("01", 12.0, 0, "V"), ("02", 9.5, 0, "B"), ("02", 11.0, 0, "V"),
                  ("03", None, 0, "V"),
                  ("05", 13.0, 1, "V"))  # fmt: skip
    assert (v.band, v.brightest, v.faintest, v.top, v.bottom) == ("V", 11.0, 13.0, 11.0, 13.0)
    assert [(p.id, p.mag, p.fainter, p.x, p.y) for p in v.points] == [
        (0, 12.0, False, 0.0, 0.5), (2, 11.0, False, 0.25, 0.0), (4, 13.0, True, 1.0, 1.0),
    ]  # fmt: skip
    assert (v.points[0].at_utc, v.points[0].night) == ("2026-12-09T01:00:00.000Z", "2026-12-08")
    # una sola sta in mezzo, su una scala larga due decimi
    assert (b.band, b.brightest, b.faintest) == ("B", 9.5, 9.5)
    assert (b.top, b.bottom) == pytest.approx((9.4, 9.6))
    assert (b.points[0].x, b.points[0].y) == pytest.approx((0.5, 0.5))
    assert _curva(("01", None, 0, None)) == []


def test_the_words_outlive_the_files(db):
    """Il file si toglie e si rimette: l'oggetto e' nuovo, l'appunto e' il suo."""
    f = register.put(db, "a", _ades("3202 | |"))
    assert objects.write(db, _id(db, "(3202)"), Words("bella coda", "Phaethon mio"))
    objects.take_out(db, f.file_id)
    assert objects.listed(db) == []
    register.put(db, "altro", _ades("1 | |"))
    register.put(db, "b", _ades("3202 | |"))
    parole = {o.name: o.words for o in objects.listed(db)}
    assert parole == {"(3202)": Words("bella coda", "Phaethon mio"), "(1)": Words("", "")}


def test_the_words_of_one_with_only_the_observer_s_name(db):
    """Quel nome, un'altra notte, e' di un altro: l'appunto no. Col nome ufficiale resta."""
    register.put(db, "a", _suo("mio1"))
    register.put(db, "b", _suo("mio1", giorno=14, ar="200"))
    primo = db.execute("SELECT MIN(id) FROM register_objects").fetchone()[0]
    objects.write(db, primo, Words("il primo", ""))
    assert [o.words.note for o in objects.listed(db)] == ["", "il primo"]
    register.put(db, "c", _ades("3202 | |"))  # la stessa misura, col suo nome
    note = {o.name: o.words.note for o in objects.listed(db)}
    assert note == {"mio1": "", "(3202)": "il primo"}
    objects.write(db, _id(db, "(3202)"), Words("cambiato", ""))
    assert [tuple(r) for r in db.execute("SELECT key, note FROM register_notes")] == [
        ("(3202)", "cambiato")
    ]


def test_a_name_used_again_the_same_day_is_somebody_else_s(db):
    """La notte del 9 finisce il 10 UTC, quella dopo comincia il 10: stesso nome, due oggetti."""
    register.put(db, "a", _suo("A1", ora="23:00:00"))
    register.put(db, "b", _suo("A1", giorno=10, ora="02:00:00"))
    register.put(db, "c", _suo("A1", giorno=10, ora="22:00:00", ar="200"))
    due, uno = objects.listed(db)
    assert (uno.measures, due.measures) == (2, 1)
    objects.write(db, due.id, Words("del secondo", ""))
    objects.write(db, uno.id, Words("del primo", ""))
    assert [o.words.note for o in objects.listed(db)] == ["del secondo", "del primo"]


def test_the_words_follow_the_first_measure_alone(db):
    """Una delle due misure prende il nome ufficiale: l'appunto resta a chi ha la prima."""
    register.put(db, "a", _suo("A1"))
    register.put(db, "b", _suo("A1", ora="04:00:00"))
    objects.write(db, _id(db, "A1"), Words("nota", ""))
    register.put(db, "c", _ades("3202 | |", ora="04:00:00"))
    assert {o.name: o.words.note for o in objects.listed(db)} == {"A1": "nota", "(3202)": ""}


def test_the_words_stay_when_the_first_measure_goes(db):
    """Tolto il file della prima misura l'oggetto c'e' ancora: l'appunto anche, una volta sola."""
    a = register.put(db, "a", _suo("A1", ora="01:00:00"))
    register.put(db, "b", _suo("A1", ora="02:00:00"))
    register.put(db, "c", _suo("B2", giorno=14, ar="200"))
    b2 = _id(db, "B2")
    objects.write(db, _id(db, "A1"), Words("mia nota", "sigla"))
    objects.write(db, b2, Words("altra", ""))
    assert objects.take_out(db, a.file_id)
    assert {o.name: (o.measures, o.words) for o in objects.listed(db)} == {
        "A1": (1, Words("mia nota", "sigla")), "B2": (1, Words("altra", "")),
    }  # fmt: skip
    objects.write(db, _id(db, "A1"), Words("cambiata", ""))
    register.put(db, "a", _suo("A1", ora="01:00:00"))  # rimesso: niente appunti vecchi
    assert {o.name: o.words.note for o in objects.listed(db)} == {"A1": "cambiata", "B2": "altra"}
    assert not objects.take_out(db, 99)


def test_words_taken_away_leave_nothing(db):
    register.put(db, "a", _ades("3202 | |"))
    uno = _id(db, "(3202)")
    objects.write(db, uno, Words("x", ""))
    objects.write(db, uno, Words("", "sigla"))
    assert objects.listed(db)[0].words == Words("", "sigla")
    objects.write(db, uno, Words("", ""))
    assert db.execute("SELECT COUNT(*) FROM register_notes").fetchone()[0] == 0
    assert not objects.write(db, 99, Words("x", ""))


def test_the_words_go_in_the_backup(db):
    register.put(db, "a", _ades("3202 | |"))
    parole = Words("nota", "sigla", watched=True, archived=True)
    objects.write(db, _id(db, "(3202)"), parole)
    dati = backup.collect(db, this_machine=False)
    assert backup.has_answers(dati) and backup.summary(dati)["answers"] == 1
    db.execute("DELETE FROM register_notes")
    backup.restore(db, dati, this_machine=False)
    assert objects.listed(db)[0].words == parole


def test_two_joined_are_one_under_the_official_name(db):
    register.put(db, "a", _suo("mio1"))
    register.put(db, "b", _ades("3202 | |", giorno=14))
    mio, vero = _id(db, "mio1"), _id(db, "(3202)")
    objects.write(db, mio, Words("da mio1", "uno"))
    objects.write(db, vero, Words("da 3202", "due"))
    assert objects.join(db, mio, vero) == vero
    (o,) = objects.listed(db)
    assert (o.id, o.name, list(o.names), o.measures) == (vero, "(3202)", ["mio1"], 2)
    assert o.words == Words("da 3202\nda mio1", "due, uno")
    register.put(db, "c", _suo("mio1"))  # la stessa misura torna: sta con lui
    assert [(o.id, o.measures) for o in objects.listed(db)] == [(vero, 2)]


@pytest.mark.parametrize("ufficiali", [True, False])
def test_two_of_a_rank_go_under_the_one_asked(db, ufficiali):
    uno, due = (" |2015 TQ990 |", " |2026 XA912 |") if ufficiali else (" | |mio1", " | |mio2")
    register.put(db, "a", _ades(uno))
    register.put(db, "b", _ades(due, giorno=14))
    ids = [r[0] for r in db.execute("SELECT id FROM register_objects ORDER BY id")]
    assert objects.join(db, ids[1], ids[0]) == ids[1]
    assert [(o.id, o.measures, len(o.names)) for o in objects.listed(db)] == [(ids[1], 2, 1)]
    register.put(db, "c", _ades(uno, giorno=16))
    assert len(objects.listed(db)) == (1 if ufficiali else 2)  # il nome suo vale una notte


@pytest.mark.parametrize(
    "numero, sigla", [("3202 | |", " |2026 XA912 |"), ("912P | |", " |C/2026 X99 |")]
)
@pytest.mark.parametrize("prima", [True, False])
def test_a_number_stays_over_a_designation(db, numero, sigla, prima):
    register.put(db, "a", _ades(numero))
    register.put(db, "b", _ades(sigla, giorno=14))
    n, s = (r[0] for r in db.execute("SELECT id FROM register_objects ORDER BY id"))
    assert objects.join(db, *((n, s) if prima else (s, n))) == n


@pytest.mark.parametrize("prima", [True, False])
def test_a_designation_stays_over_the_observer_s_name(db, prima):
    register.put(db, "a", _suo("mio1"))
    register.put(db, "b", _ades(" |2026 XA912 |", giorno=14))
    mio, vero = _id(db, "mio1"), _id(db, "2026 XA912")
    assert objects.join(db, *((mio, vero) if prima else (vero, mio))) == vero


def _gemelle(db):
    """La stessa misura con due nomi ufficiali, da due file."""
    a = register.put(db, "a", _ades("3202 | |"))
    b = register.put(db, "b", _ades(" |2026 XA912 |", ora="02:08:10.0", ar="157.5001"))
    return a, b, _id(db, "(3202)"), _id(db, "2026 XA912")


def test_a_measure_both_had_is_one(db):
    _, b, uno, due = _gemelle(db)
    assert objects.join(db, uno, due) == uno
    (r,) = objects.measures(db, uno)
    assert (r["at_utc"][17:], r["ra_deg"]) == ("10.000Z", 157.5001)  # dice il file piu' nuovo
    register.take_out(db, b.file_id)
    (r,) = objects.measures(db, uno)
    assert (r["at_utc"][17:], r["ra_deg"]) == ("09.600Z", 157.5)


@pytest.mark.parametrize("prima", [True, False])
def test_of_two_that_may_be_the_twin_is_the_nearest(db, prima):
    """Un file da' due posti nello stesso istante, l'altro oggetto ha il secondo."""
    a = _ades(" |2026 XA912 |") + "\n" + _ades(" |2026 XA912 |", ar="157.6").split("\n")[2]
    register.put(db, "a", a)
    register.put(db, "b", _ades("3202 | |", ar="157.6"))
    db.execute(
        "UPDATE register_measures SET state = 'confirmed', published_in = 'MPS 1' WHERE id ="
        " (SELECT measure_id FROM register_sources WHERE ra_deg = 157.6 AND file_id = 1)"
    )
    ids = [_id(db, "2026 XA912"), _id(db, "(3202)")]
    tenuto = objects.join(db, *(ids if prima else ids[::-1]))
    assert tenuto is not None
    detto = sorted((r["ra_deg"], r["state"]) for r in objects.measures(db, tenuto))
    assert detto == [(157.5, "provisional"), (157.6, "confirmed")]


def test_two_twins_each_find_their_own(db):
    """Due posti per parte, nello stesso istante: ognuno col suo, anche se il primo e' vicino."""

    def due(nome, x, y):
        return _ades(nome, ar=x) + "\n" + _ades(nome, ar=y).split("\n")[2]

    register.put(db, "a", due(" |2026 XA912 |", "157.5", "157.6"))
    register.put(db, "b", due("3202 | |", "157.6001", "157.51"))
    tenuto = objects.join(db, _id(db, "2026 XA912"), _id(db, "(3202)"))
    assert tenuto is not None
    assert sorted(r["ra_deg"] for r in objects.measures(db, tenuto)) == [157.51, 157.6001]


def test_the_nearest_star_brightness_is_the_twin(db):
    """Una magnitudine non ha posto: la piu' simile in luce."""
    register.put(db, "a", aavso(STELLA, STELLA.replace("11.135", "13.2")))
    register.put(db, "b", aavso(STELLA.replace("SS CYG", "V1").replace("11.135", "13.1")))
    tenuto = objects.join(db, _id(db, "V1"), _id(db, "SS CYG"))
    assert tenuto is not None
    assert sorted(r["mag"] for r in objects.measures(db, tenuto)) == [11.135, 13.1]


DETTO = {
    "provisional": (None, "in the queue"),
    "confirmed": ("MPS 1", "published"),
    "rejected": (None, "was rejected"),
}


@pytest.mark.parametrize(
    "suo, altro, resta",
    [
        (None, "confirmed", "confirmed"),
        ("confirmed", "rejected", "confirmed"),
        ("rejected", "confirmed", "confirmed"),
        (None, "rejected", "rejected"),
        ("rejected", None, "rejected"),
        ("rejected", "provisional", "provisional"),
        ("provisional", "rejected", "provisional"),
        (None, "provisional", "provisional"),
        ("provisional", "confirmed", "confirmed"),
    ],
)
def test_the_best_word_stays_with_the_measure_both_had(db, suo, altro, resta):
    _, _, uno, due = _gemelle(db)
    for oggetto, stato in ((uno, suo), (due, altro)):
        if stato:
            db.execute(
                "UPDATE register_measures SET state = ?, published_in = ?, said = ?,"
                " said_ra_deg = 157.5, said_dec_deg = -0.5 WHERE object_id = ?",
                (stato, *DETTO[stato], oggetto),
            )
    objects.join(db, uno, due)
    (r,) = objects.measures(db, uno)
    assert (r["state"], r["published_in"], r["said"]) == (resta, *DETTO[resta])


def test_two_measures_of_one_file_stay_two(db):
    """Un file solo le dava a due oggetti: sono due, anche nello stesso istante."""
    testo = _ades("3202 | |") + "\n" + _ades(" |2026 XA912 |", ar="157.6").split("\n")[2]
    register.put(db, "a", testo)
    objects.join(db, _id(db, "(3202)"), _id(db, "2026 XA912"))
    (o,) = objects.listed(db)
    assert o.measures == 2


def test_different_instants_stations_and_bands_stay_apart(db):
    a = STELLA.replace("SS CYG", "V1")
    register.put(db, "a", aavso(a))
    register.put(db, "b", aavso(STELLA.replace(",V,", ",B,"), STELLA.replace(".589", ".590")))
    objects.join(db, _id(db, "V1"), _id(db, "SS CYG"))
    assert [o.measures for o in objects.listed(db)] == [3]
    register.put(db, "c", _ades("3202 | |"))
    register.put(db, "d", _ades(" |2026 XA912 |", stazione="Y88"))
    objects.join(db, _id(db, "(3202)"), _id(db, "2026 XA912"))
    assert objects.listed(db, "Y88")[0].measures == 1


@pytest.mark.parametrize("prima", [True, False])
def test_an_asteroid_that_is_a_comet_is_a_comet(db, prima):
    register.put(db, "a", _ades(" |2026 XA912 |"))
    register.put(db, "b", riga80("    C", "K26X990", giorno="2026 12 14.08900"))
    ids = sorted((o.id for o in objects.listed(db)), reverse=prima)
    objects.join(db, *ids)
    assert [o.kind for o in objects.listed(db)] == ["comet"]


def test_a_star_is_nothing_that_moves(db):
    register.put(db, "a", aavso(STELLA))
    register.put(db, "b", _ades("3202 | |"))
    ids = [o.id for o in objects.listed(db)]
    for coppia in (ids, ids[::-1]):
        with pytest.raises(ValueError):
            objects.join(db, *coppia)
    for coppia in ((ids[0], ids[0]), (ids[0], 99), (99, ids[0])):
        assert objects.join(db, *coppia) is None
    assert len(objects.listed(db)) == 2


def test_the_routes(client_vuoto):
    file = "/api/v1/research/register/files"
    for nome, testo in (("a", _suo("mio1")), ("b", _ades("3202 | |", giorno=14)),
                        ("c", aavso(STELLA))):  # fmt: skip
        assert client_vuoto.post(file, json={"name": nome, "text": testo}).status_code == 200
    r = client_vuoto.get(ROTTA).json()
    assert {(s["code"], s["site"], s["measures"]) for s in r["stations"]} == {
        ("X99", None, 2), ("XYZ", None, 1),
    }  # fmt: skip
    assert len(r["objects"]) == 3
    r = client_vuoto.get(ROTTA, params={"station": "X99"}).json()
    vero, mio = r["objects"]
    assert vero == {
        "id": vero["id"], "kind": "asteroid", "name": "(3202)", "names": [], "note": "",
        "own_names": "", "marks": SEGNI, "quality": None, "measures": 1, "state": "provisional",
        "states": {"provisional": 1, "confirmed": 0, "rejected": 0},
        "nights": 1, "first_night": "2026-12-13",
        "last_night": "2026-12-13", "mag_min": 18.2, "mag_max": 18.2, "band": "G",
    }  # fmt: skip
    qui = f"{ROTTA}/{vero['id']}"
    r = client_vuoto.put(
        f"{qui}/words", json={"note": " nota ", "own_names": " sigla ", "marks": SEGNI}
    ).json()
    assert (r["object"]["note"], r["object"]["own_names"]) == ("nota", "sigla")
    r = client_vuoto.post(f"{ROTTA}/{mio['id']}/join", json={"other_id": vero["id"]}).json()
    assert (r["object"]["id"], len(r["measures"])) == (vero["id"], 2)
    assert r == client_vuoto.get(qui).json()
    assert (r["measures"][0]["station"], r["measures"][0]["fainter"]) == ("X99", False)
    ((g,), punti) = ([c["band"] for c in r["curves"]], r["curves"][0]["points"])
    assert (g, [p["x"] for p in punti]) == ("G", [0, 1])


def test_the_words_have_a_limit_that_two_joined_stay_under(client_vuoto, db):
    """La pagina si ferma a un decimo: due appunti uniti si salvano ancora."""
    register.put(db, "a", _ades("3202 | |"))
    db.commit()
    rotta = f"{ROTTA}/{_id(db, '(3202)')}/words"
    nota, sigle = research_register.NOTE_MOST, research_register.NAMES_MOST
    assert (nota, sigle) == (10 * 4000, 10 * 300)
    pieni = {"note": "n" * nota, "own_names": "s" * sigle, "marks": SEGNI}
    assert client_vuoto.put(rotta, json=pieni).json()["object"]["note"] == "n" * nota
    for campo in ("note", "own_names"):
        assert client_vuoto.put(rotta, json=pieni | {campo: pieni[campo] + "x"}).status_code == 422


def test_the_routes_refuse(client_vuoto, db):
    register.put(db, "a", aavso(STELLA))
    register.put(db, "b", _ades("3202 | |"))
    db.commit()
    uno, due = (o.id for o in objects.listed(db))
    parole = {"note": "", "own_names": "", "marks": SEGNI}
    for r in (
        client_vuoto.get(f"{ROTTA}/99"),
        client_vuoto.put(f"{ROTTA}/99/words", json=parole),
        client_vuoto.post(f"{ROTTA}/{uno}/join", json={"other_id": 99}),
    ):
        assert (r.status_code, r.json()["detail"]) == (404, {"code": "object_not_found"})
    r = client_vuoto.post(f"{ROTTA}/{uno}/join", json={"other_id": due})
    assert (r.status_code, r.json()["detail"]) == (422, {"code": "different_kinds"})
