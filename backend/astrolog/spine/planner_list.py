"""The Planner's lists (planner.md, "Trova"): Migliori di stanotte under the Criteri, Progetti in
corso, Le mie riprese. Reads the hours the sky round wrote: picks and orders, never counts."""

import datetime as dt
import json
import sqlite3
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Protocol

import numpy as np

from ..catalog import designation
from ..catalog.family import TYPE_FAMILY, Family
from ..db import config
from ..site_of import home_site
from ..units import ARCMIN_PER_DEG
from ..vocab.bodies import ADDED_SLUG
from . import catalog_sky, project_panels, project_read, rigs


class ListName(StrEnum):
    """Which planner list to show: the best tonight, the projects, or the objects shot."""

    BEST = "best"
    PROJECTS = "projects"
    SHOTS = "shots"


class Order(StrEnum):
    """The tavola's seven (Planner v84:857-859); hours first."""

    HOURS = "hours"
    ALTITUDE = "altitude"
    CATALOGUE = "catalogue"
    SIZE = "size"
    MAGNITUDE = "magnitude"
    SURFACE = "surface_brightness"
    HIGHEST_AT = "highest_at"


class TypeGroup(StrEnum):
    """The tavola's six kinds (cupola.js:58)."""

    GALAXIES = "galaxies"
    NEBULAE = "nebulae"
    PLANETARY = "planetary_nebulae"
    REMNANTS = "supernova_remnants"
    OPEN = "open_clusters"
    GLOBULAR = "globular_clusters"


# Catalog types with a Criteri kind of their own, not their family's.
_OWN_GROUP = {
    "PLANETARY_NEBULA": frozenset({TypeGroup.PLANETARY}),
    "SUPERNOVA_REMNANT": frozenset({TypeGroup.REMNANTS}),
    "GLOBULAR_CLUSTER": frozenset({TypeGroup.GLOBULAR}),
    # OpenNGC `Cl+N` and Sesame `Cl*`: young clusters, the open ones
    "OPEN_CLUSTER": frozenset({TypeGroup.OPEN}),
    "STAR_CLUSTER": frozenset({TypeGroup.OPEN}),
    "CLUSTER_NEBULA": frozenset({TypeGroup.OPEN, TypeGroup.NEBULAE}),  # M 42 (#187)
}
# Criteri kind of every other galaxy or nebula type, by its family.
_FAMILY_GROUP = {Family.GALAXY: TypeGroup.GALAXIES, Family.NEBULA: TypeGroup.NEBULAE}


def type_groups(type_code: str | None) -> frozenset[TypeGroup]:
    """Empty: stars and the rest, in no kind of the Criteri. Two for a cluster with its nebula."""
    if type_code is None:
        return frozenset()
    if type_code in _OWN_GROUP:
        return _OWN_GROUP[type_code]
    family = TYPE_FAMILY.get(type_code)
    group = _FAMILY_GROUP.get(family) if family else None
    return frozenset() if group is None else frozenset({group})


class CatalogueGroup(StrEnum):
    """The catalogue choices of the planner's criteria: Messier, NGC, IC, Sharpless or other."""

    MESSIER = "messier"
    NGC = "ngc"
    IC = "ic"
    SH2 = "sh2"
    OTHER = "other"


# Catalogue code -> Criteri catalogue choice; any other code is "other".
_CATALOGUE_GROUP = {
    "M": CatalogueGroup.MESSIER,
    "NGC": CatalogueGroup.NGC,
    "IC": CatalogueGroup.IC,
    "Sh2": CatalogueGroup.SH2,
}


class ArchiveChoice(StrEnum):
    """Which objects the planner's criteria keep by the archive: all, never shot, or shot."""

    ALL = "all"
    NEVER = "never"
    SHOT = "shot"


class Direction(StrEnum):
    """Sectors of 45 degrees from north, in `catalog_sky`'s order."""

    N = "n"
    NE = "ne"
    E = "e"
    SE = "se"
    S = "s"
    SW = "sw"
    W = "w"
    NW = "nw"


def direction_of(azimuth_deg: float) -> Direction:
    """The sector an azimuth falls in, centred on its compass point: 'verso sud-est'."""
    sectors = list(Direction)
    return sectors[round(azimuth_deg / catalog_sky.SECTOR_DEG) % len(sectors)]


class SkyState(StrEnum):
    """Whether tonight's written sky is ready, stale and being rewritten, pending, or has no
    site."""

    READY = "ready"
    STALE = "stale"  # written for older thresholds or catalogue: shown, being rewritten
    PENDING = "pending"  # tonight not written yet
    NO_SITE = "no_site"  # no home site or no zone


@dataclass(frozen=True, slots=True)
class Criteria:
    """The planner's criteria: altitude, duration, Moon band, directions, types, catalogues,
    archive, fields, magnitude, surface, size and coordinate ranges."""

    altitude_deg: int
    duration_min: int
    moon: str = "broad"  # a `catalog_sky.BANDS`
    directions: frozenset[Direction] = frozenset()
    types: frozenset[TypeGroup] = frozenset()
    catalogues: frozenset[CatalogueGroup] = frozenset()
    archive: ArchiveChoice = ArchiveChoice.ALL
    fields: tuple[tuple[float, float], ...] = ()  # sides in degrees, every one must hold it
    magnitude_max: float | None = None
    surface_max: float | None = None
    size_min: float | None = None
    size_max: float | None = None
    dec_min: float | None = None
    dec_max: float | None = None
    ra_min: float | None = None
    ra_max: float | None = None
    constellation: str | None = None


class Extent(Protocol):
    """How large an object is: its axes in arcmin and their angle."""

    @property
    def size_major(self) -> float | None:
        """The major axis; None: nobody knows."""

    @property
    def size_minor(self) -> float | None:
        """The minor axis; None: a circle."""

    @property
    def angle_deg(self) -> float | None:
        """The major axis from North through East; None: a circle."""


@dataclass(frozen=True, slots=True)
class Entry:
    """A catalogue object as the planner lists it: names, type, position, size, magnitude,
    catalogues."""

    key: str
    name: str
    common_name: str | None
    type_code: str | None
    constellation: str | None
    ra_deg: float
    dec_deg: float
    size_major: float | None  # arcmin
    size_minor: float | None
    angle_deg: float | None
    magnitude: float | None
    surface: float | None
    catalogues: frozenset[CatalogueGroup]
    candidate: bool  # a discovery no spectrum confirms

    @property
    def known(self) -> bool:
        """A common name or Messier, as the search's order."""
        return self.common_name is not None or CatalogueGroup.MESSIER in self.catalogues


@dataclass(frozen=True, slots=True)
class Shot:
    """What the archive holds of an object: frames, integration, untimed frames and productions."""

    frames: int
    integration_s: float
    untimed: int
    productions: int


@dataclass(frozen=True, slots=True)
class Row:
    """One object of a planner list: entry, minutes visible, highest point, transit, Moon distance,
    what the archive holds and its project."""

    entry: Entry
    visible_min: int | None  # None: tonight not written
    highest_alt: float | None
    highest_at: str | None
    transit_at: str | None
    moon_deg: int | None
    shot: Shot | None
    project: dict | None = None  # `project_read.rows`' row


@dataclass(frozen=True, slots=True)
class Listing:
    """A planner list as the page gets it: sky state, night, written altitudes, empty archive,
    rows."""

    state: SkyState
    night: str | None
    altitudes: list[int]  # the altitudes written, the Criteri's choices
    archive_empty: bool
    rows: list[Row]


# Every catalog entry with its catalogues, then the added objects under their prefixed key.
_ENTRIES = """
SELECT e.slug, e.name, e.common_name, e.type_code, e.constellation, e.ra_deg, e.dec_deg,
       e.size_major_arcmin, e.size_minor_arcmin, e.position_angle_deg, e.magnitude,
       e.surface_brightness, (SELECT json_group_array(n.catalog) FROM catalog_names n
                              WHERE n.slug = e.slug), e.candidate
FROM catalog_entries e
UNION ALL
SELECT :added || key, name, NULL, type_code, NULL, ra_deg, dec_deg, NULL, NULL, NULL, NULL, NULL,
       '[]', 0
FROM added_objects
"""
# Per catalog object in the Archive: frames, integration s, untimed frames, productions.
_SHOTS = """
SELECT r.catalog_slug, SUM(r.frames), SUM(COALESCE(r.integration_s, 0)),
       SUM(COALESCE(r.untimed, 0)),
       (SELECT COUNT(*) FROM archive_productions p JOIN archive_rows q ON q.row_key = p.row_key
        WHERE q.catalog_slug = r.catalog_slug)
FROM archive_rows r WHERE r.catalog_slug IS NOT NULL GROUP BY r.catalog_slug
"""
# Tonight's written point per object: highest altitude and time, transit, Moon distance.
_TONIGHT = "SELECT key, highest_alt, highest_at, transit_at, moon_deg FROM catalog_tonight"


def _groups(codes: Iterable[str]) -> frozenset[CatalogueGroup]:
    """The Criteri catalogue choices an entry's catalogue codes fall in; none: "other"."""
    return frozenset(_CATALOGUE_GROUP.get(c, CatalogueGroup.OTHER) for c in codes) or frozenset(
        {CatalogueGroup.OTHER}
    )


def entries(conn: sqlite3.Connection) -> dict[str, Entry]:
    """Catalog entries and added objects the Planner can list, by key."""
    return {
        r[0]: Entry(*r[:12], catalogues=_groups(json.loads(r[12])), candidate=bool(r[13]))
        for r in conn.execute(_ENTRIES, {"added": ADDED_SLUG})
    }


def shots(conn: sqlite3.Connection) -> dict[str, Shot]:
    """What the Archive holds of each catalog object, by slug: frames, seconds, productions."""
    return {r[0]: Shot(int(r[1]), float(r[2]), int(r[3]), int(r[4])) for r in conn.execute(_SHOTS)}


def fits(entry: Extent, width_deg: float, height_deg: float) -> bool:
    """An angle exists that holds the ellipse (planner.md, "I giudizi"): its box at any angle has
    sides^2 between b^2 and a^2, summing to a^2+b^2. No angle or minor axis: major, short side."""
    if entry.size_major is None:
        return False
    a, short = entry.size_major / ARCMIN_PER_DEG, min(width_deg, height_deg)
    if entry.size_minor is None or entry.angle_deg is None:
        return a <= short
    b = entry.size_minor / ARCMIN_PER_DEG
    return b <= short and a * a + b * b <= width_deg**2 + height_deg**2


def rig_field(
    conn: sqlite3.Connection, rig_id: int, cols: int = 1, rows: int = 1, overlap_pct: float = 0
) -> tuple[float, float] | None:
    """The field `gear_numbers` wrote, of the mosaic when asked; None: the rig lacks a datum."""
    panel = rigs.written_field(conn, rig_id)
    if panel is None:
        return None
    return (
        project_panels.mosaic_side(panel[0], cols, overlap_pct),
        project_panels.mosaic_side(panel[1], rows, overlap_pct),
    )


def _within(value: float | None, low: float | None, high: float | None) -> bool:
    """Whether a value lies in the bounds, each optional; a missing value fails any bound."""
    if low is None and high is None:
        return True
    if value is None:
        return False
    return (low is None or value >= low) and (high is None or value <= high)


def _ra_within(ra: float, low: float | None, high: float | None) -> bool:
    """Circular: from 300 to 30 goes through 0, as the tavola (Planner v84:845)."""
    if low is None and high is None:
        return True
    lo, hi = 0.0 if low is None else low, 360.0 if high is None else high
    return lo <= ra <= hi if lo <= hi else ra >= lo or ra <= hi


def _catalogue_ok(e: Entry, c: Criteria, shot: bool) -> bool:
    """Whether an entry passes the Criteri's kind, catalogue, archive, constellation and fields."""
    if c.types and not type_groups(e.type_code) & c.types:
        return False
    if c.catalogues and not e.catalogues & c.catalogues:
        return False
    if c.archive is ArchiveChoice.NEVER and shot:
        return False
    if c.archive is ArchiveChoice.SHOT and not shot:
        return False
    if c.constellation is not None and e.constellation != c.constellation:
        return False
    return all(fits(e, w, h) for w, h in c.fields)


def _limits_ok(e: Entry, c: Criteria) -> bool:
    """Whether an entry's magnitude, surface brightness, size, Dec and RA are within the Criteri."""
    return (
        _within(e.magnitude, None, c.magnitude_max)
        and _within(e.surface, None, c.surface_max)
        and _within(e.size_major, c.size_min, c.size_max)
        and _within(e.dec_deg, c.dec_min, c.dec_max)
        and _ra_within(e.ra_deg, c.ra_min, c.ra_max)
    )


def _minutes(part: catalog_sky.Part, c: Criteria) -> dict[str, int] | None:
    """Visible minutes per object for the choice; chosen sectors add up, each sample in one.
    Altitude off the written grid (Impostazioni just changed): the nearest written one."""
    alts = part.grid["altitudes"]
    if not alts or c.moon not in part.grid["bands"]:
        return None
    alt = min(alts, key=lambda a: (abs(a - c.altitude_deg), -a))
    cube = part.data[part.grid["bands"].index(c.moon), :, alts.index(alt)]
    sectors = [list(Direction).index(d) + 1 for d in c.directions]
    picked = cube[sectors].sum(axis=0) if sectors else cube[0]
    return dict(zip(part.keys, np.asarray(picked).tolist(), strict=True))


def _last(value: float | str | None, *, descending: bool = False) -> tuple[bool, object]:
    """Missing values last whichever the direction."""
    if value is None:
        return (True, 0)
    return (False, -value if descending and not isinstance(value, str) else value)


def _tie(r: Row) -> tuple[object, ...]:
    """Tie-break of the lists: well-known objects first, then brighter, then by designation."""
    return (not r.entry.known, *_last(r.entry.magnitude), designation.sort_key(r.entry.name))


# Sort key of each list order, missing values last; ties by `_tie`, except catalogue
# (designation only) and magnitude (then designation).
_ORDERS: dict[Order, Callable[[Row], tuple[object, ...]]] = {
    Order.HOURS: lambda r: (*_last(r.visible_min, descending=True), *_tie(r)),
    Order.ALTITUDE: lambda r: (*_last(r.highest_alt, descending=True), *_tie(r)),
    Order.CATALOGUE: lambda r: designation.sort_key(r.entry.name),
    Order.SIZE: lambda r: (*_last(r.entry.size_major, descending=True), *_tie(r)),
    Order.MAGNITUDE: lambda r: (*_last(r.entry.magnitude), designation.sort_key(r.entry.name)),
    Order.SURFACE: lambda r: (*_last(r.entry.surface), *_tie(r)),
    Order.HIGHEST_AT: lambda r: (*_last(r.highest_at), *_tie(r)),
}


@dataclass(frozen=True, slots=True)
class TonightSky:
    """Tonight's written sky for the criteria: state, night, altitudes, visible minutes and
    points."""

    state: SkyState
    night: str | None
    altitudes: list[int]
    minutes: dict[str, int] | None
    points: dict[str, tuple]


def tonight_sky(conn: sqlite3.Connection, c: Criteria, night: dt.date) -> TonightSky:
    """Tonight's written sky for the Criteri: state, altitudes, visible minutes and points."""
    site = home_site(conn)
    if site is None or not site.timezone:
        return TonightSky(SkyState.NO_SITE, None, [], None, {})
    part = catalog_sky.read_part(conn, "hours")
    if part is None or part.night != night.isoformat():
        return TonightSky(SkyState.PENDING, None, [], None, {})
    fresh = part.basis == catalog_sky.tonight_basis(
        conn, site, night.isoformat(), config.read(conn)
    )
    points = {r[0]: r[1:] for r in conn.execute(_TONIGHT)}
    return TonightSky(
        SkyState.READY if fresh else SkyState.STALE,
        part.night,
        part.grid["altitudes"],
        _minutes(part, c),
        points,
    )


def row_of(e: Entry, sky: TonightSky, shot: Shot | None, project: dict | None = None) -> Row:
    """A list row: the entry with tonight's minutes and point, its shots and its project."""
    point = sky.points.get(e.key, (None, None, None, None))
    minutes = None if sky.minutes is None else sky.minutes.get(e.key)
    return Row(e, minutes, *point, shot=shot, project=project)


def _best(
    entries_: dict[str, Entry], sky: TonightSky, shot: dict[str, Shot], c: Criteria
) -> list[Row]:
    """Migliori di stanotte: entries visible at least the Criteri's minutes and passing them."""
    if sky.minutes is None:
        return []
    out = []
    for key, e in entries_.items():
        if sky.minutes.get(key, 0) < c.duration_min:
            continue
        if _catalogue_ok(e, c, key in shot) and _limits_ok(e, c):
            out.append(row_of(e, sky, shot.get(key)))
    return out


def _projects(conn: sqlite3.Connection, entries_: dict[str, Entry], sky: TonightSky) -> list[Row]:
    """In corso as the Progetti page; hours at the Criteri's altitude and Moon, any direction."""
    out = []
    for p in project_read.rows(conn):
        e = entries_.get(p["catalog_slug"])
        if p["group"] == "running" and e is not None:
            out.append(row_of(e, sky, None, p))
    return sorted(out, key=_ORDERS[Order.HOURS])


def _shot_rows(entries_: dict[str, Entry], sky: TonightSky, shot: dict[str, Shot]) -> list[Row]:
    """Objects of the archive in the catalogue (a comet moves: none), longest exposure first."""
    out = [row_of(entries_[k], sky, s) for k, s in shot.items() if k in entries_]
    return sorted(out, key=lambda r: (-(r.shot.integration_s if r.shot else 0), _tie(r)))


def listing(
    conn: sqlite3.Connection,
    which: ListName,
    c: Criteria,
    *,
    night: dt.date,
    order: Order = Order.HOURS,
) -> Listing:
    """Every row, in `order`; projects and shots keep their own."""
    # projects and shots: any direction (planner.md, "Trova")
    sky = tonight_sky(
        conn, c if which is ListName.BEST else replace(c, directions=frozenset()), night
    )
    entries_ = entries(conn)
    shot = shots(conn)
    if which is ListName.BEST:
        rows = sorted(_best(entries_, sky, shot, c), key=_ORDERS[order])
    elif which is ListName.PROJECTS:
        rows = _projects(conn, entries_, sky)
    else:
        rows = _shot_rows(entries_, sky, shot)
    return Listing(sky.state, sky.night, sky.altitudes, not shot, rows)
