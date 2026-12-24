"""La riga di filtro di un frame dalla grafia risolta (`spine/frame_filter.py`): la riga della lista
trovata per forma, nata al primo uso, o una riga gia' chiamata cosi' che la adotta; i conti del
giro e le date del gesto. Le prove dal file scansionato: `test_one_filter_vocabulary.py`."""

import logging
import sqlite3

import pytest

from astrolog.spine import declarations, frame_filter
from astrolog.spine.frame_filter import Spelled
from astrolog.spine.gear_create import create_filter
from astrolog.spine.stages import mark_pending
from astrolog.vocab.filters import Passband
from conftest import insert_frame

ORA = "2026-11-29T12:00:00+00:00"


@pytest.fixture
def riletture(monkeypatch):
    """L'ora con cui le grafie si rileggono dopo un cambio di filtro (`filters_changed`)."""
    ore: list[str] = []

    def rilegge(conn, now):
        assert isinstance(conn, sqlite3.Connection)
        ore.append(now)

    monkeypatch.setattr(declarations.filter_words, "refresh", rilegge)
    return ore


def _riga(conn, filter_id):
    return tuple(
        conn.execute(
            "SELECT name, passband, standard, is_none FROM filters WHERE id = ?", (filter_id,)
        ).fetchone()
    )


def test_a_wheel_position_means_the_filter_a_frame_s_name_would(conn):
    """Issue #166: forma della lista, nome tuo, risposta data; la prima posizione vince; un filtro
    senza banda vale per nome; una forma senza riga non inventa filtri."""
    create_filter(conn, "Lum", Passband.L, ORA, standard="l")
    create_filter(conn, "Antlia 3nm", Passband.HA, ORA)
    create_filter(conn, "Boh", Passband.UNKNOWN, ORA)
    conn.execute(
        "INSERT INTO header_aliases(kind, header_value, target_key, created_at)"
        " VALUES('filter', 'pos 4', 'Antlia 3nm', ?)",
        (ORA,),
    )
    posizioni = ["Luminance", "L", "Pos 4", "antlia  3NM", "BOH", "R"]
    nomi = frame_filter.wheel_names(conn, posizioni, False)
    assert (nomi["lum"], nomi["antlia 3nm"], nomi["boh"]) == ("Luminance", "Pos 4", "BOH")
    assert nomi["r"] == "R"
    assert conn.execute("SELECT COUNT(*) FROM filters").fetchone()[0] == 3


@pytest.mark.parametrize(
    ("posizioni", "osc"),
    [
        (["Dual-NB", "L"], "L"),
        (["R", "G", "B", "L"], "L"),  # mai il rosso davanti alla matrice
        (["R", "G", "B"], None),
        (["L", "osc"], "osc"),  # il nome proprio vince
        (["Dual-NB", "Open"], "Open"),
        (["None", "L"], "None"),
        (["Astrodon L"], "Astrodon L"),  # un filtro tuo di luminanza
        (["1", "2"], None),
        (["R", "UV/IR Cut", "L"], "UV/IR Cut"),  # il taglio lascia passare tutto il visibile
    ],
)
def test_on_a_colour_camera_the_matrix_takes_a_position_with_all_the_light(conn, posizioni, osc):
    create_filter(conn, "Lum", Passband.L, ORA, standard="l")
    create_filter(conn, "R", Passband.R, ORA, standard="r")
    create_filter(conn, "OSC", Passband.OSC, ORA, standard="osc")
    create_filter(conn, "Dual-NB", Passband.DUO_HAOIII, ORA)
    create_filter(conn, "Astrodon L", Passband.L, ORA)
    nomi = frame_filter.wheel_names(conn, posizioni, True)
    assert nomi.get("osc") == osc
    assert nomi.get("dual-nb") == ("Dual-NB" if "Dual-NB" in posizioni else None)
    assert "lum" not in nomi


def test_on_a_colour_camera_a_uv_ir_cut_serves_its_own_row_and_the_matrix(conn):
    create_filter(conn, "OSC", Passband.OSC, ORA, standard="osc")
    create_filter(conn, "Taglio", Passband.OSC_UVIR, ORA, standard="uvir")  # renamed by the user
    create_filter(conn, "Astronomik L-2", Passband.OSC_UVIR, ORA)
    nomi = frame_filter.wheel_names(conn, ["Open", "UV/IR-Cut"], True)
    assert (nomi["osc"], nomi["taglio"]) == ("Open", "UV/IR-Cut")
    nomi = frame_filter.wheel_names(conn, ["Astronomik L-2"], True)
    assert (nomi["osc"], nomi["astronomik l-2"]) == ("Astronomik L-2",) * 2


def test_on_a_colour_camera_narrowband_is_itself_and_red_serves_nothing(conn):
    create_filter(conn, "R", Passband.R, ORA, standard="r")
    create_filter(conn, "Antlia", Passband.HA, ORA, standard="ha")
    nomi = frame_filter.wheel_names(conn, ["Red", "H-alpha", "L"], True)  # no OSC row yet: its name
    assert nomi == {
        "red": "Red", "h-alpha": "H-alpha", "l": "L", "antlia": "H-alpha", "osc": "L",
    }  # fmt: skip


def test_a_row_the_scan_would_adopt_is_matched_before_its_first_frame(conn):
    """«Lum» scritto a mano, senza forma: la stessa riga che `standard_row` adotterebbe."""
    create_filter(conn, "Lum", Passband.UNKNOWN, ORA)
    create_filter(conn, "G", Passband.G, ORA)
    create_filter(conn, "OIII", Passband.HA, ORA)  # another band: not that filter
    nomi = frame_filter.wheel_names(conn, ["L", "Green", "O"], False)
    assert (nomi["lum"], nomi["g"], nomi.get("oiii")) == ("L", "Green", None)


def _frame(conn: sqlite3.Connection, filter_id: int | None, nome: str) -> int:
    frame = insert_frame(conn, nome, created_at="prima", filter_id=filter_id)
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
