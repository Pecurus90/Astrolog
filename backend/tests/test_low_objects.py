"""L'oggetto basso scritto per frame col tipo dell'oggetto (passo 40.8, ADR 0039): stella sotto 45
gradi, esteso sotto 30; tipo o altezza ignoti, nessuna riga."""

import pytest

from astrolog.pipeline import behind, low_objects
from astrolog.spine.stages import StageName, StageStatus, mark_pending, set_status
from conftest import one, sky_solved
from identify_bench import M31, corri
from test_frame_suggestions import _frame, _rig


def _object(conn, slug):
    conn.execute(
        "INSERT OR IGNORE INTO objects (catalog_slug, identity_method, identity_confidence,"
        " created_at) VALUES (?, 'coord_confirmed', 'certain', 'ora')",
        (slug,),
    )
    return one(conn, "SELECT id FROM objects WHERE catalog_slug = ?", (slug,))


def _shot(conn, slug, altitude, *, copy=None, image_type="light"):
    """Un frame misurato col cielo a quell'altezza, appeso a un oggetto di catalogo o a nessuno."""
    shots = one(conn, "SELECT COUNT(*) FROM frames")
    frame_id = _frame(conn, _rig(conn, focal=100.0 + shots), shots, copy=copy)
    object_id = _object(conn, slug) if slug else None
    conn.execute(
        "UPDATE frames SET object_id = ?, image_type = ? WHERE id = ?",
        (object_id, image_type, frame_id),
    )
    with_altitude = altitude is not None
    conn.execute(
        "INSERT INTO pipeline_sky (frame_id, solved, mid_utc, altitude_deg, azimuth_deg,"
        " hour_angle_h, computed_at) VALUES (?, 1, ?, ?, ?, ?, 'ora')",
        (
            frame_id,
            "2024-05-17T22:00:00.000000+00:00" if with_altitude else None,
            altitude,
            180.0 if with_altitude else None,
            0.0 if with_altitude else None,
        ),
    )
    return frame_id


def _written(conn):
    return {
        r["frame_id"]: (r["low"], r["star"])
        for r in conn.execute("SELECT * FROM pipeline_low_objects")
    }


@pytest.mark.parametrize(
    ("slug", "altitude", "expected"),
    [
        ("m-31", 29.9, (1, 0)),  # galassia: estesa, sotto 30
        ("m-31", 30.0, (0, 0)),
        ("ic-1088", 44.9, (1, 1)),  # stella: sotto 45
        ("ic-1088", 45.0, (0, 1)),
        ("m-45", 29.0, (1, 0)),  # ammasso aperto: esteso
    ],
)
def test_the_threshold_is_the_kind_s(archivio, slug, altitude, expected):
    frame = _shot(archivio, slug, altitude)
    low_objects.rebuild(archivio)
    assert _written(archivio) == {frame: expected}


@pytest.mark.parametrize("slug", ["ic-1090", "pk-0-00-2", None])
def test_a_kind_the_catalog_does_not_say_writes_nothing(archivio, slug):
    """OTHER e UNKNOWN del catalogo, o un frame senza oggetto: non si inventa un tipo."""
    _shot(archivio, slug, 10.0)
    low_objects.rebuild(archivio)
    assert _written(archivio) == {}


def test_an_unknown_altitude_a_copy_and_an_untyped_frame_write_nothing(archivio):
    _shot(archivio, "m-31", None)
    original = _shot(archivio, "m-31", 10.0)
    _shot(archivio, "m-31", 10.0, copy=original)
    _shot(archivio, "m-31", 10.0, image_type="unknown")
    low_objects.rebuild(archivio)
    assert _written(archivio) == {original: (1, 0)}


def test_a_free_name_object_writes_nothing(archivio):
    frame = _shot(archivio, None, 10.0)
    archivio.execute(
        "INSERT INTO objects (identity_method, identity_confidence, created_at)"
        " VALUES ('exact_name', 'low', 'ora')"
    )
    archivio.execute(
        "UPDATE frames SET object_id = (SELECT MAX(id) FROM objects) WHERE id = ?", (frame,)
    )
    low_objects.rebuild(archivio)
    assert _written(archivio) == {}


def test_it_is_written_again_not_added(archivio):
    frame = _shot(archivio, "m-31", 10.0)
    low_objects.rebuild(archivio)
    archivio.execute("UPDATE pipeline_sky SET altitude_deg = 60.0 WHERE frame_id = ?", (frame,))
    low_objects.rebuild(archivio)
    assert _written(archivio) == {frame: (0, 0)}


def test_the_end_of_behind_s_round_writes_it(archivio):
    """Un'altezza riscritta senza che identify giri: la riscrive la fine del giro di Behind."""
    frame = _shot(archivio, "m-31", 10.0)
    behind._end_of_round(archivio, "2026-01-01T00:00:00Z")
    assert _written(archivio) == {frame: (1, 0)}


def test_a_round_of_identify_writes_it(archivio):
    """Identify sposta gli oggetti anche dal worker vecchio: a fine giro lo riscrive lui."""
    frame = _shot(archivio, None, 10.0)
    archivio.execute("UPDATE frames SET object_raw = 'M 31' WHERE id = ?", (frame,))
    mark_pending(archivio, frame)
    sky_solved(archivio, frame, *M31, scale=2.0, width=1.5, height=1.0)
    set_status(archivio, frame, StageName.NORMALIZE, StageStatus.DONE)
    corri(archivio)
    assert _written(archivio) == {frame: (1, 0)}
