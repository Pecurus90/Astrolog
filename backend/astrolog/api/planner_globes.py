"""The pictures of the bodies over HTTP (sistema-solare.md, "Le immagini"): the maps to wrap on
them, the Sun of today, the name under a click on the Moon."""

import datetime as dt
import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import AwareDatetime, BaseModel, Field

from .. import sun_pictures
from ..catalog import globes, sky_chart
from ..catalog.globes import GlobeFile, MoonName
from ..ephemeris import globe
from ..site_of import home_site
from ..spine import moon_terminator
from ..spine.moon_terminator import Relief
from ..sun_pictures import SunLight
from . import kept_file, sun_card
from .deps import get_db
from .models_sun import SunCard
from .planner_body import asked_instant

router = APIRouter(prefix="/api/v1", tags=["planner"])

_TYPES = {"webp": "image/webp", "png": "image/png"}  # by the file's extension


class GlobeMap(BaseModel):
    """A picture of a body and who to thank."""

    key: str = Field(description="The body, or `rings`.")
    url: str
    credit: str = Field(description="Author and licence, shown beside it; never translated.")


class GlobeMaps(BaseModel):
    """Answer of `GET /planner/globes`. A map is twice as wide as high: north up, longitude from
    -180 on the left growing eastward. Venus, Uranus and Neptune have none: no face they keep."""

    maps: list[GlobeMap]
    rings_from: float = Field(description="Where the strip of the rings starts, in Saturn's radii.")
    rings_to: float


class SunMark(BaseModel):
    """A region of the Sun's card on the disc: how far from its middle toward West and toward South
    on the sky, in radii."""

    number: int = Field(description="NOAA's number.")
    west: float
    south: float


class SunToday(BaseModel):
    """Answer of `GET /planner/sun/{light}`: the last picture there is."""

    at: dt.datetime = Field(description="When it was taken.")
    url: str
    disc_fraction: float = Field(
        description="Of its side, how much the disc takes: solar north up, the disc in the middle."
    )
    credit: str
    axis_deg: float = Field(description="Of the solar north, from the sky's through east.")
    regions: list[SunMark] = Field(
        description="The regions of `GET /sun/activity`, in its order, where they were when the "
        "picture was taken; one behind the limb is left out."
    )


class MoonPlace(BaseModel):
    """Answer of `GET /planner/moon/name`."""

    feature: MoonName | None = Field(description="Null: nothing named there, or off the disc.")


class MoonTerminator(BaseModel):
    """Answer of `GET /planner/moon/terminator`: the largest craters, then the largest mountains."""

    features: list[Relief] = Field(
        description="Each with the Sun's altitude over it, whether there it rises, and its place "
        "in arcsec from the disc's middle toward West and toward South."
    )
    highest_sun_deg: float = Field(description="The Sun's altitude they are all under.")


@router.get("/planner/globes", response_model=GlobeMaps)
def planner_globes() -> GlobeMaps:
    """The maps shipped with the app: where each is and its credit."""
    return GlobeMaps(
        maps=[
            GlobeMap(
                key=file.name.lower(),
                url=f"{router.prefix}/planner/globes/{file.value}",
                credit=globes.CREDITS[file],
            )
            for file in GlobeFile
        ],
        rings_from=globes.RINGS_FROM,
        rings_to=globes.RINGS_TO,
    )


# [C RFC 9110 15.3.1: 200 OK]
@router.get(
    "/planner/globes/{file}",
    response_class=Response,
    responses={200: {"content": {t: {} for t in _TYPES.values()}}},
)
def planner_globe(request: Request, file: GlobeFile) -> Response:
    """A map as shipped, or 304 when the page has it."""
    tag = sky_chart.digest(globes.PATHS[file])
    return kept_file.answer(
        request, tag, _TYPES[file.rpartition(".")[2]], lambda: globes.read(file)
    )


def _marks(face: globe.Globe, card: SunCard | None) -> list[SunMark]:
    """The card's regions on this face; one behind the limb when the picture was taken has none."""
    radius = face.diameter_arcsec / 2
    middle = (face.latitude_deg, face.meridian_deg)
    marks = []
    for r in card.regions if card else []:
        if globe.height_over((r.latitude, r.longitude), middle) <= 0:
            continue
        west, south = globe.point_of_place(face, r.latitude, r.longitude)
        marks.append(SunMark(number=r.number, west=west / radius, south=south / radius))
    return marks


@router.get("/planner/sun/{light}", response_model=SunToday)
def planner_sun(
    request: Request, light: SunLight, conn: sqlite3.Connection = Depends(get_db)
) -> SunToday:
    """The Sun's last picture in this light, brought from Helioviewer at most once an hour; without
    network the last one kept, with its instant. 504 `sun_unreachable`: there is none."""
    found = request.app.state.sun_pictures.latest(light, dt.datetime.now(dt.UTC))
    if found is None:
        raise HTTPException(status_code=504, detail={"code": "sun_unreachable"})
    face = globe.globes("sun", [found.at])[0]
    return SunToday(
        axis_deg=face.axis_deg,
        regions=_marks(face, sun_card.read_card(conn)),
        at=found.at,
        url=f"{router.prefix}/planner/sun/{light}/picture?at={found.file.stem}",
        disc_fraction=sun_pictures.DISC_FRACTION,
        credit=sun_pictures.SOURCES[light].credit,
    )


# [C RFC 9110 15.3.1: 200 OK]
@router.get(
    "/planner/sun/{light}/picture",
    response_class=Response,
    responses={200: {"content": {_TYPES["png"]: {}}}},
)
def planner_sun_picture(request: Request, light: SunLight) -> Response:
    """The picture itself, from this server's disk; `at` in its address only tells one from the
    next. 404 `not_found` before the first."""
    found = request.app.state.sun_pictures.kept(light)
    if found is None:
        raise HTTPException(status_code=404, detail={"code": "not_found"})
    return kept_file.answer(request, found.file.stem, _TYPES["png"], found.file.read_bytes)


def _moon_from_home(at: dt.datetime | None, conn: sqlite3.Connection) -> globe.Globe:
    """The Moon as the home site sees it; 409 `no_site`, 422 `out_of_ephemeris`."""
    now, home = asked_instant(at), home_site(conn)
    if home is None:
        raise HTTPException(status_code=409, detail={"code": "no_site"})
    return globe.globes("moon", [now], (home.latitude, home.longitude))[0]


@router.get("/planner/moon/terminator", response_model=MoonTerminator)
def planner_moon_terminator(
    at: Annotated[AwareDatetime | None, Query(description="The instant; without it, now.")] = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> MoonTerminator:
    """The craters and mountains with the Sun low over them at an instant, as the Moon is seen from
    home: what throws long shadows. 409 `no_site`; 422 `out_of_ephemeris`."""
    return MoonTerminator(
        features=moon_terminator.standing_out(_moon_from_home(at, conn)),
        highest_sun_deg=moon_terminator.HIGHEST_SUN_DEG,
    )


@router.get("/planner/moon/name", response_model=MoonPlace)
def planner_moon_name(
    x: Annotated[float, Query(description="Arcsec from the disc's middle toward West.")],
    y: Annotated[float, Query(description="Toward South.")],
    at: Annotated[AwareDatetime | None, Query(description="The instant; without it, now.")] = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> MoonPlace:
    """The IAU's name of what is under a click on the Moon, as it is seen from home at that
    instant. 409 `no_site`; 422 `out_of_ephemeris`."""
    place = globe.place_on_disc(_moon_from_home(at, conn), x, y)
    return MoonPlace(feature=None if place is None else globes.moon_name_at(*place))
