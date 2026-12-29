"""Projects of the Solar system (docs/domini/sistema-solare.md, "Salvato in Progetti"): what the
Planner sends, what Progetti shows and the Planner opens again."""

from pydantic import BaseModel, ConfigDict, Field

from ..ephemeris.bodies import Body
from ..spine.body_frame import PlanetaryFilter, Zone
from .models_planner_body_frame import BodyMosaicIn, BodyShotIn


class SolarProjectIn(BodyShotIn):
    """Request to save a body as the Planner shows it: whole, on a rig of Attrezzatura. `at`: the
    instant the zone was drawn at."""

    model_config = ConfigDict(extra="forbid")

    body: Body
    rig_id: int
    mosaic: BodyMosaicIn | None = Field(
        None, description="Null: a single field. Kept for the Moon and the Sun alone."
    )


class SolarProjectEdit(SolarProjectIn):
    """Request to update a saved body with every choice as the Planner shows it now."""

    same_zone: bool = Field(
        default=False,
        description="The zone was not drawn again: the project keeps its own, `mosaic.zone` is not"
        " read. Behind the limb the zone shown is not the saved place.",
    )


class SolarMosaic(BaseModel):
    """The mosaic of a saved body."""

    overlap_pct: float
    whole: bool = Field(description="False: a zone drawn on it.")
    place: str | None = Field(
        description="What the middle of a zone of the Moon is called, IAU's name; null: no name,"
        " no zone, or the Sun."
    )


class SolarProjectRow(BaseModel):
    """A row of Progetti, group Sistema solare: no hours, no goal."""

    id: int
    body: Body
    rig_id: int | None = Field(description="Null when no rig has its key any more.")
    rig_title: str | None
    factor: float = Field(description="Reducer below 1, Barlow above; 1: none.")
    filter: PlanetaryFilter
    rotation_deg: float
    mosaic: SolarMosaic | None = Field(description="Null: a single field.")
    created_at: str


class SolarProjectDetail(SolarProjectRow):
    """One project, with its zone where it is on the disc at an instant: the Planner opens on it."""

    zone: Zone | None = Field(
        description="Arcsec from the disc's middle, x toward West and y toward South, North up;"
        " null: no zone."
    )


class SolarProjectList(BaseModel):
    """Answer of `GET /solar-projects`: last made first."""

    projects: list[SolarProjectRow]
