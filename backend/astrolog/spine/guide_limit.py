"""The guiding limit of a setup (notte-col-plugin.md par. 6): its picture with perfect guiding, how
much guiding may widen it, and the guide RMS where N.I.N.A. stops a frame."""

import math
import sqlite3
from collections import defaultdict

from ..db.replace_table import replace_rows
from ..db.transaction import transaction
from ..units import median_of
from . import announced_frames

# How much wider guiding may make the stars than the same picture guided perfectly, per cent.
LOSS_PCT = 30  # [P docs/domini/notte-col-plugin.md par. 6: each setup can change it]
# Guide steps before the limit looks: with 15 an early swing stops frames that would end well.
MIN_POINTS = 30  # [M docs/domini/notte-col-plugin.md par. 6: 711 frames replayed]
# Star FWHM per arcsec of total guide RMS, the error even on the two axes: 2 sqrt(2 ln 2) / sqrt(2).
FWHM_PER_RMS = 2 * math.sqrt(math.log(2))  # [C en.wikipedia.org/wiki/Full_width_at_half_maximum]
# An automatic limit is never under these, arcsec and times the usual guiding: good nights go on.
_LOWEST, _OVER_USUAL = 0.8, 1.5  # [D the plugin's docs/ACCORDO.md, "limite_guida"]
# Nor over this, arcsec.
_HIGHEST = 3.0  # [D the plugin's docs/ACCORDO.md, "limite_guida"]
# The last nights of a setup that count, one vote each.
_NIGHTS = 10  # [D the plugin's research "perdita accettata", par. 2]
# Nights under which the setup is not known.
_FEWEST_NIGHTS = 3  # [D the plugin's research "perdita accettata", par. 2]
# Measured frames that make a night.
_FEWEST_FRAMES = 5  # [D the plugin's docs/ASTROLOG-IN-ATTESA.md par. 1]
# Exposure, seconds, under which guiding has no time to drift.
_SHORTEST_S = 60  # [D the plugin's research "perdita accettata", par. 2]

# The derived table's columns, as `rebuild` writes them.
_COLUMNS = ("rig_id", "perfect_fwhm_arcsec", "guide_rms_arcsec", "nights")
# One setup's perfect picture and usual guiding.
_READ = "SELECT perfect_fwhm_arcsec, guide_rms_arcsec FROM rig_guide WHERE rig_id = ?"


def rebuild(conn: sqlite3.Connection) -> None:
    """Every setup again, from the frames whose stars and guiding are both known."""
    nights: dict[tuple[int, str], list[tuple[float, float]]] = defaultdict(list)
    for rig_id, night, fwhm, rms in announced_frames.guided(conn, _SHORTEST_S):
        # guiding wider than the stars: 0, the median carries it
        alone = math.sqrt(max(fwhm**2 - (FWHM_PER_RMS * rms) ** 2, 0.0))
        nights[rig_id, night].append((alone, rms))
    by_rig: dict[int, list[tuple[float, float]]] = defaultdict(list)
    for (rig_id, _), frames in sorted(nights.items(), reverse=True):  # the last night first
        if len(frames) >= _FEWEST_FRAMES and len(by_rig[rig_id]) < _NIGHTS:
            by_rig[rig_id].append(
                (median_of([f for f, _ in frames]), median_of([g for _, g in frames]))
            )
    rows = [
        (rig_id, perfect, median_of([g for _, g in said]), len(said))
        for rig_id, said in by_rig.items()
        if len(said) >= _FEWEST_NIGHTS and (perfect := median_of([f for f, _ in said])) > 0
    ]
    with transaction(conn):
        replace_rows(conn, "rig_guide", _COLUMNS, rows)


def limit_arcsec(perfect_fwhm: float, usual_rms: float, loss_pct: float) -> float:
    """The total guide RMS that widens the perfect picture by the loss, inside its bounds."""
    rms = _widening_rms(perfect_fwhm, loss_pct)
    return round(min(max(rms, _least(usual_rms)), _HIGHEST), 2)


def _widening_rms(perfect_fwhm: float, loss_pct: float) -> float:
    """The guide RMS that widens the perfect picture by the loss, bounds apart."""
    return perfect_fwhm * math.sqrt((1 + loss_pct / 100) ** 2 - 1) / FWHM_PER_RMS


def _least(usual_rms: float) -> float:
    """The lowest automatic limit of a setup with this usual guiding."""
    return max(_OVER_USUAL * usual_rms, _LOWEST)


def at_least(conn: sqlite3.Connection, rig_id: int, loss_pct: float | None) -> bool:
    """Whether the automatic limit is the lowest one, not what the loss asks: the card says it."""
    row = conn.execute(_READ, (rig_id,)).fetchone()
    loss = LOSS_PCT if loss_pct is None else loss_pct
    return row is not None and _widening_rms(row[0], loss) < _least(row[1])


def automatic(conn: sqlite3.Connection, rig_id: int, loss_pct: float | None) -> dict[str, float]:
    """What the setup's two empty fields stand for; no limit without enough nights."""
    out: dict[str, float] = {"guide_loss_pct": LOSS_PCT}
    row = conn.execute(_READ, (rig_id,)).fetchone()
    if row is None:
        return out
    loss = LOSS_PCT if loss_pct is None else loss_pct
    return {**out, "guide_limit_arcsec": limit_arcsec(row[0], row[1], loss)}
