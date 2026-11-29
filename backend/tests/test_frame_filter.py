"""La riga di filtro di un frame dalla grafia risolta (`spine/frame_filter.py`): la riga della lista
trovata per forma, nata al primo uso, o una riga gia' chiamata cosi' che la adotta; i conti del
giro e le date del gesto. Le prove dal file scansionato: `test_one_filter_vocabulary.py`."""

import logging

import pytest

from astrolog.spine import declarations, frame_filter
from astrolog.spine.frame_filter import Spelled
from astrolog.spine.gear_create import create_filter
from astrolog.spine.stages import mark_pending
from astrolog.vocab.filters import Passband

ORA = "2026-11-29T12:00:00+00:00"


@pytest.fixture
def riletture(monkeypatch):
    """L'ora con cui le grafie si rileggono dopo un cambio di filtro (`filters_changed`)."""
    ore: list[str] = []
    monkeypatch.setattr(declarations.filter_words, "refresh", lambda _conn, now: ore.append(now))
    return ore


def _riga(conn, filter_id):
    return tuple(
        conn.execute(
            "SELECT name, passband, standard, is_none FROM filters WHERE id = ?", (filter_id,)
        ).fetchone()
    )


def _frame(conn, filter_id, nome):
    frame = conn.execute(
        "INSERT INTO frames(frame_hash, image_type, filter_id, created_at)"
        " VALUES(?, 'light', ?, 'prima')",
        (nome, filter_id),
    ).lastrowid
    mark_pending(conn, frame, "prima")
    conn.execute("UPDATE frame_stages SET status = 'done' WHERE frame_id = ?", (frame,))
    return frame


def _normalize(conn, frame):
    return tuple(
        conn.execute(
            "SELECT status, updated_at FROM frame_stages"
            " WHERE frame_id = ? AND stage = 'normalize'",
            (frame,),
        ).fetchone()
    )


def test_a_standard_row_is_born_once_and_counted_once(conn, riletture):
    conti = {"filters": 3}
    filter_id, nota = frame_filter.standard_row(conn, "l", ORA, conti)
    assert (nota, conti, _riga(conn, filter_id)) == (True, {"filters": 4}, ("Lum", "L", "l", 0))
    assert riletture == [ORA]

    assert frame_filter.standard_row(conn, "l", ORA, conti) == (filter_id, True)
    assert (conti, riletture) == ({"filters": 4}, [ORA])  # found by its form: nothing changes


@pytest.mark.parametrize("banda", [Passband.UNKNOWN, Passband.L])
def test_a_row_already_called_so_becomes_the_standard_and_its_frames_are_read_again(
    conn, riletture, banda
):
    """Una riga "Lum" senza forma, banda ignota o la stessa: e' quel filtro. I suoi frame erano una
    domanda sotto quel nome, e il normalize li rilegge; quelli di un altro filtro no."""
    lum = create_filter(conn, "Lum", banda, "prima")
    altro = create_filter(conn, "Ha", Passband.HA, "prima")
    suo, non_suo = _frame(conn, lum, "a"), _frame(conn, altro, "b")
    conti = {"filters": 3}

    assert frame_filter.standard_row(conn, "l", ORA, conti) == (lum, True)

    assert (conti, _riga(conn, lum)) == ({"filters": 3}, ("Lum", "L", "l", 0))
    assert (_normalize(conn, suo), _normalize(conn, non_suo)) == (
        ("pending", ORA), ("done", "prima"),
    )  # fmt: skip
    assert riletture == [ORA]


@pytest.mark.parametrize(
    ("banda", "standard", "is_none"),
    [
        (Passband.HA, None, False),  # another band
        (Passband.UNKNOWN, "r", False),  # another form, renamed to the name
        (Passband.UNKNOWN, None, True),  # "no filter" called so
    ],
)
def test_a_row_already_called_so_that_is_another_filter_is_left_and_said(
    conn, riletture, caplog, banda, standard, is_none
):
    preso = create_filter(conn, "Lum", banda, "prima", is_none=is_none, standard=standard)
    prima = _riga(conn, preso)
    conti = {"filters": 3}

    with caplog.at_level(logging.WARNING, logger=frame_filter.__name__):
        assert frame_filter.standard_row(conn, "l", ORA, conti) == (None, False)

    assert (conti, _riga(conn, preso), riletture) == ({"filters": 3}, prima, [])
    [avviso] = [r for r in caplog.records if r.name == frame_filter.__name__]
    assert (avviso.getMessage(), avviso.filter) == ("normalize: nome della lista preso", "Lum")


def test_a_name_never_seen_is_spelled_as_nothing(conn):
    nulla = Spelled(None, None, False)
    assert frame_filter.spelled(conn, "mai vista") == nulla
    assert frame_filter.spelled(conn, None) == nulla
    assert frame_filter.spelled(conn, "") == nulla


def test_what_was_said_gives_the_filter_and_whether_its_band_is_known(conn, riletture):
    conti = {"filters": 0}
    noto = create_filter(conn, "Ha 7nm", Passband.HA, "prima")
    ignoto = create_filter(conn, "Filtro3", Passband.UNKNOWN, "prima")
    assert frame_filter._said(conn, Spelled(None, "Ha 7nm", True), ORA, conti) == (noto, True)
    assert frame_filter._said(conn, Spelled(None, "Filtro3", True), ORA, conti) == (ignoto, False)
    assert frame_filter._said(conn, Spelled(None, None, False), ORA, conti) == (None, False)
    assert frame_filter._said(conn, Spelled("none", None, False), ORA, conti) == (None, False)


def test_a_name_with_nothing_said_is_born_once_as_a_question(conn):
    conti = {"filters": 3}
    nulla = Spelled(None, None, False)
    filter_id, nota = frame_filter.by_name(conn, "filtro3", nulla, ORA, conti)
    assert (nota, conti, _riga(conn, filter_id)) == (
        False, {"filters": 4}, ("Filtro3", "UNKNOWN", None, 0),
    )  # fmt: skip
    assert frame_filter.by_name(conn, "filtro3", nulla, ORA, conti) == (filter_id, False)
    assert conti == {"filters": 4}


def test_on_a_colour_camera_the_matrix_is_the_filter_but_a_screw_on_one_stays(conn, riletture):
    """Banda larga: OSC. Una banda stretta avvitata davanti resta se stessa, detta dalla lista o
    da un tuo filtro; una tua risposta resta tua. Il resto e' la matrice."""
    conti = {"filters": 0}
    osc, _ = frame_filter.standard_row(conn, "osc", ORA, conti)
    mio_ha = create_filter(conn, "Ha 7nm", Passband.HA, "prima")
    create_filter(conn, "Mio L", Passband.L, "prima")
    risposto = create_filter(conn, "Filtro3", Passband.UNKNOWN, "prima")

    def su_colore(raw, said):
        return frame_filter.on_colour(conn, raw, said, ORA, conti)

    assert su_colore("L", Spelled("l", None, False)) == (osc, True)
    ha, nota = su_colore("Ha", Spelled("ha", None, False))
    assert (nota, _riga(conn, ha)) == (True, ("Hα", "HA", "ha", 0))  # glifo-ok: name shown before
    assert su_colore("Ha 7nm", Spelled(None, "Ha 7nm", False)) == (mio_ha, True)
    assert su_colore("Mio L", Spelled(None, "Mio L", False)) == (osc, True)
    assert su_colore("filtro3", Spelled(None, "Filtro3", True)) == (risposto, False)
    assert su_colore("boh", Spelled(None, None, False)) == (osc, True)
    assert su_colore("boh", Spelled(None, None, True)) == (osc, True)  # its filter is gone
    assert conti == {"filters": 2}  # OSC and Hα, born once each


@pytest.mark.parametrize("said", [Spelled(None, None, False), Spelled(None, "Mio L", False)])
def test_the_first_colour_frame_of_the_archive_gives_birth_to_osc(conn, riletture, said):
    create_filter(conn, "Mio L", Passband.L, "prima")
    conti = {"filters": 3}
    osc, nota = frame_filter.on_colour(conn, "boh", said, ORA, conti)
    assert (nota, conti, _riga(conn, osc), riletture) == (
        True, {"filters": 4}, ("OSC", "OSC", "osc", 0), [ORA],
    )  # fmt: skip


def test_a_rename_and_a_forgotten_filter_read_the_names_again_at_the_gesture_s_time(
    conn, riletture
):
    """L'ora del gesto arriva a chi rilegge le grafie: la regola e la rilettura la portano."""
    declarations.rename(conn, "filter", "Filtro3", "Ha", ORA)
    assert one_rule(conn) == ("filtro3", "Ha", ORA)
    assert riletture == [ORA, ORA]  # learn, then the rules leading to the old name

    declarations.forget_filter(conn, "Ha", ORA)
    assert (one_rule(conn), riletture) == (None, [ORA, ORA, ORA])

    declarations.rename(conn, "camera", "ASI2600", "ZWO ASI2600MM", ORA)
    assert riletture == [ORA, ORA, ORA]  # only a filter's names are read again


def one_rule(conn):
    row = conn.execute(
        "SELECT header_value, target_key, created_at FROM header_aliases WHERE kind = 'filter'"
    ).fetchone()
    return None if row is None else tuple(row)
