"""Il giro dello stadio `group` visto da fuori: l'avanzamento frame per frame, il frame che si
rompe, quello che nel frattempo non e' piu' pronto, la Luna delle notti scritte."""

import logging

import pytest

from astrolog.spine import group
from astrolog.spine.stages import invalidate, set_status
from group_bench import ROMA, corri, luogo, posa, prepara, stato


@pytest.fixture
def archivio(conn):
    return prepara(conn)


def test_every_frame_says_where_the_round_is_and_the_receipt_counts_them(archivio):
    luogo(archivio, ROMA)
    posa(archivio, quando="2024-05-17T22:00:00Z", hash_="a")
    posa(archivio, quando="2024-05-17T23:00:00Z", hash_="b")
    events = list(group.group_frames(archivio))
    assert [(e["current"], e["total"]) for e in events[:-1]] == [(1, 2), (2, 2)]
    assert events[-1]["total"] == 2


def test_a_frame_that_breaks_is_failed_with_its_reason_and_the_next_goes_on(archivio, monkeypatch):
    luogo(archivio, ROMA)
    rotto = posa(archivio, quando="2024-05-17T22:00:00Z", hash_="a")
    sano = posa(archivio, quando="2024-05-17T23:00:00Z", hash_="b")
    vero = group._one_frame

    def one(conn, frame_id, known, counts):
        if frame_id == rotto:
            raise RuntimeError("disco che sparisce")
        return vero(conn, frame_id, known, counts)

    monkeypatch.setattr(group, "_one_frame", one)
    ricevuta = corri(archivio)
    assert stato(archivio, rotto) == ("failed", "internal_error")
    assert stato(archivio, sano) == ("done", None)
    assert ricevuta["errors"] == 1
    assert ricevuta["errors_detail"] == [
        {"frame_id": rotto, "reason": "RuntimeError: disco che sparisce"}
    ]


def test_a_frame_no_longer_ready_when_its_turn_comes_is_left_alone(archivio, monkeypatch):
    luogo(archivio, ROMA)
    primo = posa(archivio, quando="2024-05-17T22:00:00Z", hash_="a")
    secondo = posa(archivio, quando="2024-05-17T23:00:00Z", hash_="b")
    lavorati = []

    def one(conn, frame_id, known, counts):
        lavorati.append(frame_id)
        set_status(conn, secondo, "identify", "pending")  # torna indietro mentre il giro corre

    monkeypatch.setattr(group, "_one_frame", one)
    corri(archivio)
    assert lavorati == [primo]


def test_a_frame_that_now_waits_leaves_its_old_night(archivio):
    luogo(archivio, ROMA)
    f = posa(archivio, quando="2024-05-17T22:00:00Z")
    corri(archivio)
    archivio.execute("UPDATE frames SET object_id = NULL WHERE id = ?", (f,))
    invalidate(archivio, [f], "group")
    corri(archivio)
    riga = archivio.execute("SELECT night_id, session_id FROM frames WHERE id = ?", (f,))
    assert tuple(riga.fetchone()) == (None, None)


def test_the_nights_just_made_get_their_moon(archivio):
    luogo(archivio, ROMA)
    posa(archivio, quando="2024-05-17T22:00:00Z")
    corri(archivio)
    assert archivio.execute("SELECT COUNT(*) FROM night_moons").fetchone()[0] == 1


def test_a_moon_that_falls_is_logged_and_the_nights_stay(archivio, monkeypatch, caplog):
    def falls(conn):
        raise RuntimeError("effemeridi assenti")

    monkeypatch.setattr(group.night_moons, "refresh", falls)
    luogo(archivio, ROMA)
    posa(archivio, quando="2024-05-17T22:00:00Z")
    with caplog.at_level(logging.INFO):
        ricevuta = corri(archivio)
    assert ricevuta["status"] == "ok"
    assert "notti: la Luna delle notti non scritta" in caplog.messages
    assert "group: inizio" in caplog.messages
    assert archivio.execute("SELECT COUNT(*) FROM nights").fetchone()[0] == 1
