"""Il sito dalla notte (ADR 0026, passo 41.2): un frame senza coordinate prende il sito degli altri
frame della stessa notte, se ne dicono uno solo; altrimenti la casa, come prima."""

import pytest

from astrolog.levels import MoonRule
from astrolog.spine import group, nights
from group_bench import (
    ARIZONA,
    ROMA,
    corri,
    luogo,
    notte_di,
    posa,
    prepara,
    sessione_di,
    stato,
)

# Le 22 in Arizona, le 7 del mattino dopo a Roma: per tutti e due la notte del 17.
SERA_ARIZONA = "2024-05-18T05:00:00Z"
UN_ORA_DOPO = "2024-05-18T06:00:00Z"
# Un secondo sito vero, a 12 km da casa: per Roma e' la stessa notte del 17.
VICINO = ("Vicino", 45.6, 11.667, "Europe/Rome")


@pytest.fixture
def archivio(conn):
    return prepara(conn)


def _sito(conn, frame_id):
    return conn.execute(
        "SELECT s.name FROM sites s JOIN nights n ON n.site_id = s.id"
        " JOIN frames f ON f.night_id = n.id WHERE f.id = ?",
        (frame_id,),
    ).fetchone()[0]


def test_a_frame_without_coordinates_joins_the_site_of_its_night(archivio):
    luogo(archivio, ROMA)
    luogo(archivio, ARIZONA, casa=False)
    con = posa(archivio, quando=SERA_ARIZONA, coord=ARIZONA[1:3])
    senza = posa(archivio, quando=UN_ORA_DOPO, oggetto=2)
    corri(archivio)
    assert _sito(archivio, senza) == "Deserto"
    assert notte_di(archivio, senza)["id"] == notte_di(archivio, con)["id"]
    assert archivio.execute("SELECT COUNT(*) FROM nights").fetchone()[0] == 1


def test_the_order_the_frames_arrive_in_does_not_matter(archivio):
    luogo(archivio, ROMA)
    luogo(archivio, ARIZONA, casa=False)
    senza = posa(archivio, quando=UN_ORA_DOPO, oggetto=2)
    posa(archivio, quando=SERA_ARIZONA, coord=ARIZONA[1:3])
    corri(archivio)
    assert _sito(archivio, senza) == "Deserto"
    assert archivio.execute("SELECT COUNT(*) FROM nights").fetchone()[0] == 1


def test_frames_with_coordinates_arriving_later_take_it_from_home(archivio):
    luogo(archivio, ROMA)
    luogo(archivio, ARIZONA, casa=False)
    senza = posa(archivio, quando=UN_ORA_DOPO, oggetto=2)
    corri(archivio)
    assert _sito(archivio, senza) == "Casa"
    posa(archivio, quando=SERA_ARIZONA, coord=ARIZONA[1:3])
    corri(archivio)
    assert _sito(archivio, senza) == "Deserto"
    assert archivio.execute("SELECT COUNT(*) FROM nights").fetchone()[0] == 1


def test_the_receipt_counts_the_session_of_a_frame_lent_later(archivio):
    luogo(archivio, ROMA)
    luogo(archivio, ARIZONA, casa=False)
    posa(archivio, quando=UN_ORA_DOPO, oggetto=2)
    corri(archivio)
    posa(archivio, quando=SERA_ARIZONA, coord=ARIZONA[1:3])
    ricevuta = corri(archivio)
    # la sessione del frame con le coordinate, e quella del frame ripassato nella sua notte
    assert (ricevuta["nights"], ricevuta["sessions"], ricevuta["errors"]) == (1, 2, 0)


def test_a_lent_frame_that_breaks_is_failed_and_told_in_the_receipt(archivio, monkeypatch):
    luogo(archivio, ROMA)
    luogo(archivio, ARIZONA, casa=False)
    senza = posa(archivio, quando=UN_ORA_DOPO, oggetto=2)
    corri(archivio)
    con = posa(archivio, quando=SERA_ARIZONA, coord=ARIZONA[1:3])
    lavora = group._one_frame

    def rotto(conn, frame_id, known, counts):
        if frame_id == senza:
            raise RuntimeError("rotto")
        lavora(conn, frame_id, known, counts)

    monkeypatch.setattr(group, "_one_frame", rotto)
    ricevuta = corri(archivio)
    assert stato(archivio, senza) == ("failed", "internal_error")
    assert stato(archivio, con) == ("done", None)
    assert ricevuta["errors"] == 1
    assert ricevuta["errors_detail"] == [{"frame_id": senza, "reason": "RuntimeError: rotto"}]


def test_two_sites_in_the_same_night_leave_it_at_home(archivio):
    luogo(archivio, ROMA)
    luogo(archivio, ARIZONA, casa=False)
    luogo(archivio, VICINO, casa=False)
    posa(archivio, quando=SERA_ARIZONA, coord=ARIZONA[1:3])
    posa(archivio, quando="2024-05-17T21:00:00Z", coord=VICINO[1:3])
    senza = posa(archivio, quando=UN_ORA_DOPO, oggetto=2)
    corri(archivio)
    assert _sito(archivio, senza) == "Casa"


def test_a_second_site_arriving_later_sends_it_back_home(archivio):
    luogo(archivio, ROMA)
    luogo(archivio, ARIZONA, casa=False)
    luogo(archivio, VICINO, casa=False)
    posa(archivio, quando=SERA_ARIZONA, coord=ARIZONA[1:3])
    senza = posa(archivio, quando=UN_ORA_DOPO, oggetto=2)
    corri(archivio)
    assert _sito(archivio, senza) == "Deserto"
    posa(archivio, quando="2024-05-17T21:00:00Z", coord=VICINO[1:3])
    corri(archivio)
    assert _sito(archivio, senza) == "Casa"


def test_without_a_home_a_second_site_leaves_it_waiting_outside_any_night(archivio):
    luogo(archivio, ARIZONA, casa=False)
    luogo(archivio, VICINO, casa=False)
    posa(archivio, quando=SERA_ARIZONA, coord=ARIZONA[1:3])
    senza = posa(archivio, quando=UN_ORA_DOPO, oggetto=2)
    corri(archivio)
    posa(archivio, quando="2024-05-17T21:00:00Z", coord=VICINO[1:3])
    ricevuta = corri(archivio)
    assert stato(archivio, senza) == ("skipped", "no_active_site")
    assert notte_di(archivio, senza) is None
    assert sessione_di(archivio, senza) is None
    # il giro ha lavorato un frame solo: il ripasso non gonfia la ricevuta
    assert (ricevuta["linked"], ricevuta["waiting"]) == (1, 0)


def test_the_night_still_says_its_site_comes_from_the_frames(archivio):
    luogo(archivio, ROMA)
    luogo(archivio, ARIZONA, casa=False)
    posa(archivio, quando=SERA_ARIZONA, coord=ARIZONA[1:3])
    senza = posa(archivio, quando=UN_ORA_DOPO, oggetto=2)
    corri(archivio)
    meteo = nights.Observed("observed", lambda _data, _fuso: None)
    [riga] = nights.page(
        archivio, ids=[notte_di(archivio, senza)["id"]], weather=meteo, rule=MoonRule()
    )
    assert riga["site_from"] == "frames"


def test_another_night_of_that_site_lends_nothing(archivio):
    luogo(archivio, ROMA)
    luogo(archivio, ARIZONA, casa=False)
    posa(archivio, quando=SERA_ARIZONA, coord=ARIZONA[1:3])
    senza = posa(archivio, quando="2024-05-20T21:00:00Z", oggetto=2)
    corri(archivio)
    assert _sito(archivio, senza) == "Casa"


def test_without_a_home_the_night_still_gives_its_site(archivio):
    luogo(archivio, ARIZONA, casa=False)
    senza = posa(archivio, quando=UN_ORA_DOPO, oggetto=2)
    posa(archivio, quando=SERA_ARIZONA, coord=ARIZONA[1:3])
    corri(archivio)
    assert stato(archivio, senza) == ("done", None)
    assert _sito(archivio, senza) == "Deserto"


def test_without_a_home_a_night_arriving_later_frees_the_waiting_frame(archivio):
    luogo(archivio, ARIZONA, casa=False)
    senza = posa(archivio, quando=UN_ORA_DOPO, oggetto=2)
    corri(archivio)
    assert stato(archivio, senza) == ("skipped", "no_active_site")
    posa(archivio, quando=SERA_ARIZONA, coord=ARIZONA[1:3])
    corri(archivio)
    assert _sito(archivio, senza) == "Deserto"
