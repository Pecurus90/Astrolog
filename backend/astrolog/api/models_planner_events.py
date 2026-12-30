"""The answer of `GET /planner/events` (docs/domini/eventi.md)."""

from enum import StrEnum

from pydantic import BaseModel, Field

from ..ephemeris.bodies import Body
from ..ephemeris.eclipses import EclipseKind
from ..ephemeris.jovian import GalileanMoon
from ..ephemeris.satellites import TrackPoint
from ..levels import Verdict
from ..spine.planner_list import SkyState


class EventType(StrEnum):
    """What happens."""

    SATELLITE = "satellite"
    ECLIPSE = "eclipse"
    OCCULTATION = "occultation"
    MEETING = "meeting"
    SHADOW = "shadow"


class SatelliteName(StrEnum):
    """The satellites, by the name the page writes."""

    ISS = "iss"
    TIANGONG = "tiangong"
    HUBBLE = "hubble"


class MomentKey(StrEnum):
    """The moments of an event, each with its words on the page."""

    ENTERS_DISC = "enters_disc"
    LEAVES_DISC = "leaves_disc"
    PASSES_BESIDE = "passes_beside"
    PENUMBRA_BEGINS = "penumbra_begins"
    PARTIAL_BEGINS = "partial_begins"
    FULL_BEGINS = "full_begins"
    MAXIMUM = "maximum"
    FULL_ENDS = "full_ends"
    PARTIAL_ENDS = "partial_ends"
    PENUMBRA_ENDS = "penumbra_ends"
    VANISHES = "vanishes"
    RETURNS = "returns"
    NEAREST = "nearest"
    SHADOW_ENTERS = "shadow_enters"
    SHADOW_LEAVES = "shadow_leaves"
    MOON_ENTERS = "moon_enters"
    MOON_LEAVES = "moon_leaves"


class EventMoment(BaseModel):
    """One of them."""

    key: MomentKey
    at: str = Field(description="In the site's zone, to the tenth of a second.")
    altitude_deg: float = Field(description="Of the body; negative: under the horizon.")
    moon: GalileanMoon | None = Field(default=None, description="Of a shadow: whose.")


# A place in the picture: arcsec from the middle of the main body, toward West and toward South.
type PicturePlace = tuple[float, float]


class EventFace(BaseModel):
    """How the main body looks at the event."""

    diameter_arcsec: float
    lit_pct: float
    bright_limb_deg: float = Field(description="Towards the Sun, from North through East.")
    axis_deg: float


# A place on the ground: latitude and longitude, degrees.
type GroundPlace = tuple[float, float]


class SatellitePassage(BaseModel):
    """A satellite before the Sun or the Moon."""

    name: SatelliteName
    inside: bool = Field(description="The site is in the strip: it sees it on the disc.")
    duration_s: float | None = Field(description="From the site; null: beside the disc.")
    longest_s: float = Field(description="From the centre line.")
    size_arcsec: float
    range_km: float
    line_km: float = Field(description="From the site to the centre line.")
    line_bearing_deg: float = Field(description="Towards it, from North through East.")
    strip_km: float
    outside_km: float = Field(description="From the site to the strip; 0 inside.")
    nearest: PicturePlace
    heading: PicturePlace = Field(description="The way it goes, length one.")
    orbit_at: str = Field(description="The instant its orbit was measured for, UTC.")
    track: list[TrackPoint] = Field(
        description="The strip near the site, in the order the satellite goes."
    )


class EclipseSeen(BaseModel):
    """An eclipse of the main body. `cover`: the Moon on the Sun, the Earth's shadow on the Moon."""

    kind: EclipseKind
    magnitude: float
    cover: PicturePlace
    cover_arcsec: float = Field(description="Radius.")
    penumbra_arcsec: float | None = Field(description="Radius; null for the Sun.")
    maximum_visible: bool = Field(description="False: at its maximum it is under the horizon.")
    credit: str = Field(description="Shown beside it, never translated.")


class OccultationSeen(BaseModel):
    """A planet behind the Moon."""

    planet: Body
    planet_arcsec: float
    vanishes: PicturePlace
    returns: PicturePlace
    vanishes_lit: bool = Field(description="At the Moon's bright edge.")
    returns_lit: bool


class MeetingSeen(BaseModel):
    """Two bodies near each other when the site sees them best: the first is the main body."""

    other: Body
    apart_deg: float
    other_arcsec: float
    place: PicturePlace


class ShadowSeen(BaseModel):
    """A moon's shadow on Jupiter."""

    moon: GalileanMoon
    enters: PicturePlace
    leaves: PicturePlace


class SkyEvent(BaseModel):
    """One event from the home site; of the five parts, only the one of its type is there."""

    id: str
    type: EventType
    at: str = Field(description="The instant it is counted down to, in the site's zone.")
    starts_at: str
    ends_at: str
    body: Body = Field(description="In the middle of the picture.")
    altitude_deg: float = Field(description="Of the body at `at`.")
    low: bool = Field(description="Under the lowest altitude of the settings all the time.")
    everyday: bool = Field(
        description="It comes so often that the list of every type leaves it out."
    )
    face: EventFace
    moments: list[EventMoment]
    satellite: SatellitePassage | None = None
    eclipse: EclipseSeen | None = None
    occultation: OccultationSeen | None = None
    meeting: MeetingSeen | None = None
    shadows: list[ShadowSeen] = Field(default=[], description="One, or two there together.")


class EventClouds(BaseModel):
    """The forecast of the nearest hour."""

    cloud_pct: int
    level: Verdict


class ListedEvent(SkyEvent):
    """An event with its sky."""

    clouds: EventClouds | None = Field(description="Null: not forecast yet, or past.")


class SatelliteOrbits(BaseModel):
    """How the last round of downloads went."""

    status: str | None = Field(
        description="ok, refused, limited, unreachable, bad_answer; null: not asked yet."
    )
    kept: bool = Field(description="There is an orbit for some satellite, fresh or old.")
    source: str


class PlannerEvents(BaseModel):
    """Answer of `GET /planner/events`: the past week and what comes, in time order."""

    state: SkyState = Field(description="`ready`, `pending`: not written yet, or `no_site`.")
    site: str | None
    timezone: str | None
    place: GroundPlace | None = Field(description="The site's.")
    min_altitude_deg: int
    satellites_until: str | None = Field(description="How far their passages are looked for, UTC.")
    until: str | None = Field(description="The same for the others.")
    shadows_until: str | None = Field(description="The same for the shadows on Jupiter.")
    orbits: SatelliteOrbits
    events: list[ListedEvent]
