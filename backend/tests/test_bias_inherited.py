"""Il bias passa alla grafia nuova della stessa camera (passo 40.7, ADR 0048): i driver cambiano il
nome scritto, la camera resta; lo SQM dei suoi frame si riscrive. Solo se le sorelle concordano."""

import pytest

from astrolog.pipeline import behind, sqm_measure
from astrolog.pipeline.sqm_measure import sqm_root
from conftest import LATER
from test_pipeline_sqm_measure import _CARDS, _row, _shot

NEW = "ZWO ASI2600MM Pro"  # la grafia del frame di _shot
OLD = "ZWO ASI2600MM"


def _camera(conn, name="ASI2600MM") -> int:
    return conn.execute(
        "INSERT INTO instruments (kind, name, created_at) VALUES ('camera', ?, ?)", (name, LATER)
    ).lastrowid


def _offsets(conn, camera_id, *spellings):
    """Le righe che night_measures.rebuild scrive dal ponte, qui a mano: (grafia, offset)."""
    conn.executemany(
        "INSERT INTO camera_offsets (camera_id, camera, offset, frames) VALUES (?, ?, ?, 1)",
        [(camera_id, c, o) for c, o in spellings],
    )


def _bias(conn, camera, offset, adu):
    conn.execute(
        "INSERT INTO pipeline_camera_bias (camera, offset, bias_adu) VALUES (?, ?, ?)",
        (camera, offset, adu),
    )


def _biases(conn):
    return dict(
        ((c, o), b) for c, o, b in conn.execute("SELECT * FROM pipeline_camera_bias").fetchall()
    )


@pytest.fixture
def colour(conn, tmp_path):
    """Uno scatto a colori della grafia nuova, misurato senza bias: niente SQM."""
    root = _shot(conn, tmp_path, *_CARDS, "BAYERPAT= 'RGGB'")
    sqm_root(conn, root, LATER, tmp_path / "astap")
    row = _row(conn)
    assert row is not None and row["sqm"] is None
    return conn


def test_a_new_spelling_takes_the_bias_and_its_sky_brightness(colour, monkeypatch):
    rebuilt = []
    monkeypatch.setattr(sqm_measure.night_measures, "rebuild", rebuilt.append)
    camera = _camera(colour)
    _offsets(colour, camera, (OLD, 50), (NEW, 50))
    _bias(colour, OLD, 50, 100.0)
    assert sqm_measure.inherit_biases(colour, LATER) == 1
    assert _biases(colour) == {(OLD, 50): 100.0, (NEW, 50): 100.0}
    row = _row(colour)
    assert row is not None and row["bias_adu"] == 100.0 and row["sqm"] is not None
    assert rebuilt == [colour]


def test_siblings_that_disagree_give_nothing(colour, monkeypatch):
    """Due grafie con due bias diversi: quale valga per la terza non si sa, si chiede."""
    rebuilt = []
    monkeypatch.setattr(sqm_measure.night_measures, "rebuild", rebuilt.append)
    camera = _camera(colour)
    _offsets(colour, camera, (OLD, 50), ("ASI2600MM", 50), (NEW, 50))
    _bias(colour, OLD, 50, 100.0)
    _bias(colour, "ASI2600MM", 50, 120.0)
    assert sqm_measure.inherit_biases(colour, LATER) == 0
    assert (NEW, 50) not in _biases(colour)
    assert rebuilt == []


def test_siblings_that_agree_give_it_once(colour):
    camera = _camera(colour)
    _offsets(colour, camera, (OLD, 50), ("ASI2600MM", 50), (NEW, 50))
    _bias(colour, OLD, 50, 100.0)
    _bias(colour, "ASI2600MM", 50, 100.0)
    assert sqm_measure.inherit_biases(colour, LATER) == 1
    assert _biases(colour)[(NEW, 50)] == 100.0


def test_another_offset_or_another_camera_gives_nothing(colour):
    """Il bias e' della camera a quell'offset: un altro offset, o la stessa parola su un'altra
    camera dell'inventario, non lo danno."""
    camera, other = _camera(colour), _camera(colour, "ASI294MM")
    _offsets(colour, camera, (OLD, 30), (NEW, 50))
    _offsets(colour, other, (OLD, 50))
    _bias(colour, OLD, 30, 100.0)
    _bias(colour, OLD, 50, 140.0)
    assert sqm_measure.inherit_biases(colour, LATER) == 0
    assert (NEW, 50) not in _biases(colour)


def test_the_unknown_offset_inherits_from_the_unknown_offset(conn):
    camera = _camera(conn)
    _offsets(conn, camera, (OLD, None), (NEW, None), (NEW, 50))
    _bias(conn, OLD, None, 100.0)
    assert sqm_measure.inherit_biases(conn, LATER) == 1
    assert _biases(conn) == {(OLD, None): 100.0, (NEW, None): 100.0}


def test_a_declared_bias_is_never_overwritten(conn):
    camera = _camera(conn)
    _offsets(conn, camera, (OLD, 50), (NEW, 50))
    _bias(conn, OLD, 50, 100.0)
    _bias(conn, NEW, 50, 90.0)
    assert sqm_measure.inherit_biases(conn, LATER) == 0
    assert _biases(conn) == {(OLD, 50): 100.0, (NEW, 50): 90.0}


def test_a_declared_bias_at_the_unknown_offset_is_never_overwritten(conn):
    camera = _camera(conn)
    _offsets(conn, camera, (OLD, None), (NEW, None))
    _bias(conn, OLD, None, 100.0)
    _bias(conn, NEW, None, 90.0)
    assert sqm_measure.inherit_biases(conn, LATER) == 0
    assert _biases(conn) == {(OLD, None): 100.0, (NEW, None): 90.0}


def test_an_inherited_bias_writes_the_sites_sky_again(conn, monkeypatch):
    """Lo SQM cambiato cambia il cielo dei siti (site_sky.py), come un bias dichiarato."""
    rebuilt = []
    monkeypatch.setattr(sqm_measure, "rebuild", lambda c, now: rebuilt.append((c, now)))
    camera = _camera(conn)
    _offsets(conn, camera, (OLD, 50), (NEW, 50))
    _bias(conn, OLD, 50, 100.0)
    sqm_measure.inherit_biases(conn, LATER)
    assert rebuilt == [(conn, LATER)]
    sqm_measure.inherit_biases(conn, LATER)  # niente da dare: niente da riscrivere
    assert rebuilt == [(conn, LATER)]


def test_behinds_round_hands_the_bias_down(conn):
    camera = _camera(conn)
    _offsets(conn, camera, (OLD, 50), (NEW, 50))
    _bias(conn, OLD, 50, 100.0)
    behind._end_of_round(conn, LATER)
    assert _biases(conn)[(NEW, 50)] == 100.0
