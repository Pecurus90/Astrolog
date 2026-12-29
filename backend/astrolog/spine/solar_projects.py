"""Projects of the Solar system (sistema-solare.md, "Salvato in Progetti"): a body with the setup
and the choices of the Planner. No hours, no goal, no good months."""

import math
import sqlite3
from dataclasses import astuple, dataclass

from ..catalog import globes
from ..clock import now_iso
from ..db.inserted import inserted_id
from ..ephemeris.bodies import Body
from ..ephemeris.globe import Globe, place_on_disc, point_of_place
from . import rigs
from .body_frame import PlanetaryFilter, Zone

# A point on the limb itself has no place, by a rounding: it is asked this far inside.
_ON_DISC = 1 - 1e-9  # [T]
_TURN = 360  # [T] degrees of a turn

# What tells a project from another, in the order of `Choices` and then of `Pinned`.
COLUMNS = (
    "body", "rig_key", "factor", "filter", "rotation_deg", "overlap_pct",
    "zone_lat_deg", "zone_lon_deg", "zone_reach", "zone_width", "zone_height",
)  # fmt: skip
_LISTED = ", ".join(COLUMNS)  # the same, in a statement
_MARKS = ", ".join("?" * len(COLUMNS))  # segnaposto-ok: the columns, not the rows
# Every project, or one, last made first.
_ROWS = "SELECT * FROM solar_projects WHERE ? IS NULL OR id = ? ORDER BY id DESC"
# The project with the same choices; IS: a missing zone is equal to itself.
_SAME = f"SELECT id FROM solar_projects WHERE {' AND '.join(f'{c} IS ?' for c in COLUMNS)}"  # noqa: S608
# A new project: its choices, then when.
_INSERT = f"INSERT INTO solar_projects ({_LISTED}, created_at) VALUES ({_MARKS}, ?)"  # noqa: S608
# Other choices for one that is there.
_UPDATE = f"UPDATE solar_projects SET {', '.join(f'{c} = ?' for c in COLUMNS)} WHERE id = ?"  # noqa: S608
_DELETE = "DELETE FROM solar_projects WHERE id = ?"  # One project gone.


@dataclass(frozen=True, slots=True)
class Pinned:
    """A zone held to the body: its middle by coordinates, on the Sun longitude from the middle of
    the disc; `reach`, radii from there, 1 if on it; its sides in radii."""

    latitude_deg: float
    longitude_deg: float
    reach: float
    width: float
    height: float


@dataclass(frozen=True, slots=True)
class Choices:
    """What the Planner saves of a body. `overlap_pct` None: no mosaic; `zone` None: all of it."""

    body: Body
    rig_key: str
    factor: float
    filter: PlanetaryFilter
    rotation_deg: float
    overlap_pct: float | None
    zone: Pinned | None


@dataclass(frozen=True, slots=True)
class SolarProject:
    """A saved project; rig None: no rig has its key any more."""

    id: int
    choices: Choices
    rig_id: int | None
    rig_title: str | None
    created_at: str


def _meridian(body: Body, g: Globe) -> float:
    """Where the longitudes of a zone start: the Sun turns and its spots go, its disc stays."""
    return g.meridian_deg if body == "sun" else 0


def pin(body: Body, g: Globe, zone: Zone) -> Pinned:
    """The zone drawn on the disc as it is at that instant, held to the body."""
    radius = g.diameter_arcsec / 2
    x, y = (zone.x0 + zone.x1) / 2, (zone.y0 + zone.y1) / 2
    reach = max(1.0, math.hypot(x, y) / radius)
    inside = _ON_DISC / reach
    place = place_on_disc(g, x * inside, y * inside)
    assert place is not None  # brought inside the limb
    lat, lon = place
    turned = math.remainder(lon - _meridian(body, g), _TURN)
    return Pinned(
        lat, turned, reach, abs(zone.x1 - zone.x0) / radius, abs(zone.y1 - zone.y0) / radius
    )


def unpin(body: Body, g: Globe, zone: Pinned) -> Zone:
    """Where the zone is on the disc at another instant, North up."""
    radius = g.diameter_arcsec / 2
    x, y = point_of_place(g, zone.latitude_deg, zone.longitude_deg + _meridian(body, g))
    x, y = x * zone.reach, y * zone.reach
    w, h = zone.width * radius / 2, zone.height * radius / 2
    return Zone(x - w, y - h, x + w, y + h)


def place_name(choices: Choices) -> str | None:
    """What the middle of a zone of the Moon is called, IAU's; None: no name, or no zone there."""
    zone = choices.zone
    if choices.body != "moon" or zone is None or zone.reach > 1:
        return None
    named = globes.moon_name_at(zone.latitude_deg, zone.longitude_deg)
    return None if named is None else named.name


def _project(row: sqlite3.Row, by_key: dict[str, tuple[int, str]]) -> SolarProject:
    """A row with its rig as it is called now."""
    pinned = tuple(row[c] for c in COLUMNS[6:])
    rig_id, title = by_key.get(row["rig_key"], (None, None))
    return SolarProject(
        id=row["id"],
        choices=Choices(
            body=row["body"],
            rig_key=row["rig_key"],
            factor=row["factor"],
            filter=PlanetaryFilter(row["filter"]),
            rotation_deg=row["rotation_deg"],
            overlap_pct=row["overlap_pct"],
            zone=None if row["zone_lat_deg"] is None else Pinned(*pinned),
        ),
        rig_id=rig_id,
        rig_title=title,
        created_at=row["created_at"],
    )


def rows(conn: sqlite3.Connection, project_id: int | None = None) -> list[SolarProject]:
    """Every project, or one, last made first."""
    by_key = rigs.titles_by_key(conn)
    return [_project(r, by_key) for r in conn.execute(_ROWS, (project_id, project_id))]


def _values(c: Choices) -> tuple[object, ...]:
    """The choices as `COLUMNS` stores them."""
    zone = (None,) * 5 if c.zone is None else astuple(c.zone)
    return (
        c.body, c.rig_key, c.factor, c.filter.value, c.rotation_deg, c.overlap_pct, *zone,
    )  # fmt: skip


def same(conn: sqlite3.Connection, choices: Choices) -> int | None:
    """The project that already has these choices."""
    found = conn.execute(_SAME, _values(choices)).fetchone()
    return None if found is None else found[0]


def insert(conn: sqlite3.Connection, choices: Choices) -> int:
    """A new project; its id."""
    return inserted_id(conn.execute(_INSERT, (*_values(choices), now_iso())))


def update(conn: sqlite3.Connection, project_id: int, choices: Choices) -> None:
    """Other choices for a project that is there."""
    conn.execute(_UPDATE, (*_values(choices), project_id))


def delete(conn: sqlite3.Connection, project_id: int) -> None:
    """The project goes; nothing hangs on it."""
    conn.execute(_DELETE, (project_id,))
