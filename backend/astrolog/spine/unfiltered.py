"""A camera's colour for frames silent on the filter: without `BAYERPAT` mono and colour look alike.
The card first, then the files' vote; what sat in front is the gear answer (`signature.py`)."""

import re
import sqlite3
from collections.abc import Callable, Mapping
from typing import Any

from ..db.declared import declared_by_key
from ..vocab.instruments import InstrumentKind
from . import declarations as decl
from .declarations import CameraType
from .stages import StageName, invalidate

# The camera type the files voted for one camera, by name.
_COLOUR = "SELECT camera_type FROM instruments WHERE kind = 'camera' AND name = ?"
# The camera type the files voted for every camera.
_COLOURS = "SELECT name, camera_type FROM instruments WHERE kind = 'camera'"

# Frames without a Bayer matrix on rigs with this camera.
_OF_CAMERA = """
SELECT f.id FROM frames f JOIN rigs r ON r.id = f.rig_id
WHERE r.camera_id = ? AND f.bayer_pattern IS NULL
"""


def _voted_colour(conn: sqlite3.Connection, camera_name: str) -> bool:
    """What the FILES voted (`camera_specs`), not what the user wrote on the card."""
    row = conn.execute(_COLOUR, (camera_name,)).fetchone()
    return row is not None and row["camera_type"] == CameraType.COLOR


def is_colour(
    conn: sqlite3.Connection,
    camera_name: str | None,
    voted: Mapping[str, str | None] | None = None,
) -> bool:
    """The card first, then the files' vote, as the page shows the card (`gear.camera_specs`).
    `voted` is the vote normalization takes before its round (`camera_specs.ahead`)."""
    if not camera_name:
        return False
    written = written_colour(conn, camera_name)
    if written is not None:
        return written == CameraType.COLOR
    if voted is not None:
        return voted.get(camera_name) == CameraType.COLOR
    return _voted_colour(conn, camera_name)


def colour_reader(conn: sqlite3.Connection) -> Callable[[str | None], bool]:
    """`is_colour` for many cameras, same rule: the cards and the files' votes read once each."""
    written = declared_by_key(conn, decl.EntityType.INSTRUMENT, "camera_type")
    voted = {r["name"]: r["camera_type"] for r in conn.execute(_COLOURS)}

    def colour(camera_name: str | None) -> bool:
        if not camera_name:
            return False
        said = written.get(decl.instrument_key(InstrumentKind.CAMERA, camera_name))
        return (said if said is not None else voted.get(camera_name)) == CameraType.COLOR

    return colour


def written_colour(conn: sqlite3.Connection, camera_name: str) -> str | None:
    """The camera type the user wrote on the camera's card, None if unwritten."""
    key = decl.instrument_key(InstrumentKind.CAMERA, camera_name)
    return decl.declared(conn, decl.EntityType.INSTRUMENT, key, "camera_type")


def camera_card(conn: sqlite3.Connection, camera_name: str | None, field: str, voted: Any) -> Any:
    """A camera's card field: the card wins over the `instruments` column; None: unknown."""
    if camera_name is None:
        return None
    key = decl.instrument_key(InstrumentKind.CAMERA, camera_name)
    said = decl.declared(conn, decl.EntityType.INSTRUMENT, key, field)
    return voted if said is None else said


def camera_type(conn: sqlite3.Connection, camera_name: str | None, voted: str | None) -> str | None:
    """'mono', 'color' or None: the card wins over the files' vote (`instruments.camera_type`)."""
    return camera_card(conn, camera_name, "camera_type", voted)


def declare_sensor(
    conn: sqlite3.Connection, camera_name: str, colour: bool, now: str | None = None
) -> None:
    """A filter answer also writes mono, over an earlier "colour" too, unless the files say colour:
    there the answer speaks of the filter, and the sensor is theirs to tell."""
    if colour:
        spec = CameraType.COLOR
    elif not _voted_colour(conn, camera_name):
        spec = CameraType.MONO
    else:
        return
    decl.declare_instrument_spec(conn, InstrumentKind.CAMERA, camera_name, "camera_type", spec, now)


# Says nothing: digits, dashes, a camera word; `open` an empty slot, asked by signature
# like none and no filter (spina-normalize.md)
_JUNK = re.compile(r"^(?:\d+|-+|dslr|open)$", re.IGNORECASE | re.ASCII)


def says_no_filter(filter_raw: str | None) -> bool:
    """Missing, garbage, or the standard form "none"."""
    written = (filter_raw or "").strip()
    if not written or _JUNK.match(written):
        return True
    return decl.standard_of(written) == decl.StandardFilter.NONE


def requeue(conn: sqlite3.Connection, camera_id: int) -> list[int]:
    """Copies and frames already answered included, or changing one's mind would move nothing.
    Frames with a matrix stay out: OSC whatever the answer, reworking them would be dead work."""
    frames = [r[0] for r in conn.execute(_OF_CAMERA, (camera_id,))]
    invalidate(conn, frames, StageName.NORMALIZE)
    return frames
