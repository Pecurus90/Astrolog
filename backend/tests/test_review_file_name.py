"""Il nome del file in Da confermare (ADR 0026, passo 41.1): un gruppo senza nome e senza cielo i
cui file, nella forma ASIAIR, dicono un oggetto del catalogo, arriva con quell'oggetto fra le
risposte, segnato "dal nome del file". Un nome solo: un gruppo misto non propone niente, perche' la
risposta vale per tutti i suoi frame. E il prefisso del nome da' il tipo a chi l'header non lo dice.
"""

from fastapi.testclient import TestClient

from astrolog.api.app import create_app
from astrolog.spine import object_candidates
from conftest import db, populate, review, unnamed_cards, write_fits

NOTTE = "2024-03-12"


def _posa(path, minuto, **header):
    # ASIAIR senza OBJECT e senza cielo; il puntamento della montatura fa il gruppo
    card = {"IMAGETYP": "Light", "EXPTIME": 120.0, "INSTRUME": "ZWO ASI2600MC Pro"}
    card |= {"FOCALLEN": 400.0, "XPIXSZ": 3.76, "RA": 148.9, "DEC": 69.1}
    return write_fits(path, {**card, "DATE-OBS": f"{NOTTE}T21:{minuto:02d}:00", **header})


def _nome(target, i):
    return f"Light_{target}_120.0s_Bin1_2600MC_gain100_20240312-21{i:02d}00_-10.0C_{i:04d}.fit"


def _pagina(db_path, root):
    populate(db_path, root)
    return TestClient(create_app(db_path), base_url="http://localhost")


def _proposte(client):
    (scheda,) = unnamed_cards(review(client))
    return [(c["slug"], c["source"]) for c in scheda["candidates"]]


def test_the_file_name_proposes_its_catalog_object(db_path_col_catalogo, tmp_path):
    for i in range(2):
        _posa(tmp_path / "lib" / "M81" / _nome("M81", i), i)
    with _pagina(db_path_col_catalogo, tmp_path / "lib") as c:
        (scheda,) = unnamed_cards(review(c))
        assert scheda["candidates"] == [
            {
                "slug": "m-81",
                "name": "M 81",
                "common_name": scheda["candidates"][0]["common_name"],
                "in_frame": None,
                "type_code": "GALAXY",
                "source": "file_name",
            }
        ]


def test_the_panels_of_one_mosaic_propose_their_one_target(db_path_col_catalogo, tmp_path):
    for i, pannello in enumerate(("M81_1-1", "M81_1-2")):
        _posa(tmp_path / "lib" / "M81" / _nome(pannello, i), i)
    with _pagina(db_path_col_catalogo, tmp_path / "lib") as c:
        assert _proposte(c) == [("m-81", "file_name")]


def test_a_file_name_of_two_objects_proposes_both(db_path_col_catalogo, tmp_path):
    """`Abell 31` e' un ammasso di galassie e una nebulosa planetaria: li distingue il tipo."""
    for i in range(2):
        _posa(tmp_path / "lib" / "a" / _nome("Abell 31 LRGB", i), i)  # la palette non conta
    with _pagina(db_path_col_catalogo, tmp_path / "lib") as c:
        assert _proposte(c) == [("abell-31", "name"), ("pk-219p31-1", "name")]


def test_a_group_whose_files_disagree_proposes_nothing(db_path_col_catalogo, tmp_path):
    _posa(tmp_path / "lib" / "a" / _nome("M81", 0), 0)
    _posa(tmp_path / "lib" / "a" / _nome("M82", 1), 1)
    with _pagina(db_path_col_catalogo, tmp_path / "lib") as c:
        assert _proposte(c) == []


def test_a_group_that_disagrees_does_not_stop_the_others(db_path_col_catalogo, tmp_path):
    for g, (ra, nomi) in enumerate([(20, "M81 M82"), (90, "M81 M81"), (160, "M81 M82")]):
        for i, nome in enumerate(nomi.split()):
            _posa(tmp_path / "lib" / str(g) / _nome(nome, 10 * g + i), 10 * g + i, RA=float(ra))
    with _pagina(db_path_col_catalogo, tmp_path / "lib") as c, db(c) as conn:
        (riga,) = object_candidates._file_name_proposals(conn)
        assert (riga[1], riga[2], riga[-1]) == (0, "m-81", "file_name")


def test_a_name_the_catalog_does_not_know_proposes_nothing(db_path_col_catalogo, tmp_path):
    for i in range(2):
        _posa(tmp_path / "lib" / "x" / _nome("FOV test", i), i)
    with _pagina(db_path_col_catalogo, tmp_path / "lib") as c:
        assert _proposte(c) == []


def test_a_header_without_type_takes_it_from_the_name(db_path, tmp_path):
    root = tmp_path / "lib"
    _posa(root / "luci" / _nome("M81", 0), 0, IMAGETYP=None)
    _posa(root / "buio" / "Dark_120.0s_Bin1_2600MC_gain100_-10.0C_0001.fit", 1, IMAGETYP=None)
    with _pagina(db_path, root) as c:
        with db(c) as conn:
            tipi = conn.execute(
                "SELECT p.rel_path, f.image_type FROM frames f"
                " JOIN pipeline_files p ON p.frame_id = f.id"
            ).fetchall()
        assert [(r[0].split("/")[0], r[1]) for r in tipi] == [("luci", "light")]
        assert review(c)["typeless"] == []
