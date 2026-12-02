"""Le schede degli oggetti trovati in Da confermare (`api/review_page.py`, `_found_cards`): la
scheda somma i frame rimasti all'oggetto e quelli messi fuori sotto la sua chiave, e quella di una
chiave tutta fuori resta in pagina col suo nome."""

from astrolog.api import review_page
from astrolog.api.review_page import NONE_ANSWER
from astrolog.db.connect import connect
from astrolog.spine import declarations as decl
from astrolog.spine import object_answer as risposta
from identify_bench import M31, corri, posa


def _schede(conn):
    return {c.key: c for c in review_page._found_cards(conn, review_page._candidates(conn))}


def _tempo(conn, frame_id, secondi):
    conn.execute("UPDATE frames SET exposure_s = ? WHERE id = ?", (secondi, frame_id))


def test_a_card_sums_the_frames_left_and_those_put_out(archivio):
    dentro = posa(archivio, obj="M 31", cielo=M31, hash_="a")
    fuori = posa(archivio, obj="M 31", cielo=M31, hash_="b")
    posa(archivio, obj="M 31", cielo=M31, hash_="c")  # senza tempo
    _tempo(archivio, dentro, 60.0)
    _tempo(archivio, fuori, 300.0)
    corri(archivio)
    risposta.declare_not_an_object(archivio, "m-31")
    impronta = archivio.execute(
        "SELECT fingerprint FROM pipeline_frames WHERE id = ?", (dentro,)
    ).fetchone()[0]
    decl.forget(archivio, decl.EntityType.FRAME, impronta, decl.FRAME_OBJECT)
    corri(archivio)
    scheda = _schede(archivio)["object:m-31"]
    assert (scheda.frames, scheda.integration_s, scheda.untimed) == (3, 360.0, 1)
    assert scheda.answer is None


def test_a_card_whose_frames_are_all_said_out_shows_the_answer(archivio):
    posa(archivio, obj="M 31", cielo=M31)
    corri(archivio)
    risposta.declare_not_an_object(archivio, "m-31")  # identify non e' ancora ripassato
    assert _schede(archivio)["object:m-31"].answer == NONE_ANSWER


def test_a_catalog_key_all_put_out_keeps_its_names(archivio):
    frame = posa(archivio, obj="M 31", cielo=M31)
    _tempo(archivio, frame, 120.0)
    corri(archivio)
    risposta.declare_not_an_object(archivio, "m-31")
    corri(archivio)
    scheda = _schede(archivio)["object:m-31"]
    assert (scheda.name, scheda.slug, scheda.common_name) == ("M 31", "m-31", "Andromeda Galaxy")
    assert (scheda.searched, scheda.answer, scheda.frames, scheda.integration_s) == (
        True,
        NONE_ANSWER,
        1,
        120.0,
    )


def test_a_free_name_all_put_out_is_shown_as_written(db_path):
    conn = connect(db_path)
    posa(conn, obj="M 31", cielo=M31)
    corri(conn)
    risposta.declare_not_an_object(conn, "M 31")
    corri(conn)
    scheda = _schede(conn)["object:M 31"]
    assert (scheda.name, scheda.slug, scheda.common_name) == ("M 31", None, None)
