"""The Planner's setups (planner.md, "Il setup"): a rig's written numbers or a trial one through
`rig_numbers`; the forecast seeing over the object's visible hours."""

import json
import sqlite3
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from ..db import config
from ..levels import IDEAL_LOW_PX, SamplingClass, sampling_of
from ..site_of import home_site
from ..units import ARCSEC_PER_RAD_PER_1000
from . import planner_frame, project_tonight
from .planner_list import SkyState
from .planner_object import Card
from .rig_numbers import RigCard, numbers

# A rig's written Gear numbers and its focal in mm.
_RIG = """
SELECT n.numbers_json, r.focal_mm FROM gear_numbers AS n JOIN rigs AS r ON r.id = n.subject_id
WHERE n.subject = 'rig' AND n.subject_id = ?
"""


@dataclass(frozen=True, slots=True)
class Trial:
    """Only to look: never saved (planner.md:89)."""

    focal_mm: float
    factor: float  # reducer below 1, Barlow above
    pixel_um: float
    width_px: int
    height_px: int
    aperture_mm: float | None


@dataclass(frozen=True, slots=True)
class Setup:
    """A setup the planner compares: focal, field, scale, the seeing it suits, focal ratio."""

    rig_id: int | None  # None: the trial setup
    name: str | None
    focal_mm: float
    width_deg: float
    height_deg: float
    scale_arcsec_px: float
    seeing_from: float
    seeing_to: float
    focal_ratio: float | None


class NoFieldError(LookupError):
    """The rig lacks a datum of its field or scale: the page says which in Attrezzatura."""

    def __init__(self, rig_id: int | None, missing: str | None) -> None:
        """`missing`: the datum as the rig's numbers name it, `camera` for the piece itself."""
        super().__init__(rig_id)
        self.missing = missing


def _setup(rig_id: int | None, name: str | None, focal: float, n: dict[str, Any]) -> Setup:
    """A Planner setup from a rig's numbers: field, scale, seeing range, focal ratio; NoFieldError
    if field or scale is missing."""
    field, sampling = n.get("field", {}), n.get("sampling", {})
    if None in (field.get("width"), field.get("height"), sampling.get("value")):
        gap = field.get("missing") or sampling.get("missing") or {}
        raise NoFieldError(rig_id, gap.get("field") or gap.get("kind"))
    return Setup(
        rig_id, name, focal, field["width"], field["height"], sampling["value"],
        sampling["seeing_from"], sampling["seeing_to"], n.get("focal_ratio", {}).get("value"),
    )  # fmt: skip


def rig_setup(conn: sqlite3.Connection, rig_id: int) -> Setup | None:
    """None: no such rig. NoFieldError: no field or scale written."""
    row = conn.execute(_RIG, (rig_id,)).fetchone()
    if row is None:
        return None
    if row[1] is None:
        raise NoFieldError(rig_id, "focal_mm")
    n = json.loads(row[0])
    return _setup(rig_id, (n.get("label") or {}).get("name"), row[1], n)


def trial_setup(t: Trial) -> Setup:
    """The trial setup's numbers from typed focal, reducer or Barlow factor, pixel and sensor."""
    focal = t.focal_mm * t.factor
    camera = {"pixel_size_um": t.pixel_um, "width_px": t.width_px, "height_px": t.height_px}
    optics = None if t.aperture_mm is None else {"aperture_mm": t.aperture_mm}
    return _setup(None, None, focal, numbers(RigCard(focal, optics=optics, camera=camera)))


class SeeingState(StrEnum):
    """Whether the seeing is known for a setup's judgment, or why not: no sky, not visible, no
    key, or no forecast for the visible hours."""

    KNOWN = "known"
    NO_SKY = "no_sky"  # no home site, or the sky round has not written yet
    NOT_VISIBLE = "not_visible"  # "nessuna ora visibile: niente seeing per il giudizio"
    NO_KEY = "no_key"  # "Giudizio col seeing previsto: serve la chiave Meteoblue."
    NO_FORECAST = "no_forecast"  # the key, but no seeing for those hours


def sky_seeing(conn: sqlite3.Connection, card: Card) -> tuple[float | None, SeeingState]:
    """The card's night, even a stale one: window and forecast of the same night."""
    site = home_site(conn)
    if site is None or card.state not in (SkyState.READY, SkyState.STALE) or card.night is None:
        return None, SeeingState.NO_SKY
    if card.window is None:
        return None, SeeingState.NOT_VISIBLE
    if not config.read(conn).meteoblue_key:
        return None, SeeingState.NO_KEY
    value = planner_frame.seeing(
        project_tonight.forecast_hours(conn, site.id, card.night), card.window
    )
    return (None, SeeingState.NO_FORECAST) if value is None else (value, SeeingState.KNOWN)


@dataclass(frozen=True, slots=True)
class Sampling:
    """A setup's sampling against the seeing: its class, the scale at bin 2, the largest fit
    pixel."""

    seeing_class: SamplingClass | None  # only with the seeing
    bin2_scale: float  # "con bin 2 x 2, {s} arcsec/px" (planner.md:218)
    pixel_max_um: float | None  # "pixel fino a {p} um con questa focale" (planner.md:220-221)


def sampling(setup: Setup, seeing: float | None) -> Sampling:
    """The setup's sampling judgement: class against the seeing, bin 2 scale, largest pixel in um
    for this focal (the seeing over `IDEAL_LOW_PX` pixels, the ideal's lower edge)."""
    if seeing is None:
        return Sampling(None, 2 * setup.scale_arcsec_px, None)
    return Sampling(
        sampling_of(setup.seeing_from, setup.seeing_to, seeing),
        2 * setup.scale_arcsec_px,
        seeing / IDEAL_LOW_PX * setup.focal_mm / ARCSEC_PER_RAD_PER_1000,
    )
