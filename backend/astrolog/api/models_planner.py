"""Planner shapes (planner.md, "Trova"): rows ready for the screen, words and names of types and
constellations left to it."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from ..spine.planner_list import (
    ArchiveChoice,
    CatalogueGroup,
    Direction,
    ListName,
    Order,
    SkyState,
    TypeGroup,
)
from ..spine.planner_search import Match
from .models_projects import ProjectRow
from .models_review import OnlineFound


class NameRow(BaseModel):
    key: str = Field(description="The catalogue slug, or `added:` and the key of an added object.")
    name: str = Field(description="The designation written when one was found, else the main one.")
    primary: str | None = Field(
        description="The main designation, beside `name` when the search found another; null for "
        "an added object."
    )
    common_name: str | None
    type_code: str | None = Field(description="The catalogue's code; null: Sesame gave none.")
    constellation: str | None = Field(description="IAU code; null for an added object.")
    ra_deg: float
    dec_deg: float
    match: Match = Field(
        description="How it was found, strongest first; `misspelt`: one letter off."
    )
    in_archive: bool


class NameSearch(BaseModel):
    total: int = Field(description="Every object found; `rows` are the first `limit`.")
    rows: list[NameRow]


class OnlineName(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)  # [T]


class PlannerOnline(BaseModel):
    status: Literal["found", "not_found", "offline"] = Field(
        description="`offline`: the service did not answer, nothing is written."
    )
    answer: OnlineFound | None
    key: str | None = Field(
        description="Where it is already: the catalogue entry Sesame's answer lands on, or the "
        "added object; null: flying there adds it."
    )


class ListQuery(BaseModel):
    """The Criteri (tavola v84 Planner:826-893), all together; a blank one does not count. They
    pick only `best`; `projects` and `shots` read the altitude and the Moon for their hours."""

    model_config = ConfigDict(extra="forbid")

    which: ListName = ListName.BEST
    order: Order = Order.HOURS
    limit: int = Field(12, ge=1, description="All of them: `total`.")  # [D tavola v84 Planner:870]
    altitude_deg: int | None = Field(
        None, description="One of `altitudes`; null: the Impostazioni's."
    )
    # [D tavola v84 Planner:879]
    duration_min: int | None = Field(
        None,
        ge=30,
        le=480,
        description="[D tavola v84 Planner:879: 0.5 to 8 h]; null: Impostazioni.",
    )
    moon: Literal["none", "broad", "oiii", "narrow"] = Field(
        "broad", description="The band whose Moon rule counts; `none`: the Moon does not count."
    )
    direction: list[Direction] = Field([], description="Sectors from north; none: every one.")
    kind: list[TypeGroup] = []
    catalogue: list[CatalogueGroup] = Field([], description="Any designation of the object.")
    archive: ArchiveChoice = ArchiveChoice.ALL
    rig: list[int] = Field([], description="Fits the field of every rig, of the mosaic if asked.")
    cols: int = Field(1, ge=1, le=20)  # [T]
    rows: int = Field(1, ge=1, le=20)  # [T]
    # [C N.I.N.A. Framing Assistant: overlapPercentage = 0.2]
    overlap_pct: float = Field(20, ge=0, lt=100, description="N.I.N.A.'s 20% to start.")
    magnitude_max: float | None = None
    surface_max: float | None = None
    size_min: float | None = Field(None, ge=0, description="Arcmin.")
    size_max: float | None = Field(None, ge=0)
    dec_min: float | None = Field(None, ge=-90, le=90)  # [T] the sky's own bounds
    dec_max: float | None = Field(None, ge=-90, le=90)  # [T]
    # [T] the sky's own bounds
    ra_min: float | None = Field(None, ge=0, le=360, description="Round: from 300 to 30 crosses 0.")
    ra_max: float | None = Field(None, ge=0, le=360)  # [T]
    # [C IAU constellation abbreviations: three letters]
    constellation: str | None = Field(None, max_length=3, description="IAU code.")


class ListShot(BaseModel):
    frames: int
    integration_s: float = Field(
        description="Exposure in the archive; 0 with `untimed` frames only."
    )
    untimed: int = Field(description="Frames without an exposure time.")
    productions: int


class ListRow(BaseModel):
    key: str = Field(description="The catalogue slug, or `added:` and the key of an added object.")
    name: str = Field(description="The main designation, or the added object's name.")
    common_name: str | None
    type_code: str | None
    constellation: str | None
    ra_deg: float
    dec_deg: float
    size_arcmin: float | None = Field(description="Major axis.")
    magnitude: float | None
    surface_brightness: float | None
    visible_min: int | None = Field(
        description="Visible minutes tonight for the Criteri's altitude, Moon and directions; "
        "null: tonight not written yet."
    )
    highest_alt: float | None = Field(description="Highest in the astronomical dark; null: none.")
    highest_at: str | None = Field(description="ISO with the site's offset.")
    moon_deg: int | None = Field(description="From the Moon at midnight (ADR 0034).")
    shot: ListShot | None = Field(description="Its frames in the archive; null: never shot.")
    project: ProjectRow | None = Field(description="Only in `projects`: the project's row.")


class PlannerList(BaseModel):
    state: SkyState = Field(
        description="`stale`: written for older thresholds or catalogue, shown while the sky "
        "round rewrites it; `pending`: tonight not written yet; `no_site`: no home site or zone."
    )
    night: str | None
    altitudes: list[int] = Field(description="The altitudes the Criteri may choose.")
    archive_empty: bool = Field(description="No frame in the archive: the Archivio choice is off.")
    total: int = Field(description="Every row; `rows` are the first `limit`.")
    rows: list[ListRow]


class PlannerAdded(BaseModel):
    key: str = Field(description="The added object's key, `added:` and its key.")
