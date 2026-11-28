"""Passo 40.6: un vocabolario dei filtri. La lista di `pipeline/filters.py` e' la sola (ADR 0031):
la spina legge la grafia che la scansione ha risolto, le risposte stanno in `header_aliases`."""

import pytest

import porta
from astrolog.clock import now_iso
from astrolog.spine import declarations, gear, gear_create, gear_delete
from conftest import add_folder, frame_by_file, one, write_light


@pytest.fixture
def root(conn, tmp_path):
    return add_folder(conn, tmp_path / "lib")


def _scan(conn, tmp_path, root, written, name, **header):
    """Un frame con quel filtro scritto, scansionato e normalizzato: nome e banda del filtro."""
    write_light(tmp_path / "lib" / name, filt=written, **{"INSTRUME": "ATR2600M", **header})
    porta.fill(conn, root, porta.Upto.NORMALIZED)
    row = conn.execute(
        "SELECT fi.name, fi.passband FROM filters fi WHERE fi.id = ?",
        (frame_by_file(conn, name)["filter_id"],),
    ).fetchone()
    return None if row is None else (row["name"], row["passband"])


@pytest.mark.parametrize("written", ["Lum", "O3", "S2", "Hb", "Clear", "Ha 7nm", "Dual"])
def test_a_word_without_a_source_is_a_question_on_a_mono_camera(conn, tmp_path, root, written):
    """Il vocabolario vecchio le riconosceva; la lista standard no (ADR 0031: senza fonte si
    chiede). La riga nasce con la banda ignota: e' la domanda di Da confermare."""
    assert _scan(conn, tmp_path, root, written, "a.fits") == (written, "UNKNOWN")


@pytest.mark.parametrize(
    ("written", "name", "band"),
    [("L", "Lum", "L"), ("Luminance", "Lum", "L"), ("H-alpha", "Hα", "HA"),
     ("O III", "OIII", "OIII"), ("H", "Hα", "HA"), ("UV/IR Cut", "IR-Cut", "OSC_UVIR"),
     ("H-beta", "Hβ", "HB")],
)  # fmt: skip
def test_a_standard_spelling_lands_on_its_row(conn, tmp_path, root, written, name, band):
    """Una forma della lista nasce sulla riga standard, coi nomi che l'app gia' mostrava."""
    assert _scan(conn, tmp_path, root, written, "a.fits") == (name, band)
    standard = one(conn, "SELECT standard FROM pipeline_filter_spellings WHERE written = ?",
                   (written,))  # fmt: skip
    assert one(conn, "SELECT standard FROM filters WHERE name = ?", (name,)) == standard


def test_a_renamed_standard_row_keeps_its_spelling_without_a_rule(conn, tmp_path, root):
    """La riga sa quale forma standard vuol dire: rinominarla non scrive nessuna regola."""
    _scan(conn, tmp_path, root, "Ha", "a.fits")
    ha = one(conn, "SELECT id FROM filters WHERE name = 'Hα'")
    gear.declare_filter(conn, ha, {"name": "Baader Ha 7nm"}, now=now_iso())
    on_forms = "SELECT COUNT(*) FROM header_aliases WHERE header_value IN ('ha', 'h')"
    assert one(conn, on_forms) == 0
    assert _scan(conn, tmp_path, root, "H", "b.fits") == ("Baader Ha 7nm", "HA")


def test_two_wheel_slots_are_two_answers(conn, tmp_path, root):
    """`Filter (2)` non e' `Filter (3)`: gli indici ASCOM si tolgono ai nomi degli strumenti,
    non a un filtro (ADR 0031: abbinamento esatto)."""
    mine = gear_create.filter_declared(conn, "Mio Ha", [{"band": "HA"}], now_iso())
    assert mine
    declarations.learn(conn, "filter", "Filter (2)", "Mio Ha")
    assert _scan(conn, tmp_path, root, "Filter (2)", "a.fits") == ("Mio Ha", "HA")
    assert _scan(conn, tmp_path, root, "Filter (3)", "b.fits") == ("Filter (3)", "UNKNOWN")


def test_deleting_a_filter_turns_its_answers_back_into_questions(conn, tmp_path, root):
    mine = gear_create.filter_declared(conn, "Mio Ha", [{"band": "HA"}], now_iso())
    declarations.learn(conn, "filter", "Filtro1", "Mio Ha")
    gear_delete.delete_filter(conn, mine)
    assert one(conn, "SELECT COUNT(*) FROM header_aliases WHERE kind = 'filter'") == 0
    assert _scan(conn, tmp_path, root, "Filtro1", "a.fits") == ("Filtro1", "UNKNOWN")


def test_a_renamed_colour_row_is_not_born_again(conn, tmp_path, root):
    assert _scan(conn, tmp_path, root, "L", "a.fits", BAYERPAT="RGGB") == ("OSC", "OSC")
    osc = one(conn, "SELECT id FROM filters WHERE name = 'OSC'")
    gear.declare_filter(conn, osc, {"name": "Colore"}, now=now_iso())
    assert _scan(conn, tmp_path, root, "R", "b.fits", BAYERPAT="RGGB") == ("Colore", "OSC")
    assert one(conn, "SELECT COUNT(*) FROM filters WHERE passband = 'OSC'") == 1


def test_a_filter_written_by_hand_with_a_standard_name_is_that_standard(conn, tmp_path, root):
    """`Ha` scritto a mano, 7 nm: i frame `Ha` vanno li', e la riga standard non nasce."""
    gear_create.filter_declared(conn, "Ha", [{"band": "HA", "width_nm": 7.0}], now_iso())
    assert _scan(conn, tmp_path, root, "Ha", "a.fits") == ("Ha", "HA")
    assert one(conn, "SELECT COUNT(*) FROM filters") == 1


def test_one_home_for_filters_and_answers(conn):
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert not {"pipeline_filters", "pipeline_filter_bands", "pipeline_filter_answers"} & tables
    filters = {r[1] for r in conn.execute("PRAGMA table_info(filters)")}
    assert "standard" in filters
    assert "catalog_id" not in filters
    assert "standard" in {r[1] for r in conn.execute("PRAGMA table_info(header_aliases)")}


def test_the_model_catalogue_is_gone(client):
    assert client.get("/api/v1/vocab/filter-models").status_code == 404


def test_two_filters_never_share_a_key(conn):
    """`ANTLIA  3nm` is `Antlia 3nm` to the scan: a second filter would split its frames."""
    first = gear_create.filter_declared(conn, "Antlia 3nm", [{"band": "HA"}], now_iso())
    with pytest.raises(gear_create.SpellingTakenError):
        gear_create.filter_declared(conn, "ANTLIA  3nm", [{"band": "HA"}], now_iso())
    other = gear_create.filter_declared(conn, "Baader Ha", [{"band": "HA"}], now_iso())
    with pytest.raises(gear_create.SpellingTakenError):
        gear.declare_filter(conn, other, {"name": "antlia 3NM"}, now=now_iso())
    gear.declare_filter(conn, first, {"name": "ANTLIA 3nm"}, now=now_iso())  # its own key


def test_a_broad_word_on_colour_is_osc_whatever_came_first(conn, tmp_path, root):
    """`Lum` is the name of the L row: on a matrix it is OSC, seen before or after a mono `L`."""
    colour = {"BAYERPAT": "RGGB", "INSTRUME": "ASI2600MC"}
    assert _scan(conn, tmp_path, root, "Lum", "a.fits", **colour) == ("OSC", "OSC")
    assert _scan(conn, tmp_path, root, "L", "b.fits") == ("Lum", "L")
    porta.fill(conn, root, porta.Upto.NORMALIZED)
    assert _scan(conn, tmp_path, root, "Lum", "c.fits", **colour) == ("OSC", "OSC")
    first = frame_by_file(conn, "a.fits")["filter_id"]
    assert first == frame_by_file(conn, "c.fits")["filter_id"]
