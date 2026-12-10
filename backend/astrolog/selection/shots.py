"""The frames the selection works on, with every measure the formula and the rows read.
Light originals with an object and a setup; unmeasured ones come too, without values."""

import sqlite3
from dataclasses import dataclass
from typing import Any

from ..pipeline.filters import filter_key
from ..spine.object_answer import CATALOG, NAME
from ..spine.rigs import rigs_with_keys
from .formula import Measure

PERCENT = 100.0  # [U] moon illumination is stored 0..1, the rows read percent (v63 2.1)

# Measure -> SQL; FWHM and HFD come in both units, the group picks one (`Shot.value`).
_COLUMNS: dict[Measure, str] = {
    Measure.STARS: "m.stars",
    Measure.ECCENTRICITY: "m.eccentricity",
    Measure.SNR: "m.psf_snr",
    Measure.BACKGROUND: "m.background_adu",
    Measure.GRADIENT: "m.gradient_noise",
    Measure.ALTITUDE: "s.altitude_deg",
    Measure.SIGNAL_WEIGHT: "m.psf_signal_weight",
    Measure.TRAILS: "m.trails",
    Measure.SKY_RATE: "m.sky_rate_adu_s",
    Measure.MOON_ALTITUDE: "s.moon_altitude_deg",
    Measure.MOON_SEPARATION: "s.moon_separation_deg",
    Measure.MOON_ILLUMINATION: f"s.moon_illumination * {PERCENT}",
    Measure.PSF_RESIDUAL: "m.psf_residual",
    Measure.FWHM_SIGMA: "m.fwhm_sigma_px",
    Measure.ECCENTRICITY_SIGMA: "m.eccentricity_sigma",
    Measure.SATURATED: "m.saturated",
    Measure.PSF_FLUX: "m.psf_flux_adu",
    Measure.PSF_MEAN_FLUX: "m.psf_mean_flux_adu",
    Measure.PSF_COUNT: "m.psf_count",
    Measure.MEDIAN: "m.median_adu",
    Measure.SIGMA: "m.sigma_adu",
    Measure.ENTROPY: "m.entropy_bits",
    Measure.NOISE_RATIO: "m.noise_ratio",
    Measure.MSTAR: "m.mstar_adu",
    Measure.NSTAR: "m.nstar_adu",
    Measure.ROW_BANDING: "m.row_banding",
    Measure.COLUMN_BANDING: "m.column_banding",
    Measure.GRADIENT_ANGLE: "m.gradient_angle_deg",
    Measure.AZIMUTH: "s.azimuth_deg",
    Measure.HOUR_ANGLE: "s.hour_angle_h",
    Measure.PIER_SIDE: "CASE c.pier_side WHEN 'east' THEN 0 WHEN 'west' THEN 1 END",
    Measure.ZERO_POINT: "q.zero_point_mag",
    Measure.SUN_ALTITUDE: "s.sun_altitude_deg",
}
# The select list of every measure, each named by its formula word.
_MEASURE_SQL = ",\n       ".join(f"{sql} AS {m.value}" for m, sql in _COLUMNS.items())
# Light originals with object and setup, not deleted: group keys, units, sky and every measure.
_FRAMES = f"""
SELECT f.id, f.object_id, f.rig_id, f.filter_id,
       CAST(round(f.exposure_s * 1000) AS INTEGER) AS exposure_ms, f.gain, f."offset", f.binning,
       p.fingerprint, fl.name AS filter_name, o.catalog_slug,
       (SELECT n.name FROM object_names AS n WHERE n.object_id = f.object_id
        ORDER BY n.is_primary DESC, n.id LIMIT 1) AS object_name,
       m.outcome = 'measured' AS measured, m.fwhm_px, m.hfd_px,
       s.fwhm_arcsec, s.hfd_arcsec, s.airmass, q.sqm, sol.scale_arcsec_px, i.aperture_mm, lo.low,
       {_MEASURE_SQL}
FROM frames AS f
JOIN pipeline_frames AS p ON p.id = f.id
JOIN objects AS o ON o.id = f.object_id
JOIN rigs AS g ON g.id = f.rig_id
LEFT JOIN instruments AS i ON i.id = g.optics_id
LEFT JOIN filters AS fl ON fl.id = f.filter_id
LEFT JOIN pipeline_measures AS m ON m.frame_id = f.id
LEFT JOIN pipeline_sky AS s ON s.frame_id = f.id
LEFT JOIN pipeline_sqm AS q ON q.frame_id = f.id
LEFT JOIN pipeline_cards AS c ON c.file_id = p.card_file_id
LEFT JOIN pipeline_solutions AS sol ON sol.frame_id = f.id AND sol.outcome = 'solved'
LEFT JOIN pipeline_low_objects AS lo ON lo.frame_id = f.id
WHERE f.image_type = 'light' AND f.copy_of IS NULL AND f.set_aside IS NOT 'deleted'
"""  # noqa: S608 - our column map, not user values
# Condition on `_FRAMES`: only the applied frames of one written group.
_OF_GROUP = " AND f.id IN (SELECT frame_id FROM selection_frames WHERE group_id = ? AND draft = 0)"


@dataclass(frozen=True)
class GroupKey:
    """ADR 0050's object group: object, setup, filter, exposure, gain, offset, binning."""

    object_id: int
    rig_id: int
    filter_id: int | None
    exposure_ms: int | None
    gain: Any
    offset: Any
    binning: Any


@dataclass(frozen=True)
class Shot:
    id: int
    fingerprint: str
    group: GroupKey
    measured: bool
    values: dict[Measure, float]  # only the known ones, FWHM and HFD apart
    fwhm_px: float | None
    hfd_px: float | None
    fwhm_arcsec: float | None
    hfd_arcsec: float | None
    scale_arcsec_px: float | None
    aperture_mm: float | None
    low: bool | None  # under the object's altitude (ADR 0039: 30 extended, 45 star)
    rule_keys: tuple[str, str, str]  # rig_key, filter_key, group_key of selection_rules
    airmass: float | None = None  # chart only: no row, no formula word (board MK0)
    sky_brightness: float | None = None  # SQM at the zenith, chart only

    def value(self, measure: Measure, arcsec: bool) -> float | None:
        if measure is Measure.FWHM:
            return self.fwhm_arcsec if arcsec else self.fwhm_px
        if measure is Measure.HFD:
            return self.hfd_arcsec if arcsec else self.hfd_px
        return self.values.get(measure)


def _object_key(row: sqlite3.Row) -> str:
    """A frame's object as a rule key: its catalog slug, else its primary name, prefixed."""
    if row["catalog_slug"]:
        return CATALOG + row["catalog_slug"]
    return NAME + (row["object_name"] or "")


def _group_key(row: sqlite3.Row) -> str:
    """The group key of selection rows: object, exposure ms, gain, offset, binning joined by `|`."""
    parts = (_object_key(row), row["exposure_ms"], row["gain"], row["offset"], row["binning"])
    return "|".join("" if p is None else str(p) for p in parts)


def _shot(row: sqlite3.Row, rig_keys: dict[int, str]) -> Shot:
    """A frame row as a Shot: group, rule keys, measures if measured, airmass and sky always."""
    measured = bool(row["measured"])
    values = {m: float(row[m.value]) for m in _COLUMNS if measured and row[m.value] is not None}
    group = GroupKey(
        row["object_id"], row["rig_id"], row["filter_id"], row["exposure_ms"], row["gain"],
        row["offset"], row["binning"],
    )  # fmt: skip
    keys = (
        rig_keys.get(row["rig_id"], ""),
        filter_key(row["filter_name"]) if row["filter_name"] else "",
        _group_key(row),
    )
    return Shot(
        row["id"], row["fingerprint"], group, measured, values,
        row["fwhm_px"] if measured else None, row["hfd_px"] if measured else None,
        row["fwhm_arcsec"] if measured else None, row["hfd_arcsec"] if measured else None,
        row["scale_arcsec_px"], row["aperture_mm"],
        None if row["low"] is None else bool(row["low"]), keys,
        row["airmass"], row["sqm"],  # the sky's, not the stars': there without a measure too
    )  # fmt: skip


def load(conn: sqlite3.Connection, group_id: int | None = None) -> list[Shot]:
    """Every frame of the selection, or the ones a written group holds."""
    rig_keys = {r["id"]: key for key, r in rigs_with_keys(conn)}
    if group_id is None:
        rows = conn.execute(_FRAMES + " ORDER BY f.id")
    else:
        rows = conn.execute(_FRAMES + _OF_GROUP + " ORDER BY f.id", (group_id,))
    return [_shot(r, rig_keys) for r in rows]
