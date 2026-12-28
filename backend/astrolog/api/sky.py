"""The photographed sky under the field (carta.md, ADR 0057): which maps, and their tiles."""

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

from .. import sky_maps
from ..sky_maps import Look, Miss, SkyMap

# Where Aladin asks the tiles, one folder per map: open without the key (`access.TILES`).
TILES_PATH = "/api/v1/sky/hips/"

router = APIRouter(prefix="/api/v1", tags=["planner"])

# The type of each file a HiPS has, by its extension; the map's card has none.
_TYPES = {
    "jpg": "image/jpeg",
    "png": "image/png",
    "fits": "application/fits",  # [C RFC 4047]
}
# What a missing file answers. [C RFC 9110 15.5.5: 404, 15.6.5: 504]
_STATUS = {Miss.NO_TILE: 404, Miss.UNREACHABLE: 504}


class SkyMapOut(BaseModel):
    """A map to put under the field, its name from the key."""

    key: SkyMap
    url: str = Field(description="Its HiPS folder on this server, as Aladin Lite takes it.")
    format: str = Field(description="Its tiles: `jpeg`, `png` or `fits`.")
    covered: bool = Field(description="Whether it has sky at the declination asked.")
    credit: str = Field(description="Author and licence, shown with the map; never translated.")
    look: Look | None = Field(description="Null: its tiles are pictures already.")


class SkyMaps(BaseModel):
    """Answer of `GET /sky/maps`: every map, in the page's order."""

    maps: list[SkyMapOut]


@router.get("/sky/maps", response_model=SkyMaps)
def sky_map_list(
    dec_deg: float = Query(..., ge=-90, le=90),  # [T] the sphere
) -> SkyMaps:
    """The maps to choose from, each with whether it covers this declination: outside, a map is
    black, and the page says it and shows DSS2, that covers the whole sky."""
    return SkyMaps(
        maps=[
            SkyMapOut(
                key=key,
                url=TILES_PATH + key.value,
                format=source.format,
                covered=sky_maps.covers(key, dec_deg),
                credit=source.credit,
                look=source.look,
            )
            for key, source in sky_maps.SOURCES.items()
        ]
    )


# [C RFC 9110 15.3.1: 200 OK]
@router.get(
    TILES_PATH.removeprefix(router.prefix) + "{key}/{path:path}",
    response_class=Response,
    responses={200: {"content": {"image/jpeg": {}, "image/png": {}, _TYPES["fits"]: {}}}},
)
def sky_map_file(request: Request, key: SkyMap, path: str) -> Response:
    """A file of the map's HiPS (IVOA HiPS 1.0): a tile, its description, its coverage. Read from
    this server's disk, or brought from the CDS the first time. Asked by Aladin Lite, without the
    key: public surveys, from a fixed host.

    404 `no_tile`: no sky of this map there, or not a HiPS file. 504 `map_unreachable`."""
    content = request.app.state.sky_tiles.read(key, path)
    if isinstance(content, Miss):
        raise HTTPException(status_code=_STATUS[content], detail={"code": content.value})
    return Response(
        content,
        media_type=_TYPES.get(path.rpartition(".")[2], "text/plain"),
        headers={
            "Cache-Control": f"public, max-age={sky_maps.KEPT_S}",
            "X-Content-Type-Options": "nosniff",
        },
    )
