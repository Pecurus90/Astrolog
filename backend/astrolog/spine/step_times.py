"""How long each step of a setup's night takes, measured by the plugin (notte-col-plugin.md par. 8):
the value the plan counts on in an empty field, and whether a written one is far from it."""

import math
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from statistics import median_low

# The share of the last nights the value covers.
_COVERED = 0.9  # [P docs/domini/notte-col-plugin.md par. 8: replayed on 10 real nights]
# A night this many times the middle one is an accident (clouds, a lost star), not the setup.
_ACCIDENT = 3  # [M docs/domini/notte-col-plugin.md par. 8: 10 nights, 95 s at most and one 869]
# With this many real nights the trial's sequence no longer counts.
_REAL_ENOUGH = 3  # [T] as many as the guiding limit asks before it speaks
# A written number is far from the measured past both: a share of it, and seconds.
_FAR_SHARE, _FAR_S = 0.25, 2  # [T] night to night it moves less; the flip is known to 2 s

# A setup's measured times.
_READ = "SELECT field, seconds, nights FROM rig_step_times WHERE rig_key = ?"
# One of them, over the last.
_WRITE = "INSERT OR REPLACE INTO rig_step_times (rig_key, field, seconds, nights) VALUES (?,?,?,?)"


@dataclass(frozen=True, slots=True)
class StepTime:
    """A step's time in whole seconds and the real nights behind it; 0: the trial's alone."""

    seconds: int
    nights: int

    def far_from(self, written: float | None) -> bool:
        """Whether a number the user wrote is far enough to say it; nothing written is not."""
        if written is None:
            return False
        off = abs(written - self.seconds)
        return off > _FAR_S and off > _FAR_SHARE * self.seconds


def of_nights(real: Sequence[float], trial: float | None) -> StepTime | None:
    """From each night's mean, as the plan multiplies the time by its times: what 9 nights in 10
    stay within, accidents apart; the worst with fewer. None: nothing measured."""
    nights = [*real]
    if trial is not None and len(real) < _REAL_ENOUGH:
        nights.append(trial)
    if not nights:
        return None
    most = _ACCIDENT * median_low(nights)
    usual = sorted(n for n in nights if n <= most)
    seconds = usual[math.ceil(_COVERED * len(usual)) - 1]
    return StepTime(math.ceil(round(seconds, 3)), len(real))


def read(conn: sqlite3.Connection, rig_key: str) -> dict[str, StepTime]:
    """The setup's measured times by field of its night."""
    return {r[0]: StepTime(r[1], r[2]) for r in conn.execute(_READ, (rig_key,))}


def write(conn: sqlite3.Connection, rig_key: str, field: str, time: StepTime | None) -> None:
    """Caller's transaction. The field's time; None: no longer measured."""
    if time is None:
        conn.execute("DELETE FROM rig_step_times WHERE rig_key = ? AND field = ?", (rig_key, field))
    else:
        conn.execute(_WRITE, (rig_key, field, time.seconds, time.nights))
