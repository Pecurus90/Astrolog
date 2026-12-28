"""The sky dome's answers (carta.md, "La cupola"). Places are degrees on the J2000 sky; the night's
`turns` bring them over the site."""

from pydantic import BaseModel, Field

from ..catalog.sky_labels import SkyGroup
from ..ephemeris.bodies import Body
from ..spine.planner_list import SkyState

SkyPlace = tuple[float, float]


class StarName(BaseModel):
    """A star's proper name, IAU where there is one."""

    star: int = Field(description="Its position in the lists of `ChartStars`.")
    name: str


class ChartStars(BaseModel):
    """The stars down to magnitude 6.5, the brightest first: one list per quantity."""

    ra_deg: list[float]
    dec_deg: list[float]
    magnitude: list[float]
    color_bv: list[float | None] = Field(
        description="B-V, blue under 0 and red over 1.5; null: not measured, a white star."
    )
    names: list[StarName]


class ConstellationFigure(BaseModel):
    """A constellation's lines and where its name goes."""

    code: str = Field(description="The IAU's three letters.")
    label_ra_deg: float
    label_dec_deg: float
    brightest: float = Field(
        description="Magnitude of the figure's brightest star: which names come first from afar."
    )
    lines: list[list[SkyPlace]] = Field(description="Polylines, right ascension and declination.")


class SkyChart(BaseModel):
    """Answer of `GET /sky/chart`."""

    version: str = Field(description="The sources, with their versions.")
    stars: ChartStars
    constellations: list[ConstellationFigure]
    ecliptic: list[SkyPlace] = Field(description="A closed line.")


class DomeBody(BaseModel):
    """The Sun, the Moon or a planet through the night, seen from the site."""

    key: Body
    ra_deg: list[float] = Field(description="One per instant of `times`; it may cross 360.")
    dec_deg: list[float]


class DomeSky(BaseModel):
    """What of a night is written once: `tonight_sky.dome_json`."""

    times: list[str] = Field(
        default=[],
        description="ISO instants in UTC, noon to noon at the site, evenly spaced: between two, "
        "turn the sky evenly (slerp) and the bodies along with it.",
    )
    turns: list[tuple[float, float, float, float]] = Field(
        default=[],
        description="At each instant, the unit quaternion x, y, z, w that brings a J2000 "
        "direction (x to 0 h, y to 6 h, z to the north pole) to x east, y up, z south. No "
        "refraction, as every altitude of the app.",
    )
    bodies: list[DomeBody] = []


class SkyNight(DomeSky):
    """Answer of `GET /sky/night`; its lists are empty unless `ready`."""

    state: SkyState = Field(
        description="`ready`; `pending`: tonight not written yet; `no_site`: no home site or zone."
    )
    night: str | None = Field(description="YYYY-MM-DD in the site's zone; null unless `ready`.")
    site: str | None = Field(description="The home site's name; null without one.")
    timezone: str | None = Field(
        description="The site's zone (IANA): an instant the page picks is said in it; null without "
        "one."
    )
    from_deg: list[float] | None = Field(
        description="The site's low edge with its margin, one value per degree of azimuth from "
        "north through east; null without one."
    )
    to_deg: list[float | None] | None = Field(
        description="The high edge with its margin, null where free to the zenith; null without "
        "one."
    )


class ShotObject(BaseModel):
    """An object of the archive on the dome, with its hours."""

    key: str = Field(description="The catalogue slug, or `added:` and the key of an added object.")
    label: str = Field(description="As `/sky/objects` writes it.")
    group: SkyGroup
    ra_deg: float
    dec_deg: float
    size_major_arcmin: float | None
    frames: int
    integration_s: float
    untimed: int = Field(description="Frames that do not say how long they lasted.")


class ShotObjects(BaseModel):
    """Answer of `GET /sky/shot`."""

    objects: list[ShotObject] = Field(description="The longest integration first.")
