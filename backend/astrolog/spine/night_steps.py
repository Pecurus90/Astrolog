"""The finished steps of the night with their durations, as the N.I.N.A. plugin sends them
(notte-col-plugin.md par. 8): the last nights are kept, and each arrival writes the setup's time."""

import math
import sqlite3
from collections import defaultdict
from dataclasses import dataclass, replace
from statistics import fmean

from ..db.keep_once import keep_once
from ..db.replace_table import replace_rows
from ..site_of import night_said
from . import rigs, step_times
from .step_times import StepTime

# A slew with its centring, as the plugin writes it; between a mosaic's panels too.
_SLEW = "puntamento"
# The field of the setup's night each step measures, by the plugin's word. Warming and flats are not
# here: they come after the last frame and move nothing of the plan.
_FIELDS = {
    _SLEW: "slew_s",
    "autofocus": "focus_s",
    "cambio_filtro": "filter_s",
    "dither": "dither_s",
    "flip": "flip_s",
    "unpark": "unpark_s",
    "park": "park_s",
    "apertura_tetto": "open_s",
    "chiusura_tetto": "close_s",
}
# A slew inside the setup's own field: from a mosaic's panel to the next.
_PANEL_FIELD = "panel_s"

# Nights of a step that count, the setup's last ones; of the trial's sequences, the last one.
_NIGHTS, _TRIALS = 10, 1  # [T] ten as the guiding limit's; a trial before the last is out of date
# Older nights of a step than its last ones.
_FORGET = """
DELETE FROM night_steps WHERE rig_key = :key AND step = :step AND trial = :trial
AND night_date NOT IN (
  SELECT DISTINCT night_date FROM night_steps
  WHERE rig_key = :key AND step = :step AND trial = :trial
  ORDER BY night_date DESC LIMIT :nights)
"""
# A step's durations.
_KEPT = (
    "SELECT trial, night_date, duration_s, distance_deg FROM night_steps"
    " WHERE rig_key = ? AND step = ?"
)


@dataclass(frozen=True, slots=True, kw_only=True)
class NightStep:
    """One finished step, its fields the table's columns; None: the plugin did not say it."""

    id: str
    rig_key: str | None = None  # from the setup's id, on arrival
    night_date: str | None = None
    step: str | None = None
    started_at: str | None = None
    duration_s: float | None = None
    attempts: int | None = None
    distance_deg: float | None = None
    filter_name: str | None = None
    filter_from: str | None = None
    trial: bool = False
    arrived_at: str


def arrive(conn: sqlite3.Connection, setup_id: int | None, said: NightStep) -> bool:
    """Caller's transaction. Keeps the step and writes its setup's time; `False`: already there, or
    of no use without a setup of AstroLog, a night, a name and a duration."""
    key = next((k for k, r in rigs.rigs_with_keys(conn) if r["id"] == setup_id), None)
    night = night_said(conn, said.night_date, said.started_at)
    # its columns take no null: a step without one of these is not kept
    if not keep_once(conn, "night_steps", replace(said, rig_key=key, night_date=night)):
        return False
    assert key is not None
    assert said.step is not None
    for field, time in _times(conn, key, said.step).items():
        step_times.write(conn, key, field, time)
    return True


def follow(conn: sqlite3.Connection) -> None:
    """Every setup's times again, with the rigs' numbers: steps came back from a backup, went to
    another setup's name, or a rig's field changed."""
    steps = conn.execute("SELECT DISTINCT rig_key, step FROM night_steps").fetchall()
    rows = [
        (key, field, time.seconds, time.nights)
        for key, step in steps
        for field, time in _times(conn, key, step).items()
        if time is not None
    ]
    replace_rows(conn, "rig_step_times", ("rig_key", "field", "seconds", "nights"), rows)


def _times(conn: sqlite3.Connection, key: str, step: str) -> dict[str, StepTime | None]:
    """Forgets the step's old nights; the time of its field, or of a slew's two."""
    for trial, nights in ((0, _NIGHTS), (1, _TRIALS)):
        conn.execute(_FORGET, {"key": key, "step": step, "trial": trial, "nights": nights})
    if step not in _FIELDS:
        return {}
    across = _across_deg(conn, key) if step == _SLEW else None
    found: dict[str, dict[tuple[int, str], list[float]]] = {_FIELDS[step]: defaultdict(list)}
    if step == _SLEW:
        found[_PANEL_FIELD] = defaultdict(list)
    for trial, night, duration, distance in conn.execute(_KEPT, (key, step)):
        near = across is not None and distance is not None and distance <= across
        found[_PANEL_FIELD if near else _FIELDS[step]][trial, night].append(duration)
    out: dict[str, StepTime | None] = {}
    for field, by_night in found.items():
        trials = [fmean(v) for (trial, _), v in by_night.items() if trial]
        real = [fmean(v) for (trial, _), v in by_night.items() if not trial]
        out[field] = step_times.of_nights(real, trials[0] if trials else None)
    return out


def _across_deg(conn: sqlite3.Connection, key: str) -> float | None:
    """The diagonal of the setup's field: the next panel is never further. None: not known."""
    rig = dict(rigs.rigs_with_keys(conn)).get(key)
    field = None if rig is None else rigs.written_field(conn, rig["id"])
    return None if field is None else math.hypot(*field)
