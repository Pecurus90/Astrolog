"""The sky dome's data (carta.md, "La cupola"): the fixed sky, tonight's turn over the home site,
and what was shot. The catalogue's objects are `/sky/objects` asked over the whole sky."""

import json
import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, Request, Response

from ..catalog import sky_chart
from ..catalog.sky_chart import SkyFile
from ..site_of import home_site
from ..spine import sky_objects
from ..spine.planner_list import SkyState
from . import kept_file
from .deps import get_db
from .models_dome import DomeSky, ShotObject, ShotObjects, SkyChart, SkyNight
from .tonight import written_tonight

router = APIRouter(prefix="/api/v1", tags=["planner"])

# The edges of a site as `ephemeris.edges.profiles` wrote them.
_EDGES = "SELECT horizon_window_json ->> '$.profiles' FROM sites WHERE id = ?"


def _shipped(request: Request, file: SkyFile, content_type: str) -> Response:
    """A file of the fixed sky, or 304 when the page has it."""
    tag = sky_chart.digest(sky_chart.FOLDER / file)
    return kept_file.answer(request, tag, content_type, lambda: sky_chart.read(file))


# [C RFC 9110 15.3.1: 200 OK]
@router.get("/sky/chart", response_class=Response, responses={200: {"model": SkyChart}})
def sky_fixed(request: Request) -> Response:
    """The sky that does not change with the night: stars, constellation figures, ecliptic. Shipped
    with the app: 304 when the page has it already. Names of the constellations are the IAU's
    Latin ones, by `code`."""
    return _shipped(request, SkyFile.CHART, "application/json")


# [C RFC 9110 15.3.1: 200 OK]
@router.get(
    "/sky/milky-way", response_class=Response, responses={200: {"content": {"image/png": {}}}}
)
def sky_milky_way(request: Request) -> Response:
    """The Milky Way's light as a grey picture, black where there is none: right ascension 0 to
    360 degrees from left to right, declination 90 to -90 from top to bottom. 304 when the page
    has it already."""
    return _shipped(request, SkyFile.MILKY_WAY, "image/png")


def _edges(conn: sqlite3.Connection, site_id: int) -> dict[str, Any]:
    """The two edges that count, margin in; None each without."""
    written = conn.execute(_EDGES, (site_id,)).fetchone()[0]
    profiles = json.loads(written) if written else {}
    return {k: profiles.get(k) for k in ("from_deg", "to_deg")}


@router.get("/sky/night", response_model=SkyNight)
def sky_night(conn: sqlite3.Connection = Depends(get_db)) -> SkyNight:
    """Tonight over the home site: how the sky turns from noon to noon, where the Sun, the Moon
    and the planets are, and the site's two edges. Read as `tonight_sky` wrote it, never computed;
    `/tonight` has the same night's hours, twilights and Moon phase."""
    home = home_site(conn)
    if home is None:
        return SkyNight(
            state=SkyState.NO_SITE,
            night=None,
            site=None,
            timezone=None,
            from_deg=None,
            to_deg=None,
        )
    row = written_tonight(conn, home)
    sky = DomeSky() if row is None else DomeSky.model_validate_json(row["dome_json"])
    missing = SkyState.PENDING if home.timezone else SkyState.NO_SITE
    return SkyNight(
        state=missing if row is None else SkyState.READY,
        night=None if row is None else row["night_date"],
        site=home.name,
        timezone=home.timezone,
        **_edges(conn, home.id),
        **dict(sky),
    )


@router.get("/sky/shot", response_model=ShotObjects)
def sky_shot(conn: sqlite3.Connection = Depends(get_db)) -> ShotObjects:
    """What the archive holds, where it is in the sky, with its hours: the map of what was shot.
    One row per object, so it does not page. The Moon, the planets, comets and asteroids are not
    here: they have no fixed place."""
    return ShotObjects(
        objects=[
            ShotObject(
                key=o.key,
                label=o.label,
                group=o.group,
                ra_deg=o.ra_deg,
                dec_deg=o.dec_deg,
                size_major_arcmin=o.size_major,
                frames=s.frames,
                integration_s=s.integration_s,
                untimed=s.untimed,
            )
            for o, s in sky_objects.shot(conn)
        ]
    )
