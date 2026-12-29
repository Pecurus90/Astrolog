"""A body in a setup's field (docs/domini/sistema-solare.md, "Nel campo del setup"). Plane: North
up, East left; x toward West, y toward South, in arcsec from the middle of the disc."""

from dataclasses import astuple

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

from ..spine.body_frame import CriticalRatio, Panels, PlanetaryFilter, Point, Zone
from ..spine.project_panels import OVERLAP_START_PCT
from ..units import ARCSEC_PER_DEG
from .models_planner_frame import OneSetupIn


class BodyMosaicIn(BaseModel):
    """The mosaic of the Moon or of the Sun."""

    model_config = ConfigDict(extra="forbid")

    zone: Zone | None = Field(None, description="Null: the whole body, the Moon where it is lit.")
    overlap_pct: float = Field(OVERLAP_START_PCT, ge=0, le=50)  # [D tavola v139 PlannerSolare2]

    @field_validator("zone")
    @classmethod
    def _near(cls, zone: Zone | None) -> Zone | None:
        """Within a degree of the disc's middle: a zone is drawn on the body."""
        if zone is not None and not all(abs(v) <= ARCSEC_PER_DEG for v in astuple(zone)):
            raise ValueError("the zone leaves the body")
        return zone


class BodyShotIn(BaseModel):
    """How a body is shot, behind whatever setup: to look at it and to save it."""

    at: AwareDatetime | None = Field(None, description="The instant, with its offset; null: now.")
    # [D tavola v139 PlannerSolare2: up to 5] and down to any reducer
    factor: float = Field(
        1.0,
        ge=0.2,
        le=5,
        description="Reducer below 1, Barlow above, in front of the setup's own.",
    )
    filter: PlanetaryFilter = PlanetaryFilter.NONE
    rotation_deg: float = Field(
        0.0,
        ge=0,
        lt=360,  # [T] one turn, as the deep sky's
        description="From North through East.",
    )


class BodyFrameIn(BodyShotIn, OneSetupIn):
    """Request to frame a body: one setup, vera or di prova, its Barlow, filter and angle."""

    mosaic: BodyMosaicIn = Field(
        BodyMosaicIn(zone=None, overlap_pct=OVERLAP_START_PCT),
        description="Read for the Moon and the Sun alone.",
    )


class BodyFilter(BaseModel):
    """A filter to choose and the wavelength its critical ratio is computed on."""

    key: PlanetaryFilter
    wavelength_nm: int


class PlannerBodyFrame(BaseModel):
    """Answer of `POST /planner/bodies/{body}/frame`: numbers and shapes, computed."""

    rig_id: int | None
    name: str | None = Field(description="Null: the trial setup.")
    focal_mm: float = Field(description="With the Barlow or the reducer, as all that follows.")
    pixel_um: float
    focal_ratio: float | None = Field(description="Null: no aperture written.")
    scale_arcsec_px: float
    width_arcsec: float
    height_arcsec: float
    field: list[Point] = Field(description="The sensor on the body, four corners, at the angle.")
    diameter_px: float
    fits: bool = Field(
        description="The whole body in the short side, Saturn with its rings: at any angle."
    )
    critical: CriticalRatio
    longest_clip_s: int | None = Field(
        description="Until the middle of the disc moves by a pixel; Mars, Jupiter and Saturn."
    )
    km_per_px: float | None = Field(description="In the middle of the disc; the Moon and the Sun.")
    mosaic: Panels | None = Field(description="The Moon and the Sun; null for a planet.")
    filters: list[BodyFilter]
