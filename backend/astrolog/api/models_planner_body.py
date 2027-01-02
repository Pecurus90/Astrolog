"""The Planner's Solar system (docs/domini/sistema-solare.md). Instants are ISO with the site's
offset; angles on the sky go from the north of date through east."""

from pydantic import BaseModel, Field

from ..ephemeris.bodies import Body
from ..ephemeris.globe import SeasonKind
from ..ephemeris.jovian import MoonThen
from ..levels import Verdict
from ..spine.body_sky import MoonStretch, Passage
from ..spine.planner_list import SkyState
from ..spine.planner_setups import SeeingState
from .models_weather import SkyBandOut


class BodyFace(BaseModel):
    """How the body looks from the site at the instant asked."""

    distance_au: float
    distance_km: float
    diameter_arcsec: float
    flattening: float = Field(description="How much shorter the polar diameter is, 0 to 1.")
    lit_pct: float = Field(description="Of the disc, 0 to 100; the Sun's is 100.")
    elongation_deg: float = Field(
        description="From the Sun: positive in the evening sky, negative in the morning one."
    )
    meridian_deg: float = Field(
        description="Longitude in the middle of the disc, as the body's maps count it: the Moon's "
        "libration, the Sun's L0, the central meridian of a planet (Jupiter's in System III)."
    )
    latitude_deg: float = Field(
        description="Latitude in the middle of the disc, centric: the Moon's libration, the Sun's "
        "B0; Saturn's is the tilt of the rings, negative when their south face is seen."
    )
    axis_deg: float = Field(description="Position angle of the north pole; the Sun's P.")
    sun_meridian_deg: float = Field(description="Longitude where the Sun is overhead.")
    sun_latitude_deg: float = Field(description="Latitude where the Sun is overhead.")
    bright_limb_deg: float = Field(description="Position angle of the middle of the lit limb.")
    colongitude_deg: float | None = Field(
        description="The Moon's: 0 at first quarter, 90 full, 180 last quarter. Null elsewhere."
    )
    second_system_deg: float | None = Field(
        description="Jupiter's central meridian in System II, the Red Spot's. Null elsewhere."
    )
    red_spot_deg: float | None = Field(
        description="The Red Spot's longitude in System II that day, from the settings."
    )
    map_east_deg: float = Field(
        description="Of the body's map (`GET /planner/globes`), the longitude eastward in the "
        "middle of the disc; Jupiter's has the Red Spot at 0, so it is where the settings say."
    )
    moons: list[MoonThen] = Field(description="Jupiter's four, from East to West; else empty.")


class BodySeeing(BaseModel):
    """The forecast seeing at the body's altitude, with the Meteo's word for it."""

    arcsec: float
    level: Verdict


class BodyMoment(BaseModel):
    """An instant to shoot at."""

    at: str
    altitude_deg: float
    seeing: BodySeeing | None = Field(description="Null: no forecast for that hour.")


class BodyBest(BaseModel):
    """The best moment of the next 24 hours: the least seeing where all the hours have a forecast,
    else the highest; and the unbroken stretch around it."""

    moment: BodyMoment
    starts_at: str
    ends_at: str
    minutes: int
    low: bool = Field(
        description="Under the lowest usable altitude, the Sun alone: its highest point all the "
        "same, and the stretch in which the site sees it."
    )


class BodyDay(BaseModel):
    """A night by the date of its evening; for the Sun, Mercury and Venus a day."""

    date: str
    best: BodyMoment | None = Field(description="Null: never up enough, or already over.")
    highest: BodyMoment | None = Field(
        description="Where it gets, however low, with the sky dark if it needs it, past hours of "
        "that day too; null: never up."
    )


class BodyCurvePoint(BaseModel):
    """The altitude every quarter of an hour."""

    at: str
    altitude_deg: float
    floor_deg: float = Field(description="The lowest it can be shot at in that direction.")
    usable: bool
    seeing_arcsec: float | None


class BodySeason(BaseModel):
    """An opposition, or a greatest elongation of Mercury and Venus."""

    kind: SeasonKind
    at: str
    elongation_deg: float = Field(description="Positive in the evening sky, negative before dawn.")
    diameter_arcsec: float
    lit_pct: float
    top_at: str = Field(description="The nearest passage on the site's meridian.")
    top_altitude_deg: float = Field(description="How high it is there; negative: it never rises.")
    usable: bool = Field(description="Not under the lowest altitude of the settings.")


class PlannerBodySeasons(BaseModel):
    """Answer of `GET /planner/bodies/{body}/seasons`."""

    min_altitude_deg: int = Field(description="The lowest altitude of the settings.")
    seasons: list[BodySeason] = Field(
        description="From now on, in time order; empty for the Sun and the Moon."
    )


class BodyAltitude(BaseModel):
    """A body to choose, and how high it is at the instant asked."""

    key: Body
    altitude_deg: float
    usable: bool = Field(description="Over the lowest altitude of the settings.")


class BodyHere(BaseModel):
    """What depends on the site; the altitudes are geometric, without refraction."""

    altitude_deg: float
    azimuth_deg: float
    corrector: bool = Field(
        description="A planet or the Moon up but under the altitude where the atmospheric "
        "dispersion corrector serves."
    )
    daylight: bool = Field(description="The Sun is up at the instant asked.")
    best: BodyBest | None = Field(description="Null: never up enough in the next 24 hours.")
    highest: BodyMoment | None = Field(description="As a day's, in the next 24 hours.")
    seeing_state: SeeingState
    days: list[BodyDay]
    curve: list[BodyCurvePoint]
    bands: list[SkyBandOut]
    red_spot: list[Passage] = Field(description="Jupiter's, in the curve's hours.")
    moons: list[MoonStretch] = Field(
        description="Of Jupiter's moons, those of the curve's hours while Jupiter can be shot, in "
        "time order. A moon eclipsed and then behind is two of them, one after the other."
    )


class BodyTonight(BaseModel):
    """The night the app calls tonight now, whatever instant is asked (`site_of.tonight_at`)."""

    night: str = Field(description="YYYY-MM-DD, its evening's date at the site.")
    ends_at: str = Field(description="Its sunrise, as an instant.")


class PlannerBody(BaseModel):
    """Answer of `GET /planner/bodies/{body}`."""

    tonight: BodyTonight | None = Field(description="Null without a home site or a time zone.")

    state: SkyState = Field(description="`ready`, or `no_site`: no home site or no time zone.")
    body: Body
    at: str | None
    site: str | None
    timezone: str | None
    min_altitude_deg: int = Field(description="The lowest altitude of the settings.")
    bodies: list[BodyAltitude]
    face: BodyFace | None
    here: BodyHere | None
