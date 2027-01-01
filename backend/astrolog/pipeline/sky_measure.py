"""Measures of a shot on the sky (ADR 0022 points 5 and 7, docs/domini/misure.md): its pixel
measures with the solution, the site and the time. Written by the stage, never by a reader."""

import datetime as dt
import sqlite3
import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ..db.transaction import transaction
from ..ephemeris.airmass import airmass_of, apparent_altitude, at_zenith
from ..ephemeris.frames import MoonAndSun, moon_and_sun
from ..ephemeris.in_field import mid_exposure
from ..measure_list import SIDES, SkySide
from ..units import in_arcsec
from . import sqm_measure
from .altitude import Observed, observed
from .footprint import position_angle
from .scan import busy

# Where a shot was taken: its card, else the site of its night, else home (ADR 0026).
_LAT = (
    "CASE WHEN c.site_lat_deg IS NOT NULL THEN c.site_lat_deg"
    " WHEN n.id IS NOT NULL THEN w.latitude ELSE h.latitude END"
)
# The same, its longitude.
_LON = (
    "CASE WHEN c.site_lat_deg IS NOT NULL THEN c.site_lon_deg"
    " WHEN n.id IS NOT NULL THEN w.longitude ELSE h.longitude END"
)
# Measured shots with what their sky is made of. Time and site from the card of the file
# measured: the shot's own (frame_card.py), a copy only if it could not be read.
_SHOTS = (
    "SELECT m.frame_id, m.hfd_px, m.fwhm_px, m.off_axis_px, m.angle_deg, m.gradient_angle_deg,"  # noqa: S608
    f" c.start_utc, c.exposure_s, {_LAT} AS site_lat_deg, {_LON} AS site_lon_deg,"
    " c.pointing_ra_deg, c.pointing_dec_deg, s.ra_deg, s.dec_deg, s.scale_arcsec_px,"
    " s.cd1_1, s.cd1_2, s.cd2_1, s.cd2_2"
    " FROM pipeline_measures AS m JOIN pipeline_files AS f ON f.id = m.file_id"
    " JOIN pipeline_cards AS c ON c.file_id = m.file_id"
    " LEFT JOIN pipeline_solutions AS s ON s.frame_id = m.frame_id AND s.outcome = 'solved'"
    " LEFT JOIN pipeline_sky AS k ON k.frame_id = m.frame_id"
    " LEFT JOIN frames AS r ON r.id = m.frame_id LEFT JOIN nights AS n ON n.id = r.night_id"
    " LEFT JOIN sites AS w ON w.id = n.site_id LEFT JOIN sites AS h ON h.is_default"
)
# Those without a row, or with one before their solution came.
PENDING = (
    f"{_SHOTS} WHERE f.root_id = :root AND m.outcome <> 'unreadable'"
    " AND (k.frame_id IS NULL OR (k.solved = 0 AND s.frame_id IS NOT NULL))"
    " ORDER BY m.frame_id"
)
# Those whose row was written for another place: their night or home has moved since.
_MOVED = (
    f"{_SHOTS} WHERE k.frame_id IS NOT NULL AND c.site_lat_deg IS NULL"
    f" AND (k.site_lat_deg IS NOT {_LAT} OR k.site_lon_deg IS NOT {_LON}) ORDER BY m.frame_id"
)

# Named as MoonAndSun's fields and as their columns.
LIGHT = ("moon_altitude_deg", "moon_separation_deg", "moon_illumination", "sun_altitude_deg")
# Columns of a frame's sky row past its id: pointing, seeing, angles, Moon and Sun.
_COLUMNS = (
    "solved", "mid_utc", "altitude_deg", "airmass", "hfd_arcsec", "fwhm_arcsec", "off_axis_arcsec",
    "hfd_zenith_arcsec", "fwhm_zenith_arcsec", "angle_pa_deg", "angle_axis", "gradient_pa_deg",
    "gradient_side", "azimuth_deg", "hour_angle_h", *LIGHT, "site_lat_deg", "site_lon_deg",
    "computed_at",
)  # fmt: skip
# Writes a frame's sky row, replacing the earlier one
UPSERT = (
    f"INSERT INTO pipeline_sky (frame_id, {', '.join(_COLUMNS)})"  # noqa: S608 - our names
    f" VALUES (:frame_id, {', '.join(':' + c for c in _COLUMNS)})"
    f" ON CONFLICT (frame_id) DO UPDATE SET {', '.join(f'{c} = excluded.{c}' for c in _COLUMNS)}"
)

# Nearer to East-West than to North-South: along RA. [T] the two axes split at half a right angle
AXIS_SPLIT_DEG = 45.0


@dataclass
class SkyResult:
    """What the sky stage wrote: how many frames got a sky row."""

    written: int = 0


def sky_root(
    conn: sqlite3.Connection, root_id: int, now: str, *, stop: threading.Event | None = None
) -> SkyResult:
    """No pixels read: the root's sky in two ephemeris calls per site, then
    one write."""
    with busy(root_id):
        rows = conn.execute(PENDING, {"root": root_id}).fetchall()
        if stop is not None and stop.is_set():
            return SkyResult()
        values = [_on_sky(row, now) for row in rows]
        _with_altitudes(rows, values)
        with transaction(conn):
            conn.executemany(UPSERT, values)
        return SkyResult(written=len(values))


def follow_sites(conn: sqlite3.Connection, now: str) -> int:
    """The skies of the shots whose card says no site, where their night or home has moved: no
    pixel read, the sky brightness with them. How many; under the caller's transaction, or none."""
    rows = conn.execute(_MOVED).fetchall()
    if not rows:
        return 0
    values = [_on_sky(row, now) for row in rows]
    _with_altitudes(rows, values)
    conn.execute("SAVEPOINT follow_sites")
    try:
        conn.executemany(UPSERT, values)
        sqm_measure.follow_altitude(conn, [row["frame_id"] for row in rows])
    except Exception:
        conn.execute("ROLLBACK TO follow_sites")
        conn.execute("RELEASE follow_sites")
        raise
    conn.execute("RELEASE follow_sites")
    return len(rows)


def sky_side(position_deg: float) -> SkySide:
    """A position angle (North toward East, footprint.position_angle) as one of eight points,
    each 45 degrees wide and centred on its direction."""
    return SIDES[int(((position_deg + 22.5) % 360) // 45)]


def sky_axis(position_deg: float) -> str:
    """'ra' along East-West, 'dec' along North-South: the nearer one."""
    return "ra" if abs(position_deg % 180.0 - 90.0) < AXIS_SPLIT_DEG else "dec"


def _on_sky(row: sqlite3.Row, now: str) -> dict[str, object]:
    """All but the altitude: what the solution alone gives."""
    scale = row["scale_arcsec_px"]
    cd = (row["cd1_1"], row["cd1_2"], row["cd2_1"], row["cd2_2"])
    axis = _turned(cd, row["angle_deg"])
    angle = None if axis is None else axis % 180.0
    bright = _turned(cd, row["gradient_angle_deg"])
    return {
        "frame_id": row["frame_id"], "solved": int(row["ra_deg"] is not None),
        "mid_utc": mid_exposure(row["start_utc"], row["exposure_s"]),
        "hfd_arcsec": in_arcsec(row["hfd_px"], scale),
        "fwhm_arcsec": in_arcsec(row["fwhm_px"], scale),
        "off_axis_arcsec": in_arcsec(row["off_axis_px"], scale),
        "angle_pa_deg": angle, "angle_axis": None if angle is None else sky_axis(angle),
        "gradient_pa_deg": bright,
        "gradient_side": None if bright is None else sky_side(bright),
        "altitude_deg": None, "airmass": None, "computed_at": now,
        "site_lat_deg": row["site_lat_deg"], "site_lon_deg": row["site_lon_deg"],
    }  # fmt: skip


def _turned(cd: tuple[float | None, ...], angle_deg: float | None) -> float | None:
    """A pixel angle on the sky; no matrix or no angle: None."""
    if angle_deg is None or None in cd:
        return None
    return position_angle(cd, angle_deg)  # type: ignore[arg-type]


@dataclass(frozen=True, slots=True)
class OnSky:
    """Where the frame pointed and what lit it, at mid exposure (Image Analysis par. 2.1.1).
    None: no centre (pointing values), or no site or time (all)."""

    pointed: Observed | None  # altitude geometric: apparent_altitude adds the air
    lit: MoonAndSun | None


def on_sky(rows: Sequence[Mapping[str, Any]]) -> list[OnSky]:
    """Centre solved, else the card's pointing; the card's site; mid exposure; two ephemeris
    calls per site. The comparison tool calls it too, on a card."""
    timed = [
        (i, (row["site_lat_deg"], row["site_lon_deg"]), dt.datetime.fromisoformat(mid),
         _centre(row))
        for i, row in enumerate(rows)
        if row["site_lat_deg"] is not None
        and (mid := mid_exposure(row["start_utc"], row["exposure_s"])) is not None
    ]  # fmt: skip
    pointing = [t for t in timed if t[3] is not None]
    found = observed([t[3] for t in pointing], [t[2] for t in pointing], [t[1] for t in pointing])  # type: ignore[misc]
    pointed = {t[0]: o for t, o in zip(pointing, found, strict=True)}
    lights = moon_and_sun([t[2] for t in timed], [t[1] for t in timed], [t[3] for t in timed])
    lit = {t[0]: m for t, m in zip(timed, lights, strict=True)}
    return [OnSky(pointed.get(i), lit.get(i)) for i in range(len(rows))]


def apparent_altitude_of(sky: OnSky) -> float | None:
    """The pointing's altitude with refraction added, in degrees; None without a pointing."""
    return None if sky.pointed is None else apparent_altitude(sky.pointed.altitude_deg)


def _with_altitudes(rows: list[sqlite3.Row], values: list[dict[str, object]]) -> None:
    """Altitude, air mass, zenith values; azimuth, hour angle, Moon and Sun."""
    for value, sky in zip(values, on_sky([dict(r) for r in rows]), strict=True):
        altitude = apparent_altitude_of(sky)
        airmass = None if altitude is None else airmass_of(altitude)
        value |= {"altitude_deg": altitude, "airmass": airmass}
        value["hfd_zenith_arcsec"] = at_zenith(value["hfd_arcsec"], airmass)  # type: ignore[arg-type]
        value["fwhm_zenith_arcsec"] = at_zenith(value["fwhm_arcsec"], airmass)  # type: ignore[arg-type]
        pointed, lit = sky.pointed, sky.lit
        value["azimuth_deg"] = None if pointed is None else pointed.azimuth_deg
        value["hour_angle_h"] = None if pointed is None else pointed.hour_angle_h
        value |= {name: None if lit is None else getattr(lit, name) for name in LIGHT}


def _centre(row: Mapping[str, Any]) -> tuple[float, float] | None:
    """The frame's centre (RA, Dec) in degrees: the solution's, else the header's pointing."""
    if row["ra_deg"] is not None:
        return row["ra_deg"], row["dec_deg"]
    if row["pointing_ra_deg"] is not None:
        return row["pointing_ra_deg"], row["pointing_dec_deg"]
    return None
