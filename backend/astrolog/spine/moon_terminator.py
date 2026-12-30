"""What stands out on the Moon at an instant (sistema-solare.md, "Il terminatore"): craters and
mountains where the Sun is low, that throw long shadows."""

from dataclasses import dataclass
from enum import StrEnum

from ..catalog import globes
from ..ephemeris import globe

# The Sun's highest over a place that still stands out: its shadows are over five times as long as
# what throws them is high. [T] no source gives a limit, only "near the terminator"
HIGHEST_SUN_DEG = 10.0
# The Earth's lowest over it: nearer the limb a circle is a line.
_LOWEST_EARTH_DEG = 15.0  # [T]
# How the IAU's name of what is not a crater begins.
_MOUNTAINS = ("Mons ", "Mont ", "Promontorium ")
# And how a plain's begins.
_PLAINS = ("Mare ", "Oceanus ", "Sinus ", "Lacus ", "Palus ")
# The only albedo feature the IAU names on the Moon: a bright patch on flat ground. [C IAU]
_PATCH = "Reiner Gamma"


class ReliefKind(StrEnum):
    """What it is; plains throw no shadow and are left out."""

    CRATER = "crater"
    MOUNTAIN = "mountain"


# How many of each are worth reading, the largest: a mountain is never as wide as a crater.
MOST = {ReliefKind.CRATER: 9, ReliefKind.MOUNTAIN: 4}  # [T]


@dataclass(frozen=True, slots=True)
class Relief:
    """One of them, as it is lit and seen."""

    name: str
    kind: ReliefKind
    diameter_km: float
    sun_deg: float  # over its middle
    morning: bool  # there the Sun is rising
    place: tuple[float, float]  # arcsec West and South of the disc's middle
    size_arcsec: float


def _kind(name: str) -> ReliefKind | None:
    """What the IAU's name says it is; None for what is flat."""
    if name.startswith(_PLAINS) or name == _PATCH:
        return None
    return ReliefKind.MOUNTAIN if name.startswith(_MOUNTAINS) else ReliefKind.CRATER


def _relief(g: globe.Globe, n: globes.MoonName) -> Relief | None:
    """A feature with the Sun low over it, seen well enough; None for the others."""
    kind, there = _kind(n.name), (n.latitude_deg, n.longitude_deg)
    if kind is None:
        return None
    sun = globe.height_over(there, (g.sun_latitude_deg, g.sun_meridian_deg))
    earth = globe.height_over(there, (g.latitude_deg, g.meridian_deg))
    if not 0 < sun <= HIGHEST_SUN_DEG or earth < _LOWEST_EARTH_DEG:
        return None
    return Relief(
        name=n.name,
        kind=kind,
        diameter_km=n.diameter_km,
        sun_deg=sun,
        # the Sun goes westward over the Moon too: where it is still to the east it rises
        morning=globe.eastward("moon", g.sun_meridian_deg - n.longitude_deg) > 0,
        place=globe.point_of_place(g, *there),
        size_arcsec=g.diameter_arcsec * n.diameter_km / (2 * globe.RADIUS_KM["moon"]),
    )


def standing_out(g: globe.Globe) -> list[Relief]:
    """The largest craters, then the largest mountains, with the Sun low over them."""
    lit = [r for n in globes.moon_names() if (r := _relief(g, n)) is not None]
    lit.sort(key=lambda r: r.diameter_km, reverse=True)
    return [r for kind, most in MOST.items() for r in [x for x in lit if x.kind == kind][:most]]
