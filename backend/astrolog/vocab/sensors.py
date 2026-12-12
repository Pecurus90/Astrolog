"""The sensors of the Planner's trial setup (planner.md, "Il setup"): our list, one row per
geometry, read from `data/sensors.json`. A missing or unreadable file is an empty list."""

import json
import logging
from dataclasses import dataclass
from enum import StrEnum
from functools import cache
from pathlib import Path
from typing import Literal

from ..units import sensor_side_mm

log = logging.getLogger(__name__)

FILE = Path(__file__).with_name("data") / "sensors.json"  # the shipped sensor list


class Use(StrEnum):
    """What a sensor is made for: deep sky, planetary, solar, or other."""

    DEEP_SKY = "deep_sky"
    PLANETARY = "planetary"
    SOLAR = "solar"
    OTHER = "other"


# Order of the sensor groups for each use asked.
# [D tavola PlannerSolare2:450-453: the list opens on the use asked, Altri last]
_ORDER = {
    Use.DEEP_SKY: (Use.DEEP_SKY, Use.PLANETARY, Use.SOLAR, Use.OTHER),
    Use.PLANETARY: (Use.PLANETARY, Use.SOLAR, Use.DEEP_SKY, Use.OTHER),
    Use.SOLAR: (Use.SOLAR, Use.PLANETARY, Use.DEEP_SKY, Use.OTHER),
}


@dataclass(frozen=True)
class Sensor:
    """A known camera sensor: name, pixel size, resolution, colour, uses and its source."""

    id: str
    name: str
    pixel_um: float
    width_px: int
    height_px: int
    color: Literal["mono", "color", "both"] | None
    uses: tuple[Use, ...]
    url: str
    said: str

    @property
    def width_mm(self) -> float:
        """The sensor's width in millimetres, from pixel size and columns."""
        return sensor_side_mm(self.pixel_um, self.width_px)

    @property
    def height_mm(self) -> float:
        """The sensor's height in millimetres, from pixel size and rows."""
        return sensor_side_mm(self.pixel_um, self.height_px)


@dataclass(frozen=True)
class Group:
    """The sensors of one use, for the sensor picker."""

    use: Use
    sensors: tuple[Sensor, ...]


def _row(raw: dict) -> Sensor:
    """One sensor from a file row; `other` among its uses is dropped, no use means other."""
    uses = tuple(Use(u) for u in raw["uses"] if u != Use.OTHER)
    return Sensor(
        id=raw["id"],
        name=raw["name"],
        pixel_um=float(raw["pixel_um"]),
        width_px=int(raw["width_px"]),
        height_px=int(raw["height_px"]),
        color=raw["color"],
        uses=uses,
        url=raw["url"],
        said=raw["said"],
    )


def read(file: Path = FILE) -> tuple[Sensor, ...]:
    """Largest first. One bad row spoils the file: a half list would hide sensors silently."""
    try:
        rows = json.loads(file.read_text(encoding="utf-8"))["sensors"]
        found = tuple(_row(raw) for raw in rows)
    except (OSError, ValueError, KeyError, TypeError) as err:
        log.error("sensori: non si e' potuto leggere %s: %s", file, err)
        return ()
    return tuple(sorted(found, key=lambda s: s.width_mm * s.height_mm, reverse=True))


@cache
def all_sensors() -> tuple[Sensor, ...]:
    """The shipped sensor list, largest first, read once."""
    return read()


def _in(sensor: Sensor, use: Use) -> bool:
    """Whether a sensor belongs to a use's group; `other` holds those with no use."""
    return not sensor.uses if use == Use.OTHER else use in sensor.uses


def groups(first: Use) -> list[Group]:
    """A sensor of two uses sits in both groups; empty groups are left out."""
    out = []
    for use in _ORDER.get(first, _ORDER[Use.DEEP_SKY]):
        found = tuple(s for s in all_sensors() if _in(s, use))
        if found:
            out.append(Group(use, found))
    return out
