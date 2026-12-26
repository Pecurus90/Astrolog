"""Comets and asteroids inside each frame's cone at its instant (ADR 0026): MPC elements, the
planets' pull, light time, astrometric ICRS from the site like `in_field`."""

import datetime as dt
import math
from collections.abc import Sequence
from dataclasses import dataclass, replace

import numpy as np
from numpy.typing import NDArray
from skyfield.api import wgs84
from skyfield.constants import C_AUDAY
from skyfield.data.spice import inertial_frames

from ..units import JULIAN_YEAR_D
from . import bodies, kepler, nbody
from .frames import directions
from .kepler import Vectors
from .mpc import Kind, Orbit

# Water ice stops driving a comet beyond this distance: past it no jets push it off its orbit.
# [C Marsden, Sekanina & Yeomans 1973, AJ 78, 211: g(r), r0 = 2.808 au]
ACTIVE_AU = 2.808
# [M NEOWISE, q 0.293 au: the closest perihelion crossed in test_ephemeris_minor, 0,01']
MEASURED_Q_AU = 0.29  # closest perihelion the one-day N-body step was checked on, au
# Steps of a day are too long also this near a perihelion below `MEASURED_Q_AU`.
CLOSE_D = 3.0  # [M 0.0005 au of error three days from it, 15 au a few hours from it]
# How far from its epoch a body is followed day by day for a drawing.
FOLLOWED_D = 30 * JULIAN_YEAR_D  # [T] a second of work: only elements long abandoned are farther
# Coefficients (A, B) of the two phase terms in the asteroid H, G magnitude.
# [C Bowell et al. 1989, Asteroids II, p. 549: the H, G phase function]
_HG = ((3.33, 0.63), (1.87, 1.22))
# MPC elements are ecliptic J2000; skyfield's matrix turns ICRS into that ecliptic.
ECLIPTIC = np.asarray(inertial_frames["ECLIPJ2000"])


@dataclass(frozen=True, slots=True)
class Cone:
    """A circle on the sky searched for comets and asteroids: centre and radius in degrees."""

    ra_deg: float
    dec_deg: float
    radius_deg: float


@dataclass(frozen=True, slots=True)
class MinorSeen:
    """A comet or asteroid inside a searched circle: designation, position and estimated
    magnitude."""

    designation: str
    ra_deg: float
    dec_deg: float
    magnitude: float | None  # V from H, G; a comet's total from H, K; None without H
    kind: Kind = Kind.ASTEROID


def perihelion_states(orbits: Sequence[Orbit]) -> tuple[Vectors, Vectors]:
    """Position and velocity at perihelion, ICRS axes."""
    w, node, i = (
        np.radians([getattr(o, k) for o in orbits])
        for k in ("perihelion_arg_deg", "node_deg", "incl_deg")
    )
    q = np.array([o.q_au for o in orbits])
    e = np.array([o.e for o in orbits])
    p = np.stack([np.cos(w) * np.cos(node) - np.sin(w) * np.sin(node) * np.cos(i),
                  np.cos(w) * np.sin(node) + np.sin(w) * np.cos(node) * np.cos(i),
                  np.sin(w) * np.sin(i)], axis=1)  # fmt: skip
    qv = np.stack([-np.sin(w) * np.cos(node) - np.cos(w) * np.sin(node) * np.cos(i),
                   -np.sin(w) * np.sin(node) + np.cos(w) * np.cos(node) * np.cos(i),
                   np.cos(w) * np.sin(i)], axis=1)  # fmt: skip
    speed = np.sqrt(kepler.MU_SUN * (1 + e) / q)
    return (q[:, None] * p) @ ECLIPTIC, (speed[:, None] * qv) @ ECLIPTIC


def _passes(orbit: Orbit, lo: float, hi: float) -> bool:
    """Whether a perihelion, the elements' one or another turn's, falls between two instants."""
    if orbit.e >= 1:
        return lo < orbit.perihelion_jd < hi
    period = kepler.period_d(orbit.q_au / (1 - orbit.e))
    return math.ceil((lo - orbit.perihelion_jd) / period) * period + orbit.perihelion_jd < hi


def heliocentric(orbit: Orbit, t_jd: float) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Place and speed of one body at a TT Julian day, ICRS axes: pulled by the planets, or
    two-body where the one-day step or DE421 cannot follow it, enough for a drawing."""
    first, last = (float(jd) for jd in bodies.as_times(list(bodies.covered())).tt)
    lo, hi = sorted((t_jd, orbit.epoch_jd))
    tight = orbit.q_au < MEASURED_Q_AU and _passes(orbit, lo - CLOSE_D, hi + CLOSE_D)
    near = first <= lo and hi <= last and hi - lo <= FOLLOWED_D
    pulled = orbit.perturbed and near and not tight
    alone = replace(orbit, perturbed=pulled)
    ((_, r, v),) = _states([alone], [0], np.array([t_jd]))
    return r[0], v[0]


def valid(orbit: Orbit, t_jd: NDArray[np.float64]) -> NDArray[np.bool_]:
    """A comet only in its elements' apparition, at any distance: another perihelion between
    them and the frame pushed it (46P 2018, 2025 elements: 216'). Asteroids always."""
    if orbit.kind == Kind.ASTEROID:
        return np.ones_like(t_jd, dtype=bool)
    # a one-day step cannot follow a perihelion closer than the measured ones: not crossed
    tight = orbit.perturbed and orbit.q_au < MEASURED_Q_AU
    lo, hi = np.minimum(t_jd, orbit.epoch_jd), np.maximum(t_jd, orbit.epoch_jd)
    crosses = tight & (lo < orbit.perihelion_jd) & (orbit.perihelion_jd < hi)
    return ~crosses & _apparition(orbit, t_jd)


def _apparition(orbit: Orbit, t_jd: NDArray[np.float64]) -> NDArray[np.bool_]:
    """Per instant, whether a comet's elements still hold: own apparition, no perihelion crossed,
    or one crossed with the instant inside its active span. Far or unbound: always."""
    if orbit.e >= 1 or orbit.q_au >= ACTIVE_AU:
        return np.ones_like(t_jd, dtype=bool)
    a = orbit.q_au / (1 - orbit.e)
    period = kepler.period_d(a)
    cos_e = (1 - ACTIVE_AU / a) / orbit.e
    anomaly = np.arccos(np.clip(cos_e, -1, 1))
    active = (anomaly - orbit.e * np.sin(anomaly)) * period / (2 * np.pi)
    lo, hi = np.minimum(t_jd, orbit.epoch_jd), np.maximum(t_jd, orbit.epoch_jd)
    first = np.ceil((lo - orbit.perihelion_jd) / period)
    last = np.floor((hi - orbit.perihelion_jd) / period)
    between = last - first + 1
    passage = orbit.perihelion_jd + first * period
    # own apparition: nearest perihelion is the elements' one, no other crossed (12P 2023 0,44')
    own = (np.rint((t_jd - orbit.perihelion_jd) / period) == 0) & (
        between - ((first <= 0) & (last >= 0)) <= 0
    )
    # one passage between, with the frame inside it: only part of its push, measured (67P 0,37')
    return own | (between <= 0) | ((between == 1) & (np.abs(t_jd - passage) <= active))


def magnitude_hg(h: float, g: float, r: NDArray[np.float64], distance: NDArray[np.float64],
                 sun_obs: NDArray[np.float64]) -> NDArray[np.float64]:  # fmt: skip
    """Asteroid apparent magnitude from H and G, Sun and observer distances in au, with phase."""
    cos_phase = np.clip((r**2 + distance**2 - sun_obs**2) / (2 * r * distance), -1, 1)
    tan_half = np.tan(np.arccos(cos_phase) / 2)
    (a1, b1), (a2, b2) = _HG
    shade1, shade2 = np.exp(-a1 * tan_half**b1), np.exp(-a2 * tan_half**b2)
    return h + 5 * np.log10(r * distance) - 2.5 * np.log10((1 - g) * shade1 + g * shade2)


def comet_magnitude(h: float, k: float, r: float, distance: float) -> float:
    """Total magnitude as the MPC's H and K mean it: m = H + 5 log Delta + 2.5 K log r (B. Gray,
    Project Pluto; the BAA's K1 is 2.5 K). A forecast: comets miss it by magnitudes."""
    return float(h + 5 * np.log10(distance) + 2.5 * k * np.log10(r))


def minor_seen(
    orbits: Sequence[Orbit],
    instants: Sequence[dt.datetime],
    sites: Sequence[tuple[float, float] | None],
    cones: Sequence[Cone],
) -> list[list[MinorSeen]]:
    """One list per frame: the bodies inside its cone. A frame outside DE421 gets none."""
    found: list[list[MinorSeen]] = [[] for _ in instants]
    inside = [i for i, t in enumerate(instants) if bodies.covers(t)]
    if not orbits or not inside:
        return found
    t_jd = np.array(bodies.as_times([instants[i] for i in inside]).tt)
    observer = _observers([instants[i] for i in inside], [sites[i] for i in inside])
    sky = _Sky(orbits, t_jd, observer, [cones[i] for i in inside])
    for group in _groups(orbits, t_jd):
        for k, r, v in _states(orbits, group, t_jd):
            for seen in sky.look(group, k, r, v):
                found[inside[k]].append(seen)
    return found


def _observers(
    instants: Sequence[dt.datetime], sites: Sequence[tuple[float, float] | None]
) -> NDArray[np.float64]:
    """Heliocentric observer, (instants, 3): the Earth's centre, or the site on it."""
    out = np.empty((len(instants), 3))
    kernel = bodies.kernel()
    for site in dict.fromkeys(sites):
        at = [i for i, s in enumerate(sites) if s == site]
        times = bodies.as_times([instants[i] for i in at])
        earth = kernel["earth"]
        where = earth if site is None else earth + wgs84.latlon(site[0], site[1])
        here = where.at(times).position.au - kernel["sun"].at(times).position.au  # pyright: ignore[reportAttributeAccessIssue, reportOperatorIssue]
        out[at] = np.asarray(here).T
    return out


def _groups(orbits: Sequence[Orbit], t_jd: NDArray[np.float64]) -> list[list[int]]:
    """Bodies sharing an epoch integrate together; a body valid at no frame is dropped."""
    by_epoch: dict[float | None, list[int]] = {}
    first, last = (float(jd) for jd in bodies.as_times(list(bodies.covered())).tt)
    for n, orbit in enumerate(orbits):
        # an epoch outside DE421 cannot be integrated from: the MPC has comets of 1558
        outside = orbit.perturbed and not first <= orbit.epoch_jd <= last
        if not outside and valid(orbit, t_jd).any():
            # the unperturbed fits go two-body from their own perihelion: one group for all
            by_epoch.setdefault(orbit.epoch_jd if orbit.perturbed else None, []).append(n)
    return list(by_epoch.values())


def _states(orbits: Sequence[Orbit], group: list[int], t_jd: NDArray[np.float64]):  # noqa: ANN202
    """`(frame, r, v)` for the group at every frame instant: integrated from the epoch, or two-body
    for the MPC's unperturbed fits, which is how the MPC made them."""
    members = [orbits[n] for n in group]
    rp, vp = perihelion_states(members)
    tp = np.array([o.perihelion_jd for o in members])
    epoch = members[0].epoch_jd
    if not members[0].perturbed:
        # one exact solve per day, then the same half-day hop as the integrated ones
        days = np.rint(t_jd)
        for day in np.unique(days):
            r, v = kepler.propagate(rp, vp, day - tp)
            for k in np.flatnonzero(days == day):
                yield int(k), *kepler.hop(r, v, float(t_jd[k] - day))
        return
    r0, v0 = kepler.propagate(rp, vp, epoch - tp)
    yield from nbody.at_instants(r0, v0, epoch, t_jd)


class _Sky:
    """What one frame sees of a group's bodies at its instant."""

    def __init__(
        self,
        orbits: Sequence[Orbit],
        t_jd: NDArray[np.float64],
        observer: NDArray[np.float64],
        cones: Sequence[Cone],
    ) -> None:
        """Keeps orbits, times and observer positions; turns each circle into a centre vector and
        cosine."""
        self.orbits, self.t_jd, self.observer = orbits, t_jd, observer
        self.centre = directions([(c.ra_deg, c.dec_deg) for c in cones]).T
        self.cos_radius = np.cos(np.radians([c.radius_deg for c in cones]))

    def look(self, group: list[int], k: int, r: Vectors, v: Vectors) -> list[MinorSeen]:
        """The bodies of a group inside circle k, positions corrected for light time, orbits valid
        then."""
        # light time: the body where it was when the light left; the hop is minutes long
        seen = r - self.observer[k]
        for _ in range(2):
            seen = r - v * (np.linalg.norm(seen, axis=1) / C_AUDAY)[:, None] - self.observer[k]
        distance = np.linalg.norm(seen, axis=1)
        unit = seen / distance[:, None]
        hit = np.flatnonzero(unit @ self.centre[k] >= self.cos_radius[k])
        out = []
        for j in hit:
            orbit = self.orbits[group[j]]
            if not valid(orbit, self.t_jd[k : k + 1])[0]:
                continue
            out.append(
                MinorSeen(
                    orbit.designation,
                    *_radec(unit[j]),
                    self._magnitude(orbit, k, r[j], distance[j]),
                    orbit.kind,
                )
            )
        return out

    def _magnitude(self, orbit: Orbit, k: int, r: Vectors, distance: float) -> float | None:
        """Apparent magnitude of one body: comet total from H, K, asteroid from H, G; None without
        H."""
        if orbit.h is None or orbit.slope is None:
            return None
        if orbit.kind == Kind.COMET:
            return comet_magnitude(orbit.h, orbit.slope, float(np.linalg.norm(r)), distance)
        sides = [np.linalg.norm(r), distance, np.linalg.norm(self.observer[k])]
        r_sun, d_obs, sun_obs = (np.array([x]) for x in sides)
        return float(magnitude_hg(orbit.h, orbit.slope, r_sun, d_obs, sun_obs)[0])


def _radec(unit: NDArray[np.float64]) -> tuple[float, float]:
    """RA in [0, 360): a tiny negative angle modulo 360 rounds to 360.0."""
    ra = float(np.degrees(np.arctan2(unit[1], unit[0])) % 360)
    return (0.0 if ra >= 360 else ra), float(np.degrees(np.arcsin(np.clip(unit[2], -1, 1))))
