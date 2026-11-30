"""Un sito spostato senza cambiare fuso rimette in coda solo le notti che l'app gli aveva dato: una
notte dichiarata e' una risposta, e resta (`spine/site_requeue.py`, `requeue_nights_of`)."""

import pytest

from astrolog.spine import site_requeue
from group_bench import prepara, stato
from test_group_stage import _declared_at_shelter


@pytest.fixture
def archivio(conn):
    return prepara(conn)


def test_a_site_moved_in_its_own_zone_leaves_its_declared_nights(archivio):
    rifugio, f = _declared_at_shelter(archivio, "2024-05-18T11:00:00Z")
    site_requeue.requeue_nights_of(archivio, rifugio)
    assert stato(archivio, f) == ("done", None)
