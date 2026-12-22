"""The writes of `normalize`: static queries, no decisions. Creating a piece, a filter or a rig
lives in `gear_create` and `rigs`, because hand-written answers need them too."""

import sqlite3
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass

from ..db import idlist
from ..units import same_focal
from . import camera_sky, counts

# Rig focal (ADR 0016): measured with the card's pixel; else scale x rig camera's pixel (yours over
# the files') x binning, never the sky's pixel; else FOCALLEN. `focal_from_scale`: db/connect.
_FOCAL = (
    "COALESCE((SELECT w.measured_focal_mm FROM frame_sky w WHERE w.frame_id = f.id),"
    " focal_from_scale(f.binning * (SELECT COALESCE((SELECT d.value FROM declarations d"
    "   WHERE d.entity_type = 'instrument' AND d.entity_key = i.kind || '|' || i.name"
    "   AND d.field = 'pixel_size_um'), i.pixel_size_um) FROM rigs r"
    "   JOIN instruments i ON i.id = r.camera_id WHERE r.id = f.rig_id),"
    "  (SELECT w.scale_arcsec_px FROM frame_sky w WHERE w.frame_id = f.id)),"
    " f.focal_mm_raw)"
)
# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# The listed frames' rig focal next to their own focal (`_FOCAL`), `{listed}` a held id list.
_OFF_FOCAL = (
    f"SELECT f.id, r.focal_mm, {_FOCAL} FROM frames f"  # noqa: S608 - constants, listed ids
    " JOIN rigs r ON r.id = f.rig_id WHERE f.id IN {listed}"
)


def frame(conn: sqlite3.Connection, frame_id: int) -> sqlite3.Row:
    """One frame's row with its rig focal in mm as `focal_mm`: measured, from scale, or FOCALLEN."""
    return conn.execute(
        f"SELECT f.*, {_FOCAL} AS focal_mm FROM frames f WHERE f.id = ?",  # noqa: S608 - constant
        (frame_id,),
    ).fetchone()


def off_their_focal(conn: sqlite3.Connection, frame_ids: Iterable[int]) -> list[int]:
    """Of these frames, those whose rig is not at their focal (ADR 0016): one put on a rig only
    now reads its camera's pixel, and its measured focal can leave the header's."""
    with idlist.holding(conn, frame_ids) as listed:
        rows = conn.execute(_OFF_FOCAL.format(listed=listed)).fetchall()
    return [frame for frame, rig_focal, focal in rows if not same_focal(rig_focal, focal)]


def none_filter_id(conn: sqlite3.Connection) -> int | None:
    """Found by `is_none`, not by name: the user may have renamed it."""
    row = conn.execute("SELECT id FROM filters WHERE is_none = 1").fetchone()
    return None if row is None else row["id"]


# One row per camera and per what its files say (`camera_sky.CAMERA_FRAMES`), listed frames out.
_CAMERA_VOTES = (
    """
SELECT i.id AS camera_id, i.name AS camera, f.pixel_size_um, f.binning, f.naxis1, f.naxis2,
       f.bayer_pattern IS NOT NULL AS color, COUNT(f.id) AS n, COUNT(c.file_id) AS cards,
       COUNT(c.set_temp_c) AS setpoints, COUNT(c.ccd_temp_c) AS temps, COUNT(c.iso) AS isos"""
    + camera_sky.CAMERA_FRAMES
    + """ AND f.id NOT IN {listed}
LEFT JOIN pipeline_frames p ON p.id = f.id
LEFT JOIN pipeline_cards c ON c.file_id = p.card_file_id
GROUP BY i.id, f.pixel_size_um, f.binning, f.naxis1, f.naxis2, color
"""
)


def camera_votes(conn: sqlite3.Connection, leaving_out: Iterable[int] = ()) -> list[sqlite3.Row]:
    """`leaving_out` are the frames that do not vote with the rig they have now."""
    with idlist.holding(conn, leaving_out) as listed:
        return conn.execute(_CAMERA_VOTES.format(listed=listed)).fetchall()


def camera_colours(conn: sqlite3.Connection) -> dict[int, tuple[str, str | None]]:
    """`{camera id: (name, voted colour)}`, read before a new vote rewrites it."""
    rows = conn.execute("SELECT id, name, camera_type FROM instruments WHERE kind = 'camera'")
    return {r["id"]: (r["name"], r["camera_type"]) for r in rows}


@dataclass(frozen=True, slots=True)
class CameraFromFiles:
    """What the files say of a camera's card, `None` where they do not agree or say nothing."""

    camera_type: str | None
    pixel_size_um: float | None
    width_px: int | None
    height_px: int | None
    cooled: bool | None
    gone: bool = False  # some frame has no card any more: its files left the disk


def camera_cooling(conn: sqlite3.Connection, camera_id: int) -> bool | None:
    """What the files last said of a camera's cooling."""
    said = conn.execute("SELECT cooled FROM instruments WHERE id = ?", (camera_id,)).fetchone()[0]
    return None if said is None else bool(said)


def set_camera_specs(conn: sqlite3.Connection, camera_id: int, said: CameraFromFiles) -> None:
    """Write a camera's type, pixel, sensor size and cooling as its files say, only when they
    differ."""
    values = (said.camera_type, said.pixel_size_um, said.width_px, said.height_px, said.cooled)
    conn.execute(
        "UPDATE instruments SET camera_type = ?, pixel_size_um = ?, width_px = ?, height_px = ?,"
        " cooled = ? WHERE id = ? AND (camera_type IS NOT ? OR pixel_size_um IS NOT ?"
        " OR width_px IS NOT ? OR height_px IS NOT ? OR cooled IS NOT ?)",
        (*values, camera_id, *values),
    )


# Every frame claiming to be the same shot as one given (date, camera, exposure). One without all
# three has no brood: `NULL = NULL` would tie real frames together.
_BROODS = """
SELECT f.id, f.date_obs, f.instrument_raw, f.exposure_s, f.software_raw, f.rewrite_mark, f.copy_of
FROM frames f JOIN (
    SELECT DISTINCT date_obs, instrument_raw, exposure_s FROM frames WHERE id IN {listed}
    AND date_obs IS NOT NULL AND instrument_raw IS NOT NULL AND exposure_s IS NOT NULL
) k ON f.date_obs = k.date_obs AND f.instrument_raw = k.instrument_raw
   AND f.exposure_s = k.exposure_s
ORDER BY f.date_obs, f.instrument_raw, f.exposure_s
"""


def broods(conn: sqlite3.Connection, frame_ids: Iterable[int]) -> Iterator[sqlite3.Row]:
    """Row by row; the id list stays held until the reading ends."""
    with idlist.holding(conn, frame_ids) as listed:
        yield from conn.execute(_BROODS.format(listed=listed))


# The focal groups of one camera: another camera's focals must not move its anchors.
CameraBuckets = Mapping[str | None, Mapping[float, float]]

# Each camera's rig focals in mm: one per frame on a rig, then each rig's own.
_WRITTEN_FOCALS = f"""
SELECT c.name AS camera, {_FOCAL} AS focal FROM frames f JOIN rigs r ON r.id = f.rig_id
LEFT JOIN instruments c ON c.id = r.camera_id
UNION ALL
SELECT c.name, r.focal_mm FROM rigs r LEFT JOIN instruments c ON c.id = r.camera_id
"""  # noqa: S608 - constant


def written_focals(conn: sqlite3.Connection) -> dict[str | None, list[float | None]]:
    """Per camera, the focals of the frames on its rigs and of the rigs: groups made on one round
    alone would change with the order the archive is read in."""
    focals: dict[str | None, list[float | None]] = {}
    for r in conn.execute(_WRITTEN_FOCALS):
        focals.setdefault(r["camera"], []).append(r["focal"])
    return focals


def off_their_group(conn: sqlite3.Connection, buckets: CameraBuckets) -> list[int]:
    """Frames not on the rig their group picks: the first by id of their optics, camera and focal
    group (as `rigs.find_rig`). Groups move with new focals, and two rigs can end in one."""
    rigs = conn.execute(
        "SELECT r.id, r.optics_id, r.camera_id, r.focal_mm, c.name AS camera FROM rigs r"
        " LEFT JOIN instruments c ON c.id = r.camera_id ORDER BY r.id"
    ).fetchall()
    picked: dict[tuple[int | None, int | None, float | None], int] = {}
    group_of: dict[int, tuple[int | None, int | None, float | None]] = {}
    for r in rigs:
        key = (r["optics_id"], r["camera_id"], buckets.get(r["camera"], {}).get(r["focal_mm"]))
        group_of[r["id"]] = key
        picked.setdefault(key, r["id"])
    sql = (
        f"SELECT f.id, f.rig_id, {_FOCAL} AS focal, c.name AS camera FROM frames f"  # noqa: S608
        " JOIN rigs r ON r.id = f.rig_id LEFT JOIN instruments c ON c.id = r.camera_id"
    )
    moved = []
    for f in conn.execute(sql):
        groups = buckets.get(f["camera"], {})
        if f["focal"] not in groups:
            continue
        optics, camera, rig_group = group_of[f["rig_id"]]
        mine = (optics, camera, groups[f["focal"]])
        if rig_group != mine[2] or picked[mine] != f["rig_id"]:
            moved.append(f["id"])
    return moved


@dataclass(frozen=True, slots=True)
class Normalized:
    """What `normalize` writes on a frame. `on_frame` holds the carried instruments by kind; column
    `<kind>_id`, kinds from `counts.CARRIED`."""

    filter_id: int | None
    rig_id: int | None
    software: str | None
    copy_of: int | None
    on_frame: Mapping[str, int | None]


# module level: mutmut upper-cases SQL in functions; the kinds are ours, never user values

# Writes a frame's normalized filter, rig, software, copy and carried pieces.
_SET_NORMALIZED = (
    "UPDATE frames SET filter_id = ?, rig_id = ?, software = ?,"  # noqa: S608
    f" copy_of = ?{''.join(f', {k}_id = ?' for k in counts.CARRIED)} WHERE id = ?"
)


def set_normalized(conn: sqlite3.Connection, frame_id: int, row: Normalized) -> None:
    """Write a frame's filter, rig, software, copy and on-frame instruments from normalize."""
    conn.execute(
        _SET_NORMALIZED,
        (
            row.filter_id,
            row.rig_id,
            row.software,
            row.copy_of,
            *(row.on_frame[k] for k in counts.CARRIED),
            frame_id,
        ),
    )
