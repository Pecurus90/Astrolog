"""The eclipses a site sees (contract: docs/domini/eventi.md): contacts, magnitude, the drawing at
the maximum, with the constants of Espenak's canons."""

import datetime as dt
import math
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

import numpy as np
from skyfield.constants import AU_KM

from ..units import ARCSEC_PER_DEG, SECONDS_PER_HOUR
from . import EARTH_KM, SUN_ARCSEC, bodies, moon
from .sky_plane import apart_deg, offset_arcsec, unit
from .target import above

# The Moon's radius as a share of the Earth's; the smaller one for what must be wholly dark.
# [C NASA, SEmono/reference/radius.html: k = 0.2725076 exterior contacts, 0.272281 interior]
MOON_K, MOON_K_DARK = 0.2725076, 0.272281
# The Sun's radius, km.
_SUN_KM = math.sin(math.radians(SUN_ARCSEC / ARCSEC_PER_DEG)) * AU_KM
# How much the air widens the Earth in its shadow. [C Danjon's rule, NASA LEcat5/shadow.html: 1.01]
_AIR = 1.01
# Around a new or full Moon: hours looked at, seconds between samples; contacts are interpolated.
_AROUND_H, _STEP_S = 5, 20  # [T]


class EclipseKind(StrEnum):
    """What it becomes from the site; the first is the Moon's alone, the last the Sun's."""

    PENUMBRAL = "penumbral"
    PARTIAL = "partial"
    TOTAL = "total"
    ANNULAR = "annular"


class Contact(StrEnum):
    """The moments of an eclipse, in order. For the Moon: into the penumbra, into the umbra."""

    PENUMBRA_BEGINS = "penumbra_begins"
    PARTIAL_BEGINS = "partial_begins"
    FULL_BEGINS = "full_begins"  # totality, or the ring
    MAXIMUM = "maximum"
    FULL_ENDS = "full_ends"
    PARTIAL_ENDS = "partial_ends"
    PENUMBRA_ENDS = "penumbra_ends"


@dataclass(frozen=True, slots=True)
class Moment:
    """A contact and how high the eclipsed body is there."""

    contact: Contact
    at: dt.datetime
    altitude_deg: float


@dataclass(frozen=True, slots=True)
class Eclipse:
    """An eclipse at its maximum. `cover`: the Moon over the Sun, or the umbra over the Moon, its
    middle in arcsec West and South of the eclipsed one's; radii in arcsec."""

    body: bodies.Body
    kind: EclipseKind
    magnitude: float  # share of the diameter covered; of a penumbral one, by the penumbra
    moments: tuple[Moment, ...]
    cover: tuple[float, float]
    cover_arcsec: float
    disc_arcsec: float
    penumbra_arcsec: float | None  # the Moon's alone

    @property
    def at(self) -> dt.datetime:
        """The maximum."""
        return next(m.at for m in self.moments if m.contact == Contact.MAXIMUM)


@dataclass(frozen=True, slots=True)
class _Course:
    """Two round things near each other, by instant, degrees: how far apart and their radii."""

    apart: np.ndarray
    disc: np.ndarray
    cover: np.ndarray  # what decides the partial contacts
    dark: np.ndarray  # and the full ones
    penumbra: np.ndarray | None
    place: np.ndarray  # of the cover, arcsec West and South


def _radius_deg(km: float, away_au: np.ndarray) -> np.ndarray:
    """The apparent radius of a globe."""
    return np.degrees(np.arcsin(km / (away_au * AU_KM)))


def _north(instants: Sequence[dt.datetime]) -> np.ndarray:
    """The north of date, by instant."""
    return np.asarray(bodies.as_times(instants).M)[2]


def _sun_course(instants: Sequence[dt.datetime], site: tuple[float, float]) -> _Course:
    """The Moon over the Sun, from the site."""
    sun, moon_ = (
        np.asarray(bodies.observed(b, instants, site).position.au) for b in ("sun", "moon")
    )
    far, near = np.linalg.norm(sun, axis=0), np.linalg.norm(moon_, axis=0)
    line, over = sun / far, moon_ / near
    return _Course(
        apart=apart_deg(line, over),
        disc=_radius_deg(_SUN_KM, far),
        cover=_radius_deg(MOON_K * EARTH_KM, near),
        dark=_radius_deg(MOON_K_DARK * EARTH_KM, near),
        penumbra=None,
        place=offset_arcsec(line, _north(instants), over),
    )


def _moon_course(instants: Sequence[dt.datetime]) -> _Course:
    """The Earth's shadow over the Moon, from the Earth's centre: the same for every site."""
    sun, moon_ = (np.asarray(bodies.observed(b, instants).position.au) for b in ("sun", "moon"))
    far, near = np.linalg.norm(sun, axis=0), np.linalg.norm(moon_, axis=0)
    line, shadow = moon_ / near, unit(-sun)
    wide = _AIR * _radius_deg(EARTH_KM, near) + _radius_deg(EARTH_KM, far)
    lit = _radius_deg(_SUN_KM, far)
    return _Course(
        apart=apart_deg(line, shadow),
        disc=_radius_deg(MOON_K * EARTH_KM, near),
        cover=wide - lit,
        dark=wide - lit,
        penumbra=wide + lit,
        place=offset_arcsec(line, _north(instants), shadow),
    )


def _lowest(values: np.ndarray) -> float:
    """The sample, with its fraction, of the bottom of a curve: the parabola of the three there."""
    i = int(np.clip(np.argmin(values), 1, len(values) - 2))
    low, mid, high = values[i - 1 : i + 2]
    return i + float((low - high) / (2 * (low - 2 * mid + high)))


def _magnitude(c: _Course, cover: np.ndarray, at: float) -> float:
    """The share of the disc's diameter inside the cover."""
    share = (cover + c.disc - c.apart) / (2 * c.disc)
    return float(np.interp(at, np.arange(len(share)), share))


def _kind(c: _Course, i: int) -> EclipseKind | None:
    """What it is at its maximum; None: they miss each other."""
    apart, disc = c.apart[i], c.disc[i]
    if apart < abs(c.dark[i] - disc):
        return EclipseKind.TOTAL if c.dark[i] > disc else EclipseKind.ANNULAR
    if apart < c.cover[i] + disc:
        return EclipseKind.PARTIAL
    if c.penumbra is not None and apart < c.penumbra[i] + disc:
        return EclipseKind.PENUMBRAL
    return None


def _contacts(c: _Course, instants: Sequence[dt.datetime], at: float) -> dict[Contact, dt.datetime]:
    """Every contact that happens."""
    step = instants[1] - instants[0]
    out = {Contact.MAXIMUM: instants[0] + step * at}
    pairs = [
        (c.cover + c.disc, Contact.PARTIAL_BEGINS, Contact.PARTIAL_ENDS),
        (np.abs(c.dark - c.disc), Contact.FULL_BEGINS, Contact.FULL_ENDS),
    ]
    if c.penumbra is not None:
        pairs.append((c.penumbra + c.disc, Contact.PENUMBRA_BEGINS, Contact.PENUMBRA_ENDS))
    for reach, begins, ends in pairs:
        for a, b in above(instants, (reach - c.apart).tolist()):
            out |= {begins: a, ends: b}
    return out


def _eclipse(body: bodies.Body, around: dt.datetime, site: tuple[float, float]) -> Eclipse | None:
    """The eclipse of a new or full Moon, if the site sees any of it."""
    half = _AROUND_H * SECONDS_PER_HOUR // _STEP_S
    instants = [around + dt.timedelta(seconds=_STEP_S * i) for i in range(-half, half + 1)]
    c = _sun_course(instants, site) if body == "sun" else _moon_course(instants)
    at = _lowest(c.apart)
    i = round(at)
    kind = _kind(c, i)
    if kind is None:
        return None
    contacts = sorted(_contacts(c, instants, at).items(), key=lambda k: k[1])
    altitudes = bodies.body_altitudes(body, [t for _, t in contacts], *site)
    # between two contacts under the horizon it may rise and set only near the poles
    if max(altitudes) <= 0:
        return None
    by = c.penumbra if kind == EclipseKind.PENUMBRAL and c.penumbra is not None else c.cover
    return Eclipse(
        body=body,
        kind=kind,
        magnitude=_magnitude(c, by, at),
        moments=tuple(Moment(k, t, a) for (k, t), a in zip(contacts, altitudes, strict=True)),
        cover=(float(c.place[0, i]), float(c.place[1, i])),
        cover_arcsec=float(c.cover[i]) * ARCSEC_PER_DEG,
        disc_arcsec=float(c.disc[i]) * ARCSEC_PER_DEG,
        penumbra_arcsec=None if c.penumbra is None else float(c.penumbra[i]) * ARCSEC_PER_DEG,
    )


def eclipses(start: dt.datetime, end: dt.datetime, site: tuple[float, float]) -> list[Eclipse]:
    """Those of the Sun and of the Moon with a contact over the site's horizon, in time order."""
    phases = moon.main_phases(start, end)
    found = (_eclipse("sun" if p.kind == "new" else "moon", p.at, site) for p in phases)
    return [e for e in found if e is not None]
