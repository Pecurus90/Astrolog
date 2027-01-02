"""Sky brightness of solved shots (ADR 0022 point 8): ASTAP's method, the catalogue beside ASTAP,
the camera's bias at that offset. Written by the stage and by a declared bias, never by a reader."""

import sqlite3
import threading
import time
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..db.transaction import transaction
from ..sqm_shots import SQM_SHOTS
from . import night_measures
from .pixels import Pixels, read_pixels
from .scan import busy
from .site_sky import rebuild
from .sqm import Wcs, calibrate, scale_arcsec, sky_brightness
from .star_catalogue import catalogue_in

# Shots with their sky row and solution, without a sky brightness yet; card of the measured file.
PENDING = (  # SQM_SHOTS is a constant: nothing from outside in the text
    "SELECT k.frame_id, k.airmass, m.file_id, f.rel_path, c.bayer, c.bin_x, c.camera, c.offset,"  # noqa: S608
    " s.ra_deg, s.dec_deg, s.crpix1, s.crpix2, s.cd1_1, s.cd1_2, s.cd2_1, s.cd2_2"
    " FROM pipeline_sky AS k JOIN pipeline_measures AS m ON m.frame_id = k.frame_id"
    " JOIN pipeline_files AS f ON f.id = m.file_id"
    " JOIN pipeline_cards AS c ON c.file_id = m.file_id"
    " JOIN pipeline_solutions AS s ON s.frame_id = k.frame_id AND s.outcome = 'solved'"
    " LEFT JOIN pipeline_filter_spellings AS p ON p.written = c.filter"
    " WHERE f.root_id = :root AND k.solved = 1 AND s.crpix1 IS NOT NULL"
    " AND NOT EXISTS (SELECT 1 FROM pipeline_sqm AS q WHERE q.frame_id = k.frame_id)"
    f" AND {SQM_SHOTS} ORDER BY k.frame_id"
)

# The declared bias, ADU, of a camera at an offset
BIAS = "SELECT bias_adu FROM pipeline_camera_bias WHERE camera = ? AND offset IS ?"

# Drops the bias of a camera at an offset
_FORGET_BIAS = "DELETE FROM pipeline_camera_bias WHERE camera = ? AND offset IS ?"
# Declares the bias of a camera at an offset
_WRITE_BIAS = "INSERT INTO pipeline_camera_bias (camera, offset, bias_adu) VALUES (?, ?, ?)"
# Measured sky brightness rows of a camera at an offset, with what recomputing them needs
_BIASED_SHOTS = (
    "SELECT q.frame_id, q.zero_point_mag, q.sky_adu, q.colour, k.airmass, s.cd1_2, s.cd2_2"
    " FROM pipeline_sqm AS q JOIN pipeline_sky AS k ON k.frame_id = q.frame_id"
    " JOIN pipeline_solutions AS s ON s.frame_id = q.frame_id"
    " JOIN pipeline_cards AS c ON c.file_id = q.file_id"
    " WHERE q.outcome = 'measured' AND c.camera = ? AND c.offset IS ?"
)
# Writes a shot's bias and the sky brightness computed with it
_REWRITE_SQM = "UPDATE pipeline_sqm SET bias_adu = ?, sqm = ? WHERE frame_id = ?"
# A shot whose altitude moved: kept, its brightness alone changes
_MEASURED_SHOT = (
    "SELECT q.frame_id, q.zero_point_mag, q.sky_adu, q.colour, q.bias_adu, k.airmass, s.cd1_2,"
    " s.cd2_2 FROM pipeline_sqm AS q JOIN pipeline_sky AS k ON k.frame_id = q.frame_id"
    " JOIN pipeline_solutions AS s ON s.frame_id = q.frame_id"
    " WHERE q.frame_id = ? AND q.outcome = 'measured' AND k.airmass IS NOT NULL"
)
# The others are measured again at the next round: with an altitude where there was none, or none
_FORGET_SHOT = "DELETE FROM pipeline_sqm WHERE frame_id = ?"
# Spellings without a bias whose siblings (same camera of the page, same offset) have one bias
_HEIRS = """
SELECT o.camera, o.offset, MIN(b.bias_adu)
FROM camera_offsets AS o
JOIN camera_offsets AS s
  ON s.camera_id = o.camera_id AND s.offset IS o.offset AND s.camera <> o.camera
JOIN pipeline_camera_bias AS b ON b.camera = s.camera AND b.offset IS s.offset
WHERE NOT EXISTS (
  SELECT 1 FROM pipeline_camera_bias AS x WHERE x.camera = o.camera AND x.offset IS o.offset
)
GROUP BY o.camera, o.offset
HAVING MIN(b.bias_adu) = MAX(b.bias_adu)
ORDER BY o.camera, o.offset
"""

# Writes a shot's sky brightness row: outcome, zero point, sky, bias, SQM, time taken
INSERT = (
    "INSERT INTO pipeline_sqm (frame_id, file_id, outcome, catalogue, zero_point_mag,"
    " calibration_stars, sky_adu, colour, bias_adu, sqm, duration_s, computed_at)"
    " VALUES (:frame_id, :file_id, :outcome, :catalogue, :zero_point_mag, :calibration_stars,"
    " :sky_adu, :colour, :bias_adu, :sqm, :duration_s, :computed_at)"
)


@dataclass
class SqmResult:
    """What the SQM stage wrote: how many frames got a sky brightness row."""

    written: int = 0


def sqm_root(
    conn: sqlite3.Connection, root_id: int, now: str, catalogues: Path | None,
    *, stop: threading.Event | None = None,
) -> SqmResult:  # fmt: skip
    """One shot at a time, a write each. No Gaia BP catalogue in `catalogues`: all wait."""
    code = None if catalogues is None else catalogue_in(catalogues)
    if code is None or catalogues is None:
        return SqmResult()
    with busy(root_id):
        root = conn.execute("SELECT path FROM pipeline_roots WHERE id = ?", (root_id,)).fetchone()
        result = SqmResult()
        for row in conn.execute(PENDING, {"root": root_id}).fetchall():
            if stop is not None and stop.is_set():
                break
            path = Path(root["path"], row["rel_path"])
            try:
                values = _measured(conn, path, row, (catalogues, code))
            except OSError:  # an area file missing: catalogue half installed, the shot waits
                continue
            with transaction(conn):
                conn.execute(INSERT, values | {"computed_at": now})
            result.written += 1
        return result


def declare_bias(
    conn: sqlite3.Connection, camera: str, offset: int | None, bias_adu: float | None, now: str
) -> None:
    """The camera's bias at that offset, None takes it back; its shots' sky brightness written
    again, and the sites'."""
    with transaction(conn):
        _set_bias(conn, camera, offset, bias_adu)
        rebuild(conn, now)
    night_measures.rebuild(conn)  # its own transaction: after this one


def follow_altitude(conn: sqlite3.Connection, frame_ids: Iterable[int]) -> None:
    """Shots whose altitude was written again: the brightness with it, no pixel read. Under the
    caller's transaction."""
    for frame_id in frame_ids:
        shot = conn.execute(_MEASURED_SHOT, (frame_id,)).fetchone()
        if shot is None:
            conn.execute(_FORGET_SHOT, (frame_id,))
            continue
        bias = shot["bias_adu"]
        conn.execute(_REWRITE_SQM, (bias, _brightness(shot, bias), frame_id))


def inherit_biases(conn: sqlite3.Connection, now: str) -> int:
    """A new spelling of a camera takes the bias its siblings at that offset agree on (drivers
    rename, the camera stays: ADR 0048); how many did. Siblings that disagree: none, it waits."""
    with transaction(conn):
        heirs = conn.execute(_HEIRS).fetchall()
        for camera, offset, bias_adu in heirs:
            _set_bias(conn, camera, offset, bias_adu)
        if heirs:
            rebuild(conn, now)
    if heirs:
        night_measures.rebuild(conn)
    return len(heirs)


def _set_bias(
    conn: sqlite3.Connection, camera: str, offset: int | None, bias_adu: float | None
) -> None:
    """Under the caller's transaction."""
    conn.execute(_FORGET_BIAS, (camera, offset))
    if bias_adu is not None:
        conn.execute(_WRITE_BIAS, (camera, offset, bias_adu))
    for shot in conn.execute(_BIASED_SHOTS, (camera, offset)).fetchall():
        conn.execute(_REWRITE_SQM, (bias_adu, _brightness(shot, bias_adu), shot["frame_id"]))


def _measured(
    conn: sqlite3.Connection, path: Path, row: sqlite3.Row, catalogue: tuple[Path, str]
) -> dict[str, object]:
    """A shot's sky brightness row from its pixels and the catalogue: zero point, sky, bias and
    SQM in mag/arcsec^2, or why not (no altitude, unreadable, calibration failed)."""
    values: dict[str, object] = {
        "frame_id": row["frame_id"], "file_id": None, "outcome": "no_altitude",
        "catalogue": None, "zero_point_mag": None, "calibration_stars": None, "sky_adu": None,
        "colour": None, "bias_adu": None, "sqm": None, "duration_s": None,
    }  # fmt: skip
    if row["airmass"] is None:  # ASTAP: "Negative altitude calculated!"
        return values
    start = time.perf_counter()
    values |= {"file_id": row["file_id"], "outcome": "unreadable"}
    read = read_pixels(path)
    if isinstance(read, Pixels):
        colour = row["bayer"] == 1 and (row["bin_x"] or 1) == 1  # ASTAP: Bayer only unbinned
        found = calibrate(read.data, _wcs(row), catalogue[0], catalogue[1], colour=colour)
        values |= {"outcome": "calibration_failed", "catalogue": catalogue[1]}
        values["colour"] = int(colour)
        if found is not None:
            bias = conn.execute(BIAS, (row["camera"], row["offset"])).fetchone()
            values |= {
                "outcome": "measured", "zero_point_mag": found.zero_point_mag,
                "calibration_stars": found.stars, "sky_adu": found.sky_adu,
                "bias_adu": None if bias is None else bias["bias_adu"],
            }  # fmt: skip
            values["sqm"] = _brightness(dict(row) | values, bias and bias["bias_adu"])
    return values | {"duration_s": time.perf_counter() - start}


def _brightness(shot: Mapping[str, Any], bias_adu: float | None) -> float | None:
    """Colour without bias: none, up to 0.9 mag off; mono without: written, 0.03-0.18 off."""
    if shot["colour"] and bias_adu is None:
        return None
    scale = scale_arcsec(shot["cd1_2"], shot["cd2_2"])
    zero_point, sky, airmass = shot["zero_point_mag"], shot["sky_adu"], shot["airmass"]
    return sky_brightness(zero_point, sky, bias_adu or 0.0, scale, airmass)


def _wcs(row: sqlite3.Row) -> Wcs:
    """The shot's solved WCS: centre, reference pixel, CD matrix."""
    return Wcs(
        row["ra_deg"], row["dec_deg"], (row["crpix1"], row["crpix2"]),
        (row["cd1_1"], row["cd1_2"], row["cd2_1"], row["cd2_2"]),
    )  # fmt: skip
