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
from ..spine.planner_object import Season
from ..spine.planner_search import Match
from ..spine.project_panels import MOSAIC_MAX, OVERLAP_START_PCT
from ..vocab.filters import MoonBand
from .models_counts import Counted
from .models_projects import Framing, ProjectRow, SkyMonth
from .models_review import OfferFilter, OnlineFound, OnlineStatus

# `catalog_sky.BANDS`: no Moon rule, then each `MoonBand`
MoonChoice = Literal["none", "broad", "oiii", "narrow"]


class NameRow(BaseModel):
    """An object the Planner's name search found: designations, type, position, how found."""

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
    candidate: bool = Field(description="A recent discovery no spectrum confirms yet.")


class NameSearch(BaseModel):
    """Answer of `GET /planner/search`: the first matching objects and how many matched in all."""

    total: int = Field(description="Every object found; `rows` are the first `limit`.")
    rows: list[NameRow]


class OnlineName(BaseModel):
    """Request carrying a name the catalogue lacks, to ask Sesame for it or to add what it found."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)  # [T]


class PlannerOnline(BaseModel):
    """Answer of `POST /planner/online`: Sesame's answer for the name, and where the object is."""

    status: OnlineStatus = Field(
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
    moon: MoonChoice = Field(
        "broad", description="The band whose Moon rule counts; `none`: the Moon does not count."
    )
    direction: list[Direction] = Field([], description="Sectors from north; none: every one.")
    kind: list[TypeGroup] = []
    catalogue: list[CatalogueGroup] = Field([], description="Any designation of the object.")
    archive: ArchiveChoice = ArchiveChoice.ALL
    rig: list[int] = Field([], description="Fits the field of every rig, of the mosaic if asked.")
    cols: int = Field(1, ge=1, le=MOSAIC_MAX)
    rows: int = Field(1, ge=1, le=MOSAIC_MAX)
    # [C N.I.N.A. Framing Assistant: overlapPercentage = 0.2], home OVERLAP_START_PCT
    overlap_pct: float = Field(OVERLAP_START_PCT, ge=0, lt=100, description="N.I.N.A.'s to start.")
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


class ListShot(Counted):
    """What the archive holds of a Planner row's object: frames, their time, its productions."""

    productions: int


class ListRow(BaseModel):
    """An object in a Planner list: catalogue data, visibility tonight, frames shot, its project."""

    key: str = Field(description="The catalogue slug, or `added:` and the key of an added object.")
    name: str = Field(description="The main designation, or the added object's name.")
    common_name: str | None
    type_code: str | None
    constellation: str | None
    ra_deg: float
    dec_deg: float
    candidate: bool = Field(description="A recent discovery no spectrum confirms yet.")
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
    """Answer of `GET /planner/list`: tonight's rows of one list, its state, the altitudes."""

    state: SkyState = Field(
        description="`stale`: written for older thresholds or catalogue, shown while the sky "
        "round rewrites it; `pending`: tonight not written yet; `no_site`: no home site or zone."
    )
    night: str | None
    altitudes: list[int] = Field(description="The altitudes the Criteri may choose.")
    archive_empty: bool = Field(description="No frame in the archive: the Archivio choice is off.")
    total: int = Field(description="Every row; `rows` are the first `limit`.")
    rows: list[ListRow]


class ObjectQuery(BaseModel):
    """The Criteri's altitude and Moon, as the list that opened the card."""

    model_config = ConfigDict(extra="forbid")

    altitude_deg: int | None = Field(None, description="Null: the Impostazioni's.")
    moon: MoonChoice = "broad"


class SkyWhere(BaseModel):
    """Where an object stands at one instant: altitude, azimuth and the compass sector."""

    at: str = Field(description="ISO with the site's offset.")
    altitude_deg: float
    azimuth_deg: float = Field(description="East of north; on the meridian 180 or 0.")
    toward: Direction = Field(description="The azimuth's sector: 'verso sud-est'.")


class SkyTrackPoint(BaseModel):
    """A point of an object's path tonight: its altitude and azimuth, and the horizon under it."""

    at: str
    altitude_deg: float
    azimuth_deg: float
    horizon_deg: float | None = Field(description="The site's horizon under it; null: none drawn.")


class FoundFraming(Framing):
    """The frames' median centre, turned as they were; a confirmed mosaic's grid from its panels
    (`project_offers`). Crea counts its panels."""


class FoundSetup(BaseModel):
    """A rig with frames of this object and no project: the hours and framing its project would
    start from. A rig with a project is in `projects`."""

    rig_id: int
    rig_key: str
    rig_title: str | None
    frames: int = Field(description="Those that count, as a project's.")
    nights: int | None = Field(description="Distinct nights; null: no frame knows its night.")
    done_s: float
    last_night: str | None = Field(description="YYYY-MM-DD; null: no frame knows its night.")
    filters: list[OfferFilter] = Field(description="Most done first.")
    framing: FoundFraming | None = Field(
        description="Null: a mirrored or unsolved frame, no rig field, a frame outside one field "
        "or a mosaic's panels that hold no grid; the page centres the object."
    )


class PlannerObject(BaseModel):
    """Answer of `GET /planner/object/{key}`: an object's card tonight and over the year."""

    state: SkyState = Field(description="As the list's; without the sky, catalogue and archive.")
    night: str | None
    row: ListRow = Field(description="As in the lists; `visible_min` in any direction.")
    size_minor_arcmin: float | None
    angle_deg: float | None = Field(description="Position angle, north through east.")
    altitude_deg: int | None = Field(description="The written altitude read, nearest the asked.")
    windows: list[list[str]] = Field(
        description="First and last instant of each stretch visible in the astronomical dark, to "
        "3 minutes: above the altitude, inside the site's low and high edge; empty: none tonight."
    )
    highest: SkyWhere | None = Field(
        description="Highest in the dark inside the site's edges; below 0: never rises."
    )
    transit: SkyWhere | None = Field(description="Culmination with the Sun down; null: by day.")
    moon_near: list[MoonBand] = Field(
        description="Bands nearer the Moon than their rule (ADR 0034): only moonless dark counts."
    )
    track: list[SkyTrackPoint] = Field(
        description="Every 15 minutes, the Sun under the horizon; dark and Moon: `/tonight`."
    )
    months: list[SkyMonth] = Field(description="January to December; empty without the year.")
    window_until: int | None = Field(description="Last good month of the season it is in.")
    back_month: int | None = Field(description="Out of season: first month of the next one.")
    overlap_start_pct: float = Field(
        default=OVERLAP_START_PCT, description="A new framing's overlap, when nothing is saved."
    )
    season: Season = Field(
        description="Where the season stands, as a project's group: the page reads it (#141)."
    )
    best_from: int | None = Field(
        description="'Periodo migliore': first month of the longest good run; null: every month "
        "or none, `months` says which."
    )
    best_to: int | None = Field(description="Its last month; equal to `best_from`: one month.")
    projects: list[ProjectRow]
    found: list[FoundSetup] = Field(
        description="Rigs with frames and no project, most hours first."
    )


class PlannerAdded(BaseModel):
    """Answer of `POST /planner/added`: the key of the object Sesame found, now added."""

    key: str = Field(description="The added object's key, `added:` and its key.")
