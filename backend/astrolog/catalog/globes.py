"""The maps of the bodies of the Solar system, shipped with the app, and the names of the Moon
(sistema-solare.md, "Le immagini"). Made by `tools/globi.py`, sources and licences in its NOTICE."""

import json
import math
from dataclasses import dataclass
from enum import StrEnum
from functools import cache
from pathlib import Path

# The maps, the names and their NOTICE.
FOLDER = Path(__file__).with_name("globes")
# Mean radius of the Moon: a degree on it in kilometres.
_MOON_DEG_KM = math.radians(1) * 1737.4  # [C IAU WGCCRE 2015, table 5]
# Around a small crater a click still means it, in degrees on the Moon. [T]
_NEAR_DEG = 0.6


class GlobeFile(StrEnum):
    """The pictures: a map for each body that keeps its face, and Saturn's rings."""

    MOON = "moon.webp"
    MERCURY = "mercury.webp"
    MARS = "mars.webp"
    JUPITER = "jupiter.webp"
    SATURN = "saturn.webp"
    RINGS = "rings.png"


# Looked up, never joined from what a request says.
PATHS: dict[GlobeFile, Path] = {file: FOLDER / file for file in GlobeFile}
# Author and licence, shown beside the picture as they ask; never translated.
CREDITS: dict[GlobeFile, str] = {
    GlobeFile.MOON: "NASA's Scientific Visualization Studio \u00b7 LROC WAC, NASA/GSFC/ASU",
    GlobeFile.MERCURY: "MESSENGER MDIS \u00b7 NASA/JHUAPL/ASU/Carnegie Science, USGS",
    GlobeFile.MARS: "MGS TES albedo \u00b7 Christensen et al. 2001, NASA/ASU, USGS",
    GlobeFile.JUPITER: "Hubble OPAL 2025 \u00b7 NASA, ESA, A.A. Simon, M.H. Wong \u00b7 CC BY 4.0",
    GlobeFile.SATURN: "Solar System Scope \u00b7 CC BY 4.0",
    GlobeFile.RINGS: "Solar System Scope \u00b7 CC BY 4.0",
}
# Where the strip of the rings starts and ends, in equatorial radii of Saturn.
# [M the Cassini and Encke gaps of the strip on the NASA Saturnian Rings Fact Sheet's radii]
RINGS_FROM, RINGS_TO = 1.163, 2.339


@dataclass(frozen=True, slots=True)
class MoonName:
    """A feature of the Moon as the IAU names it: longitude eastward from -180."""

    name: str
    latitude_deg: float
    longitude_deg: float
    diameter_km: float


def read(file: GlobeFile) -> bytes:
    """A picture, as shipped."""
    return PATHS[file].read_bytes()


@cache
def moon_names() -> tuple[MoonName, ...]:
    """The round features with a name of their own, without the lettered craters around them."""
    text = (FOLDER / "moon-names.json").read_text(encoding="utf-8")
    return tuple(MoonName(*row) for row in json.loads(text))


def _direction(latitude_deg: float, longitude_deg: float) -> tuple[float, float, float]:
    """A place on a globe as a unit vector."""
    lat, lon = math.radians(latitude_deg), math.radians(longitude_deg)
    return math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)


def _apart_deg(a: MoonName, latitude_deg: float, longitude_deg: float) -> float:
    """Degrees on the Moon between a feature's middle and a place."""
    here = _direction(latitude_deg, longitude_deg)
    there = _direction(a.latitude_deg, a.longitude_deg)
    # half the angle from both diagonals: exact near and far, where a cosine loses its digits
    beyond = tuple(-v for v in there)
    return math.degrees(2 * math.atan2(math.dist(here, there), math.dist(here, beyond)))


def moon_name_at(latitude_deg: float, longitude_deg: float) -> MoonName | None:
    """The smallest feature whose circle holds the place: a crater inside a sea is the crater. A
    small one answers from a little around it too. None: nothing named there."""
    held = [
        n
        for n in moon_names()
        if _apart_deg(n, latitude_deg, longitude_deg)
        <= max(n.diameter_km / 2 / _MOON_DEG_KM, _NEAR_DEG)
    ]
    return min(held, key=lambda n: n.diameter_km, default=None)
