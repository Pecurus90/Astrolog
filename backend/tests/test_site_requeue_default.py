"""Un sito spostato senza cambiare fuso rimette in coda solo le notti che l'app gli aveva dato: una
notte dichiarata e' una risposta, e resta (`spine/site_requeue.py`, `requeue_nights_of`). Un
ripristino che sposta un sito fa lo stesso giro (#113)."""

import pytest

from astrolog.spine import backup, site_requeue
from group_bench import corri, notte_di, prepara, stato
from test_group_stage import _declared_at_shelter


@pytest.fixture
def archivio(conn):
    return prepara(conn)


def test_a_site_moved_in_its_own_zone_leaves_its_declared_nights(archivio):
    rifugio, f = _declared_at_shelter(archivio, "2024-05-18T11:00:00Z")
    site_requeue.requeue_nights_of(archivio, rifugio)
    assert stato(archivio, f) == ("done", None)


def _rifugio_dal_file(lat, lon):
    return {"version": backup.VERSION, "sites": [
        {"name": "Rifugio", "latitude": lat, "longitude": lon, "is_default": 0},
    ]}  # fmt: skip


def test_a_restore_that_moves_a_site_to_another_zone_cuts_its_nights_again(archivio):
    """#113: il ripristino che porta il sito a New York rimette in coda anche la notte
    dichiarata, come `PATCH /sites/{id}`; la notte rifatta ha il fuso nuovo."""
    rifugio, f = _declared_at_shelter(archivio, "2024-05-18T11:00:00Z")  # Roma 13:00
    backup.restore(archivio, _rifugio_dal_file(40.71, -74.0))
    assert stato(archivio, f)[0] != "done"
    corri(archivio)
    notte = notte_di(archivio, f)
    assert (notte["night_date"], notte["site_id"]) == ("2024-05-17", rifugio)


def test_a_restore_that_leaves_a_site_where_it_was_requeues_nothing(archivio):
    rifugio, f = _declared_at_shelter(archivio, "2024-05-18T11:00:00Z")
    lat, lon = archivio.execute(
        "SELECT latitude, longitude FROM sites WHERE id = ?", (rifugio,)
    ).fetchone()
    backup.restore(archivio, _rifugio_dal_file(lat, lon))
    assert stato(archivio, f) == ("done", None)
