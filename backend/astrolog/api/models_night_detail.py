"""A night for its window (`docs/domini/notti.md`, *Tutto della notte*): the Nights page's row and
what only the window shows, ready for the screen."""

from typing import Literal

from pydantic import BaseModel, Field

from .models_counts import Counted
from .models_gear import RigPart
from .models_nights import Night


class NightRig(Counted):
    """A setup that took the night: as the Gear page names it, with that night's frames."""

    id: int
    name: str | None = Field(description="The name you gave it, if you gave it one.")
    title: str = Field(
        description="Its one name, as the Gear page gives it: yours, else optics and camera short "
        'joined by a middle dot, "?" for the missing one.'
    )
    optics: str | None
    camera: str | None
    focal_mm: float | None
    scale_arcsec_px: float | None = Field(description="Measured on its solved frames, median.")
    width_deg: float | None
    height_deg: float | None
    parts: list[RigPart] = Field(description="As in the Gear page, in the card's order.")


class Distance(BaseModel):
    """An object's distance from the catalog, rounded for reading, in light years or millions."""

    value: float = Field(description="Whole light years, or millions with one decimal under ten.")
    unit: Literal["ly", "million_ly"]


class ObjectFacts(BaseModel):
    """What the catalog says of an object of the night; all null outside the catalog."""

    key: str = Field(description="The stable key, the same as the night's objects.")
    common_name: str | None = Field(description="The catalog's common name, as the search's.")
    type_code: str | None
    constellation: str | None = Field(description="Three-letter IAU code.")
    distance: Distance | None
    extent_ly: float | None = Field(
        description="How big it really is, two figures: distance times its larger size."
    )


class NightObjectFacts(ObjectFacts):
    """An object of the night with what the catalog says and its project, if it has one."""

    project_id: int | None = Field(
        description="The object's first project, for the link to Progetti (Riepilogo v139);"
        " null: none."
    )


class NightDetail(BaseModel):
    """Answer of `GET /nights/{id}`: the night's row, first and last frame, rigs, objects' facts."""

    night: Night
    first_start: str | None = Field(
        description="The first frame's start, in the site's zone with its offset; null when no "
        "frame says when."
    )
    last_end: str | None = Field(description="The last frame's end: its start plus its exposure.")
    rigs: list[NightRig] = Field(description="Most time first; frames with no known rig are out.")
    objects: list[NightObjectFacts] = Field(description="In the order of the night's objects.")
