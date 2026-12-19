"""The search in the bar. A result says who it is (`key`, `id`, `kind`), never a page address: the
pages and their parameters live in the frontend, and a second home would drift."""

from typing import Literal

from pydantic import BaseModel, Field

from .models_counts import Counted
from .models_projects import Group
from .models_review import InstrumentKind


class FoundObject(Counted):
    """An Archive row: an object, or a confirmed mosaic (`panels`)."""

    key: str = Field(description="The Archive row's key: `/archive?key=` narrows to it alone.")
    name: str | None = Field(description="As the Archive names it.")
    common_name: str | None = Field(
        description="The catalog's common name, when it is not already the name."
    )
    panels: int | None = Field(description="A mosaic's panels; null for an object.")
    slug: str | None = Field(
        description="The catalog slug, of the object or of the mosaic's target: the Planner opens"
        " on it; null outside the catalog."
    )


class FoundProject(BaseModel):
    """A project, found by its given name, its object's name or common name (Cerca v139)."""

    id: int
    title: str = Field(description="The name given in Modifica, else the object's name.")
    object_name: str
    common_name: str | None
    group: Group
    done_s: float = Field(description="Hours of frames that count, as Progetti shows them.")
    goal_s: float | None = Field(description="The goal; null without one.")
    untimed: int = Field(description="Frames that count without an exposure time.")


class FoundNight(Counted):
    """A night, found by date or by an object shot in it; its counts are the whole night's."""

    id: int
    night_date: str
    site: str


class FoundPiece(BaseModel):
    """A piece or a filter you own. Hours not counted yet (`counted` false) or that the files do
    not tell (`no_hours`) arrive null, never zero."""

    id: int
    kind: InstrumentKind | Literal["filter"]
    name: str
    counted: bool
    frames: int | None
    integration_s: float | None
    untimed: int | None
    no_hours: Literal["files_silent", "no_rig"] | None


class FoundSite(BaseModel):
    """A site the search found by name, with how many nights it has."""

    id: int
    name: str
    nights: int


class Found[Item](BaseModel):
    """One group of the bar's search results: the first few found, and how many in all."""

    items: list[Item]
    total: int = Field(description="How many in all: `items` are the first few.")


class DateRead(BaseModel):
    """A date the text was read as; `year` and `day` null where it did not write them."""

    year: int | None
    month: int
    day: int | None


class NightsWhy(BaseModel):
    """Why these nights (Cerca v77): the dates read (`5/6` both ways), the one object shot
    (`object`, its Archive name), or several objects."""

    by: Literal["dates", "object", "objects"]
    dates: list[DateRead]
    object: str | None


class FoundNights(Found[FoundNight]):
    """The nights the search found, with why: the dates read or the objects shot in them."""

    why: NightsWhy | None = Field(description="Null when no night is found.")


class SearchExamples(BaseModel):
    """The empty field's hints, from your own archive; null when there is none to show."""

    gear: str | None = Field(
        description="The piece or filter with the most time; none counted yet, the first by name."
    )
    site: str | None = Field(description="The default site.")
    project: str | None = Field(description="The first project of the Progetti page, its title.")


class SearchResult(BaseModel):
    """Answer of `GET /search`: objects, nights, gear, sites and projects matching the text, and
    hints."""

    objects: Found[FoundObject]
    nights: FoundNights
    gear: Found[FoundPiece]
    sites: Found[FoundSite]
    projects: Found[FoundProject]
    archive_empty: bool = Field(
        description="No frame read yet: the archive groups stay empty until the first scan."
    )
    examples: SearchExamples
