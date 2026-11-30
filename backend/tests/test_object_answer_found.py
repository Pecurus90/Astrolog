"""La risposta sulla scheda di cio' che si e' trovato (`spine/object_answer.py`): l'ora che porta,
quali frame tornano col bersaglio e quali dimenticano il "non e' un oggetto", la correzione che
chiude un giro, i rifiuti."""

import pytest

from astrolog.db.connect import connect
from astrolog.spine import declarations as decl
from astrolog.spine import object_answer as risposta
from astrolog.spine import typeless_answer, unnamed
from astrolog.spine.object_answer import UnknownTargetError
from identify_bench import M31, corri, posa

ADESSO = "2001-02-03T04:05:06.000Z"


def _impronta(conn, frame_id):
    sql = "SELECT fingerprint FROM pipeline_frames WHERE id = ?"
    return conn.execute(sql, (frame_id,)).fetchone()[0]


def _parola(conn, frame_id):
    """La risposta scritta sul frame, e quando."""
    riga = conn.execute(
        "SELECT value, created_at FROM declarations WHERE entity_type = 'frame' AND entity_key = ?",
        (_impronta(conn, frame_id),),
    ).fetchone()
    return tuple(riga) if riga else None


def _ore(conn, entity_type, field):
    return {
        r[0]
        for r in conn.execute(
            "SELECT created_at FROM declarations WHERE entity_type = ? AND field = ?",
            (entity_type, field),
        )
    }


# --- l'ora --------------------------------------------------------------------------------------


def test_not_an_object_carries_the_hour_it_was_said(archivio):
    frame = posa(archivio, obj="M 31", cielo=M31)
    corri(archivio)
    risposta.declare_not_an_object(archivio, "m-31", now=ADESSO)
    assert _parola(archivio, frame) == ("none", ADESSO)


def test_an_answer_on_a_found_object_carries_its_hour(archivio):
    posa(archivio, obj="M 31", cielo=M31)
    corri(archivio)
    risposta.declare_found(archivio, "m-31", slug="m-45", now=ADESSO)
    assert _ore(archivio, "object", risposta.CORRECTION) == {ADESSO}


def test_an_answer_on_a_card_without_its_object_carries_its_hour(db_path):
    conn = connect(db_path)
    posa(conn, obj="M 31", cielo=M31)
    corri(conn)
    risposta.declare_not_an_object(conn, "M 31")
    corri(conn)
    risposta.declare_found(conn, "M 31", name="Andromeda", now=ADESSO)
    assert _ore(conn, "object", risposta.CORRECTION) == {ADESSO}
    assert _ore(conn, "object", risposta.WITHOUT_CATALOG) == {ADESSO}


def test_a_group_answer_carries_its_hour(archivio):
    frame = posa(archivio, solve="failed")
    corri(archivio)
    chiave = unnamed.key_of_frame(archivio, frame)
    unnamed.declare(archivio, chiave, name="La mia cometa", now=ADESSO)
    assert _parola(archivio, frame)[1] == ADESSO


def test_frames_stopped_waiting_for_a_type_carry_the_hour(archivio, monkeypatch):
    frame = posa(archivio, obj="M 31", cielo=M31)
    corri(archivio)
    monkeypatch.setattr(typeless_answer, "_WAITING_AND_ATTACHED", f"SELECT {frame}")
    assert typeless_answer.detach_waiting(archivio, now=ADESSO) == [frame]
    ore = archivio.execute(
        "SELECT DISTINCT updated_at FROM frame_stages WHERE frame_id = ? AND status = 'pending'",
        (frame,),
    ).fetchall()
    assert ADESSO in [r[0] for r in ore]


# --- quali frame tornano col bersaglio ------------------------------------------------------


def test_changing_ones_mind_gives_the_target_only_to_frames_without_name_or_sky(archivio):
    """Col nome nell'header, o col cielo che ha candidati, il frame si ritrova da solo: dimentica.
    Senza nome e col cono vuoto o senza cielo, solo la sua parola lo riporta: il bersaglio."""
    col_nome = posa(archivio, obj="M 31", hash_="a")  # nessun cielo: empty_cone NULL
    muto = posa(archivio, solve="failed", hash_="b")
    corri(archivio)
    chiave = unnamed.key_of_frame(archivio, muto)
    unnamed.declare(archivio, chiave, slug="m-31")
    unnamed.requeue(archivio, chiave)
    corri(archivio)
    archivio.execute("UPDATE frames SET empty_cone = 1 WHERE id = ?", (muto,))
    risposta.declare_not_an_object(archivio, "m-31")
    corri(archivio)

    risposta.declare_found(archivio, "m-31", slug="m-31")

    assert _parola(archivio, col_nome) is None
    assert _parola(archivio, muto)[0] == "catalog:m-31"


def test_a_frame_without_the_users_word_does_not_stop_the_others(archivio):
    primo = posa(archivio, obj="M 31", cielo=M31, hash_="a")
    secondo = posa(archivio, obj="M 31", hash_="b")
    corri(archivio)
    risposta.declare_not_an_object(archivio, "m-31")
    decl.forget(archivio, decl.EntityType.FRAME, _impronta(archivio, primo), decl.FRAME_OBJECT)
    corri(archivio)
    risposta.declare_found(archivio, "m-31", slug="m-31")
    assert _parola(archivio, secondo) is None


# --- la correzione che chiude un giro ---------------------------------------------------------


def test_a_second_thought_forgets_the_step_it_takes_back(db_path):
    conn = connect(db_path)
    risposta.correct_object(conn, "Primo", name="Secondo")
    risposta.correct_object(conn, "Secondo", name="Primo")
    chiavi = conn.execute(
        "SELECT entity_key, field FROM declarations WHERE entity_type = 'object'"
    ).fetchall()
    assert sorted(map(tuple, chiavi)) == [
        ("Secondo", risposta.CORRECTION),
        ("Secondo", risposta.WITHOUT_CATALOG),
    ]


# --- il catalogo e i rifiuti --------------------------------------------------------------------


def test_a_slug_is_found_as_a_slug(archivio):
    assert risposta.catalog_entry(archivio, "m-31").slug == "m-31"


def test_a_rule_points_at_the_entry_as_its_primary_name(archivio):
    nome, voce = risposta.catalog_target(archivio, "m-31")
    assert (nome, voce.slug, voce.is_primary) == ("M 31", "m-31", 1)


def test_a_card_that_is_not_there_says_which(archivio):
    with pytest.raises(LookupError, match="^oggetto nessuna$"):
        risposta.declare_found(archivio, "nessuna", slug="m-31")
    with pytest.raises(LookupError, match="^oggetto nessuna$"):
        risposta.declare_not_an_object(archivio, "nessuna")


def test_a_card_without_its_object_refuses_an_unknown_slug(db_path):
    conn = connect(db_path)
    posa(conn, obj="M 31", cielo=M31)
    corri(conn)
    risposta.declare_not_an_object(conn, "M 31")
    corri(conn)
    with pytest.raises(UnknownTargetError):
        risposta.declare_found(conn, "M 31", slug="xyz-999")
