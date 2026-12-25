"""L'aggancio di un blocco trascinato al cambio del vicino (tavola v97 392), dai due lati."""

import datetime as dt

import pytest

from astrolog.spine import night_plan
from astrolog.spine.night_plan import Block
from test_api_night_plan import _notte_finta, _ora

VICINO = Block("8.0.0", "oggetto", 8, 0, _ora(21, 0), _ora(22, 0))
ORA = dt.timedelta(hours=1)


@pytest.mark.parametrize(
    "inizio, attaccato",
    [
        (_ora(22, 28), _ora(22, 20)),  # otto minuti dopo il cambio: ancora
        (_ora(22, 12), _ora(22, 20)),
        (_ora(22, 29), _ora(22, 29)),
        (_ora(19, 48), _ora(19, 40)),  # finisce otto minuti dopo l'inizio del cambio
        (_ora(19, 32), _ora(19, 40)),
        (_ora(19, 31), _ora(19, 31)),
    ],
)
def test_a_dragged_block_lands_on_the_change_whole(inizio, attaccato):
    n = _notte_finta((7, 0, False), (8, 0, False))
    assert n.timing.change_s == 20 * 60
    assert night_plan._snapped(n, [VICINO], inizio, inizio + ORA) == (attaccato, attaccato + ORA)
