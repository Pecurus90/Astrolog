"""Mattone 4, scheda Filtro: nome scritto abbinato esatto a lista standard, risposte, filtri
dell'utente (ADR 0031). Risposta vale per nome scritto, per sempre."""

import re
import sqlite3

import pytest

from astrolog.db.connect import connect
from astrolog.pipeline import filters
from astrolog.pipeline.card import read_card
from astrolog.pipeline.filters import FORMS, StandardFilter, filter_key, resolve
from astrolog.pipeline.roots import add_root
from astrolog.pipeline.scan import scan_root
from astrolog.pipeline.software import Software
from astrolog.spine import declarations, frame_filter, gear, gear_create
from astrolog.sqm_shots import SQM_SHOTS
from conftest import NOW, nina_light

# test-tolto: test_two_filters_cannot_share_a_key -- `answer` gone; `filter_declared` takes two
# names with one key (reported as a possible fault).

# test-tolto: test_a_failed_answer_leaves_nothing -- it proved the refusal above, gone too.

# test-tolto: test_a_filter_with_answers_cannot_be_deleted -- deleting now drops its answers
# (test_one_filter_vocabulary.py::test_deleting_a_filter_turns_its_answers_back_into_questions).

# test-tolto: test_an_answer_that_would_contradict_the_list_is_refused -- live cases (standard
# form, blank) in ..._writes_nothing; no band is a question, a standard name is that form.


def _spelling(conn: sqlite3.Connection, written: str) -> tuple[str | None, str | None]:
    row = conn.execute(
        "SELECT standard, filter_name FROM pipeline_filter_spellings WHERE written = ?", (written,)
    ).fetchone()
    return (row["standard"], row["filter_name"])


def _answer(conn: sqlite3.Connection, written: str, target: str | StandardFilter) -> None:
    declarations.learn(conn, "filter", written, target, NOW)


def _filter(conn: sqlite3.Connection, name: str, band: str = "HA", width: float = 3.0) -> int:
    return gear_create.filter_declared(conn, name, [{"band": band, "width_nm": width}], NOW)


@pytest.mark.parametrize(
    ("written", "standard"),
    [
        ("L", StandardFilter.L), ("R", StandardFilter.R), ("G", StandardFilter.G),
        ("B", StandardFilter.B), ("H", StandardFilter.HA), ("O", StandardFilter.OIII),
        ("S", StandardFilter.SII),  # archive: N.I.N.A. letters; H/O/S map decision 10
        ("Ha", StandardFilter.HA), ("H-alpha", StandardFilter.HA), ("OIII", StandardFilter.OIII),
        ("O III", StandardFilter.OIII), ("SII", StandardFilter.SII), ("S II", StandardFilter.SII),
        ("H-beta", StandardFilter.HB), ("Luminance", StandardFilter.L), ("Red", StandardFilter.R),
        ("UV/IR-Cut", StandardFilter.UVIR), ("UV/IR Cut", StandardFilter.UVIR),
        ("None", StandardFilter.NONE),
        ("No filter", StandardFilter.NONE),
        (" ha ", StandardFilter.HA), ("O  III", StandardFilter.OIII), ("HA", StandardFilter.HA),
    ],
)  # fmt: skip
def test_a_standard_spelling_matches_without_case_or_extra_blanks(conn, written, standard):
    resolve(conn, written)
    assert _spelling(conn, written) == (standard, None)


@pytest.mark.parametrize(
    "written", ["Ha7nm", "Ha 7nm", "H-a", "O3", "S2", "Hb", "Lum", "Rosso", "IR-cut"]
)  # IR-cut: ZWO's label, but a plain IR cut may pass UV
def test_anything_else_is_asked_never_guessed(conn, written):
    resolve(conn, written)
    assert _spelling(conn, written) == (None, None)


def test_forms_are_ascii_normalized_and_unique():
    """FITS header: solo ASCII; Hα e Hβ solo nomi a schermo."""
    for form in FORMS:
        assert form.isascii()
        assert filter_key(form) == form
    assert len(FORMS) == len(set(FORMS))


def test_an_answer_to_a_standard_holds_for_every_spelling_of_its_key(conn):
    resolve(conn, "Ha 7nm")
    resolve(conn, "HA  7NM")
    _answer(conn, "Ha 7nm", StandardFilter.HA)
    assert _spelling(conn, "Ha 7nm") == (StandardFilter.HA, None)
    assert _spelling(conn, "HA  7NM") == (StandardFilter.HA, None)


def test_an_answer_holds_for_a_file_scanned_later(conn, tmp_path):
    _answer(conn, "Ha 7nm", StandardFilter.HA)
    nina_light(tmp_path / "a.fits", 1, ("FILTER  = 'Ha 7nm'",))
    scan_root(conn, add_root(conn, tmp_path, NOW), NOW)
    assert _spelling(conn, "Ha 7nm") == (StandardFilter.HA, None)


def test_a_new_filter_is_born_from_its_answer_with_bands_and_width(conn):
    resolve(conn, "Ha 3nm")
    resolve(conn, "Ha 7nm")
    _filter(conn, "Antlia Ha 3nm", width=3.0)
    _answer(conn, "Ha 3nm", "Antlia Ha 3nm")
    _filter(conn, "Optolong Ha 7nm", width=7.0)
    _answer(conn, "Ha 7nm", "Optolong Ha 7nm")
    assert _spelling(conn, "Ha 3nm") == (None, "Antlia Ha 3nm")
    assert _spelling(conn, "Ha 7nm") == (None, "Optolong Ha 7nm")
    widths = conn.execute(
        "SELECT f.name, b.band, b.width_nm FROM filter_bands b JOIN filters f ON f.id = b.filter_id"
        " ORDER BY b.width_nm"
    ).fetchall()
    expected = [("Antlia Ha 3nm", "HA", 3.0), ("Optolong Ha 7nm", "HA", 7.0)]
    assert [tuple(w) for w in widths] == expected


def test_a_written_name_equal_to_a_user_filter_matches_it(conn):
    _filter(conn, "Antlia 3nm")
    resolve(conn, "ANTLIA 3NM")
    assert _spelling(conn, "ANTLIA 3NM") == (None, "Antlia 3nm")


def test_a_spelling_seen_before_its_filter_is_born_matches_it(conn):
    resolve(conn, "Antlia 3nm")
    _filter(conn, "Antlia 3nm")
    assert _spelling(conn, "Antlia 3nm") == (None, "Antlia 3nm")


def test_a_second_answer_can_point_to_an_existing_user_filter(conn):
    _filter(conn, "Antlia 3nm")
    _answer(conn, "Ha 3nm", "Antlia 3nm")
    resolve(conn, "Antlia Ha")
    _answer(conn, "Antlia Ha", "Antlia 3nm")
    assert _spelling(conn, "Antlia Ha") == (None, "Antlia 3nm")


@pytest.mark.parametrize(("written", "target"), [("H", StandardFilter.OIII), ("  ", "Mio Ha")])
def test_an_answer_on_a_standard_form_or_on_nothing_writes_nothing(conn, written, target):
    """La forma standard non si risponde mai: la porta la sua riga (prima: ValueError)."""
    _filter(conn, "Mio Ha")
    _answer(conn, written, target)
    assert conn.execute("SELECT COUNT(*) FROM header_aliases").fetchone()[0] == 0
    resolve(conn, "H")
    assert _spelling(conn, "H") == (StandardFilter.HA, None)


def test_a_renamed_filter_carries_its_answers_and_spellings(conn):
    resolve(conn, "Ha 3nm")
    antlia = _filter(conn, "Antlia 3nm")
    _answer(conn, "Ha 3nm", "Antlia 3nm")
    gear.declare_filter(conn, antlia, {"name": "Antlia Ha 3nm"}, now=NOW)
    assert _spelling(conn, "Ha 3nm") == (None, "Antlia Ha 3nm")


def test_after_a_rename_the_new_name_matches_and_the_old_follows_it(conn):
    """Chiave dal nome, una casa: il nome nuovo indica il filtro; il vecchio, scritto nei file
    gia' presi, diventa una risposta verso il nuovo (rinomina = unione, `declarations.rename`)."""
    antlia = _filter(conn, "Antlia 3nm")
    gear.declare_filter(conn, antlia, {"name": "Antlia Ha 3nm"}, now=NOW)
    resolve(conn, "ANTLIA HA 3NM")
    resolve(conn, "Antlia 3nm")
    assert _spelling(conn, "ANTLIA HA 3NM") == (None, "Antlia Ha 3nm")
    assert _spelling(conn, "Antlia 3nm") == (None, "Antlia Ha 3nm")


def test_a_filter_born_with_an_answered_name_takes_that_name(conn):
    """Nome gia' risposto, poi filtro con quel nome: il nome indica il filtro."""
    resolve(conn, "Antlia 3nm")
    _answer(conn, "Antlia 3nm", StandardFilter.OIII)
    _filter(conn, "Antlia 3nm")
    assert _spelling(conn, "Antlia 3nm") == (None, "Antlia 3nm")


def test_the_name_of_a_user_filter_is_never_answered_as_something_else(conn):
    """Il nome di un tuo filtro indica quel filtro: una risposta non lo scavalca."""
    _filter(conn, "Antlia 3nm")
    _answer(conn, "antlia  3NM", StandardFilter.OIII)
    resolve(conn, "Antlia 3nm")
    assert _spelling(conn, "Antlia 3nm") == (None, "Antlia 3nm")


def test_an_answer_never_fails_because_a_scan_batch_saved_meanwhile(db_path, monkeypatch):
    """Lotto della scansione salvato fra lettura e scrittura della risposta: la risposta regge,
    il lotto aspetta il suo turno (busy_timeout)."""
    ui, scan = connect(db_path), sqlite3.connect(db_path, timeout=0)
    real = filters._filter_named

    def batch_saved_meanwhile(conn, key):
        conn.execute("SELECT 1 FROM filters").fetchall()
        try:
            scan.execute(
                "INSERT OR IGNORE INTO pipeline_filter_spellings (written, key) VALUES ('x', 'x')"
            )
            scan.commit()
        except sqlite3.OperationalError:
            scan.rollback()  # answer holds the lock: batch waits, in app by busy_timeout
        return real(conn, key)

    monkeypatch.setattr(filters, "_filter_named", batch_saved_meanwhile)
    try:
        resolve(ui, "Ha 7nm")
        _answer(ui, "Ha 7nm", StandardFilter.HA)
        assert _spelling(ui, "Ha 7nm") == (StandardFilter.HA, None)
    finally:
        ui.close()
        scan.close()


def test_the_card_keeps_the_filter_as_written():
    assert read_card(Software.NINA, {"FILTER": " Ha 7nm "}).filter == "Ha 7nm"
    assert read_card(Software.ASIAIR, {}).filter is None
    assert read_card(Software.NINA, {"FILTER": ""}).filter is None


def test_a_scan_resolves_each_written_filter(conn, tmp_path):
    nina_light(tmp_path / "a.fits", 1, ("FILTER  = 'H'",))
    nina_light(tmp_path / "b.fits", 2, ("FILTER  = 'Ha 7nm'",))
    nina_light(tmp_path / "c.fits", 3)
    scan_root(conn, add_root(conn, tmp_path, NOW), NOW)
    assert _spelling(conn, "H") == (StandardFilter.HA, None)
    assert _spelling(conn, "Ha 7nm") == (None, None)
    filters = conn.execute("SELECT filter FROM pipeline_cards ORDER BY filter").fetchall()
    assert [f["filter"] for f in filters] == [None, "H", "Ha 7nm"]


def test_the_standard_forms_written_by_hand_are_the_enums():
    """#141: `sqm_shots` sta sotto le due spine e scrive le forme a mano: restano dell'enum."""
    written = re.findall(r"p\.standard (?:IN \(([^)]*)\)|= '(\w+)')", SQM_SHOTS)
    forms = {f.strip(" '") for pair in written for group in pair if group for f in group.split(",")}
    assert forms and forms <= {s.value for s in StandardFilter}
    assert set(frame_filter.STANDARD_ROWS) - {frame_filter.OSC} <= set(StandardFilter)
