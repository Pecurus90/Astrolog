"""Cosa ha fatto l'MPC delle misure (ricerca-registro.md, "Dagli enti"): WAMO finto, stazione
X99 inventata, risposte nella forma vera."""

import datetime as dt
from types import SimpleNamespace

import pytest

from astrolog import net
from astrolog.api import orbits
from astrolog.db.connect import connect
from astrolog.research import checks, published, register
from astrolog.spine import backup
from group_bench import luogo
from test_research_binaries import _http
from test_research_reports import COLONNE, riga80

ORA = dt.datetime(2026, 12, 20, 7, 0, tzinfo=dt.UTC)
ROTTA = "/api/v1/research/register/check"


@pytest.fixture
def db(db_path):
    c = connect(db_path)
    luogo(c)
    c.execute("UPDATE sites SET mpc_code = 'X99'")
    c.commit()
    yield c
    c.close()


def _ades(sua="mio1", ora="02:08:09.6", ar="157.5", chi="|"):
    return f"{COLONNE}\n{chi}| {sua} |X99 |2026-12-09T{ora}Z |{ar} |-0.5 |18.2 |0.12 |G"


PUBBLICATA = "has been identified as (3202) and published in MPS   145016."


def _esito(
    riga=None, dice=PUBBLICATA, ref: str | None = "MPS   145016", inviata="2026-12-09T09:00"
):
    """Un record di WAMO; senza riga l'astrometria e' nascosta."""
    return {
        "iau_desig": "3202", "input_type": "trkSub", "obs80": riga, "obsid": "Abc1", "ref": ref,
        "status": "P", "status_decoded": f"{riga or ''} (Abc1) {dice}",
        "submission_id": f"{inviata}:00.001_0000Abcd",
    }  # fmt: skip


def _il(giorno, testo):
    return testo.replace("2026-12-09", f"2026-12-{giorno}")


ATTESA = {"dice": "has been identified as (3202), publication is pending.", "ref": None}
NO = {"dice": "was rejected.", "ref": None}


@pytest.fixture
def wamo(monkeypatch):
    """Il servizio finto: cio' che risponde, e cio' che gli si chiede."""
    stato = {"found": {}, "chiesti": []}

    def risponde(url, *, payload):
        assert url == published.URL
        stato["chiesti"].append(payload)
        if isinstance(stato["found"], Exception):
            raise stato["found"]
        if not isinstance(stato["found"], dict):
            return stato["found"]
        trovati = [{k: v} for k, v in stato["found"].items() if k in payload]
        return {"found": trovati, "malformed": [], "not_found": []}

    monkeypatch.setattr(published, "_fetch", risponde)
    return stato


def _stati(db):
    return [
        (r["state"], r["published_in"], r["said"])
        for r in db.execute("SELECT state, published_in, said FROM register_measures ORDER BY id")
    ]


def test_a_measure_published_says_where(db, wamo):
    register.put(db, "a", _ades())
    wamo["found"] = {"mio1 X99": [_esito(riga80("03202", ar="10 30 00.01"))]}
    assert published.check(db, ORA) == "ok"
    assert wamo["chiesti"] == [["mio1 X99"]]

    assert _stati(db) == [("confirmed", "MPS 145016", PUBBLICATA)]
    r = checks.state(db, "mpc")
    assert (r["status"], r["changed"], r["succeeded_at"]) == ("ok", 1, "2026-12-20T07:00:00.000Z")
    assert r["next_at"] == "2026-12-21T07:00:00.000Z"
    assert published.check(db, ORA) == "ok"
    assert (
        len(wamo["chiesti"]) == 1 and checks.state(db, "mpc")["changed"] == 0
    )  # confermata: basta


def test_the_observer_s_name_keeps_its_capitals_and_a_line_is_asked_as_sent(db, wamo):
    riga = riga80("00001", giorno="2026 12 09.50000")
    register.put(db, "a", _ades("Mio1b"))
    register.put(db, "b", riga)
    register.put(db, "c", _ades("", ora="05:00:00", chi="3203 |"))  # niente con cui chiederla
    wamo["found"] = {riga: [_esito(riga)]}
    published.check(db, ORA)
    assert sorted(wamo["chiesti"][0]) == sorted(["Mio1b X99", riga])
    assert [s for s, *_ in _stati(db)] == ["provisional", "confirmed", "provisional"]


def test_each_measure_of_a_name_has_its_own_word(db, wamo):
    """Tre pose con lo stesso nome: una pubblicata, una rifiutata, una che il servizio non dice."""
    register.put(db, "a", _ades() + "\n" + _ades(ora="03:00:00").split("\n")[1])
    register.put(db, "b", _ades(ora="04:00:00"))
    no = riga80("03202", giorno="2026 12 09.12500")
    wamo["found"] = {"mio1 X99": [_esito(riga80("03202")), _esito(no, **NO)]}
    published.check(db, ORA)
    assert [s for s, *_ in _stati(db)] == ["confirmed", "rejected", "provisional"]
    assert checks.state(db, "mpc")["changed"] == 2


@pytest.mark.parametrize(
    "ar, giorno, va",
    [
        ("10 30 00.06", "2026 12 09.08900", True),  # 0,9 secondi d'arco
        ("10 30 00.08", "2026 12 09.08900", False),
        ("10 30 00.00", "2026 12 09.089005", True),  # 0,43 s
        ("10 30 00.00", "2026 12 09.089007", False),
    ],
)
def test_it_is_the_same_measure_by_place_and_instant(db, wamo, ar, giorno, va):
    register.put(db, "a", _ades())
    wamo["found"] = {"mio1 X99": [_esito(riga80("03202", ar=ar, giorno=giorno))]}
    published.check(db, ORA)
    assert (_stati(db)[0][0] == "confirmed") is va


def test_another_declination_is_another_measure(db, wamo):
    register.put(db, "a", _ades())
    wamo["found"] = {"mio1 X99": [_esito(riga80("03202", dec="-00 30 02.0"))]}
    published.check(db, ORA)
    assert _stati(db) == [("provisional", None, None)]


@pytest.mark.parametrize(
    "dice, stato",
    [
        ("was rejected.", "rejected"), ("has been deleted.", "rejected"),
        ("is not a minor planet.", "rejected"), ("was suspected to be artificial.", "rejected"),
        ("was flagged as a near-duplicate.", "rejected"),
        ("is on the NEOCP/PCCP.", "provisional"), ("has not been processed.", "provisional"),
        ("is in the mba/itf processing queue.", "provisional"),
        ("has been identified as (3202), publication is pending.", "provisional"),
    ],
)  # fmt: skip
def test_the_center_s_words(db, wamo, dice, stato):
    """Finche' non e' pubblicata il servizio nasconde l'astrometria."""
    register.put(db, "a", _ades())
    wamo["found"] = {"mio1 X99": [_esito(None, dice, None)]}
    published.check(db, ORA)
    assert _stati(db) == [(stato, None, dice)]


def test_words_that_differ_and_hide_the_place_are_nobody_s(db, wamo):
    register.put(db, "a", _ades() + "\n" + _ades(ora="03:00:00").split("\n")[1])
    wamo["found"] = {"mio1 X99": [_esito(**ATTESA), _esito(**NO)]}
    published.check(db, ORA)
    assert [s for s, *_ in _stati(db)] == ["provisional"] * 2
    wamo["found"] = {"mio1 X99": [_esito(riga80("03202")), _esito(**NO)]}
    published.check(db, ORA)
    assert [s for s, *_ in _stati(db)] == ["confirmed", "rejected"]  # resta solo lei


def test_fewer_words_than_measures_are_nobody_s(db, wamo):
    """Una delle due non e' mai stata inviata: non si sa quale."""
    register.put(db, "a", _ades() + "\n" + _ades(ora="03:00:00").split("\n")[1])
    wamo["found"] = {"mio1 X99": [_esito(**NO)]}
    published.check(db, ORA)
    assert [s for s, *_ in _stati(db)] == ["provisional"] * 2


@pytest.mark.parametrize(
    "inviata, stati",
    [
        ("2026-12-09T09:00", ["rejected", "provisional"]),  # il 14 non c'era ancora
        ("2026-12-14T09:00", ["provisional", "rejected"]),
        ("2026-12-21T02:08", ["provisional", "rejected"]),  # 7 giorni dopo meno 9 secondi
        ("2026-12-21T02:09", ["provisional", "provisional"]),
        ("2026-12-09T02:00", ["provisional", "provisional"]),  # prima di tutte e due
        ("senza data", ["provisional", "provisional"]),
    ],
)
def test_a_name_used_on_two_nights_is_of_the_night_it_was_sent(db, wamo, inviata, stati):
    register.put(db, "a", _ades())
    register.put(db, "b", _il(14, _ades(ar="200")))
    wamo["found"] = {"mio1 X99": [_esito(**NO, inviata=inviata)]}
    assert published.check(db, ORA) == "ok"
    assert [s for s, *_ in _stati(db)] == stati


def test_a_sending_holds_its_whole_night(db, wamo):
    righe = [_ades(ora=o).split("\n")[1] for o in ("02:00:00", "13:59:00", "14:01:00")]
    register.put(db, "a", "\n".join([COLONNE, *righe]))
    wamo["found"] = {"mio1 X99": [_esito(**NO, inviata="2026-12-09T14:00")] * 2}
    published.check(db, ORA)
    assert [s for s, *_ in _stati(db)] == ["rejected", "rejected", "provisional"]


def test_a_line_is_one_measure_whenever_it_was_sent(db, monkeypatch):
    """La riga intera non e' un nome: vale anche inviata mesi dopo, e senza gli spazi in testa."""
    riga = riga80("", "K26X91A")
    register.put(db, "a", riga)
    risposta = {"found": [{riga.strip(): [_esito(**NO, inviata="2027-06-01T00:00")]}]}
    monkeypatch.setattr(published, "_fetch", lambda url, *, payload: risposta)
    published.check(db, ORA)
    assert riga != riga.strip() and _stati(db)[0][0] == "rejected"


@pytest.mark.parametrize("prima", [True, False])
def test_sent_twice_the_published_one_counts(db, wamo, prima):
    """La seconda copia e' respinta come doppione della prima: la misura e' pubblicata."""
    nomi = ("aaa1", "bbb1") if prima else ("bbb1", "aaa1")
    for nome in nomi:
        register.put(db, nome, _ades(nome))
    doppione = _esito(None, "was flagged as a near-duplicate.", None)
    parole = {"aaa1 X99": [_esito(riga80("03202"))], "bbb1 X99": [doppione]}
    wamo["found"] = {f"{nome} X99": parole[f"{nome} X99"] for nome in nomi}
    assert published.check(db, ORA) == "ok"
    assert _stati(db) == [("confirmed", "MPS 145016", PUBBLICATA)]
    assert checks.state(db, "mpc")["changed"] == 1


def test_a_night_already_confirmed_still_says_which_was_sent(db, wamo):
    """Il 9 mai inviata; il 14 pubblicata, poi rimandata e respinta come doppione: a ogni giro."""
    register.put(db, "a", _ades())
    register.put(db, "b", _il(14, _ades(ar="200")))
    riga = riga80("03202", ar="13 20 00.00", giorno="2026 12 14.08900")
    doppione = _esito(None, "was flagged as a near-duplicate.", None, inviata="2026-12-14T10:00")
    wamo["found"] = {"mio1 X99": [_esito(riga, inviata="2026-12-14T09:00"), doppione]}
    for _ in range(3):
        assert published.check(db, ORA) == "ok"
        assert [s for s, *_ in _stati(db)] == ["provisional", "confirmed"]
    assert len(wamo["chiesti"]) == 3


def test_a_duplicate_of_one_of_two_is_not_the_other_s(db, wamo):
    """Due pose della stessa notte, una pubblicata e rimandata: il doppione puo' essere suo."""
    register.put(db, "a", _ades() + "\n" + _ades(ora="03:00:00").split("\n")[1])
    doppione = _esito(None, "was flagged as a near-duplicate.", None, inviata="2026-12-09T10:00")
    wamo["found"] = {"mio1 X99": [_esito(riga80("03202")), doppione]}
    for _ in range(2):
        published.check(db, ORA)
        assert [s for s, *_ in _stati(db)] == ["confirmed", "provisional"]


def _intanto(monkeypatch, fa):
    """Il servizio risponde, ma intanto l'utente cambia il registro."""
    vero = published._fetch

    def risponde(url, *, payload):
        detto = vero(url, payload=payload)
        fa()
        return detto

    monkeypatch.setattr(published, "_fetch", risponde)


def test_a_place_corrected_while_the_center_answers_is_not_confirmed(db, wamo, monkeypatch):
    register.put(db, "a", _ades(chi="3202 |"))
    wamo["found"] = {"mio1 X99": [_esito(riga80("03202"))]}
    _intanto(monkeypatch, lambda: register.put(db, "b", _ades(ar="157.51", chi="3202 |")))
    published.check(db, ORA)
    assert _stati(db) == [("provisional", None, None)]


def test_a_measure_that_takes_the_number_of_one_gone_takes_no_word(db, wamo, monkeypatch):
    a = register.put(db, "a", _ades())
    wamo["found"] = {"mio1 X99": [_esito(riga80("03202"))]}

    def cambia():
        register.take_out(db, a.file_id)
        register.put(db, "b", _il(14, _ades("altra")))  # stesso posto, un'altra notte

    _intanto(monkeypatch, cambia)
    published.check(db, ORA)
    assert db.execute("SELECT id FROM register_measures").fetchone()[0] == 1
    assert _stati(db) == [("provisional", None, None)]


@pytest.mark.parametrize("prima", [True, False])
def test_one_rejected_then_corrected_is_not_rejected_by_the_old_word(db, wamo, prima):
    """Stesso nome, posto corretto, non ancora rimandata: la parola e' del posto vecchio."""
    register.put(db, "a", _ades(chi="3202 |"))
    wamo["found"] = {"mio1 X99": [_esito(**NO)]}
    if prima:
        published.check(db, ORA)
        assert _stati(db)[0][0] == "rejected"
    register.put(db, "b", _ades(ar="157.51", chi="3202 |"))
    published.check(db, ORA)
    assert _stati(db) == [("provisional", None, None)]
    register.put(db, "c", _ades(ar="157.51", chi="3202 |"))  # un terzo file col posto giusto
    published.check(db, ORA)
    assert _stati(db) == [("provisional", None, None)]
    nuova = riga80("03202", ar="10 30 02.40")
    wamo["found"] = {"mio1 X99": [_esito(**NO), _esito(nuova, inviata="2026-12-12T09:00")]}
    published.check(db, ORA)
    assert _stati(db)[0][0] == "confirmed"


def _ignote(db):
    return [
        r[0] for r in db.execute("SELECT id FROM register_measures WHERE unknown_at IS NOT NULL")
    ]


def test_what_the_center_does_not_know_is_said_only_if_asked(db, wamo):
    register.put(db, "a", _ades())
    assert _ignote(db) == []
    published.check(db, ORA)
    assert _ignote(db) == [1]
    assert db.execute("SELECT unknown_at FROM register_measures").fetchone()[0] == published.iso_z(
        ORA
    )
    register.put(db, "b", _ades("mio2", ora="05:00:00"))  # importata dopo: non ancora chiesta
    assert _ignote(db) == [1]
    wamo["found"] = {"mio1 X99": [_esito(riga80("03202"))]}
    published.check(db, ORA)
    assert _ignote(db) == [2]  # la prima ora la conosce


def test_a_name_the_center_knows_from_another_night_says_nothing(db, wamo):
    """Conosce il nome, non dice di quale notte: ne' inviata ne' ignota."""
    register.put(db, "a", _ades())
    register.put(db, "b", _il(14, _ades(ar="200")))
    wamo["found"] = {"mio1 X99": [_esito(riga80("03202"))]}
    published.check(db, ORA)
    assert [s for s, *_ in _stati(db)] == ["confirmed", "provisional"] and _ignote(db) == []


def test_one_without_a_name_to_ask_by_is_never_unknown(db, wamo):
    register.put(db, "a", _ades(" ", chi="3203 |"))
    published.check(db, ORA)
    assert wamo["chiesti"] == [] and _ignote(db) == []


def test_one_asked_in_two_ways_is_unknown_when_both_are(db, wamo):
    register.put(db, "a", _ades(chi="3202 |"))
    register.put(db, "b", riga80("03202"))
    wamo["found"] = {riga80("03202"): [_esito(None, "is in the processing queue.", None)]}
    published.check(db, ORA)
    assert _ignote(db) == []
    db.execute("UPDATE register_measures SET said = NULL, said_ra_deg = NULL, said_dec_deg = NULL")
    wamo["found"] = {}
    published.check(db, ORA)
    assert _ignote(db) == [1]


def test_what_was_left_to_ask_is_not_unknown(db, wamo, monkeypatch):
    """La seconda domanda non riesce: di quelle non si sa."""
    monkeypatch.setattr(published, "AT_A_TIME", 1)
    register.put(db, "a", _ades())
    register.put(db, "b", _ades("mio2", ora="05:00:00"))
    vero = published._fetch

    def risponde(url, *, payload):
        if "mio2 X99" in payload:
            raise _http(503)
        return vero(url, payload=payload)

    monkeypatch.setattr(published, "_fetch", risponde)
    assert published.check(db, ORA) == "unreachable"
    assert _ignote(db) == [1]


def test_what_nobody_knows_of_each_question_is_unknown(db, wamo, monkeypatch):
    monkeypatch.setattr(published, "AT_A_TIME", 1)
    register.put(db, "a", _ades())
    register.put(db, "b", _ades("mio2", ora="05:00:00"))
    published.check(db, ORA)
    assert len(wamo["chiesti"]) == 2 and _ignote(db) == [1, 2]


def test_one_unknown_whose_name_the_center_learns_is_no_longer_so(db, wamo):
    """Importate prima di inviarle; inviate, le parole sono diverse e non si sa di chi."""
    register.put(db, "a", _ades() + "\n" + _ades(ora="03:00:00").split("\n")[1])
    published.check(db, ORA)
    assert _ignote(db) == [1, 2]
    attesa = ["publication is pending", "is in the processing queue."]
    wamo["found"] = {"mio1 X99": [_esito(None, a, None) for a in attesa]}
    published.check(db, ORA)
    assert _ignote(db) == [] and [s for s, *_ in _stati(db)] == ["provisional"] * 2


@pytest.mark.parametrize(
    "prima, dopo",
    [
        (riga80("03202"), riga80("03202", ar="10 30 02.00")),
        (_ades(chi="3202 |"), _ades("mio2", chi="3202 |")),
    ],
)
def test_one_a_new_file_says_again_is_to_be_asked_again(db, wamo, prima, dopo):
    """Posto corretto, o un altro nome: di cosi' non si e' ancora chiesto."""
    register.put(db, "a", prima)
    published.check(db, ORA)
    assert _ignote(db) == [1]
    register.put(db, "b", dopo)
    assert _ignote(db) == []
    published.check(db, ORA)
    assert _ignote(db) == [1]


def test_one_corrected_while_the_center_answers_was_not_asked_of(db, wamo, monkeypatch):
    register.put(db, "a", _ades(chi="3202 |"))
    _intanto(monkeypatch, lambda: register.put(db, "b", _ades(ar="157.51", chi="3202 |")))
    published.check(db, ORA)
    assert _ignote(db) == []


def test_it_is_said_when_the_word_changed(db, wamo):
    """Non quando si e' chiesto: la stessa parola il giorno dopo non e' una novita'."""
    register.put(db, "a", _ades())

    def quando():
        return tuple(db.execute("SELECT state_at, unread FROM register_measures").fetchone())

    wamo["found"] = {"mio1 X99": [_esito(None, "is in the processing queue.", None)]}
    published.check(db, ORA)
    assert quando() == (None, 0)
    wamo["found"] = {"mio1 X99": [_esito(**NO)]}
    published.check(db, ORA)
    assert quando()[1] == 1
    db.execute("UPDATE register_measures SET unread = 0")
    published.check(db, ORA + dt.timedelta(days=1))
    assert quando() == ("2026-12-20T07:00:00.000Z", 0)
    wamo["found"] = {"mio1 X99": [_esito(None, "is in the processing queue.", None)]}
    published.check(db, ORA + dt.timedelta(days=2))
    assert quando() == (None, 0)
    wamo["found"] = {"mio1 X99": [_esito(riga80("03202"))]}
    published.check(db, ORA + dt.timedelta(days=3))
    assert quando() == ("2026-12-23T07:00:00.000Z", 1)


def test_it_keeps_what_the_center_calls_the_sending(db, wamo):
    """Quello della parola tenuta; senza nome, niente."""
    register.put(db, "a", _ades())
    doppione = _esito(None, "was flagged as a near-duplicate.", None, inviata="2026-12-09T10:00")
    wamo["found"] = {"mio1 X99": [_esito(riga80("03202")), doppione]}
    published.check(db, ORA)
    invio = "SELECT submission FROM register_measures"
    assert db.execute(invio).fetchone()[0] == "2026-12-09T09:00:00.001_0000Abcd"
    register.put(db, "b", _ades("mio2", ora="05:00:00"))
    wamo["found"] = {
        "mio2 X99": [_esito(riga80("03202", giorno="2026 12 09.20833")) | {"submission_id": None}]
    }
    published.check(db, ORA)
    assert [r[0] for r in db.execute(invio + " WHERE id = 2")] == [None]
    assert [s for s, *_ in _stati(db)] == ["confirmed", "confirmed"]


def test_one_waiting_and_its_duplicate_is_waiting(db, wamo):
    register.put(db, "a", _ades("aaa1"))
    register.put(db, "b", _ades("bbb1"))
    wamo["found"] = {"aaa1 X99": [_esito(**ATTESA)], "bbb1 X99": [_esito(**NO)]}
    published.check(db, ORA)
    assert _stati(db) == [("provisional", None, ATTESA["dice"])]


def test_a_word_without_words(db, wamo):
    register.put(db, "a", _ades())
    muto = {"obsid": "b", "submission_id": "2026-12-09T09:00:00.001_0000Abcd"}
    wamo["found"] = {"mio1 X99": [muto]}
    published.check(db, ORA)
    assert _stati(db) == [("provisional", None, "")]


def test_the_hourly_round_asks_when_it_is_due(db, wamo, monkeypatch, db_path):
    chiesti = []
    monkeypatch.setattr(orbits.ranking, "step", lambda *a: None)
    monkeypatch.setattr(orbits.elements, "step", lambda *a: None)
    monkeypatch.setattr(orbits.fetch, "step", lambda *_, **__: None)
    monkeypatch.setattr(orbits.published, "step", lambda _, now: chiesti.append(now))
    orbits.round_once(SimpleNamespace(db_path=db_path))  # type: ignore[arg-type]
    (quando,) = chiesti
    assert abs(quando - dt.datetime.now(dt.UTC)) < dt.timedelta(minutes=1)


def test_a_corrected_place_is_to_be_judged_again(db, wamo):
    register.put(db, "a", _ades(chi="3202 |"))
    wamo["found"] = {"mio1 X99": [_esito(riga80("03202"))]}
    published.check(db, ORA)
    register.put(db, "uguale", _ades(ar="157.5001", chi="3202 |"))  # 0,4 secondi d'arco: la stessa
    assert _stati(db)[0][0] == "confirmed"
    b = register.put(db, "b", _ades("mio2", ar="157.51", chi="3202 |"))
    assert (b.new, _stati(db)) == (0, [("provisional", None, None)])
    published.check(db, ORA)
    assert wamo["chiesti"][-1] == ["mio2 X99"]  # il posto vecchio non si chiede piu'
    assert _stati(db)[0][0] == "provisional"
    register.take_out(db, b.file_id)
    published.check(db, ORA)
    assert _stati(db)[0][0] == "confirmed"


def test_the_file_of_the_confirmed_place_goes_and_its_word_with_it(db, wamo):
    register.put(db, "a", _ades(ar="157.51", chi="3202 |"))
    b = register.put(db, "b", _ades(chi="3202 |"))
    wamo["found"] = {"mio1 X99": [_esito(riga80("03202"))]}
    published.check(db, ORA)
    assert _stati(db)[0][0] == "confirmed"
    register.take_out(db, b.file_id)
    assert _stati(db) == [("provisional", None, None)]


def test_across_the_zero_of_right_ascension(db, wamo):
    register.put(db, "a", _ades(ar="359.99999"))
    riga = riga80("03202", ar="00 00 00.00")
    assert register.put(db, "b", riga).new == 0
    wamo["found"] = {riga: [_esito(riga)]}
    published.check(db, ORA)
    assert _stati(db)[0][0] == "confirmed"


@pytest.mark.parametrize("rotto", [[], [None], ["x"], None, 3])
def test_a_record_that_does_not_read_stops_nobody(db, monkeypatch, rotto):
    register.put(db, "a", _ades())
    register.put(db, "b", _ades("mio2", ora="04:00:00", ar="20"))
    risposta = {"found": [{"mio1 X99": rotto}, None, {"mio2 X99": [_esito(**NO)]}]}
    monkeypatch.setattr(published, "_fetch", lambda url, *, payload: risposta)
    assert published.check(db, ORA) == "ok"
    assert [s for s, *_ in _stati(db)] == ["provisional", "rejected"]


def test_one_rejected_is_asked_again_and_may_be_published(db, wamo):
    register.put(db, "a", _ades())
    wamo["found"] = {"mio1 X99": [_esito(**NO)]}
    published.check(db, ORA)
    wamo["found"] = {"mio1 X99": [_esito(riga80("03202"))]}
    published.check(db, ORA)
    assert _stati(db)[0][:2] == ("confirmed", "MPS 145016")


def test_a_circular_promised_is_not_one_yet(db, wamo):
    register.put(db, "a", _ades())
    wamo["found"] = {"mio1 X99": [_esito(None, ATTESA["dice"], "MPS")]}
    published.check(db, ORA)
    assert _stati(db)[0][0] == "provisional"


def test_a_row_without_a_name_or_its_last_cells_stops_nobody(db, wamo):
    """La prima riga non ha con cosa essere chiesta; la seconda finisce prima della testata."""
    corta = _ades(ora="03:00:00").split("\n")[1].removesuffix("|18.2 |0.12 |G")
    register.put(db, "a", _ades("", chi="3203 |") + "\n" + corta)
    published.check(db, ORA)
    assert wamo["chiesti"] == [["mio1 X99"]]


def test_an_answer_on_what_was_not_asked_is_passed_over(db, monkeypatch):
    register.put(db, "a", _ades())
    risposta = {"found": [{"altra X99": [_esito(riga80("03202"))]}, {"mio1 X99": [{"obsid": "b"}]}]}
    monkeypatch.setattr(published, "_fetch", lambda url, *, payload: risposta)
    assert published.check(db, ORA) == "ok"
    assert _stati(db) == [("provisional", None, None)]


def test_only_the_user_s_stations_are_asked_of(db, wamo):
    register.put(db, "a", _ades().replace("|X99 |", "|X98 |"))
    published.check(db, ORA)
    assert wamo["chiesti"] == []


def test_many_are_asked_a_batch_at_a_time_and_a_stop_keeps_what_came(db, wamo, monkeypatch):
    monkeypatch.setattr(published, "AT_A_TIME", 2)
    righe = [_ades(f"n{k}", ora=f"0{k}:00:00").split("\n")[1] for k in range(5)]
    register.put(db, "a", "\n".join([COLONNE, *righe]))
    vero = published._fetch

    def poi_cade(url, *, payload):
        if len(wamo["chiesti"]) == 2:
            raise _http(429)
        return vero(url, payload=payload)

    monkeypatch.setattr(published, "_fetch", poi_cade)
    wamo["found"] = {"n0 X99": [_esito(**NO)], "n4 X99": [_esito(**NO)]}
    assert published.check(db, ORA) == "limited"
    assert wamo["chiesti"] == [["n0 X99", "n1 X99"], ["n2 X99", "n3 X99"]]
    assert [s for s, *_ in _stati(db)] == ["rejected"] + ["provisional"] * 4
    r = checks.state(db, "mpc")
    assert (r["status"], r["changed"], r["succeeded_at"]) == ("limited", 1, None)


@pytest.mark.parametrize("risposta", ["<html>", {"altro": 1}, [1], {"found": 3}])
def test_what_is_not_an_answer_changes_nothing(db, wamo, risposta, monkeypatch):
    register.put(db, "a", _ades())
    monkeypatch.setattr(published, "_fetch", lambda url, *, payload: risposta)
    assert published.check(db, ORA) == "bad_answer"
    assert _stati(db) == [("provisional", None, None)]


def test_the_round_waits_its_day_and_a_station(db, wamo):
    assert checks.state(db, "mpc") == {
        "attempted_at": None, "status": None, "succeeded_at": None, "next_at": None, "changed": 0,
    }  # fmt: skip
    register.put(db, "a", _ades())
    db.execute("UPDATE sites SET mpc_code = NULL")
    assert published.step(db, ORA) is None and checks.state(db, "mpc")["status"] is None
    db.execute("UPDATE sites SET mpc_code = 'X99'")
    assert published.step(db, ORA) == "ok"
    assert published.step(db, ORA + dt.timedelta(hours=23)) is None
    assert published.step(db, ORA + dt.timedelta(hours=24)) == "ok"
    assert len(wamo["chiesti"]) == 2


def test_a_get_may_carry_json(monkeypatch):
    viste = []

    class Risposta:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self):
            return b"[]"

    def apre(req, timeout):
        viste.append((req.get_method(), req.data, req.get_header("Content-type")))
        return Risposta()

    monkeypatch.setattr(net.urllib.request, "urlopen", apre)
    assert net.fetch("https://esempio.test/x", payload=["a b"]) == []
    assert net.fetch("https://esempio.test/x") == []
    assert viste == [("GET", b'["a b"]', "application/json"), ("GET", None, None)]


def test_the_code_is_written_in_the_site_and_travels_with_the_backup(client_vuoto, db, db_path):
    (sito,) = client_vuoto.get("/api/v1/sites").json()["items"]
    assert sito["mpc_code"] == "X99"
    rotta = f"/api/v1/sites/{sito['id']}/mpc-code"
    for sbagliato in ("x99", "X9", "X999", ""):
        assert client_vuoto.put(rotta, json={"code": sbagliato}).status_code == 422
    assert client_vuoto.put(rotta, json={"code": None}).json()["mpc_code"] is None
    assert client_vuoto.put(rotta, json={"code": "Z01"}).json()["mpc_code"] == "Z01"
    assert client_vuoto.put("/api/v1/sites/999/mpc-code", json={"code": None}).status_code == 404
    scritto = backup.read(backup.path_for(str(db_path)))
    assert scritto is not None and scritto["sites"][0]["mpc_code"] == "Z01"


def test_the_page_asks_now_and_reads_how_it_went(client_vuoto, db, wamo):
    assert client_vuoto.get(ROTTA).json()["status"] is None
    register.put(db, "a", _ades())
    db.commit()
    wamo["found"] = _http(401)
    r = client_vuoto.post(ROTTA).json()
    assert (r["status"], r["changed"]) == ("refused", 0)
    assert client_vuoto.get(ROTTA).json() == r
