"""The four great moons of Jupiter and their shadows on it (contract: docs/domini/eventi.md): the
L1.2 theory of the IMCCE, its numbers and licence in `galilean/`."""

import datetime as dt
import json
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from functools import cache
from pathlib import Path
from typing import Any

import numpy as np
from skyfield.constants import AU_KM, C_AUDAY

from . import bodies
from .globe import FLATTENING, J2000_JD, RADIUS_KM, pole_and_meridian
from .sky_plane import dot, offset_arcsec, unit
from .target import Span, above, intersect

# The day the theory counts from. [C IMCCE L1.2: Julian day 2433282.5, 1950 January 1.0 TT]
_EPOCH_JD = 2433282.5
# Minutes between two samples while the shadows are searched, seconds when one is measured: the
# shortest that matters, a shadow at the pole, lasts longer.
_SEARCH_MIN, _FINE_S = 4, 30  # [T]
# Hours looked at on each side of a shadow for the moon that casts it: the slowest, Callisto, takes
# under five to cross.
_SIDE_H = 5  # [T]
# Days between two places of Jupiter while searching: between them the line bends by arcseconds.
_PLACES_DAYS = 1  # [T]


class GalileanMoon(StrEnum):
    """The four, from the inside."""

    IO = "io"
    EUROPA = "europa"
    GANYMEDE = "ganymede"
    CALLISTO = "callisto"


@dataclass(frozen=True, slots=True)
class Shadow:
    """A shadow crossing Jupiter, by its centre, with the places on the disc in arcsec West and
    South of the middle; and the moon's own crossing when both are on it."""

    moon: GalileanMoon
    enters: dt.datetime
    leaves: dt.datetime
    enters_at: tuple[float, float]
    leaves_at: tuple[float, float]
    moon_enters: dt.datetime | None  # None: it is not on the disc with its shadow
    moon_leaves: dt.datetime | None


@cache
def _theory() -> dict[str, Any]:
    """The terms of the four, with every table as an array."""
    said = json.loads((Path(__file__).with_name("galilean") / "moons.json").read_text("utf-8"))
    said["to_equator"] = np.array(said["to_equator"])
    for terms in said["moons"].values():
        terms.update({k: np.array(terms[k]) for k in ("a", "l", "z", "zeta")})
    return said


def _angles(table: np.ndarray, days: np.ndarray) -> np.ndarray:
    """The angle of each term at each day."""
    return table[:, 1:2] + table[:, 2:3] * days


def _eccentric(mean: np.ndarray, k: np.ndarray, h: np.ndarray) -> np.ndarray:
    """Kepler's equation in the variables of small orbits, by Newton."""
    e = mean + k * np.sin(mean) - h * np.cos(mean)
    for _ in range(4):  # the eccentricities stay under a hundredth: two rounds are enough
        sin, cos = np.sin(e), np.cos(e)
        e = e + (mean - e + k * sin - h * cos) / (1 - k * cos - h * sin)
    return e


def place_km(moon: GalileanMoon, tt_jd: np.ndarray) -> np.ndarray:
    """From Jupiter's centre, on the axes of J2000: x, y, z by day. The frame of the elements is
    Jupiter's equator, as in the theory's ELEM2PV."""
    theory = _theory()
    of = theory["moons"][moon.value]
    days = np.asarray(tt_jd, dtype=float) - _EPOCH_JD
    axis = of["a"][:, 0] @ np.cos(_angles(of["a"], days))
    mean = of["l0"] + of["l1"] * days + of["l"][:, 0] @ np.sin(_angles(of["l"], days))
    k, h = (of["z"][:, 0] @ f(_angles(of["z"], days)) for f in (np.cos, np.sin))
    q, p = (of["zeta"][:, 0] @ f(_angles(of["zeta"], days)) for f in (np.cos, np.sin))
    e = _eccentric(mean, k, h)
    sin, cos = np.sin(e), np.cos(e)
    psi, away = 1 / (1 + np.sqrt(1 - k * k - h * h)), h * cos - k * sin
    x, y = axis * (cos - k - psi * h * away), axis * (sin - h + psi * k * away)
    tilt = 2 * np.sqrt(1 - q * q - p * p)
    at = np.stack([x * (1 - 2 * p * p) + y * 2 * p * q, x * 2 * p * q + y * (1 - 2 * q * q),
                   (q * y - x * p) * tilt])  # fmt: skip
    return theory["to_equator"] @ at * AU_KM


@dataclass(frozen=True, slots=True)
class _Jupiter:
    """Jupiter as its light left it, by instant: unit vectors from the Sun and from the Earth to
    it, and its pole; the day is there, in TT."""

    from_sun: np.ndarray
    from_earth: np.ndarray
    pole: np.ndarray
    tt_jd: np.ndarray


def _jupiter(instants: Sequence[dt.datetime]) -> _Jupiter:
    """From the Earth's centre: a site moves the shadow's crossing by no second."""
    seen = bodies.astrometric("jupiter", instants)
    place = np.asarray(seen.position.au)
    sun = np.asarray(bodies.astrometric("sun", instants).position.au)
    away = np.linalg.norm(place, axis=0)
    tt = np.asarray(bodies.as_times(instants).tt) - away / C_AUDAY
    pole, _ = pole_and_meridian("jupiter", tt - J2000_JD)
    return _Jupiter(unit(place - sun), place / away, pole, tt)


def _between(rough: _Jupiter, every: np.ndarray, at: np.ndarray) -> _Jupiter:
    """The same at other instants, on the straight line between two; both counted in days."""

    def line(v: np.ndarray) -> np.ndarray:
        """Each component interpolated."""
        return np.stack([np.interp(at, every, row) for row in v])

    return _Jupiter(
        unit(line(rough.from_sun)), unit(line(rough.from_earth)), unit(line(rough.pole)),
        np.interp(at, every, rough.tt_jd),
    )  # fmt: skip


def _roughly(start: dt.datetime, end: dt.datetime) -> tuple[list[dt.datetime], _Jupiter]:
    """The instants the search looks at, and Jupiter then, from one place a day."""
    days = (end - start) / dt.timedelta(days=_PLACES_DAYS)
    every = np.arange(int(days) + 2) * _PLACES_DAYS
    minutes = np.arange(0, (end - start) / dt.timedelta(minutes=1), _SEARCH_MIN)
    instants = [start + dt.timedelta(minutes=float(m)) for m in minutes]
    at = np.array([(t - start) / dt.timedelta(days=1) for t in instants])
    rough = _jupiter([start + dt.timedelta(days=float(d)) for d in every])
    return instants, _between(rough, every, at)


@dataclass(frozen=True, slots=True)
class _Cast:
    """A moon's line on Jupiter: how far inside its outline, km, negative outside; where it falls,
    not a number off the globe."""

    inside_km: np.ndarray
    spot_km: np.ndarray


def _stretched(v: np.ndarray, pole: np.ndarray) -> np.ndarray:
    """Drawn out along the pole until the flattened globe is a sphere."""
    return v + pole * dot(v, pole) * (1 / (1 - FLATTENING["jupiter"]) - 1)


def _cast(at: np.ndarray, light: np.ndarray, pole: np.ndarray) -> _Cast:
    """From a moon along a direction onto the globe; behind it, nothing falls."""
    p, d = _stretched(at, pole), _stretched(light, pole)
    size = np.linalg.norm(d, axis=0)
    along = dot(p, d) / size
    miss = np.linalg.norm(p - d / size * along, axis=0)
    radius = RADIUS_KM["jupiter"]
    inside = np.where(along < 0, radius - miss, -radius)
    with np.errstate(invalid="ignore"):
        reach = (-along - np.sqrt(radius**2 - miss**2)) / size
    return _Cast(inside, at + light * reach)


def _shown(j: _Jupiter, cast: _Cast) -> np.ndarray:
    """How far inside the shadow is, km, where the Earth sees it: past the limb it is not seen."""
    k = 1 / (1 - FLATTENING["jupiter"])
    out = unit(cast.spot_km + j.pole * dot(cast.spot_km, j.pole) * (k * k - 1))
    faces = -dot(out, j.from_earth) * RADIUS_KM["jupiter"]
    return np.where(np.isnan(faces), cast.inside_km, np.minimum(cast.inside_km, faces))


def _on_disc(j: _Jupiter, instants: Sequence[dt.datetime], cast: _Cast) -> np.ndarray:
    """Where the shadow falls in the picture of Jupiter."""
    seen = bodies.astrometric("jupiter", instants)
    place = np.asarray(seen.position.au) * AU_KM
    t = bodies.as_times(instants)
    return offset_arcsec(j.from_earth, np.asarray(t.M)[2], unit(place + cast.spot_km))


def _nearest(spans: Sequence[Span], start: dt.datetime, end: dt.datetime) -> Span | None:
    """The one that overlaps a stretch, or None."""
    return next((s for s in spans if s[0] < end and s[1] > start), None)


def _measured(moon: GalileanMoon, around: Span) -> Shadow | None:
    """A shadow found by the search, to the second; None when it only grazed between samples."""
    side = dt.timedelta(hours=_SIDE_H)
    first = around[0] - side
    count = int((around[1] - around[0] + 2 * side).total_seconds() // _FINE_S)
    instants = [first + dt.timedelta(seconds=_FINE_S * i) for i in range(count + 1)]
    j = _jupiter(instants)
    at = place_km(moon, j.tt_jd)
    cast = _cast(at, j.from_sun, j.pole)
    found = _nearest(above(instants, _shown(j, cast).tolist()), *around)
    if found is None or not any(found[0] <= t <= found[1] for t in instants):
        return None
    own = _nearest(above(instants, _cast(at, j.from_earth, j.pole).inside_km.tolist()), *found)
    places = _on_disc(j, instants, cast)
    inside = [i for i, t in enumerate(instants) if found[0] <= t <= found[1]]
    a, b = (tuple(places[:, i].tolist()) for i in (inside[0], inside[-1]))
    return Shadow(moon, *found, a, b, *(own or (None, None)))


def shadows(
    start: dt.datetime, end: dt.datetime, during: Sequence[Span] | None = None
) -> list[Shadow]:
    """Every shadow that crosses Jupiter between two instants, in time order; `during`: only those
    that touch one of these stretches, the others are not measured."""
    instants, j = _roughly(start, end)
    found = []
    for moon in GalileanMoon:
        cast = _cast(place_km(moon, j.tt_jd), j.from_sun, j.pole)
        spans = above(instants, cast.inside_km.tolist())
        for around in spans if during is None else [s for s in spans if intersect([s], during)]:
            one = _measured(moon, around)
            if one is not None:
                found.append(one)
    return sorted(found, key=lambda s: s.enters)
