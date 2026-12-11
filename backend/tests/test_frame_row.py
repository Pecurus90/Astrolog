"""La riga di `frames` la scrive la pipeline senza importare la spina (passo 40.4): due fatti
che la spina ha gia' vivono qui in copia, e queste prove le tengono legate alla loro casa."""

import pytest

from astrolog.pipeline import frame_row
from astrolog.pipeline.scanner import program_of
from astrolog.pipeline.software import normalize_software
from astrolog.spine import stages
from astrolog.spine.frame_folder import key_of_path


def test_a_frame_is_born_with_the_stages_of_the_spine():
    assert tuple(str(s) for s in stages.STAGES) == frame_row.STAGES


@pytest.mark.parametrize(
    ("root", "rel"),
    [
        ("D:\\Astro", "M31/a.fits"),
        ("D:\\Astro\\", "a.fits"),
        ("/volume1/astro", "2026/10/12/dark/d.fits"),
        ("/volume1/astro/", "/notte/a.fits"),
        ("Z:/", "x/y.fits"),
    ],
)
def test_the_folder_of_a_file_has_the_key_the_answers_use(root, rel):
    """La risposta "calibrazione" su una cartella si cerca con questa chiave: se diverge da quella
    della spina, il file entra in una cartella che l'utente ha fermato."""
    assert frame_row.folder_key(root, rel) == key_of_path(root, rel)


@pytest.mark.parametrize(
    "header",
    [
        {"SWCREATE": "Altro programma 4", "CREATOR": "ZWO ASIAIR Plus"},
        {"SWCREATE": "N.I.N.A. 3.1", "CREATOR": "ZWO ASIAIR Plus"},
        {"CREATOR": "ZWO ASIAIR Plus"},
    ],
)
def test_the_software_of_the_row_names_the_program_the_scan_recognised(header):
    """#146: il programma della scansione e il software della riga sono un fatto solo."""
    assert normalize_software(frame_row.software_text(header)) is program_of(header)


def test_the_sensor_temperature_lives_only_on_the_card(conn):
    """#141: la riga ripiegava su SET-TEMP, la scheda no; misurata e impostata stanno nella
    scheda, separate, e la riga non ne tiene copia."""
    colonne = {r[1] for r in conn.execute("PRAGMA table_info(frames)")}
    assert "ccd_temp_c" not in colonne and "ccd_temp_c" not in frame_row.COLUMNS
    scheda = {r[1] for r in conn.execute("PRAGMA table_info(pipeline_cards)")}
    assert {"ccd_temp_c", "set_temp_c"} <= scheda
