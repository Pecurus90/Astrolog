"""The sensors of the Planner's trial setup (planner.md, "Il setup"): our list, one row per
geometry, read from `data/sensors.json`. A missing or unreadable file is an empty list."""

import json
import logging
import math
import re
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from functools import cache
from pathlib import Path
from typing import Any, Literal

from ..units import sensor_side_mm

log = logging.getLogger(__name__)

FILE = Path(__file__).with_name("data") / "sensors.json"  # the shipped sensor list
# How far a camera's pixel and sides may be from the list's: makers cut a few columns.
_SAME = 0.01  # [D planner.md, "Il setup": a real frame falls on a row within 1 %]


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


@dataclass(frozen=True, slots=True)
class Light:
    """What a sensor makes of the light, as its camera's maker says; None: no page says it."""

    adc_bits: int | None = None
    qe_pct: float | None = None  # at its peak
    full_well_e: float | None = None  # at the gain that holds the most


def read_light(file: Path = FILE) -> dict[str, Light]:
    """Each sensor's light by its name; empty for a file that cannot be read, as `read`."""
    try:
        rows = json.loads(file.read_text(encoding="utf-8"))["light"]
        return {
            name: Light(raw["adc_bits"], raw["qe_pct"], raw["full_well_e"])
            for name, raw in rows.items()
        }
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
        log.error("sensori: non si e' potuta leggere la luce in %s: %s", file, err)
        return {}


@cache
def _all_light() -> dict[str, Light]:
    """The shipped light of the sensors, read once."""
    return read_light()


def _darkest(lights: list[Light]) -> Light:
    """One answer for sensors that cannot be told apart: the number that saturates first, or none
    when one of them says nothing."""

    def pick(values: list, of: Callable) -> Any:
        return None if not values or None in values else of(values)

    return Light(
        pick([x.adc_bits for x in lights], min),
        pick([x.qe_pct for x in lights], max),
        pick([x.full_well_e for x in lights], min),
    )


def light_of(
    written: str | None, pixel_um: float | None, width_px: int | None, height_px: int | None
) -> Light:
    """A camera's light by the sensor written on its card, else by the only row of the list with
    its pixel and its sides."""
    light = _all_light()
    words = re.findall(r"[A-Z0-9]+", (written or "").upper())
    if words:
        return _darkest([light[w] for w in words if w in light])
    if not (pixel_um and width_px and height_px):
        return Light()
    rows = [
        s
        for s in all_sensors()
        if math.isclose(s.pixel_um, pixel_um, rel_tol=_SAME)
        and math.isclose(s.width_px, width_px, rel_tol=_SAME)
        and math.isclose(s.height_px, height_px, rel_tol=_SAME)
    ]
    # a sensor the row has binned is another one unbinned: the row's first name speaks for it
    names = [n for s in rows for n in re.findall(r"\b[A-Z0-9]{5,}\b(?! BIN)", s.name.upper())]
    return _darkest([light.get(n, Light()) for n in names])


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
