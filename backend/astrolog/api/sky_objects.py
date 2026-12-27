"""What is on the photographed sky (carta.md, "Cosa c'e' qui"): the objects to draw over a view,
and the ones under a point of it."""

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field

from ..catalog.sky_labels import SkyGroup
from ..site_of import home_tonight
from ..spine import sky_objects
from ..spine.planner_list import SkyState
from .deps import get_db
from .models_planner import ListRow
from .planner import list_row

router = APIRouter(prefix="/api/v1", tags=["planner"])


class SkyQuery(BaseModel):
    """A place on the sky and what the page's filters keep there."""

    model_config = ConfigDict(extra="forbid")

    ra_deg: float = Field(ge=0, le=360)  # [T] the sphere
    dec_deg: float = Field(ge=-90, le=90)  # [T] the sphere
    group: list[SkyGroup] = Field([], description="The groups lit in the legend; none: no object.")
    never: bool = Field(False, description="Only what the archive never shot.")
    width_deg: float | None = Field(None, gt=0, description="The setup's field, one panel.")
    height_deg: float | None = Field(None, gt=0)
    fits: bool = Field(
        False,
        description="Without what is lost in the field: under `planner_small_pct` of its short "
        "side. What is larger stays, with its panels. Without a field it does not count.",
    )

    def wanted(self) -> sky_objects.Wanted:
        """The filters, as the domain takes them."""
        w, h = self.width_deg, self.height_deg
        return sky_objects.Wanted(
            groups=frozenset(self.group),
            never_shot=self.never,
            field=None if w is None or h is None else sky_objects.Field(w, h),
            fits_field=self.fits,
        )


class SkyViewQuery(SkyQuery):
    """A view of the sky, by its centre."""

    # [T] the whole sky
    radius_deg: float = Field(gt=0, le=180, description="From the centre to the view's corner.")
    spacing_deg: float = Field(ge=0, description="The degrees a label's room takes on the screen.")


class SkyPointQuery(SkyQuery):
    """A point of the sky, with the reach of a finger or of the mouse."""

    tolerance_deg: float = Field(ge=0, le=10)  # [T] a few px, even on the widest view


class Mosaic(BaseModel):
    """The fewest panels that hold an object, columns by rows; 1 x 1: it fits the field."""

    cols: int
    rows: int


class SkyObjectOut(BaseModel):
    """An object to draw: its label, its group in the legend, its ellipse."""

    key: str = Field(description="The catalogue slug, or `added:` and the key of an added object.")
    label: str = Field(description="Its designation in the group's catalogue.")
    group: SkyGroup = Field(description="The first of the legend's groups it belongs to.")
    ra_deg: float
    dec_deg: float
    size_major_arcmin: float | None = Field(description="Null: nobody knows, a dot.")
    size_minor_arcmin: float | None = Field(description="Null, or without an angle: a circle.")
    angle_deg: float | None = Field(description="Major axis from North through East.")
    good_tonight: bool | None = Field(
        description="Visible for the Impostazioni's duration above their altitude, broadband's "
        "Moon, as `/planner/list`; null: tonight is not written."
    )
    mosaic: Mosaic | None = Field(
        description="At the starting overlap, at some angle. Null: no field or no size, or it "
        "takes more than the largest mosaic."
    )


class SkyObjects(BaseModel):
    """Answer of `GET /sky/objects`."""

    state: SkyState
    archive_empty: bool = Field(description="No frame in the archive: `never` changes nothing.")
    objects: list[SkyObjectOut] = Field(description="The ones that come first in front.")


class SkyUnderOut(SkyObjectOut):
    """An object under a point, with its row of the Planner's lists."""

    row: ListRow


class SkyUnder(BaseModel):
    """Answer of `GET /sky/objects/at`."""

    objects: list[SkyUnderOut] = Field(description="The largest first; without a size, last.")


def _out(s: sky_objects.Seen) -> dict[str, object]:
    """The fields of `SkyObjectOut`."""
    o = s.at
    return {
        "key": o.key, "label": o.label, "group": o.group, "ra_deg": o.ra_deg,
        "dec_deg": o.dec_deg, "size_major_arcmin": o.size_major,
        "size_minor_arcmin": o.size_minor, "angle_deg": o.angle_deg,
        "good_tonight": s.good_tonight,
        "mosaic": None if s.mosaic is None else Mosaic(cols=s.mosaic[0], rows=s.mosaic[1]),
    }  # fmt: skip


@router.get("/sky/objects", response_model=SkyObjects)
def sky_objects_in_view(
    q: Annotated[SkyViewQuery, Query()], conn: sqlite3.Connection = Depends(get_db)
) -> SkyObjects:
    """The catalogue's objects over a view of the sky, as a road map names its towns: an object is
    there when the nearest one of its group that comes before it, larger and brighter, is at least
    `spacing_deg` away. Coming closer only adds. One whose centre is outside is there too if it
    enters the view; the objects added by name always are."""
    sight = sky_objects.Sight(q.ra_deg, q.dec_deg, q.radius_deg, q.spacing_deg)
    found = sky_objects.view(conn, sight, q.wanted(), home_tonight(conn))
    return SkyObjects(
        state=found.state,
        archive_empty=found.archive_empty,
        objects=[SkyObjectOut.model_validate(_out(s)) for s in found.seen],
    )


@router.get("/sky/objects/at", response_model=SkyUnder)
def sky_objects_at(
    q: Annotated[SkyPointQuery, Query()], conn: sqlite3.Connection = Depends(get_db)
) -> SkyUnder:
    """Everything under a point of the sky: the objects whose ellipse holds it or whose centre is
    within `tolerance_deg`, also the ones the view has no room to name."""
    found = sky_objects.under(
        conn, (q.ra_deg, q.dec_deg), q.tolerance_deg, q.wanted(), home_tonight(conn)
    )
    return SkyUnder(
        objects=[SkyUnderOut.model_validate({**_out(s), "row": list_row(r)}) for s, r in found]
    )
