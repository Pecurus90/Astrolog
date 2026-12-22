"""What the FILES say of a camera's card, physical pixel, colour and whole sensor, voted by its
frames. The most frequent value wins and a tie gives none; who wins on reading: `gear.camera_specs`.
"""

import sqlite3
from collections import Counter
from collections.abc import Collection, Iterable, Mapping
from dataclasses import replace
from typing import Any

from ..units import most_frequent, physical_pixel_um
from . import declarations as decl
from . import normalize_store as store
from . import unfiltered


def ahead(
    conn: sqlite3.Connection, frame_ids: Collection[int], pending: Iterable[tuple[str, bool]]
) -> dict[str, str | None]:
    """`{camera name: colour}` as the run's end will vote it, queued frames with the camera this
    pass gives them. Unqueued matrix-less frames of a camera changing colour are requeued."""
    votes: dict[str, Counter[bool]] = {}
    for r in store.camera_votes(conn, leaving_out=frame_ids):
        votes.setdefault(r["camera"], Counter())[bool(r["color"])] += r["n"]
    for camera, bayer in pending:
        votes.setdefault(camera, Counter())[bayer] += 1
    colours = {camera: _colour(v) for camera, v in votes.items()}
    for camera_id, (name, voted) in store.camera_colours(conn).items():
        if colours[name] != voted and unfiltered.written_colour(conn, name) is None:
            unfiltered.requeue(conn, camera_id)
    return colours


def from_files(conn: sqlite3.Connection, used: Mapping[str, str | None] | None = None) -> None:
    """Redone after every pass that worked a frame, so the first file does not decide for good. A
    colour other than the one the frames chose with requeues the camera's matrix-less frames."""
    before = store.camera_colours(conn)
    for camera_id, said in _voted(store.camera_votes(conn)).items():
        if said.gone and not said.cooled:  # the cards left with the files: what they said stays
            said = replace(said, cooled=store.camera_cooling(conn, camera_id))
        store.set_camera_specs(conn, camera_id, said)
        name, voted = before[camera_id]
        chosen = (used or {}).get(name, voted)  # the colour the frames chose with
        if chosen != said.camera_type and unfiltered.written_colour(conn, name) is None:
            unfiltered.requeue(conn, camera_id)


def _colour(votes: Counter[bool]) -> str | None:
    """A tie gives none: between two values of the same weight none is picked at random."""
    return decl.CameraType.COLOR if most_frequent(+votes) else None


def _whole_sensor(r: sqlite3.Row) -> tuple[int, int] | None:
    """The file's size times its binning: an unknown binning is not 1, so it does not vote."""
    if not r["binning"] or not r["naxis1"] or not r["naxis2"]:
        return None
    return r["naxis1"] * r["binning"], r["naxis2"] * r["binning"]


def _voted(rows: Iterable[sqlite3.Row]) -> dict[int, store.CameraFromFiles]:
    """Per camera, from `normalize_store.camera_votes`: colour, physical pixel, whole sensor,
    cooling."""
    votes: dict[int, tuple[Counter[Any], Counter[bool], Counter[Any], Counter[str]]] = {}
    for r in rows:
        empty = (Counter(), Counter(), Counter(), Counter())
        pixels, colours, sensors, words = votes.setdefault(r["camera_id"], empty)
        pixels[physical_pixel_um(r["pixel_size_um"], r["binning"])] += r["n"]
        colours[bool(r["color"])] += r["n"]
        sensors[_whole_sensor(r)] += r["n"]
        words.update({k: r[k] for k in ("n", "cards", "setpoints", "temps", "isos")})
    out: dict[int, store.CameraFromFiles] = {}
    for camera_id, (pixels, colours, sensors, words) in votes.items():
        pixels.pop(None, None)  # no physical pixel, no vote
        sensors.pop(None, None)
        width, height = most_frequent(sensors) or (None, None)
        colour = _colour(colours)
        out[camera_id] = store.CameraFromFiles(
            colour,
            most_frequent(pixels),
            width,
            height,
            _cooled(words, colour),
            gone=words["cards"] < words["n"],
        )
    return out


def _cooled(words: Counter[str], colour: str | None) -> bool | None:
    """SET-TEMP is a setpoint asked of a cooler (SBFITSEXT). ISO is a photo camera's, and so is a
    colour matrix whose cards have no temperature: neither cools. Else, or no card, None."""
    if words["setpoints"]:
        return True
    silent = words["cards"] and not words["temps"]
    warm = words["isos"] or (colour == decl.CameraType.COLOR and silent)
    return False if warm else None
