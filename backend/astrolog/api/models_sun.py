"""The Sun's activity as the Dashboard shows it (sole.md): each piece may be missing on its own, and
missing means its file has not arrived."""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class SolarActivity(StrEnum):
    """How active the Sun is, NOAA's five words."""

    VERY_LOW = "very_low"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    VERY_HIGH = "very_high"


class KpLevel(StrEnum):
    """What a Kp says of the Earth's magnetic field: a storm is a G1 or more."""

    QUIET = "quiet"
    ACTIVE = "active"
    STORM = "storm"


class AuroraChance(StrEnum):
    """Whether the aurora may be seen from the site in the nights the Kp covers."""

    POSSIBLE = "possible"
    UNLIKELY = "unlikely"
    NEVER = "never"
    NO_NIGHT = "no_night"


class SunInSky(BaseModel):
    """Today's Sun at the site, midnight to midnight there."""

    rises_at: str | None
    sets_at: str | None
    always: Literal["up", "down"] | None = Field(
        description="Where it stays all day; `None` when it rises or sets."
    )


class SunSpots(BaseModel):
    """The last day closed at NOAA, midnight to midnight UTC."""

    day: str = Field(description="`YYYY-MM-DD`, UTC.")
    spots: int | None = Field(
        description="Spots counted; `None` when the regions of no day kept agree with `wolf`."
    )
    groups: int | None = Field(description="The regions they are in; `None` as `spots`.")
    wolf: int | None = Field(description="NOAA's sunspot number: ten a group plus the spots.")
    flux: int | None = Field(description="Radio flux at 10.7 cm, solar flux units.")


class SunFlare(BaseModel):
    """A flare: its X-ray class and when it peaked."""

    flare_class: str
    at: str


class SunRegion(BaseModel):
    """One of the largest spotted regions, in the order of their numbers on the disc."""

    number: int = Field(description="NOAA's number.")
    spots: int
    is_complex: bool | None = Field(description="Gamma or delta; `None`: not classified.")
    is_new: bool = Field(description="Seen that day for the first time.")
    latitude: float
    longitude: float = Field(description="Carrington's.")


class KpNow(BaseModel):
    """The Kp of the three hours now running."""

    kp: int
    kp_level: KpLevel


class KpSlot(BaseModel):
    """Three hours of whole Kp; `kp` and `kp_level` are `None` where NOAA says nothing."""

    starts_at: str
    kp: int | None
    kp_level: KpLevel | None
    night: bool = Field(description="In them the site's sky gets darker than nautical twilight.")


class Aurora(BaseModel):
    """The aurora from the site."""

    chance: AuroraChance
    needs_kp: int | None = Field(description="The lowest Kp that shows it from the site.")
    kp: int | None = Field(description="The highest foreseen in a coming night.")
    night: str | None = Field(description="The night of that Kp, when the aurora is possible.")


class SunCard(BaseModel):
    """The Sun's card, written by the round for where the home site is."""

    stale_since: str | None = Field(
        description="When the oldest file arrived, once it is hours late; else `None`."
    )
    sky: SunInSky
    day: SunSpots | None
    flare_activity: SolarActivity | None = Field(
        description="From the last 24 hours' flares; `None` when the satellite's data are late."
    )
    flare: SunFlare | None = Field(description="The strongest of the last 24 hours.")
    regions: list[SunRegion]
    kp_now: KpNow | None
    days: list[str] = Field(
        description="The site's days the slots cover, eight slots each from the one its midnight "
        "falls in."
    )
    slots: list[KpSlot] = Field(description="Empty without the Kp's file.")
    aurora: Aurora | None


class SunActivity(BaseModel):
    """Answer of `GET /sun/activity`."""

    status: str | None = Field(
        description="How the last round went: ok, refused, limited, unreachable, bad_answer; "
        "`None` if there was none."
    )
    card: SunCard | None = Field(
        description="`None` until something has arrived, or without a site and its time zone."
    )
