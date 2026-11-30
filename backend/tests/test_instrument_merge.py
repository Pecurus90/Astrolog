"""L'unione di due grafie di una camera (`api/instrument_answer.py`, `merge`): quali frame tornano a
`normalize` quando la camera tenuta cambia colore o pixel, e con l'ora dell'unione. L'archivio e'
quello sintetico: ATR2600M ha un frame, ATR2600M(USB2.0) sette, tutti col pixel nei file (3,76)."""

import pytest

from astrolog.api import instrument_answer
from astrolog.db.connect import connect
from conftest import by_name, correct, gear

ADESSO = "2001-02-03T04:05:06.000Z"


@pytest.fixture
def camere(client):
    pezzi = gear(client)["instruments"]
    tenuta = by_name(pezzi, "ATR2600M(USB2.0)")["id"]
    assorbita = by_name(pezzi, "ATR2600M")["id"]
    with connect(client.app.state.db_path) as conn:
        sue = [
            r[0]
            for r in conn.execute(
                "SELECT f.id FROM frames f JOIN rigs r ON r.id = f.rig_id WHERE r.camera_id = ?"
                " ORDER BY f.id",
                (tenuta,),
            )
        ]
        (spostata,) = [
            r[0] for r in conn.execute("SELECT id FROM frames WHERE instrument_raw = 'ATR2600M'")
        ]
    return client, tenuta, assorbita, sue, spostata


def _unisci(client, assorbita, tenuta, *senza_pixel):
    with connect(client.app.state.db_path) as conn:
        for frame_id in senza_pixel:
            conn.execute("UPDATE frames SET pixel_size_um = NULL WHERE id = ?", (frame_id,))
        return conn, instrument_answer.merge(conn, assorbita, tenuta, ADESSO)


def _ora(conn, frame_id):
    sql = "SELECT updated_at FROM frame_stages WHERE frame_id = ? AND stage = 'normalize'"
    return conn.execute(sql, (frame_id,)).fetchone()[0]


def test_a_merge_that_makes_the_kept_camera_colour_redoes_all_its_frames(camere):
    client, tenuta, assorbita, sue, spostata = camere
    correct(client, assorbita, camera_type="color")
    _, rifatti = _unisci(client, assorbita, tenuta)
    assert rifatti == {*sue, spostata}


def test_a_merge_into_a_camera_already_colour_redoes_only_the_moved_frame(camere):
    client, tenuta, assorbita, _, spostata = camere
    correct(client, tenuta, camera_type="color")
    _, rifatti = _unisci(client, assorbita, tenuta)
    assert rifatti == {spostata}


def test_a_pixel_unchanged_leaves_the_kept_frames_without_one_alone(camere):
    client, tenuta, assorbita, sue, spostata = camere
    _, rifatti = _unisci(client, assorbita, tenuta, sue[0])
    assert rifatti == {spostata}


def test_a_pixel_the_merge_changes_redoes_the_frames_that_lack_one(camere):
    client, tenuta, assorbita, sue, spostata = camere
    correct(client, assorbita, pixel_size_um=2.9)
    conn, rifatti = _unisci(client, assorbita, tenuta, sue[0])
    assert rifatti == {sue[0], spostata}
    assert (_ora(conn, sue[0]), _ora(conn, spostata)) == (ADESSO, ADESSO)


def test_the_moved_frame_without_a_pixel_reads_the_kept_one_at_the_merge_hour(camere):
    client, tenuta, assorbita, _, spostata = camere
    conn, rifatti = _unisci(client, assorbita, tenuta, spostata)
    assert rifatti == {spostata}
    assert _ora(conn, spostata) == ADESSO
