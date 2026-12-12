"""Light shots of a root measured from their pixels (ADR 0022, docs/domini/misure.md): one row
per shot, from one present file, written once per VERSION; never redone by a reader."""

import os
import sqlite3
import threading
import time
from collections import Counter
from contextlib import closing
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path

from ..db.transaction import transaction
from ..frame_previews import folder_here
from ..frame_type import FrameType
from ..measure_list import STARTS
from .capacity import physical_cores, total_ram, workers
from .cores import ahead
from .debayer import pattern_of
from .inspection import sampling_class
from .pixels import Pixels, Unmeasurable, Why, read_pixels
from .preview_stage import Made, made_safely, write_row
from .scan import busy
from .shape import Shape
from .shots import first_per_shot
from .stars import Measured, measure_frame
from .values import as_number

# Card file skipped by the scan or last read unreadable (root off): a copy stands in meanwhile.
_CARD_SKIPPED = (
    "(EXISTS (SELECT 1 FROM pipeline_files AS k WHERE k.id = fr.card_file_id"
    " AND k.skip_reason IS NOT NULL) OR EXISTS (SELECT 1 FROM pipeline_measures AS u"
    " WHERE u.frame_id = fr.id AND u.file_id = fr.card_file_id AND u.outcome = 'unreadable'))"
)
# Light shots without a row read from their card, or last unreadable: the card's file, any
# root (frame_card.py); a copy, plain before .fz, only while the card does not read.
PENDING = (
    "SELECT f.id AS file_id, f.frame_id, f.rel_path, c.bayer, c.exposure_s, fr.fingerprint,"  # noqa: S608 - ours
    " c.width * c.height AS pixels,"
    " h.header ->> '$.BAYERPAT' AS BAYERPAT, h.header ->> '$.XBAYROFF' AS XBAYROFF,"
    " h.header ->> '$.YBAYROFF' AS YBAYROFF, h.header ->> '$.PEDESTAL' AS PEDESTAL,"
    " h.header ->> '$.ROWORDER' AS ROWORDER"
    " FROM pipeline_files AS f JOIN pipeline_cards AS c ON c.file_id = f.id"
    " JOIN pipeline_headers AS h ON h.file_id = f.id"
    " JOIN pipeline_frames AS fr ON fr.id = f.frame_id"
    " WHERE f.root_id = :root AND f.state = 'present' AND f.skip_reason IS NULL"
    f" AND c.frame_type = '{FrameType.LIGHT}' AND (f.id = fr.card_file_id OR {_CARD_SKIPPED})"
    " AND NOT EXISTS (SELECT 1 FROM pipeline_measures AS m"
    "   WHERE m.frame_id = f.frame_id AND m.outcome <> 'unreadable' AND m.version = :version"
    f"   AND (m.file_id = fr.card_file_id OR {_CARD_SKIPPED}))"
    " ORDER BY f.frame_id, lower(f.rel_path) LIKE '%.fz', f.id IS NOT fr.card_file_id, f.rel_path"
)

_NUMBERS = (  # TooFewStars: no hfd_px
    "stars", "kept", "hfd_px", "background_adu", "noise_adu", "ceiling_adu", "saturated",
    "psf_snr", "psf_flux_adu", "psf_mean_flux_adu", "psf_count", "psf_signal_weight",
    "gradient_noise", "gradient_angle_deg", "row_banding", "column_banding", "trails", "fwhm_tilt",
    "fwhm_curvature", "elongation_angle_deg", "elongation_coherence", "median_adu", "sigma_adu",
    "entropy_bits", "noise_ratio", "snr", "mstar_adu", "nstar_adu",
)  # fmt: skip
# Star shape columns: FWHM, eccentricity, angle, their spreads and the PSF fit residual.
_SHAPE = (
    "shape", "shape_stars", "fwhm_px", "eccentricity", "angle_deg", "fwhm_sigma_px",
    "eccentricity_sigma", "psf_residual", "psf_residual_sigma",
)  # fmt: skip
_LADDER = {start: f"ladder_{start}_dex" for start in STARTS}  # brightness ladder column per start
# HFD columns of the four image corners, in pixels
_CORNERS = ("hfd_corner_1_px", "hfd_corner_2_px", "hfd_corner_3_px", "hfd_corner_4_px")
# Inspection columns: HFD tilt, off-axis shift, corner and centre HFD
_INSPECTION = ("hfd_tilt_pct", "tilt_level", "off_axis_px", *_CORNERS, "hfd_centre_px")  # Measured
# Every pipeline_measures column a measure writes, in UPSERT's order
_WRITTEN = ("file_id", "outcome", *_NUMBERS, *_SHAPE, "sampling_class", *_INSPECTION,
            *_LADDER.values(), "sky_rate_adu_s", "duration_s", "measured_at",
            "version")  # fmt: skip
_PREVIEW = "preview"  # not a column: the preview's own row, written beside (ADR 0051)
# Only an unreadable row is written over: the others stay (misure.md), an older version's goes.
UPSERT = (
    f"INSERT INTO pipeline_measures (frame_id, {', '.join(_WRITTEN)})"  # noqa: S608 - our names
    f" VALUES (:frame_id, {', '.join(f':{c}' for c in _WRITTEN)})"
    f" ON CONFLICT (frame_id) DO UPDATE SET {', '.join(f'{c} = excluded.{c}' for c in _WRITTEN)}"
    " WHERE pipeline_measures.outcome = 'unreadable'"
)


# Raised when the numbers measure_frame writes change: every shot is measured again, once.
VERSION = 1
FRAMES_AT_ONCE = 2  # [T] plan 40.12, 24 frames on 12 cores: x1.17 with 2, x1.23 the top from 3
# [T] peak of one measure, tracemalloc on 3 cameras of 18-26 MP (plan 40.12): 84-85 B/px
BYTES_PER_PIXEL = 85


@dataclass
class MeasureResult:
    """What the measure stage did: shots measured, and those not measured counted by outcome."""

    measured: int = 0
    not_measured: Counter[str] = field(default_factory=Counter)  # outcome -> shots


def frames_at_once(cores: int | None, ram: int | None, pixels: int | None) -> int:
    """Two frames, within half the physical cores and a quarter of the RAM (D7, ADR 0033), for
    frames of `pixels`; one when their size is unknown."""
    if pixels is None:
        return 1
    each = BYTES_PER_PIXEL * pixels
    return min(FRAMES_AT_ONCE, workers(cores, ram, os.cpu_count(), each=each))


def measure_root(
    conn: sqlite3.Connection, root_id: int, now: str, *, stop: threading.Event | None = None
) -> MeasureResult:
    """Frames measured side by side, written in order on this thread (one writer), a write
    each; a stop starts none more."""
    with busy(root_id):
        root = conn.execute("SELECT path FROM pipeline_roots WHERE id = ?", (root_id,)).fetchone()
        asked = {"root": root_id, "version": VERSION}
        rows = first_per_shot(conn.execute(PENDING, asked).fetchall())
        sizes = [row["pixels"] for row in rows]
        largest = None if None in sizes else max(sizes, default=None)
        width = frames_at_once(physical_cores(), total_ram(), largest)
        result = MeasureResult()
        measured = partial(_measured, Path(root["path"]), now, folder=folder_here(conn))
        with closing(ahead(measured, rows, width, stop)) as done:  # a failed write waits for both
            for row, values in done:
                outcome = _write(conn, row, values)
                if outcome == "measured":
                    result.measured += 1
                else:
                    result.not_measured[outcome] += 1
        return result


def _write(conn: sqlite3.Connection, row: sqlite3.Row, values: dict[str, object]) -> str:
    """Writes one frame's measure and preview, first dropping a copy's or older version's row
    (not when unreadable: the earlier measure stays); returns the outcome."""
    outcome = str(values["outcome"])
    made = values.pop(_PREVIEW, None)
    with transaction(conn):
        if outcome != "unreadable":  # a copy's or an older version's goes, sky and SQM with it
            conn.execute(
                "DELETE FROM pipeline_measures WHERE frame_id = ?"
                " AND (file_id IS NOT ? OR version <> ?)",
                (row["frame_id"], row["file_id"], VERSION),
            )
        conn.execute(UPSERT, values)
        if isinstance(made, Made):  # ADR 0051: who measures writes the preview
            write_row(conn, row["frame_id"], row["file_id"], made, str(values["measured_at"]))
    return outcome


def _measured(root: Path, now: str, row: sqlite3.Row, *,
              folder: Path | None = None) -> dict[str, object]:  # fmt: skip
    """The row to write for `row`'s file, from its pixels, and its preview pictures written in
    `folder`; no database here (another thread)."""
    path = root / row["rel_path"]
    start = time.perf_counter()
    values: dict[str, object] = {key: None for key in _WRITTEN}
    pattern = pattern_of(dict(row))
    read = Unmeasurable(Why.NOT_SUPPORTED)  # a matrix not R G B (CYGM): no debayer for it
    if pattern is not None or not row["bayer"]:
        read = read_pixels(path)
    if isinstance(read, Pixels):
        pedestal = as_number(row["PEDESTAL"]) or 0.0  # ImageAnalysis eq. 8: none written, none off
        found = measure_frame(read.data, saturation=read.saturation, pattern=pattern,
                              pedestal=pedestal)  # fmt: skip
        outcome = "measured" if isinstance(found, Measured) else "too_few_stars"
        values |= {key: getattr(found, key, None) for key in _NUMBERS}
        values |= {column: found.ladder.get(start) for start, column in _LADDER.items()}
        if row["exposure_s"]:  # SkyRate: Median per second of exposure (ImageAnalysis par. 2.1.2)
            values["sky_rate_adu_s"] = found.median_adu / row["exposure_s"]
        if found.shape is not None:
            values |= _shape_values(found.shape)
        if isinstance(found, Measured):
            seen = found.inspection
            corners = seen.corners_px or (None,) * len(_CORNERS)
            values |= dict(zip(_INSPECTION, (seen.tilt_pct, seen.tilt_level, seen.off_axis_px,
                                             *corners, seen.centre_px), strict=True))  # fmt: skip
    else:
        outcome = read.why.value
    values |= {
        "frame_id": row["frame_id"], "file_id": row["file_id"], "outcome": outcome,
        "duration_s": time.perf_counter() - start, "measured_at": now, "version": VERSION,
    }  # fmt: skip
    if folder is not None:  # after measure_frame: its peak and the picture's never add up
        values[_PREVIEW] = made_safely(folder, row, path, read)
    return values


def _shape_values(shape: Shape) -> dict[str, object]:
    """The star-shape columns of a measure: PSF kind, FWHM, eccentricity, angle, their spreads."""
    return {
        "shape": shape.kind.value, "shape_stars": shape.stars, "fwhm_px": shape.fwhm_px,
        "eccentricity": shape.eccentricity, "angle_deg": shape.angle_deg,
        "psf_residual": shape.psf_residual, "sampling_class": sampling_class(shape.fwhm_px),
        "fwhm_sigma_px": spread.fwhm_px if (spread := shape.spread) else None,
        "eccentricity_sigma": spread.eccentricity if spread else None,
        "psf_residual_sigma": spread.psf_residual if spread else None,
    }  # fmt: skip
