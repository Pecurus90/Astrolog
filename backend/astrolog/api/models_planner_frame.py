"""The object in the field (planner.md, "Il setup", "La carta", "I giudizi"): shapes and judgements
ready for the screen. Plane: North up, East left; x toward West, y toward South, in arcmin."""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..levels import SamplingClass
from ..spine.planner_frame import Fit
from ..spine.planner_setups import SeeingState
from ..spine.project_panels import MOSAIC_MAX, OVERLAP_START_PCT
from ..vocab.sensors import Use

Point = tuple[float, float]


class TrialIn(BaseModel):
    """Only to look: never saved."""

    model_config = ConfigDict(extra="forbid")

    focal_mm: float = Field(gt=0, le=20000)  # [T] past any amateur focal
    factor: float = Field(1.0, gt=0, le=5, description="Reducer below 1, Barlow above.")  # [T]
    pixel_um: float = Field(gt=0, le=50)  # [T]
    width_px: int = Field(gt=0, le=100000)  # [T]
    height_px: int = Field(gt=0, le=100000)  # [T]
    aperture_mm: float | None = Field(
        None,
        gt=0,
        le=5000,  # [T] past any amateur aperture
        description="Null: no focal ratio.",
    )


class OneSetupIn(BaseModel):
    """A request on one setup: a rig of Attrezzatura or a trial one."""

    model_config = ConfigDict(extra="forbid")

    rig_id: int | None = None
    trial: TrialIn | None = Field(None, description="Instead of `rig_id`.")

    @model_validator(mode="after")
    def _one_setup(self) -> Self:
        """Refuses a request with both `rig_id` and `trial`, or with neither."""
        if (self.rig_id is None) == (self.trial is None):
            raise ValueError("serve rig_id oppure trial, uno solo")
        return self


class FrameIn(BaseModel):
    """Request to frame an object: rigs or a trial setup, angle, mosaic grid, centre, altitude."""

    model_config = ConfigDict(extra="forbid")

    rigs: list[int] = Field(
        [],
        max_length=2,  # [D tavola v84 Planner:949: a second setup, dashed]
        description="Attrezzatura's rigs, the second dashed (planner.md:100).",
    )
    trial: TrialIn | None = Field(None, description="Drawn first, before the rigs.")
    rotation_deg: float = Field(
        0.0,
        ge=0,
        lt=360,  # [T] one turn; the page shows it modulo 180 (planner.md:115)
        description="From North through East.",
    )
    cols: int = Field(1, ge=1, le=MOSAIC_MAX)
    rows: int = Field(1, ge=1, le=MOSAIC_MAX)
    # [C N.I.N.A. Framing Assistant: overlapPercentage = 0.2], home OVERLAP_START_PCT
    overlap_pct: float = Field(OVERLAP_START_PCT, ge=0, le=90)
    ra_deg: float | None = Field(
        None,
        ge=0,
        lt=360,  # [T] the sphere
        description="Field centre; null: the object.",
    )
    dec_deg: float | None = Field(None, ge=-90, le=90)  # [T] the sphere
    altitude_deg: int | None = Field(
        None,
        ge=0,
        le=90,  # [T] as RANGES planner_alt_deg in db/config.py
        description="For the seeing's hours; null: the Impostazioni's.",
    )


class SamplingOut(BaseModel):
    """A setup's sampling: class against the seeing, binned scale, largest fitting pixel."""

    seeing_class: SamplingClass | None = Field(
        description="Against the forecast seeing (ADR 0021); null without it."
    )
    bin2_scale: float = Field(description="Arcsec per pixel binned 2 x 2.")
    pixel_max_um: float | None = Field(
        description="Largest pixel that samples the seeing at half, at this focal."
    )


class SetupFrame(BaseModel):
    """One setup's field on the object: sizes, scale, focal, fit, panel corners, sampling."""

    rig_id: int | None = Field(description="Null: the trial setup.")
    name: str | None
    width_deg: float = Field(description="One panel.")
    height_deg: float
    total_width_deg: float = Field(description="The mosaic's whole field.")
    total_height_deg: float
    scale_arcsec_px: float
    focal_ratio: float | None
    focal_mm: float = Field(description="With the reducer or Barlow: 'Virtuale {f} mm'.")
    fit: Fit = Field(description="At the angle and centre asked; `fits_rotated`: another angle.")
    panels: list[list[Point]] = Field(description="Four corners each, panel 1 first, row by row.")
    sampling: SamplingOut


class PlannerFrame(BaseModel):
    """Answer of `POST /planner/object/{key}/frame`: the object's outline, each setup's field."""

    outline: list[Point] = Field(
        description="The object's ellipse, a circle of the major without an angle; empty "
        "without a size."
    )
    seeing_arcsec: float | None = Field(
        description="Mean forecast over the visible hours tonight, as Meteo (planner.md:176)."
    )
    seeing_state: SeeingState
    setups: list[SetupFrame]
    mosaic_max: int = Field(
        default=MOSAIC_MAX,
        description="Panels a side the mosaic stepper reaches, as cols and rows take.",
    )


class SensorOut(BaseModel):
    """A sensor for the trial setup: pixel size and count, sensor size, colour, source page."""

    id: str
    name: str = Field(description="The sensor, never a camera brand (planner.md, Il setup).")
    pixel_um: float
    width_px: int
    height_px: int
    width_mm: float = Field(description="Derived from pixel and count.")
    height_mm: float
    color: Literal["mono", "color", "both"] | None = Field(
        description="Mono, colour or both among the cameras; null: no maker says."
    )
    url: str = Field(description="The maker's page the row was checked on.")


class SensorGroup(BaseModel):
    """The sensors of one use as their makers declare it, largest first; `other`: none declared."""

    use: Use = Field(description="Declared by the makers; `other`: none declared.")
    sensors: list[SensorOut] = Field(description="Largest first.")


class SensorList(BaseModel):
    """Answer of `GET /planner/sensors`: the sensors to pick a trial setup from, grouped by use."""

    groups: list[SensorGroup] = Field(description="The use asked first; empty groups left out.")
