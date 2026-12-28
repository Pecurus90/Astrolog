"""What is on the photographed sky (carta.md, "Cosa c'e' qui"): the objects of a view, as far as
their labels have room, and everything under one point. Read from what is written."""

import datetime as dt
import math
import sqlite3
from collections.abc import Iterator
from dataclasses import dataclass

from ..catalog.load import unit_vector
from ..catalog.lookup import IN_BOX, Cone
from ..catalog.sky_labels import WHOLE_SKY_DEG, SkyGroup
from ..db import config
from ..units import ARCMIN_PER_DEG, radius_deg
from ..vocab.bodies import ADDED_SLUG
from . import planner_frame, planner_list
from .planner_list import Criteria, Extent, SkyState
from .project_panels import MOSAIC_MAX, OVERLAP_START_PCT, Framing, mosaic_side, unshift

# [T] half of the widest object, in degrees: how far outside a view one that enters it can be.
_WIDEST = f"SELECT COALESCE(MAX(size_major_arcmin), 0) / {2 * ARCMIN_PER_DEG} FROM catalog_entries"  # noqa: S608
# The catalogue's objects with their label and their place.
_OBJECTS = (
    "SELECT e.slug AS key, l.label, l.sky_group, l.spacing_deg, e.ra_deg, e.dec_deg,"
    " e.size_major_arcmin AS size_major, e.size_minor_arcmin AS size_minor,"
    " e.position_angle_deg AS angle_deg, e.x, e.y, e.z"
    " FROM catalog_entries e JOIN catalog_labels l ON l.slug = e.slug "
)
# In a box, as their labels have room; `IN_BOX` before the spacing.
_IN_VIEW = _OBJECTS + f"WHERE {IN_BOX} AND l.spacing_deg >= ?"
# Those the archive holds.
_HELD = _OBJECTS + "WHERE e.slug IN (SELECT catalog_slug FROM archive_rows)"  # noqa: S608
# Objects added by name: no size and no catalogue.
_ADDED = "SELECT key, name, ra_deg, dec_deg FROM added_objects"


@dataclass(frozen=True, slots=True)
class SkyObject:
    """An object as the sky draws it: label, group, place, ellipse (arcmin, angle from North
    through East)."""

    key: str
    label: str
    group: SkyGroup
    spacing_deg: float
    ra_deg: float
    dec_deg: float
    size_major: float | None
    size_minor: float | None
    angle_deg: float | None


@dataclass(frozen=True, slots=True)
class Sight:
    """A circle of sky, and the degrees a label's room takes on it."""

    ra_deg: float
    dec_deg: float
    radius_deg: float
    spacing_deg: float


@dataclass(frozen=True, slots=True)
class Field:
    """The setup's field, one panel, sides in degrees."""

    width_deg: float
    height_deg: float


@dataclass(frozen=True, slots=True)
class Wanted:
    """What the page's filters keep: the groups lit, only what was never shot, and with a field
    only what is not lost in it."""

    groups: frozenset[SkyGroup]
    never_shot: bool = False
    field: Field | None = None
    fits_field: bool = False


@dataclass(frozen=True, slots=True)
class Seen:
    """An object with what tonight and the setup say of it; None: not known."""

    at: SkyObject
    good_tonight: bool | None
    mosaic: tuple[int, int] | None


@dataclass(frozen=True, slots=True)
class View:
    """The objects of a view with tonight's state; `archive_empty`: nothing was ever shot."""

    state: SkyState
    archive_empty: bool
    seen: list[Seen]


def _added(conn: sqlite3.Connection) -> Iterator[SkyObject]:
    """The objects added by name."""
    for key, name, ra, dec in conn.execute(_ADDED):
        yield SkyObject(ADDED_SLUG + key, name, SkyGroup.OTHER, WHOLE_SKY_DEG, ra, dec,
                        None, None, None)  # fmt: skip


def _placed(row: sqlite3.Row) -> tuple[SkyObject, tuple[float, float, float]]:
    """A catalogue object from its `_OBJECTS` row, with its unit vector."""
    found = dict(row)
    place = (found.pop("x"), found.pop("y"), found.pop("z"))
    return SkyObject(group=SkyGroup(found.pop("sky_group")), **found), place


def _near(conn: sqlite3.Connection, s: Sight) -> Iterator[tuple[SkyObject, float]]:
    """Objects whose circle enters the one asked, with their distance: the added ones, always, and
    the catalogue's whose label has room."""
    whole = Cone.around(s.ra_deg, s.dec_deg, WHOLE_SKY_DEG)
    for o in _added(conn):
        sep = whole.separation_deg(unit_vector(o.ra_deg, o.dec_deg))
        if sep is not None and sep <= s.radius_deg:
            yield o, sep
    widest = conn.execute(_WIDEST).fetchone()[0]
    circle = Cone.around(s.ra_deg, s.dec_deg, s.radius_deg + widest)
    for row in conn.execute(_IN_VIEW, (*circle.box(), s.spacing_deg)):
        o, place = _placed(row)
        sep = circle.separation_deg(place)
        if sep is not None and sep <= s.radius_deg + radius_deg(o.size_major):
            yield o, sep


def shot(conn: sqlite3.Connection) -> list[tuple[SkyObject, planner_list.Shot]]:
    """What the archive holds of the objects with a fixed place, the longest integration first."""
    held = planner_list.shots(conn)
    objects = [*_added(conn), *(_placed(row)[0] for row in conn.execute(_HELD))]
    found = [(o, held[o.key]) for o in objects if o.key in held]
    return sorted(found, key=lambda f: (-f[1].integration_s, f[0].key))


def least_mosaic(o: Extent, field: Field) -> tuple[int, int] | None:
    """The fewest panels, columns by rows, whose whole field holds the object at some angle, at the
    starting overlap; None without a size, or past the largest mosaic."""
    sides = range(1, MOSAIC_MAX + 1)
    for cols, rows in sorted(((c, r) for c in sides for r in sides), key=lambda g: g[0] * g[1]):
        width = mosaic_side(field.width_deg, cols, OVERLAP_START_PCT)
        height = mosaic_side(field.height_deg, rows, OVERLAP_START_PCT)
        if planner_list.fits(o, width, height):
            return cols, rows
    return None


def _kept(o: SkyObject, w: Wanted, shot: set[str], small_pct: int) -> bool:
    """Whether the filters keep it. A size nobody knows is not a small one."""
    if o.group not in w.groups or (w.never_shot and o.key in shot):
        return False
    if not w.fits_field or w.field is None or o.size_major is None:
        return True
    short = min(w.field.width_deg, w.field.height_deg)
    return 2 * radius_deg(o.size_major) >= short * small_pct / 100


def _tonight(
    conn: sqlite3.Connection, prefs: config.Preferences, night: dt.date
) -> planner_list.TonightSky:
    """Tonight as "Migliori di stanotte" starts: the Impostazioni's altitude, broadband's Moon."""
    c = Criteria(altitude_deg=prefs.planner_alt_deg, duration_min=prefs.planner_min_min)
    return planner_list.tonight_sky(conn, c, night)


def _seen(o: SkyObject, w: Wanted, sky: planner_list.TonightSky, prefs: config.Preferences) -> Seen:
    """An object with tonight's word and its panels in the field."""
    return Seen(
        o,
        None if sky.minutes is None else sky.minutes.get(o.key, 0) >= prefs.planner_min_min,
        None if w.field is None else least_mosaic(o, w.field),
    )


def view(conn: sqlite3.Connection, s: Sight, w: Wanted, night: dt.date) -> View:
    """The objects to draw over a view, the ones that come first in front."""
    prefs = config.read(conn)
    shot = set(planner_list.shots(conn))
    sky = _tonight(conn, prefs, night)
    found = [o for o, _ in _near(conn, s) if _kept(o, w, shot, prefs.planner_small_pct)]
    found.sort(key=lambda o: (-o.spacing_deg, o.key))
    return View(sky.state, not shot, [_seen(o, w, sky, prefs) for o in found])


def _holds(o: SkyObject, ra_deg: float, dec_deg: float) -> bool:
    """Whether the object's ellipse holds the point, on the plane at its centre."""
    if o.size_major is None:
        return False
    shape = planner_frame.Shape(o.size_major, o.size_minor, o.angle_deg, o.ra_deg, o.dec_deg)
    a, b, angle = shape.axes_deg()
    # turned by the ellipse's angle, its major axis is the plane's vertical
    at = unshift(Framing(o.ra_deg, o.dec_deg, angle, 1, 1, 0), ra_deg, dec_deg)
    return at is not None and b > 0 and math.hypot(at[0] / b, at[1] / a) <= 1


def under(
    conn: sqlite3.Connection,
    point: tuple[float, float],
    tolerance_deg: float,
    w: Wanted,
    night: dt.date,
) -> list[tuple[Seen, planner_list.Row]]:
    """Every object whose ellipse holds the point, or whose centre is within the tolerance, drawn
    or not; the largest first, the ones without a size last."""
    prefs = config.read(conn)
    shot = planner_list.shots(conn)
    sky = _tonight(conn, prefs, night)
    found = [
        o
        for o, sep in _near(conn, Sight(*point, tolerance_deg, 0))
        if (sep <= tolerance_deg or _holds(o, *point))
        and _kept(o, w, set(shot), prefs.planner_small_pct)
    ]
    found.sort(key=lambda o: (-radius_deg(o.size_major), -o.spacing_deg, o.key))
    entries = planner_list.entries(conn) if found else {}
    return [
        (_seen(o, w, sky, prefs), planner_list.row_of(entries[o.key], sky, shot.get(o.key)))
        for o in found
    ]
