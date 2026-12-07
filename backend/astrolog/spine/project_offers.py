"""Each object-rig pair with frames and no project: hours and framing of the project born from them.
The Planner reads them all; the first reading's question (ADR 0052) only those read then."""

import math
import sqlite3
import statistics
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field

from ..db.replace_table import replace_rows
from ..vocab.bodies import moves
from .project_panels import Framing, panel_of
from .stages import StageName, pending_by_stage

# [C N.I.N.A. Framing Assistant: overlapPercentage = 0.2] (as `projects.overlap_pct`)
OVERLAP_PCT = 20.0
# The work after the reading that names objects and places frames on the sky (`chain.py`).
_SKY_STAGES = (StageName.SOLVE, StageName.NORMALIZE, StageName.IDENTIFY, StageName.GROUP)
# The first reading is the user's first gesture read to the end in at least one folder.
_FIRST = (
    "SELECT gesture FROM pipeline_scans WHERE status = 'ok' AND gesture IS NOT NULL"
    " ORDER BY id LIMIT 1"
)
_CLOSED = "SELECT COUNT(*) - COUNT(ended_at), MAX(ended_at) FROM pipeline_scans WHERE gesture = ?"


def first_reading_end(conn: sqlite3.Connection) -> str | None:
    """When the first reading closed, every folder of its gesture; `None` before."""
    row = conn.execute(_FIRST).fetchone()
    if row is None:
        return None
    still_open, ended = conn.execute(_CLOSED, (row[0],)).fetchone()
    return ended if still_open == 0 else None


def asked(conn: sqlite3.Connection) -> bool:
    """The question is asked once the first reading closed and its sky settled: before, objects
    are still being named and a framing would be born empty."""
    if first_reading_end(conn) is None:
        return False
    return not any(pending_by_stage(conn, _SKY_STAGES).values())


@dataclass(frozen=True, slots=True)
class Sky:
    """A solved frame: centre J2000 and the WCS angle (CROTA2, `fits/header_wcs.py`)."""

    ra_deg: float
    dec_deg: float
    crota_deg: float | None
    mirrored: bool


def _around(values: Sequence[float], origin: float) -> float:
    """Median of right ascensions on the circle, unwrapped around one of them."""
    return (origin + statistics.median((v - origin + 180.0) % 360.0 - 180.0 for v in values)) % 360


def _axial_mean(angles: Sequence[float]) -> float:
    """Mean of angles modulo 180, doubled then halved (Mardia & Jupp, Directional Statistics,
    2000, 9.3): 179 and 1 average to 0, not 90."""
    s = sum(math.sin(math.radians(2 * a)) for a in angles)
    c = sum(math.cos(math.radians(2 * a)) for a in angles)
    return round(math.degrees(math.atan2(s, c)) / 2 % 180.0, 2) % 180.0


def framing_of(skies: Sequence[Sky], field_deg: tuple[float, float] | None) -> Framing | None:
    """One field over the frames' median centre, turned as they were; `None` when it cannot hold
    them all (a mirrored or unturned frame, no rig field, a frame outside), so none lose hours."""
    if not skies or field_deg is None or any(s.mirrored or s.crota_deg is None for s in skies):
        return None
    ra = _around([s.ra_deg for s in skies], skies[0].ra_deg)
    dec = statistics.median(s.dec_deg for s in skies)
    # the project's angle is minus the WCS one: same corners on 3 real frames, 2 rigs (44.1)
    turn = _axial_mean([-(s.crota_deg or 0.0) % 180.0 for s in skies])
    framing = Framing(ra, dec, turn, 1, 1, OVERLAP_PCT)
    inside = all(panel_of(framing, *field_deg, s.ra_deg, s.dec_deg) is not None for s in skies)
    return framing if inside else None


@dataclass(slots=True)
class Pair:
    """The frames of one object and rig without a project, as the frames' loop meets them."""

    rig_id: int
    first: bool = False  # a frame read in the first reading
    mosaic: bool = False
    frames: int = 0
    integration_s: float = 0.0
    nights: set[str] = field(default_factory=set)
    skies: list[Sky] = field(default_factory=list)
    hours: dict[str, list[float]] = field(default_factory=lambda: defaultdict(lambda: [0, 0.0]))


def meet(pair: Pair, frame: sqlite3.Row, filter_key: str, first_end: str | None) -> None:
    """One frame into its pair: read in the first reading, in a mosaic, counted, solved."""
    pair.first |= first_end is not None and frame["read_at"] <= first_end
    pair.mosaic |= frame["mosaic_key"] is not None
    if frame["set_aside"] is not None:
        return  # hours and framing count as a project's would (selezione.md, "Le ore")
    if frame["ra_deg"] is not None:
        pair.skies.append(
            Sky(frame["ra_deg"], frame["dec_deg"], frame["crota_deg"], bool(frame["mirrored"]))
        )
    if frame["local_night"] is not None:
        pair.nights.add(frame["local_night"])
    pair.frames += 1
    pair.integration_s += frame["exposure_s"] or 0.0
    tally = pair.hours[filter_key]
    tally[0] += 1
    tally[1] += frame["exposure_s"] or 0.0


def write(
    conn: sqlite3.Connection,
    pairs: dict[tuple[str, str], Pair],
    fields: dict[int, tuple[float, float]],
) -> None:
    """Whole, with `project_frames`; bodies and comets stay out. A mosaic's pair has no framing
    (one field would split its panels) and is not asked: Da confermare answers the mosaic."""
    offers: list[tuple[object, ...]] = []
    hours: list[tuple[object, ...]] = []
    for (slug, key), p in pairs.items():
        if p.frames == 0 or moves(slug):
            continue
        f = None if p.mosaic else framing_of(p.skies, fields.get(p.rig_id))
        sky = (None, None, None) if f is None else (f.ra_deg, f.dec_deg, f.rotation_deg)
        last = max(p.nights, default=None)
        asked = int(p.first and not p.mosaic)
        offers.append((slug, key, p.rig_id, p.frames, p.integration_s, last,
                       len(p.nights) or None, asked, *sky))  # fmt: skip
        hours += [(slug, key, k, int(n), s) for k, (n, s) in p.hours.items()]
    replace_rows(
        conn,
        "project_offers",
        ("catalog_slug", "rig_key", "rig_id", "frames", "integration_s", "last_night",
         "nights", "asked", "ra_deg", "dec_deg", "rotation_deg"),
        offers,
    )  # fmt: skip
    replace_rows(
        conn,
        "project_offer_hours",
        ("catalog_slug", "rig_key", "filter_key", "frames", "integration_s"),
        hours,
    )
