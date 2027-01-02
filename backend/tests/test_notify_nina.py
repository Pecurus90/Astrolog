"""Gli avvisi di N.I.N.A. (passo 44.7.1.3, notifiche.md par. 1): ognuno col suo quando, una volta
per episodio, raffiche ed eventi in ritardo compresi; poi una notte intera."""

import datetime as dt

import pytest

from astrolog.clock import iso_z
from astrolog.db import config
from astrolog.db.connect import connect
from astrolog.db.transaction import transaction
from astrolog.notify import nina_alerts, push, words
from astrolog.spine import tower
from astrolog.spine.live_status import Phase
from group_bench import luogo
from nina_bench import Notte, Setup, ora

CORSO = {
    "phase": "in_corso", "object_name": "M 31", "guide_phase": "guida", "mount_phase": "insegue",
    "roof": "aperto", "safe": True, "exposing": True, "exposure_s": 300.0,
}  # fmt: skip
AVVIO, FINE = "sequenza_avviata", "sequenza_finita"


@pytest.fixture
def conn(db_path):
    c = connect(db_path)
    luogo(c)
    yield c
    c.close()


@pytest.fixture
def notte(conn, db_path, monkeypatch):
    return Notte(conn, db_path, monkeypatch)


@pytest.fixture
def fra(notte):
    return Setup(notte, "FRA400")


@pytest.fixture
def corre(notte, fra):
    """Il setup che riprende da un'ora: avvio alle 20, un frame alle 20:50, lo stato alle 21."""
    fra.evento(ora(20), AVVIO)
    fra.posa(ora(20, 50))
    fra.vivo(ora(20, 1), **CORSO)
    fra.vivo(ora(21))
    notte.giro(ora(21))
    notte.arrivate.clear()
    return fra


def test_a_start_is_told_once_with_what_is_planned(notte, fra):
    fra.piano(ora(20), ora(28), nomi=("M 31", "M 33", "M 31"))
    fra.evento(ora(20), AVVIO)
    assert notte.giri(ora(20), ora(20, 2)) == ["FRA400: sequenza avviata"]
    m = notte.ultima
    assert m.body == "In programma: M 31, M 33."
    assert (m.path, m.urgent, m.lasts_s) == ("/torre-di-controllo", False, 7200)


def test_a_start_out_of_a_plan_has_no_list(notte, fra):
    fra.evento(ora(20), AVVIO)
    notte.giro(ora(20))
    assert notte.ultima.body == ""


@pytest.mark.parametrize("dopo_s, avvisi", [(299, 1), (300, 2)])
def test_a_start_just_after_another_is_the_same_sequence(notte, fra, dopo_s, avvisi):
    fra.evento(ora(20), AVVIO)
    fra.evento(ora(20, 0, dopo_s), AVVIO)
    assert len(notte.giro(ora(20, 6))) == avvisi


def test_an_end_tells_the_whole_night_at_once(notte, corre):
    corre.posa(ora(20, 55), 600)
    corre.evento(ora(21), "istruzione_fallita", level="errore", instruction="Center")
    corre.evento(ora(21, 10), FINE, outcome="completata")
    assert notte.giro(ora(21, 10))[-1] == "FRA400: sequenza completata"
    fine = notte.ultima
    assert fine.body == "2 frame, 0,2 h, 1 errore."  # 300 s e 600 s: 0,25 h
    assert (fine.urgent, fine.lasts_s) == (False, 8 * 3600)


def test_a_stopped_sequence_waits_to_see_whether_it_starts_again(notte, corre):
    corre.evento(ora(21, 10), FINE, outcome="fermata")
    assert notte.giri(ora(21, 10), ora(21, 14, 59)) == []
    assert notte.giri(ora(21, 15), ora(21, 20)) == ["FRA400: sequenza fermata prima della fine"]
    assert notte.ultima.body == "1 frame, 0,1 h."
    assert notte.ultima.urgent


@pytest.mark.parametrize("come", ["avvio", "frame"])
def test_a_sequence_stopped_and_started_again_was_never_stopped(notte, corre, come):
    corre.evento(ora(21, 10), FINE, outcome="fermata")
    if come == "avvio":
        corre.evento(ora(21, 14), AVVIO)
    else:
        corre.posa(ora(21, 14), 60)
    corre.vivo(ora(21, 16))
    assert notte.giro(ora(21, 16)) == []


def test_nina_closed_before_the_end_is_a_stop_and_says_so(notte, corre):
    corre.evento(ora(21, 10), "nina_chiuso")
    assert notte.giri(ora(21, 10), ora(21, 14, 40)) == []
    assert notte.giro(ora(21, 15)) == ["FRA400: sequenza fermata prima della fine"]
    assert notte.ultima.body == "N.I.N.A. è stato chiuso. 1 frame, 0,1 h."


def test_nina_closed_after_the_end_or_without_a_sequence_says_nothing(notte, fra):
    fra.evento(ora(16), "nina_chiuso")
    assert notte.giro(ora(16, 30)) == []
    fra.evento(ora(20), AVVIO)
    fra.evento(ora(21), FINE, outcome="completata")
    fra.evento(ora(21, 1), "nina_chiuso")
    assert notte.giro(ora(21, 30)) == ["FRA400: sequenza avviata", "FRA400: sequenza completata"]


def test_nina_fallen_and_opened_again_is_a_stop(notte, corre):
    corre.vivo(ora(21, 3), phase="ferma", object_name=None, exposing=False)
    corre.vivo(ora(21, 7, 59))
    assert notte.giro(ora(21, 7, 59)) == []
    corre.vivo(ora(21, 8))
    assert notte.giro(ora(21, 8)) == ["FRA400: sequenza fermata prima della fine"]
    assert notte.ultima.body.startswith("N.I.N.A. è ripartito senza la sequenza. ")


def test_the_guide_star_lost_is_told_after_a_minute(notte, corre):
    corre.vivo(ora(21, 1), guide_phase="stella_persa")
    corre.vivo(ora(21, 1, 59))
    assert notte.giro(ora(21, 1, 59)) == []
    corre.vivo(ora(21, 2))
    assert notte.giro(ora(21, 2)) == ["FRA400: guida persa"]
    assert notte.ultima.urgent


def test_a_guide_star_that_comes_and_goes_is_one_trouble_until_it_guides_for_five_minutes(
    notte, corre
):
    avvisi = []
    for persa, ritrovata in ((1, 3), (7, 9), (14, 16)):
        corre.vivo(ora(21, persa), guide_phase="stella_persa")
        corre.vivo(ora(21, persa + 1))
        avvisi.append(notte.giro(ora(21, persa + 1)))
        corre.vivo(ora(21, ritrovata), guide_phase="guida")
        avvisi.append(notte.giro(ora(21, ritrovata)))
    # ritrovata alle 3, persa alle 7: lo stesso guaio; ritrovata alle 9, persa alle 14: un altro
    assert avvisi == [["FRA400: guida persa"], [], [], [], ["FRA400: guida persa"], []]


@pytest.mark.parametrize(
    "come",
    [{"phase": "ferma"}, {"phase": "attesa"}, {"safe": False}, {"roof": "chiuso"},
     {"object_name": None}],
)  # fmt: skip
def test_a_guide_lost_that_something_else_explains_is_not_told(notte, corre, come):
    corre.vivo(ora(21, 1), guide_phase="stella_persa", **come)
    corre.vivo(ora(21, 2, 30))
    assert "FRA400: guida persa" not in notte.giro(ora(21, 2, 30))


def test_a_trouble_repeated_after_every_frame_is_told_once_a_device_and_an_instruction(
    notte, corre
):
    for minuto in range(1, 6):
        corre.evento(ora(21, minuto), "dispositivo_scollegato", level="errore",
                     device="focheggiatore", reason="Timeout COM4")  # fmt: skip
        corre.evento(ora(21, minuto), "istruzione_fallita", level="errore", instruction="Center")
    corre.evento(ora(21, 6), "guasto_nuovo", level="errore")
    corre.evento(ora(21, 6), "consiglio", level="avviso", reason="un avviso non e' un errore")
    assert notte.giri(ora(21, 1), ora(21, 7)) == [
        "FRA400: scollegato: focheggiatore",
        "FRA400: istruzione fallita: Center",
        "FRA400: errore",
    ]
    assert [m.body for _, m in notte.arrivate] == [
        "Timeout COM4", "", "Codice del plugin: guasto_nuovo.",
    ]  # fmt: skip
    assert len({m.tag for _, m in notte.arrivate}) == 3  # nessuno prende il posto di un altro


def test_two_events_at_the_same_instant_do_not_stop_the_round(notte, corre):
    corre.evento(ora(21, 1), "non_sicuro")
    corre.evento(ora(21, 1), "non_sicuro")
    assert notte.giro(ora(21, 1)) == ["FRA400: condizioni non sicure"]
    assert notte.giro(ora(21, 2)) == []


def test_a_long_word_of_the_plugin_still_fits_a_push(notte, corre):
    """Un servizio push prende 4096 byte (RFC 8030 7.2), cifratura compresa."""
    lungo = "\U0001f52d" * 5000
    corre.evento(ora(21, 1), "istruzione_fallita", level="errore", instruction=lungo, reason=lungo)
    notte.giro(ora(21, 1))
    m = notte.ultima
    assert (len(m.title), len(m.body)) == (120, 400)
    assert m.title.endswith("\u2026")
    assert len(push.payload(m).encode()) < 3000


def test_what_fails_after_the_end_is_someone_packing_up(notte, corre):
    corre.evento(ora(21, 10), FINE, outcome="completata")
    corre.evento(ora(21, 12), "dispositivo_scollegato", level="errore", device="camera")
    assert notte.giro(ora(21, 13)) == ["FRA400: sequenza completata"]
    assert notte.ultima.body == "1 frame, 0,1 h."


COPIA = "copia_fallita"


def test_a_copy_that_fails_after_the_end_is_told_once_with_its_reason(notte, corre):
    """`sequenza_finita` arriva prima dell'attesa e della copia (ADR-005 del plugin)."""
    corre.evento(ora(29), FINE, outcome="completata")
    corre.vivo(ora(29), phase="ferma", object_name=None, mount_phase="parcheggiata", roof="chiuso")
    assert notte.giro(ora(29))[-1] == "FRA400: sequenza completata"
    corre.vivo(ora(33, 1))
    corre.evento(ora(33), COPIA, level="errore", reason="Exit code 16")
    corre.evento(ora(33, 0, 30), COPIA, level="errore", reason="Exit code 16")
    assert notte.giri(ora(33, 1), ora(33, 2)) == ["FRA400: copia dei frame fallita"]
    m = notte.ultima
    assert m.body == "I frame restano sul PC di N.I.N.A. Exit code 16"
    assert (m.urgent, m.lasts_s) == (False, 8 * 3600 - 60)
    quando = tower.When(ora(33, 2), "2026-12-12", "2026-12-12")
    (carta,) = tower.copies_failed(notte.conn, quando, ora(33))
    assert [carta] == tower.cards(notte.conn, quando)
    assert tower.copies_failed(notte.conn, quando, ora(33, 1)) == []


@pytest.mark.parametrize("ore, avvisi", [(7, ["FRA400: copia dei frame fallita"]), (9, [])])
def test_a_copy_failed_is_news_until_the_evening(notte, corre, ore, avvisi):
    corre.evento(ora(29), FINE, outcome="completata")
    notte.giro(ora(29))
    corre.evento(ora(30), COPIA, arriva=ora(30 + ore), level="errore")
    assert notte.giro(ora(30 + ore)) == avvisi


def test_a_copy_after_noon_belongs_to_the_night_before_and_is_told(notte, corre):
    corre.evento(ora(29), FINE, outcome="completata")
    notte.giro(ora(29))
    corre.evento(ora(38), COPIA, level="errore")  # le 15 del 13: la notte di oggi e' un'altra
    corre.evento(ora(38), "istruzione_fallita", level="errore", instruction="Center")
    assert notte.giro(ora(38), da=ora(37, 59)) == []  # AstroLog appena sveglio
    assert notte.giro(ora(38, 1), da=ora(37, 59)) == ["FRA400: copia dei frame fallita"]
    assert notte.ultima.body == "I frame restano sul PC di N.I.N.A."


@pytest.mark.parametrize("novita", ["piano", "evento"])
def test_a_copy_after_noon_is_told_even_if_the_new_night_has_news(notte, corre, novita):
    """La scheda passa alla notte nuova, la copia porta ancora quella della sera prima."""
    corre.evento(ora(29), FINE, outcome="completata")
    notte.giro(ora(29))
    if novita == "piano":
        corre.piano(ora(44), ora(52), chiesto=ora(37), sera="2026-12-13")
    else:
        corre.evento(ora(37), "dispositivo_collegato", sera="2026-12-13")
    corre.evento(ora(38), COPIA, level="errore")
    assert notte.giri(ora(38), ora(38, 5)) == ["FRA400: copia dei frame fallita"]


def test_a_copy_failed_is_not_an_error_of_the_night(notte, corre):
    corre.evento(ora(21, 1), COPIA, level="errore")
    assert notte.giro(ora(21, 1)) == ["FRA400: copia dei frame fallita"]  # la sequenza va ancora
    corre.evento(ora(21, 2), FINE, outcome="completata")
    assert notte.giro(ora(21, 2)) == ["FRA400: sequenza completata"]
    assert notte.ultima.body == "1 frame, 0,1 h."


@pytest.mark.parametrize("come", ["chiuso", "caduto"])
def test_nina_closed_while_it_waits_for_the_copy_stays_finished(notte, corre, come):
    corre.evento(ora(29), FINE, outcome="completata")
    corre.vivo(ora(29), phase="ferma", object_name=None, mount_phase="parcheggiata", roof="chiuso")
    notte.giro(ora(29))
    corre.vivo(ora(31))
    if come == "chiuso":
        corre.evento(ora(31), "nina_chiuso")
    assert notte.giri(ora(31), ora(31, 30), ogni_s=60) == []
    (carta,) = tower.cards(notte.conn, tower.When(ora(31, 30), "2026-12-12", "2026-12-12"))
    assert (carta.state, carta.since) == (tower.State.FINISHED, iso_z(ora(29)))


def test_not_safe_then_safe_again_each_once_in_the_same_place(notte, corre):
    corre.evento(ora(21, 1), "non_sicuro", level="avviso")
    corre.vivo(ora(21, 1), safe=False)
    assert notte.giro(ora(21, 1)) == ["FRA400: condizioni non sicure"]
    corre.vivo(ora(21, 3))
    assert notte.giro(ora(21, 3)) == []  # lo stato dal vivo dice la stessa cosa
    corre.evento(ora(21, 30), "sicuro", level="info")
    corre.vivo(ora(21, 30), safe=True)
    corre.vivo(ora(21, 34, 59))
    assert notte.giro(ora(21, 34, 59)) == []
    corre.vivo(ora(21, 35))
    assert notte.giri(ora(21, 35), ora(21, 35, 40)) == ["FRA400: condizioni di nuovo sicure"]
    non_sicuro, sicuro = (m for _, m in notte.arrivate)
    assert non_sicuro.tag == sicuro.tag
    assert (non_sicuro.urgent, sicuro.urgent) == (True, False)


def test_conditions_that_flap_leave_the_right_word_on_the_phone(notte, corre):
    """Nuvole che vanno e vengono: un avviso, e «di nuovo sicure» solo quando lo restano."""
    avvisi = []
    for minuto in range(1, 12):
        corre.evento(ora(21, minuto), "non_sicuro" if minuto % 2 else "sicuro")
        corre.vivo(ora(21, minuto), safe=minuto % 2 == 0)
        avvisi += notte.giro(ora(21, minuto))
    assert avvisi == ["FRA400: condizioni non sicure"] * 2  # al primo minuto e al settimo


def test_already_not_safe_at_the_start_has_no_event_and_is_told_from_the_status(notte, fra):
    fra.vivo(ora(17), phase="ferma", safe=False)
    fra.vivo(ora(17, 5))
    assert notte.giro(ora(17, 5)) == []  # di giorno, senza sequenza, non e' una notizia
    fra.evento(ora(18), AVVIO)
    fra.vivo(ora(18), phase="attesa")
    assert notte.giro(ora(18)) == ["FRA400: sequenza avviata", "FRA400: condizioni non sicure"]
    fra.vivo(ora(19), safe=True)
    fra.vivo(ora(19, 5))
    assert notte.giro(ora(19, 5)) == ["FRA400: condizioni di nuovo sicure"]


def test_without_a_live_status_the_events_alone_say_it_is_safe_again(notte, fra):
    fra.evento(ora(20), AVVIO)
    fra.evento(ora(20, 1), "non_sicuro")
    fra.evento(ora(20, 30), "sicuro")
    notte.giro(ora(20, 34, 59))
    assert notte.giro(ora(20, 35)) == ["FRA400: condizioni di nuovo sicure"]


def test_the_status_waits_a_minute_for_the_event_it_repeats(notte, corre):
    corre.vivo(ora(21, 1), safe=False)
    corre.vivo(ora(21, 1, 59))
    assert notte.giro(ora(21, 1, 59)) == []
    corre.vivo(ora(21, 2))
    assert notte.giro(ora(21, 2)) == ["FRA400: condizioni non sicure"]
    corre.evento(ora(21, 1), "non_sicuro", arriva=ora(21, 2, 10))
    assert notte.giro(ora(21, 2, 20)) == []


def test_safe_alone_is_no_news(notte, corre):
    corre.evento(ora(21, 1), "sicuro")
    assert notte.giro(ora(21, 1)) == []


def test_a_stop_that_follows_takes_the_place_of_what_caused_it(notte, corre):
    corre.evento(ora(21, 1), "non_sicuro")
    corre.vivo(ora(21, 1), safe=False)
    notte.giro(ora(21, 1))
    corre.vivo(ora(21, 2), roof="chiuso", guide_phase="stella_persa")
    corre.evento(ora(21, 3), FINE, outcome="fermata")
    corre.vivo(ora(21, 3), phase="ferma", object_name=None, mount_phase="parcheggiata")
    corre.vivo(ora(21, 8))
    assert notte.giro(ora(21, 8)) == ["FRA400: sequenza fermata prima della fine"]
    assert len({m.tag for _, m in notte.arrivate}) == 1


def test_the_roof_in_error(notte, corre):
    corre.vivo(ora(21, 1), roof="errore")
    assert notte.giro(ora(21, 1)) == ["FRA400: tetto in errore"]
    corre.vivo(ora(21, 2))
    assert notte.giro(ora(21, 2)) == []


def test_the_roof_shut_while_it_shoots(notte, corre):
    corre.vivo(ora(21, 1), roof="chiuso")
    corre.vivo(ora(21, 1, 59))
    assert notte.giro(ora(21, 1, 59)) == []
    corre.vivo(ora(21, 2))
    assert notte.giro(ora(21, 2)) == ["FRA400: tetto chiuso durante la ripresa"]


@pytest.mark.parametrize(
    "come", [{"object_name": None}, {"phase": "attesa"}, {"safe": False}, {"phase": "ferma"}]
)
def test_the_roof_shut_at_the_nights_end_or_for_a_reason_is_normal(notte, corre, come):
    corre.vivo(ora(21, 1), roof="chiuso", **come)
    corre.vivo(ora(21, 3))
    assert "FRA400: tetto chiuso durante la ripresa" not in notte.giro(ora(21, 3))


@pytest.mark.parametrize(
    "come, avviso",
    [({"roof": "errore", "safe": True}, "tetto in errore"),
     ({"roof": "aperto", "safe": False}, "tetto aperto con condizioni non sicure")],
)  # fmt: skip
def test_a_roof_wrong_since_the_afternoon_is_told_when_the_sequence_starts(
    notte, fra, come, avviso
):
    fra.vivo(ora(15), phase="ferma", **come)
    fra.evento(ora(20), AVVIO)
    fra.vivo(ora(20), phase="attesa")
    assert f"FRA400: {avviso}" in notte.giro(ora(20))


def test_the_roof_not_opened_yet_at_the_start_is_normal(notte, fra):
    fra.vivo(ora(18), roof="chiuso", safe=True, phase="ferma")
    fra.evento(ora(20), AVVIO)
    fra.vivo(ora(20), phase="in_corso", object_name="M 31")
    fra.vivo(ora(20, 5))
    assert notte.giro(ora(20, 5)) == ["FRA400: sequenza avviata"]


def test_the_roof_open_when_it_should_be_closing(notte, corre):
    corre.evento(ora(21, 1), "non_sicuro")
    corre.vivo(ora(21, 1), safe=False)
    notte.giro(ora(21, 1))
    corre.vivo(ora(21, 3, 59))
    assert notte.giro(ora(21, 3, 59)) == []
    corre.vivo(ora(21, 4))
    assert notte.giro(ora(21, 4)) == ["FRA400: tetto aperto con condizioni non sicure"]


def test_a_sequence_that_does_not_start(notte, fra):
    fra.piano(ora(20), ora(28))
    fra.vivo(ora(20, 9, 50), phase="ferma", safe=True)
    assert notte.giro(ora(20, 9, 59)) == []
    assert notte.giri(ora(20, 10), ora(20, 12)) == ["FRA400: la sequenza non è partita"]
    assert notte.ultima.body == "Nel piano cominciava alle 21:00."  # ora di Roma


def test_a_plan_asked_after_its_hour_counts_from_the_ask(notte, fra):
    fra.piano(ora(20), ora(28), chiesto=ora(22))
    assert notte.giro(ora(22, 9)) == []
    assert notte.giro(ora(22, 10)) == ["FRA400: la sequenza non è partita"]


def test_a_trial_of_the_times_explains_why_it_has_not_started(notte, fra):
    """La prova dei tempi sta usando il setup: il piano parte dopo."""
    fra.piano(ora(20), ora(28))
    fra.vivo(ora(20, 5), phase=Phase.TRIAL, safe=True)
    fra.vivo(ora(20, 30))
    assert notte.giri(ora(20, 29, 40), ora(20, 30)) == []
    fra.vivo(ora(20, 31), phase="ferma")
    assert notte.giro(ora(20, 31)) == ["FRA400: la sequenza non è partita"]


def test_a_trial_after_the_night_is_not_a_night_left_open(notte, corre):
    corre.evento(ora(21, 10), FINE, outcome="completata")
    corre.vivo(ora(21, 10), phase=Phase.TRIAL, object_name=None, guide_phase=None,
               mount_phase="insegue", roof="aperto")  # fmt: skip
    corre.vivo(ora(21, 40))
    assert not any("in ordine" in t for t in notte.giri(ora(21, 39), ora(21, 40)))


@pytest.mark.parametrize("come", ["avviata", "in attesa", "non sicuro", "chiuso"])
def test_a_sequence_that_has_a_reason_not_to_start(notte, fra, come):
    fra.piano(ora(20), ora(28))
    if come == "avviata":
        fra.evento(ora(19, 50), AVVIO)
    elif come == "in attesa":
        fra.vivo(ora(20, 20), phase="attesa")
    elif come == "non sicuro":
        fra.vivo(ora(20, 20), phase="ferma", safe=False)
    else:
        fra.evento(ora(19), "nina_chiuso")
    assert "FRA400: la sequenza non è partita" not in notte.giro(ora(20, 20))


def test_offline_in_the_middle_of_a_sequence(notte, corre):
    assert notte.giri(ora(21), ora(21, 4, 59)) == []
    assert notte.giri(ora(21, 5), ora(21, 10)) == ["FRA400: fuori linea"]
    assert notte.ultima.body == "Nessuna notizia da 5 minuti, a sequenza avviata."
    corre.vivo(ora(22), dopo_silenzio=True)
    assert notte.giro(ora(22)) == []
    assert notte.giro(ora(22, 5)) == ["FRA400: fuori linea"]  # un altro episodio


def test_a_silence_of_astrolog_itself_is_not_nina_offline(notte, corre):
    """AstroLog spento o addormentato: al risveglio nessuno ha ancora potuto parlare."""
    assert notte.giro(ora(23), da=ora(22, 58)) == []
    assert notte.giro(ora(23, 3), da=ora(22, 58)) == ["FRA400: fuori linea"]


def test_astrolog_just_awake_waits_for_the_plugins_queue(notte, fra):
    """La sequenza e' partita mentre il PC di AstroLog dormiva: lo dice la coda, fra poco."""
    fra.piano(ora(20), ora(28))
    assert notte.giro(ora(21, 1, 59), da=ora(21)) == []
    fra.evento(ora(20), AVVIO, arriva=ora(21, 2))
    assert notte.giro(ora(21, 2), da=ora(21)) == ["FRA400: sequenza avviata"]


def test_a_hole_in_the_network_does_not_tell_the_same_trouble_again(notte, corre):
    corre.vivo(ora(21, 11))
    assert notte.giro(ora(21, 11)) == ["FRA400: nessun frame in arrivo"]
    corre.vivo(ora(21, 14), dopo_silenzio=True)
    corre.vivo(ora(21, 40))
    assert notte.giro(ora(21, 40)) == []
    corre.vivo(ora(22), phase="ferma", object_name=None)
    corre.vivo(ora(22, 5))
    assert notte.giro(ora(22, 5)) == ["FRA400: sequenza fermata prima della fine"]
    corre.vivo(ora(22, 8), dopo_silenzio=True)
    corre.vivo(ora(22, 20))
    assert notte.giro(ora(22, 20)) == []


def test_a_silence_without_a_sequence_is_nobody_s_business(notte, fra):
    fra.vivo(ora(20), phase="ferma")
    assert notte.giro(ora(20, 30)) == []


def test_two_setups_silent_together_are_the_network(notte, corre):
    altro = Setup(notte, "Newton")
    altro.evento(ora(20), AVVIO)
    altro.vivo(ora(21, 0, 30), **CORSO)
    notte.giro(ora(21, 0, 30))
    assert notte.giro(ora(21, 5, 20)) == []  # il primo e' muto da 5 minuti, l'altro non ancora
    assert notte.giri(ora(21, 5, 30), ora(21, 8)) == ["N.I.N.A. fuori linea"]
    assert notte.ultima == push.Message(
        "N.I.N.A. fuori linea", "Nessun setup risponde da 5 minuti: guarda la rete.",
        "/torre-di-controllo", "nina-network", 6900, urgent=True,
    )  # fmt: skip
    corre.vivo(ora(21, 9), dopo_silenzio=True)
    assert notte.giro(ora(21, 9)) == []  # l'altro e' gia' stato detto con la rete


def test_two_setups_and_one_answers_is_not_the_network(notte, corre):
    altro = Setup(notte, "Newton")
    altro.evento(ora(20), AVVIO)
    altro.vivo(ora(21, 5), **CORSO)
    assert notte.giro(ora(21, 5)) == ["Newton: sequenza avviata", "FRA400: fuori linea"]


def test_nina_answers_and_no_frame_comes(notte, corre):
    corre.vivo(ora(21, 10))
    assert notte.giro(ora(21, 10)) == []  # l'ultimo e' arrivato alle 20:55
    corre.vivo(ora(21, 10, 1))
    assert notte.giro(ora(21, 10, 1)) == ["FRA400: nessun frame in arrivo"]
    assert notte.ultima.body == "N.I.N.A. risponde, ma non arriva un frame da 15 minuti."
    corre.vivo(ora(21, 20))
    assert notte.giro(ora(21, 20)) == []


def test_what_is_no_news_of_frames_does_not_quiet_it_and_it_is_told_again_after_one(notte, corre):
    corre.evento(ora(21, 5), "istruzione_fallita", level="errore", instruction="Center")
    notte.giro(ora(21, 5))
    corre.vivo(ora(21, 10, 59))
    assert notte.giro(ora(21, 10, 59)) == ["FRA400: nessun frame in arrivo"]
    assert "da 15 minuti" in notte.ultima.body  # 15 minuti e 59 secondi
    corre.posa(ora(21, 20))
    corre.vivo(ora(21, 41))
    assert notte.giro(ora(21, 41)) == ["FRA400: nessun frame in arrivo"]


def test_only_the_last_frame_says_how_long_the_next_may_take(notte, corre):
    corre.posa(ora(20, 56), 900)
    corre.posa(ora(21, 12), 60)
    corre.vivo(ora(21, 28, 1))
    assert notte.giro(ora(21, 28, 1)) == ["FRA400: nessun frame in arrivo"]


def test_the_guide_lost_explains_the_missing_frame(notte, corre):
    corre.vivo(ora(21, 1), guide_phase="stella_persa")
    corre.vivo(ora(21, 40))
    assert notte.giro(ora(21, 40)) == ["FRA400: guida persa"]


@pytest.mark.parametrize("dove, limite", [("stato", 40), ("frame", 51)])
def test_a_long_exposure_is_not_a_silence(notte, corre, dove, limite):
    """Tre pose da 15 minuti, dall'arrivo dell'ultimo frame."""
    if dove == "stato":
        corre.vivo(ora(21, 1), exposure_s=900.0)
    else:
        corre.posa(ora(20, 51), 900)
    corre.vivo(ora(21, limite))
    assert notte.giro(ora(21, limite)) == []
    corre.vivo(ora(21, limite, 1))
    assert notte.giro(ora(21, limite, 1)) == ["FRA400: nessun frame in arrivo"]


@pytest.mark.parametrize(
    "prima, poi",
    [({"phase": "attesa"}, {"phase": "in_corso"}), ({"roof": "chiuso"}, {"roof": "aperto"}),
     ({"safe": False}, {"safe": True})],
)  # fmt: skip
def test_a_reason_just_over_is_not_a_silence(notte, corre, prima, poi):
    corre.vivo(ora(21, 1), **prima)
    corre.vivo(ora(23), **poi)
    corre.vivo(ora(23, 15))
    assert "FRA400: nessun frame in arrivo" not in notte.giro(ora(23, 15))
    corre.vivo(ora(23, 15, 1))
    assert "FRA400: nessun frame in arrivo" in notte.giro(ora(23, 15, 1))


def test_the_disk_that_does_not_hold_the_night_is_told_once(notte, fra):
    fra.piano(ora(20), ora(28), nomi=("M 31", "M 33"), frames=100)
    fra.evento(ora(20), AVVIO)
    fra.posa(ora(20, 1), width_px=10000, height_px=10000, block="oggetto", filter_name="L")
    fra.vivo(ora(20, 10), **CORSO, disk_free_gb=30.04)
    notte.giro(ora(20, 10))
    assert notte.ultima.title.endswith(": disco quasi pieno")
    assert notte.ultima.body == "Restano 30,0 GB: non bastano per i frame ancora in piano."
    fra.vivo(ora(20, 12), disk_free_gb=20.0)
    assert notte.giro(ora(20, 12)) == []


@pytest.mark.parametrize(
    "come, testo",
    [
        ({"mount_phase": "insegue", "roof": "aperto"}, "Montatura non parcheggiata. Tetto aperto."),
        ({"mount_phase": "ferma", "roof": None}, "Montatura non parcheggiata."),
        ({"mount_phase": None, "roof": "aperto"}, "Tetto aperto."),
        ({"mount_phase": "parcheggiata", "roof": "chiuso"}, None),
        ({"mount_phase": None, "roof": None}, None),
    ],
)
@pytest.mark.parametrize("esito", ["completata", "fermata"])
def test_a_night_that_does_not_end_in_order(notte, corre, come, testo, esito):
    corre.evento(ora(21, 10), FINE, outcome=esito)
    corre.vivo(ora(21, 10), phase="ferma", object_name=None, guide_phase="ferma", **come)
    corre.vivo(ora(21, 24, 59))
    notte.giro(ora(21, 24, 59))
    assert "in ordine" not in notte.ultima.title
    corre.vivo(ora(21, 25))
    titoli = notte.giro(ora(21, 25))
    assert titoli == ([] if testo is None else ["FRA400: fine notte non in ordine"])
    if testo:
        assert notte.ultima.body == testo


def test_a_stop_in_the_evening_does_not_use_up_the_word_of_the_true_end(notte, corre):
    corre.evento(ora(21, 10), FINE, outcome="fermata")
    corre.vivo(ora(21, 10), phase="ferma", object_name=None)
    corre.vivo(ora(21, 25))
    assert "FRA400: fine notte non in ordine" in notte.giro(ora(21, 25))
    corre.evento(ora(21, 30), AVVIO)
    corre.vivo(ora(21, 30), phase="in_corso", object_name="M 31")
    corre.evento(ora(22), FINE, outcome="completata")
    corre.vivo(ora(22), phase="ferma", object_name=None)
    corre.vivo(ora(22, 15))
    assert "FRA400: fine notte non in ordine" in notte.giro(ora(22, 15))


def test_nina_closed_and_opened_again_within_five_minutes_never_stopped(notte, corre):
    corre.evento(ora(21, 1), "nina_chiuso")
    corre.evento(ora(21, 4), AVVIO)
    corre.vivo(ora(21, 4))
    assert notte.giri(ora(21, 1), ora(21, 4)) == []


def test_every_end_of_a_night_with_more_sequences_is_told(notte, corre):
    """Finita, ripartita, finita di nuovo; poi fermata due volte: ognuna e' un episodio."""
    corre.posa(
        ora(20, 56), exposure_s=None
    )  # una posa che N.I.N.A. non ha detto non pesa sulle ore
    for ore, esito in ((21, "completata"), (22, "completata"), (23, "fermata"), (24, "fermata")):
        corre.evento(ora(ore, 10), AVVIO)
        corre.evento(ora(ore, 40), FINE, outcome=esito)
        fine = "completata" if esito == "completata" else "fermata prima della fine"
        detti = notte.giro(ora(ore, 45))
        assert detti == ["FRA400: sequenza avviata", f"FRA400: sequenza {fine}"]
        assert notte.ultima.body == "2 frame, 0,1 h."


@pytest.mark.parametrize("dopo_s, avvisi", [(299, 0), (300, 1)])
def test_a_restart_five_minutes_after_is_another_sequence(notte, corre, dopo_s, avvisi):
    corre.evento(ora(21, 10), FINE, outcome="fermata")
    corre.evento(ora(21, 10, dopo_s), AVVIO)
    fermate = [x for x in notte.giro(ora(21, 20)) if "fermata" in x]
    assert len(fermate) == avvisi


def test_a_frame_begun_as_the_sequence_stops_is_not_a_restart(notte, corre):
    corre.posa(ora(21, 10))
    corre.evento(ora(21, 10), FINE, outcome="fermata")
    assert "FRA400: sequenza fermata prima della fine" in notte.giro(ora(21, 15))


def test_nina_closed_twice_in_a_night_is_two_stops(notte, corre):
    corre.evento(ora(21), "nina_chiuso")
    notte.giro(ora(21, 5))
    corre.evento(ora(22), AVVIO)
    corre.evento(ora(23), "nina_chiuso")
    assert notte.giro(ora(23, 5)) == [
        "FRA400: sequenza avviata", "FRA400: sequenza fermata prima della fine",
    ]  # fmt: skip


def test_a_trouble_of_the_second_sequence_is_told(notte, corre):
    corre.evento(ora(21), FINE, outcome="completata")
    corre.evento(ora(21), "istruzione_fallita", level="errore", instruction="Park")
    corre.evento(ora(22), AVVIO)
    corre.evento(ora(22, 1), "istruzione_fallita", level="errore", instruction="Center")
    corre.evento(ora(22, 2), None, level="errore")
    # ripartita la sequenza, anche Park torna a contare: non era chi metteva via
    assert notte.giro(ora(22, 2))[-2:] == [
        "FRA400: istruzione fallita: Center", "FRA400: errore",
    ]  # fmt: skip
    assert notte.ultima.body == ""


def test_a_trouble_at_the_very_end_still_counts(notte, corre):
    corre.evento(ora(21), "istruzione_fallita", level="errore", instruction="Park")
    corre.evento(ora(21), FINE, outcome="completata")
    assert "FRA400: istruzione fallita: Park" in notte.giro(ora(21))


def test_the_roof_goes_wrong_twice(notte, corre):
    avvisi = []
    for minuto, tetto in ((1, "errore"), (3, "aperto"), (5, "errore"), (7, "aperto"),
                          (9, "chiuso"), (12, "aperto"), (14, "chiuso")):  # fmt: skip
        corre.vivo(ora(21, minuto), roof=tetto)
        corre.vivo(ora(21, minuto + 1))
        avvisi += [x for x in notte.giro(ora(21, minuto + 1)) if "tetto" in x]
    assert avvisi == [
        "FRA400: tetto in errore", "FRA400: tetto in errore",
        "FRA400: tetto chiuso durante la ripresa", "FRA400: tetto chiuso durante la ripresa",
    ]  # fmt: skip
    assert notte.ultima.tag == f"nina-{corre.id}-state"


def test_the_roof_shut_before_the_second_sequence_is_normal(notte, corre):
    """I frame della prima non dicono che nella seconda riprendeva."""
    corre.evento(ora(21, 1), FINE, outcome="completata")
    corre.vivo(ora(21, 1), phase="ferma", object_name=None)
    corre.evento(ora(22), AVVIO)
    corre.vivo(ora(22), roof="chiuso", phase="in_corso", object_name="M 31")
    corre.vivo(ora(22, 5))
    assert not [x for x in notte.giro(ora(22, 5)) if "tetto chiuso" in x]


@pytest.mark.parametrize(
    "inizio, detto", [((20, 0, 0), True), ((21, 0, 59), True), ((21, 1, 0), False)]
)
def test_the_roof_shut_counts_the_frames_begun_before_it(notte, fra, inizio, detto):
    fra.evento(ora(20), AVVIO)
    fra.vivo(ora(20), **CORSO)
    fra.posa(ora(*inizio), 10)
    fra.vivo(ora(21, 1), roof="chiuso")
    fra.vivo(ora(21, 3))
    assert ("FRA400: tetto chiuso durante la ripresa" in notte.giro(ora(21, 3))) is detto


def test_the_roof_shut_is_told_also_when_the_start_was_never_said(notte, fra):
    fra.vivo(ora(20), **CORSO)
    fra.posa(ora(20, 50))
    fra.vivo(ora(21, 1), roof="chiuso")
    fra.vivo(ora(21, 3))
    assert notte.giro(ora(21, 3)) == ["FRA400: tetto chiuso durante la ripresa"]


def test_the_roof_open_twice_in_a_night_when_it_should_be_shut(notte, corre):
    avvisi = []
    for ore in (21, 22):
        corre.vivo(ora(ore, 1), safe=False)
        corre.vivo(ora(ore, 5))
        avvisi += [x for x in notte.giro(ora(ore, 5)) if "tetto" in x]
        corre.vivo(ora(ore, 30), safe=True)
    assert avvisi == ["FRA400: tetto aperto con condizioni non sicure"] * 2


def test_a_roof_in_error_without_a_sequence_is_not_told(notte, fra):
    fra.vivo(ora(20), phase="ferma", roof="errore")
    assert notte.giro(ora(20)) == []


def test_not_safe_from_the_status_after_an_event_said_safe(notte, corre):
    """Due volte: gli eventi dicono la prima, lo stato la seconda; e a meno di 5 minuti tace."""
    corre.evento(ora(21, 1), "non_sicuro")
    notte.giro(ora(21, 1))
    corre.evento(ora(21, 2), "sicuro")
    corre.vivo(ora(21, 3), safe=False)
    corre.vivo(ora(21, 4))
    assert notte.giro(ora(21, 4)) == []
    corre.vivo(ora(21, 5), safe=True)
    corre.vivo(ora(21, 11))
    assert notte.giro(ora(21, 11)) == ["FRA400: condizioni di nuovo sicure"]
    corre.vivo(ora(21, 12), safe=False)
    corre.vivo(ora(21, 13))
    assert notte.giro(ora(21, 13)) == ["FRA400: condizioni non sicure"]


def test_what_the_plugin_kept_on_its_disk_is_not_news(notte, fra):
    """Il PC di ripresa senza rete tutta la notte: la mattina manda la coda, e non suona niente."""
    fra.evento(ora(20), AVVIO, arriva=ora(30))
    fra.evento(ora(21), "dispositivo_scollegato", arriva=ora(30), level="errore", device="camera")
    fra.evento(ora(21, 30), FINE, arriva=ora(30), outcome="completata")
    assert notte.giro(ora(30)) == []
    righe = notte.conn.execute("SELECT kind, told FROM notices_said ORDER BY kind").fetchall()
    assert [tuple(r) for r in righe] == [("complete", 0), ("error", 0), ("started", 0)]


def test_switched_off_it_writes_down_and_stays_quiet(notte, fra):
    with transaction(notte.conn):
        config.write(notte.conn, "notify_nina", 0)
    fra.evento(ora(20), AVVIO)
    assert notte.giro(ora(20)) == []
    with transaction(notte.conn):
        config.write(notte.conn, "notify_nina", 1)
    assert notte.giro(ora(20, 1)) == []  # riaccesi, non si racconta il passato
    fra.evento(ora(21), FINE, outcome="completata")
    assert notte.giro(ora(21)) == ["FRA400: sequenza completata"]


def test_the_words_are_the_app_s_language(notte, fra):
    with transaction(notte.conn):
        config.write(notte.conn, "language", "en")
    fra.evento(ora(20), AVVIO)
    fra.evento(ora(20, 1), "dispositivo_scollegato", level="errore", device="montatura")
    fra.posa(ora(20, 1))
    fra.posa(ora(20, 7))
    fra.evento(ora(21), FINE, outcome="completata")
    assert notte.giro(ora(21)) == [
        "FRA400: sequence started", "FRA400: disconnected: mount", "FRA400: sequence completed",
    ]  # fmt: skip
    assert notte.ultima.body == "2 frames, 0.2 h, 1 error."


def test_every_alert_has_its_words_in_every_language():
    detto = {"objects": ["M 31"], "frames": 0, "exposure_s": 0, "errors": 2, "how": "closed",
             "device": None, "instruction": None, "reason": None, "code": None, "time": "21:00",
             "minutes": 5, "free_gb": 1.0, "mount": True, "roof": True}  # fmt: skip
    for lingua in config.LANGUAGES:
        for kind in nina_alerts.Kind:
            titolo, testo = words.nina(lingua, kind, detto)
            assert titolo, kind
            assert "{" not in titolo + testo
        assert set(words._PIECES[lingua]) == set(words._PIECES["it"])
        assert set(words._NINA[lingua]) == set(nina_alerts.Kind)
    assert words.nina("it", "complete", detto)[1] == "Nessun frame, 2 errori."
    uno = {**detto, "frames": 1, "exposure_s": 3600, "errors": 0}
    assert words.nina("en", "complete", uno)[1] == "1 frame, 1.0 h."


def test_tonight_is_the_home_s(notte, fra):
    """In Nuova Zelanda la sera del 12 e' mattina a Greenwich, e a mezzogiorno UTC e' notte."""
    notte.conn.execute("UPDATE sites SET timezone = 'Pacific/Auckland'")
    fra.evento(ora(9), AVVIO)
    assert notte.giro(ora(9)) == ["FRA400: sequenza avviata"]
    notte.conn.execute("DELETE FROM sites")
    fra.evento(ora(20), FINE, outcome="completata")
    assert notte.giro(ora(20)) == ["FRA400: sequenza completata"]  # senza casa, in UTC


def test_a_night_of_another_evening_says_nothing(notte, corre):
    corre.evento(ora(21, 10), FINE, outcome="completata")
    assert notte.giro(ora(21, 10) + dt.timedelta(days=1)) == []


def test_a_whole_night_tells_each_episode_once(notte, fra):
    """Dal tramonto all'alba: nuvole che vanno e vengono, un focheggiatore che si scollega e si
    ripete, la guida persa due volte vicine, la fine. Un giro ogni 40 secondi."""
    fra.piano(ora(18), ora(23), nomi=("M 31", "M 33"), frames=50)
    fra.vivo(ora(17, 40), phase="ferma", mount_phase="parcheggiata", roof="chiuso", safe=True)
    attesi = {
        ora(18): lambda t: (fra.evento(t, AVVIO), fra.stato.update(CORSO)),
        ora(19): lambda t: fra.evento(t, "dispositivo_scollegato", level="errore",
                                      device="focheggiatore"),
        ora(20): lambda t: (fra.evento(t, "non_sicuro"), fra.stato.update(safe=False)),
        ora(20, 2): lambda t: fra.stato.update(roof="chiuso"),
        ora(21): lambda t: (fra.evento(t, "sicuro"), fra.stato.update(safe=True, roof="aperto")),
        ora(22): lambda t: fra.stato.update(guide_phase="stella_persa"),
        ora(22, 4): lambda t: fra.stato.update(guide_phase="guida"),
        ora(22, 6): lambda t: fra.stato.update(guide_phase="stella_persa"),
        ora(22, 8): lambda t: fra.stato.update(guide_phase="guida"),
        ora(22, 50): lambda t: fra.stato.update(object_name=None, guide_phase="ferma",
                                                mount_phase="parcheggiata", roof="chiuso"),
        ora(23): lambda t: (fra.evento(t, FINE, outcome="completata"),
                            fra.stato.update(phase="ferma")),
    }  # fmt: skip
    t, visti = ora(17, 40), []
    while t <= ora(23, 30):
        for quando in [q for q in attesi if q <= t]:
            attesi.pop(quando)(t)
        fra.vivo(t)
        riprende = fra.stato["phase"] == "in_corso" and fra.stato["object_name"]
        if riprende and fra.stato["safe"] and t.minute % 6 == 0 and t.second == 0:
            fra.posa(t - dt.timedelta(minutes=5))
            if ora(19) < t < ora(20):  # il plugin ripete il guasto dopo ogni frame riuscito
                fra.evento(t, "dispositivo_scollegato", level="errore", device="focheggiatore")
        visti += [(iso_z(t)[11:16], titolo) for titolo in notte.giro(t)]
        t += dt.timedelta(seconds=40)
    assert visti == [
        ("18:00", "FRA400: sequenza avviata"),
        ("19:00", "FRA400: scollegato: focheggiatore"),
        ("20:00", "FRA400: condizioni non sicure"),
        ("21:05", "FRA400: condizioni di nuovo sicure"),
        ("22:01", "FRA400: guida persa"),
        ("23:00", "FRA400: sequenza completata"),
    ]
