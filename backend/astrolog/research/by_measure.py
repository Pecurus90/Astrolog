"""The register read by measure (ricerca-registro.md, "Misure"): the places with how far they are
from the orbit, and the brightness a series a night."""

import sqlite3
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ..units import median
from . import objects, residuals
from .published import State
from .register import AT_STATION, PLACE
from .residuals import Residual

# A place farther than this is no longer within a second of its orbit, and is drawn as such.
FAR = 1.0  # [T] arcseconds, the outer ring
# How much of the sky the target shows: what is out stays at its edge.
SHOWN = 1.6  # [T] arcseconds a side from the centre, the ring and half as much

# Each measure as its newest file says.
_SAID = """
JOIN register_objects o ON o.id = m.object_id
JOIN register_sources s ON s.measure_id = m.id
  AND s.file_id = (SELECT MAX(file_id) FROM register_sources WHERE measure_id = m.id)
"""
# Those of a station, an object and a year.
_WHERE = f"""
WHERE {AT_STATION} AND (:object IS NULL OR m.object_id = :object)
  AND (:year IS NULL OR substr(m.at_utc, 1, 4) = :year)
"""
# The places, the newest first, beside where the orbit puts them.
_PLACES = f"""
SELECT m.id, m.object_id, o.name, m.station, m.at_utc, m.state, m.published_in,
  s.ra_deg AS seen_ra, s.dec_deg AS seen_dec, s.mag, s.mag_err, s.band,
  p.ra_deg, p.dec_deg, p.ra_rate, p.dec_rate, p.ra_unsure, p.dec_unsure, p.altitude_deg,
  c.ra_arcsec AS their_ra, c.dec_arcsec AS their_dec, COALESCE(c.measures, 0) AS their_measures,
  COALESCE(c.stations, 0) AS their_stations
FROM register_measures m
LEFT JOIN register_orbits p ON p.measure_id = m.id AND p.at_utc = m.at_utc
{_SAID}
LEFT JOIN register_others c ON c.measure_id = m.id AND c.instant_utc = m.at_utc
  AND c.place_ra = s.ra_deg AND c.place_dec = s.dec_deg
{_WHERE} AND {PLACE}
ORDER BY m.at_utc DESC, m.id DESC LIMIT :most
"""  # noqa: S608 - constant text
# The brightnesses that are no place's.
_LIGHT = f"""
SELECT m.id, m.object_id, o.name, m.station, m.at_utc, m.state, s.mag, s.mag_err, s.fainter, s.band
FROM register_measures m
{_SAID}
{_WHERE} AND NOT {PLACE}
ORDER BY m.at_utc, m.id
"""  # noqa: S608 - constant text
# The years measured.
_YEARS = (
    "SELECT DISTINCT CAST(substr(at_utc, 1, 4) AS INTEGER) FROM register_measures ORDER BY 1 DESC"
)


@dataclass(frozen=True, slots=True)
class Asked:
    """Which measures: null, all."""

    station: str | None = None
    object_id: int | None = None
    year: int | None = None

    def row(self) -> dict[str, Any]:
        """For the queries."""
        year = None if self.year is None else f"{self.year:04}"
        return {"station": self.station, "object": self.object_id, "year": year}


@dataclass(frozen=True, slots=True)
class TargetDot:
    """A residual on the target, in arcseconds: those past the edge stay on it."""

    id: int
    x: float  # in right ascension
    y: float  # in declination
    far: bool


@dataclass(frozen=True, slots=True)
class LightSeries:
    """The brightnesses of an object in a night, in a band."""

    object_id: int
    name: str
    night: str | None
    band: str | None
    count: int
    mag_err: float | None  # the typical one; None: none said
    brightest: float | None  # None: never seen
    faintest: float | None
    state: State


def years(conn: sqlite3.Connection) -> list[int]:
    """The years measured, the newest first."""
    return [r[0] for r in conn.execute(_YEARS)]


def places(
    conn: sqlite3.Connection, asked: Asked, every: bool = False
) -> list[tuple[dict[str, Any], Residual | None]]:
    """The places measured, the newest first, each with what tells how good it is (`judged`); None:
    no orbit there yet. `every`: for a count, not only as many as a screen draws."""
    most = -1 if every else objects.MEASURES_MOST  # [C sqlite.org/lang_select: below 0, no limit]
    rows = conn.execute(_PLACES, asked.row() | {"most": most})
    return [
        (dict(r), None if r["ra_deg"] is None else residuals.judged(from_orbit(r), r)) for r in rows
    ]


def from_orbit(r: Mapping[str, Any] | sqlite3.Row) -> Residual:
    """How far a place of `places` is from its orbit, whatever the others say."""
    return residuals.of((r["seen_ra"], r["seen_dec"]), r)


def judged(
    rows: Iterable[tuple[dict[str, Any], Residual | None]],
) -> list[tuple[dict[str, Any], Residual]]:
    """The residuals that tell of the measures: not those the Center refused, nor those of an orbit
    not sure."""
    return [
        (r, x)
        for r, x in rows
        if x is not None and r["state"] != State.REJECTED and x.unsure <= residuals.UNSURE
    ]


def far(x: Residual) -> bool:
    """Whether a place is no longer within a second of where it should be."""
    return x.size > FAR


def _edge(v: float) -> float:
    """A coordinate within the target."""
    return max(-SHOWN, min(SHOWN, v))


def target(good: Iterable[tuple[dict[str, Any], Residual]]) -> list[TargetDot]:
    """The residuals as the target draws them."""
    return [TargetDot(r["id"], _edge(x.ra), _edge(x.dec), far(x)) for r, x in good]


def series(conn: sqlite3.Connection, asked: Asked) -> list[LightSeries]:
    """The brightnesses, a series for each object, night and band, the newest first."""
    zones, home = objects.zones(conn)
    groups: dict[tuple, list[sqlite3.Row]] = defaultdict(list)
    for r in conn.execute(_LIGHT, asked.row()):
        groups[r["object_id"], objects.night(r, zones, home), r["band"]].append(r)
    out = [_series(night, rows) for (_, night, _), rows in groups.items()]
    return sorted(out, key=lambda s: (s.night or "", s.object_id), reverse=True)


def _series(night: str | None, rows: Sequence[sqlite3.Row]) -> LightSeries:
    """The series some brightnesses make."""
    first = rows[0]
    seen = [r["mag"] for r in rows if not r["fainter"]]
    return LightSeries(
        first["object_id"], first["name"], night, first["band"], len(rows),
        median(r["mag_err"] for r in rows), min(seen, default=None), max(seen, default=None),
        objects.state_of({r["state"] for r in rows}),
    )  # fmt: skip
