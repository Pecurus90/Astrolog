"""A camera's pixel derived from the SKY, when the files do not say it: written by whoever changes
what it depends on, read by the page."""

import sqlite3

from ..units import hundredths, median, pixel_um_from_scale

# SQL: every camera with its frames, so one without frames forgets what they said; rewritten
# copies do not vote, they are not another frame. A caller may narrow `f` with more `AND`.
CAMERA_FRAMES = """
FROM (SELECT id, name FROM instruments WHERE kind = 'camera') i
LEFT JOIN rigs r ON r.camera_id = i.id
LEFT JOIN frames f ON f.rig_id = r.id AND f.copy_of IS NULL"""
# Each camera's solved scales, with the focal and binning they were taken at.
_SKY_VOTES = f"""
SELECT i.id AS camera_id, w.scale_arcsec_px, r.focal_mm, f.binning {CAMERA_FRAMES}
LEFT JOIN frame_sky w ON w.frame_id = f.id
"""


def write(conn: sqlite3.Connection) -> None:
    """The median, to the hundredth of a micron as makers declare it: further digits would be
    measurement noise."""
    pixels: dict[int, list[float | None]] = {}
    for r in conn.execute(_SKY_VOTES):
        one_pixel = pixel_um_from_scale(r["scale_arcsec_px"], r["focal_mm"], r["binning"])
        pixels.setdefault(r["camera_id"], []).append(one_pixel)
    for camera_id, values in pixels.items():
        pixel = hundredths(median(values))
        conn.execute(
            "UPDATE instruments SET pixel_from_sky_um = ?"
            " WHERE id = ? AND pixel_from_sky_um IS NOT ?",
            (pixel, camera_id, pixel),
        )
