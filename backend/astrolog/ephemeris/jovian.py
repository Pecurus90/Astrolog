"""The four great moons of Jupiter and their shadows on it (docs/domini/eventi.md and
sistema-solare.md): the L1.2 theory of the IMCCE, its numbers and licence in `galilean/`."""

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
from .globe import FLATTENING, J2000_JD, RADIUS_KM, diameter_arcsec, pole_and_meridian
from .sky_plane import dot, offset_arcsec, unit
from .target import Span, above, intersect

# The day the theory counts from. [C IMCCE L1.2: Julian day 2433282.5, 1950 January 1.0 TT]
_EPOCH_JD = 2433282.5
# Minutes between two samples while the shadows are searched, seconds when one is measured: the
# shortest that matters, a shadow at the pole, lasts longer.
_SEARCH_MIN, _FINE_S = 4, 30  # [T]
# Hours looked at on each side of a stretch, so that nothing is cut at its edge: the slowest,
# Callisto, takes under five to cross.
_SIDE_H = 5  # [T]
# Days between two places of Jupiter while searching: between them the line bends by arcseconds.
_PLACES_DAYS = 1  # [T]


class GalileanMoon(StrEnum):
    """The four, from the inside."""

    IO = "io"
    EUROPA = "europa"
    GANYMEDE = "ganymede"
    CALLISTO = "callisto"


# Mean radii, km. [C JPL Horizons, physical data of 501-504]
MOON_RADIUS_KM = {
    GalileanMoon.IO: 1821.49, GalileanMoon.EUROPA: 1560.8, GalileanMoon.GANYMEDE: 2631.2,
    GalileanMoon.CALLISTO: 2410.3,
}  # fmt: skip


class Crossing(StrEnum):
    """What a moon does with Jupiter, one at a time: over it, behind it, or beside it but in its
    shadow; and, whatever the moon does, its own shadow over Jupiter."""

    FRONT = "front"
    BEHIND = "behind"
    ECLIPSED = "eclipsed"
    SHADOW = "shadow"


@dataclass(frozen=True, slots=True)
class MoonPassage:
    """A moon's crossing from its start to its end, by the moon's centre."""

    moon: GalileanMoon
    kind: Crossing
    starts: dt.datetime
    ends: dt.datetime


@dataclass(frozen=True, slots=True)
class MoonThen:
    """One of Jupiter's moons at an instant: places in arcsec West and South of its middle. `doing`
    is never `shadow`: null is beside it in the sunlight; `shadow` null, not on the side we see."""

    moon: GalileanMoon
    place: tuple[float, float]
    diameter_arcsec: float
    doing: Crossing | None
    shadow: tuple[float, float] | None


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


def _shown(cast: _Cast, pole: np.ndarray, towards: np.ndarray) -> np.ndarray:
    """How far inside the spot is, km, for who looks along `towards` too: past the limb the Earth
    does not see it, past the terminator the Sun does not light it."""
    k = 1 / (1 - FLATTENING["jupiter"])
    out = unit(cast.spot_km + pole * dot(cast.spot_km, pole) * (k * k - 1))
    faces = -dot(out, towards)
    # as deep as on a sphere: even in time at the edge, where the slope of the ground is not
    deep = np.sign(faces) * (1 - np.sqrt(1 - np.minimum(faces**2, 1))) * RADIUS_KM["jupiter"]
    return np.where(np.isnan(deep), cast.inside_km, np.minimum(cast.inside_km, deep))


def _crossed(j: _Jupiter, at: np.ndarray, shadow: _Cast) -> dict[Crossing, np.ndarray]:
    """How far inside each crossing a moon is, km, negative outside. Only what is seen, as the
    IMCCE counts it: over the lit part of the disc, and in the shadow while not behind it."""
    # the globe is the same from both sides: behind it is in front of it, turned around
    behind = _cast(-at, j.from_earth, j.pole).inside_km
    dark = _cast(-at, j.from_sun, j.pole).inside_km
    return {
        Crossing.FRONT: _shown(_cast(at, j.from_earth, j.pole), j.pole, j.from_sun),
        Crossing.BEHIND: behind,
        Crossing.ECLIPSED: np.minimum(dark, -behind),
        Crossing.SHADOW: _shown(shadow, j.pole, j.from_earth),
    }


def _on_disc(j: _Jupiter, instants: Sequence[dt.datetime], at_km: np.ndarray) -> np.ndarray:
    """Where something at `at_km` from Jupiter's centre is in the picture of it."""
    seen = bodies.astrometric("jupiter", instants)
    place = np.asarray(seen.position.au) * AU_KM
    t = bodies.as_times(instants)
    return offset_arcsec(j.from_earth, np.asarray(t.M)[2], unit(place + at_km))


def _nearest(spans: Sequence[Span], start: dt.datetime, end: dt.datetime) -> Span | None:
    """The one that overlaps a stretch, or None."""
    return next((s for s in spans if s[0] < end and s[1] > start), None)


def _finely(start: dt.datetime, end: dt.datetime) -> list[dt.datetime]:
    """The instants that measure a stretch, with room on each side."""
    side = dt.timedelta(hours=_SIDE_H)
    count = int((end - start + 2 * side).total_seconds() // _FINE_S)
    return [start - side + dt.timedelta(seconds=_FINE_S * i) for i in range(count + 1)]


def _to_the_second(moon: GalileanMoon, kind: Crossing, found: Span) -> Span | None:
    """The first and the last whole second inside a crossing found between samples: the same
    whoever asks and whatever the samples. None: less than a second."""
    ends = []
    for edge, which in zip(found, (0, -1), strict=True):
        middle = edge.replace(microsecond=0)
        instants = [middle + dt.timedelta(seconds=s) for s in range(-_FINE_S, _FINE_S + 1)]
        j = _jupiter(instants)
        at = place_km(moon, j.tt_jd)
        inside = np.flatnonzero(_crossed(j, at, _cast(at, j.from_sun, j.pole))[kind] > 0)
        if not len(inside):
            return None
        ends.append(instants[inside[which]])
    return ends[0], ends[1]


def _measured(moon: GalileanMoon, around: Span) -> Shadow | None:
    """A shadow found by the search, to the second; None when it only grazed between samples."""
    instants = _finely(*around)
    j = _jupiter(instants)
    at = place_km(moon, j.tt_jd)
    cast = _cast(at, j.from_sun, j.pole)
    crossed = _crossed(j, at, cast)
    found = _nearest(above(instants, crossed[Crossing.SHADOW].tolist()), *around)
    if found is None or not any(found[0] <= t <= found[1] for t in instants):
        return None
    own = _nearest(above(instants, crossed[Crossing.FRONT].tolist()), *found)
    own = own and _to_the_second(moon, Crossing.FRONT, own)
    places = _on_disc(j, instants, cast.spot_km)
    inside = [i for i, t in enumerate(instants) if found[0] <= t <= found[1]]
    a, b = (tuple(places[:, i].tolist()) for i in (inside[0], inside[-1]))
    exact = _to_the_second(moon, Crossing.SHADOW, found)
    return exact and Shadow(moon, *exact, a, b, *(own or (None, None)))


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


def passages(start: dt.datetime, end: dt.datetime) -> list[MoonPassage]:
    """Every crossing that touches the stretch, whole even where it began before, in time order."""
    instants = _finely(start, end)
    j = _jupiter(instants)
    found = []
    for moon in GalileanMoon:
        at = place_km(moon, j.tt_jd)
        for kind, inside in _crossed(j, at, _cast(at, j.from_sun, j.pole)).items():
            spans = above(instants, inside.tolist())
            touching = [s for s in spans if intersect([s], [(start, end)])]
            exact = (_to_the_second(moon, kind, s) for s in touching)
            found += [MoonPassage(moon, kind, *s) for s in exact if s]
    return sorted(found, key=lambda p: p.starts)


def moons_at(instant: dt.datetime) -> list[MoonThen]:
    """The four as they are seen at an instant, from East to West."""
    j = _jupiter([instant])
    seen = bodies.astrometric("jupiter", [instant])
    away_km = float(np.linalg.norm(np.asarray(seen.position.km)))
    out = []
    for moon in GalileanMoon:
        at = place_km(moon, j.tt_jd)
        shadow = _cast(at, j.from_sun, j.pole)
        doing = {k for k, inside in _crossed(j, at, shadow).items() if inside[0] > 0}
        place, spot = (_on_disc(j, [instant], v)[:, 0].tolist() for v in (at, shadow.spot_km))
        out.append(
            MoonThen(
                moon,
                (place[0], place[1]),
                float(diameter_arcsec(MOON_RADIUS_KM[moon], away_km)),
                next(iter(doing - {Crossing.SHADOW}), None),
                (spot[0], spot[1]) if Crossing.SHADOW in doing else None,
            )
        )
    return sorted(out, key=lambda m: m.place[0])
