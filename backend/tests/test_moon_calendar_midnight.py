"""Issue #141, group 1: the Moon calendar takes the phase at the night's midnight
(`clock.midnight_of`, effemeridi.md), as Tonight and Nights, also on the clock-change nights."""

import pytest

from astrolog.clock import midnight_of, night_window
from astrolog.ephemeris import moon

TZ = "Europe/Rome"
# the nights the clocks change, 2020-2030: the half window is not midnight there
CHANGES = [
    *(f"{y}-03-{d}" for y, d in [(2020, 28), (2021, 27), (2022, 26), (2023, 25), (2024, 30)]),
    *(f"{y}-03-{d}" for y, d in [(2025, 29), (2026, 28), (2027, 27), (2028, 25), (2029, 24)]),
    *(f"{y}-10-{d}" for y, d in [(2020, 24), (2021, 30), (2022, 29), (2023, 28), (2024, 26)]),
    *(f"{y}-10-{d}" for y, d in [(2025, 25), (2026, 24), (2027, 30), (2028, 28), (2029, 27)]),
]


@pytest.mark.parametrize("night", CHANGES)
def test_the_calendar_phase_is_the_one_at_midnight(night: str) -> None:
    [said] = moon.calendar_nights([(night, *night_window(night, TZ))], 45.5, 11.5, 0.0)
    midnight = midnight_of(night, TZ)
    assert midnight is not None
    expected = moon.phase(midnight)
    assert (said.phase_key, said.illumination_pct) == (
        expected.phase_key,
        expected.illumination_pct,
    )
