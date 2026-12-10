"""Bodies pulled by the Sun and DE421's eight planets, Runge-Kutta 4 from their epoch: two-body
alone misses by degrees years away from it (NEOWISE: 205'). Heliocentric, au and days."""

from collections.abc import Iterator

import numpy as np
from numpy.typing import NDArray
from skyfield.constants import AU_KM

from . import bodies, kepler
from .kepler import DAY_S, Vectors

# GM of each planet with its moons, km^3/s^2.
# [C Folkner et al. 2014, DE430 and DE431, IPN Progress Report 42-196, table 8]
_PLANETS_GM = {
    "mercury barycenter": 22031.780000,
    "venus barycenter": 324858.592000,
    "earth barycenter": 403503.235502,
    "mars barycenter": 42828.375214,
    "jupiter barycenter": 126712764.800000,
    "saturn barycenter": 37940585.200000,
    "uranus barycenter": 5794548.600000,
    "neptune barycenter": 6836527.100580,
}
# GM of each planet with its moons, au^3/d^2.
_GM = np.array(list(_PLANETS_GM.values())) / AU_KM**3 * DAY_S**2  # [C Folkner 2014, above]
# Runge-Kutta step of the integration, days.
# [M one day: six comets, three asteroids within 0,5' of JPL Horizons, test_ephemeris_minor]
STEP_DAYS = 1.0


def _planets(nodes_jd: NDArray[np.float64]) -> NDArray[np.float64]:
    """Heliocentric planets, shape (nodes, 8, 3)."""
    times = bodies.tt_times(nodes_jd)
    kernel = bodies.kernel()
    sun = kernel["sun"].at(times).position.au  # pyright: ignore[reportAttributeAccessIssue]
    out = [kernel[p].at(times).position.au - sun for p in _PLANETS_GM]  # pyright: ignore[reportAttributeAccessIssue, reportOperatorIssue]
    return np.transpose(np.array(out), (2, 0, 1))


def _accel(r: Vectors, planets: NDArray[np.float64]) -> Vectors:
    """Sun plus planets, with the indirect term: the Sun itself is pulled too."""
    a = -kepler.MU_SUN * r / np.linalg.norm(r, axis=1)[:, None] ** 3
    towards = planets[None, :, :] - r[:, None, :]  # (N, 8, 3)
    direct = towards / np.linalg.norm(towards, axis=2)[:, :, None] ** 3
    indirect = planets / np.linalg.norm(planets, axis=1)[:, None] ** 3
    return a + np.einsum("p,npk->nk", _GM, direct - indirect[None, :, :])


def at_instants(
    r0: Vectors, v0: Vectors, epoch_jd: float, wanted_jd: NDArray[np.float64]
) -> Iterator[tuple[int, Vectors, Vectors]]:
    """`(index into wanted, r, v)` for every instant, in no fixed order: the node nearest each
    instant, then a two-body hop of at most half a step."""
    before = wanted_jd < epoch_jd
    for sign, side in ((-1.0, np.flatnonzero(before)), (1.0, np.flatnonzero(~before))):
        if side.size:
            yield from _one_side(r0, v0, epoch_jd, wanted_jd, side, sign)


def _one_side(  # noqa: PLR0913
    r0: Vectors,
    v0: Vectors,
    epoch_jd: float,
    wanted_jd: NDArray[np.float64],
    side: NDArray[np.intp],
    sign: float,
) -> Iterator[tuple[int, Vectors, Vectors]]:
    """`at_instants` for the instants on one side of the epoch: Runge-Kutta steps away from it,
    a two-body hop from the nearest node to each instant."""
    h = sign * STEP_DAYS
    node_of = np.rint((wanted_jd[side] - epoch_jd) / h).astype(int)
    last = int(node_of.max())
    grid = epoch_jd + h * np.arange(2 * last + 1) / 2  # nodes and midpoints
    planets = _planets(grid) if last else np.empty((1, 8, 3))
    r, v = r0, v0
    for k in range(last + 1):
        for i in side[node_of == k]:
            yield int(i), *kepler.hop(r, v, float(wanted_jd[i] - (epoch_jd + h * k)))
        if k == last:
            break
        p0, pm, p1 = planets[2 * k], planets[2 * k + 1], planets[2 * k + 2]
        k1v, k1r = _accel(r, p0), v
        k2v, k2r = _accel(r + h / 2 * k1r, pm), v + h / 2 * k1v
        k3v, k3r = _accel(r + h / 2 * k2r, pm), v + h / 2 * k2v
        k4v, k4r = _accel(r + h * k3r, p1), v + h * k3v
        r = r + h / 6 * (k1r + 2 * k2r + 2 * k3r + k4r)
        v = v + h / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
