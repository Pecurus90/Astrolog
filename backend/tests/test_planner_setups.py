"""Il setup del Planner dai conti scritti (`spine/planner_setups.py`): la riga intera, e cosa manca
quando il campo non c'e'. I conti uno per uno stanno in `test_rig_numbers.py`."""

import json

import pytest

from astrolog.db.connect import connect
from astrolog.spine.planner_setups import NoFieldError, Setup, rig_setup
from night_bench import setup

CAMPO = {"width": 2.4, "height": 1.6, "missing": None}
SCALA = {"value": 1.41, "seeing_from": 2.8, "seeing_to": 4.2, "missing": None}
PIXEL = {"kind": "camera", "field": "pixel_size_um"}


@pytest.fixture
def db(db_path):
    conn = connect(db_path)
    yield conn
    conn.close()


def _scritti(conn, **conti):
    """Un setup coi conti messi a mano, come li scrive `gear_numbers`."""
    rig, _ = setup(conn)
    conn.execute(
        "UPDATE gear_numbers SET numbers_json = ? WHERE subject = 'rig' AND subject_id = ?",
        (json.dumps(conti), rig),
    )
    return rig


def test_a_setup_carries_every_written_number(db):
    rig = _scritti(
        db, field=CAMPO, sampling=SCALA, focal_ratio={"value": 5.5}, label={"name": "Esprit"}
    )
    assert rig_setup(db, rig) == Setup(rig, "Esprit", 550.0, 2.4, 1.6, 1.41, 2.8, 4.2, 5.5)


def test_a_setup_without_name_or_focal_ratio_still_has_its_field(db):
    rig = _scritti(db, field=CAMPO, sampling=SCALA, label=None)
    assert rig_setup(db, rig) == Setup(rig, None, 550.0, 2.4, 1.6, 1.41, 2.8, 4.2, None)


@pytest.mark.parametrize(
    ("conti", "manca"),
    [
        ({}, None),
        ({"field": CAMPO}, None),
        ({"field": CAMPO, "sampling": {"value": None, "missing": PIXEL}}, "pixel_size_um"),
        ({"field": {"missing": {"kind": "camera", "field": None}}}, "camera"),
    ],
)
def test_no_field_says_the_setup_and_the_first_datum_missing(db, conti, manca):
    rig = _scritti(db, **conti)
    with pytest.raises(NoFieldError) as e:
        rig_setup(db, rig)
    assert (e.value.args, e.value.missing) == ((rig,), manca)


def test_no_focal_says_the_setup_too(db):
    rig = _scritti(db, field=CAMPO, sampling=SCALA)
    db.execute("UPDATE rigs SET focal_mm = NULL")
    with pytest.raises(NoFieldError) as e:
        rig_setup(db, rig)
    assert (e.value.args, e.value.missing) == ((rig,), "focal_mm")


def test_a_setup_gone_is_none(db):
    assert rig_setup(db, 99) is None
