"""I bordi della notte sulla griglia di 5 minuti (`night_compose.bounds`): dopo i passi dell'avvio e
un cambio, fino all'ultima posa salvata 2 minuti prima della fine."""

import datetime as dt
from types import SimpleNamespace

import pytest

from astrolog.spine.night_compose import Timing, bounds
from astrolog.spine.night_sky import NightSky

MEZZOGIORNO = dt.datetime(2026, 12, 12, 12, tzinfo=dt.UTC)
GRIGLIA = [MEZZOGIORNO + dt.timedelta(minutes=5 * i) for i in range(289)]  # noon to noon
SERA = SimpleNamespace(at=MEZZOGIORNO + dt.timedelta(hours=6))  # slot 72
ALBA = SimpleNamespace(at=MEZZOGIORNO + dt.timedelta(hours=18))  # slot 216


def _bordi(avvio, fine, minuti):
    frame = SimpleNamespace(start=avvio, end=fine)
    sky = NightSky(frame, GRIGLIA, [], None, None, None, 0.0)  # type: ignore[arg-type]
    return bounds(sky, Timing(minuti * 60, 300, 0, ()))


@pytest.mark.parametrize(
    ("minuti", "primo"),
    [
        (0, 73),
        (10, 75),  # exactly on the grid: that slot
        (11, 76),  # one minute more: the next one
        (1200, 288),  # longer than the day: the grid's last, past the end, so no slot
    ],
)
def test_the_first_slot_comes_after_the_start_steps_and_a_change(minuti, primo):
    assert _bordi(SERA, ALBA, minuti) == (primo, 215)


@pytest.mark.parametrize(("avvio", "fine"), [(None, None), (SERA, None), (None, ALBA)])
def test_a_night_without_an_edge_has_no_bounds(avvio, fine):
    assert _bordi(avvio, fine, 0) is None
