"""What a satellite's transit asks from outside (docs/domini/eventi.md): the street map under its
strip and the true time. Both only at the user's gesture."""

import time

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from .. import ground_map
from ..sky_maps import Miss

router = APIRouter(prefix="/api/v1/planner", tags=["planner"])

# The code of each reason a tile is not given. [C RFC 9110 15.5.5 and 15.6.5]
_STATUS = {Miss.NO_TILE: 404, Miss.UNREACHABLE: 504}


class GroundMap(BaseModel):
    """Answer of `GET /planner/ground`: how near one may look and who made the map."""

    zoom_min: int
    zoom_max: int
    credit: str = Field(description="Shown on the map, never translated.")
    credit_url: str


class ClockReading(BaseModel):
    """Answer of `POST /planner/clock`: the two instants of the server's part, in true time. The
    page puts its own two around them (RFC 5905, 8) and has its computer's offset."""

    received_ms: float = Field(description="When the question arrived, ms from 1970, true time.")
    replied_ms: float = Field(description="When the answer left, the same.")
    server: str = Field(description="Who said the true time.")


@router.get("/ground", response_model=GroundMap)
def ground() -> GroundMap:
    """The street map's bounds and credit. Always 200."""
    return GroundMap(
        zoom_min=ground_map.ZOOMS.start,
        zoom_max=ground_map.ZOOMS.stop - 1,
        credit=ground_map.CREDIT,
        credit_url=ground_map.CREDIT_URL,
    )


# [C RFC 9110 15.3.1: 200 OK]
@router.get(
    "/ground/{z}/{x}/{y}",
    response_class=Response,
    responses={200: {"content": {"image/png": {}}}},
)
def ground_tile(request: Request, z: int, x: int, y: int) -> Response:
    """A tile of the street map: from this server's disk, or brought from OpenStreetMap.

    404 `no_tile`: there is none there. 504 `map_unreachable`."""
    content = request.app.state.ground_tiles.read(z, x, y)
    if isinstance(content, Miss):
        raise HTTPException(status_code=_STATUS[content], detail={"code": content.value})
    return Response(
        content,
        media_type="image/png",
        headers={
            "Cache-Control": f"private, max-age={ground_map.KEPT_S}",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/clock", response_model=ClockReading)
def check_clock(request: Request) -> ClockReading:
    """Asks a public time server how far this server's clock is, and answers in true time.

    504 `time_unreachable`: no server answers."""
    received = time.time()
    reading = request.app.state.true_time.read()
    if reading is None:
        raise HTTPException(status_code=504, detail={"code": "time_unreachable"})
    return ClockReading(
        received_ms=(received + reading.offset_s) * 1000,
        replied_ms=(time.time() + reading.offset_s) * 1000,
        server=reading.server,
    )
