"""Two-body motion around the Sun, vectorised over many bodies: one formula for ellipse,
parabola and hyperbola (universal variable, Battin 1999, ch. 4.5). Days and au."""

import math

import numpy as np
from numpy.typing import NDArray
from skyfield.constants import AU_KM, GM_SUN_DE440_km3_s2

type Vectors = NDArray[np.float64]  # (N, 3)

DAY_S = 86400.0  # Seconds in a day. [C IAU: the day of 86400 SI seconds]
# [C JPL DE440: GM of the Sun, via skyfield.constants]
MU_SUN = GM_SUN_DE440_km3_s2 / AU_KM**3 * DAY_S**2  # au^3 / d^2
_SQRT_MU = float(np.sqrt(MU_SUN))  # square root of the Sun's GM, au^1.5 / d
# Laguerre-Conway converges from a crude start on every conic (Conway 1986); order 5 is his. [C]
_LAGUERRE_N = 5
_ITERATIONS = 60  # [T] cap; a solved body stops moving long before
_TOLERANCE = 1e-13  # [T] relative step on the universal variable
_SERIES_BELOW = 0.1  # [T] |z| where the closed forms lose digits to cancellation


def period_d(a_au: float) -> float:
    """The days of a turn around the Sun, from half the longest axis. [C Kepler's third law]"""
    return 2 * math.pi * math.sqrt(a_au**3 / MU_SUN)


def stumpff(z: NDArray[np.float64]) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """C(z) and S(z): trigonometric for an ellipse, hyperbolic for a hyperbola, series near 0."""
    c = np.empty_like(z)
    s = np.empty_like(z)
    near = np.abs(z) < _SERIES_BELOW
    pos = (z > 0) & ~near
    neg = (z < 0) & ~near
    zn = z[near]
    # Taylor series, terms to z^5: under 1e-16 at |z| < 0.1
    c[near] = 1 / 2 - zn / 24 + zn**2 / 720 - zn**3 / 40320 + zn**4 / 3628800 - zn**5 / 479001600
    s[near] = (
        1 / 6 - zn / 120 + zn**2 / 5040 - zn**3 / 362880 + zn**4 / 39916800 - zn**5 / 6227020800
    )
    rp = np.sqrt(z[pos])
    c[pos] = (1 - np.cos(rp)) / z[pos]
    s[pos] = (rp - np.sin(rp)) / rp**3
    rn = np.sqrt(-z[neg])
    c[neg] = (np.cosh(rn) - 1) / -z[neg]
    s[neg] = (np.sinh(rn) - rn) / rn**3
    return c, s


def propagate(r0: Vectors, v0: Vectors, dt_days: NDArray[np.float64]) -> tuple[Vectors, Vectors]:
    """Heliocentric state after `dt_days` (one per body, negative backwards)."""
    r0n = np.linalg.norm(r0, axis=1)
    sigma0 = np.einsum("ij,ij->i", r0, v0) / _SQRT_MU
    alpha = 2 / r0n - np.einsum("ij,ij->i", v0, v0) / MU_SUN  # 1 / a
    target = _SQRT_MU * dt_days
    univ = _start(target, alpha, r0n)
    for _ in range(_ITERATIONS):
        z = alpha * univ**2
        c, s = stumpff(z)
        r = univ**2 * c + sigma0 * univ * (1 - z * s) + r0n * (1 - z * c)
        f = sigma0 * univ**2 * c + (1 - alpha * r0n) * univ**3 * s + r0n * univ - target
        f2 = sigma0 * (1 - z * c) + (1 - alpha * r0n) * univ * (1 - z * s)
        n = _LAGUERRE_N
        root = np.sqrt(np.abs((n - 1) ** 2 * r**2 - n * (n - 1) * f * f2))
        step = n * f / (r + np.copysign(root, r))
        univ = univ - step
        if np.all(np.abs(step) <= _TOLERANCE * np.maximum(np.abs(univ), 1.0)):
            break
    z = alpha * univ**2
    c, s = stumpff(z)
    r = univ**2 * c + sigma0 * univ * (1 - z * s) + r0n * (1 - z * c)
    f = 1 - univ**2 * c / r0n
    g = dt_days - univ**3 * s / _SQRT_MU
    fdot = _SQRT_MU * univ * (z * s - 1) / (r * r0n)
    gdot = 1 - univ**2 * c / r
    return f[:, None] * r0 + g[:, None] * v0, fdot[:, None] * r0 + gdot[:, None] * v0


def hop(r: Vectors, v: Vectors, dt_days: float) -> tuple[Vectors, Vectors]:
    """At most half a day: second order in the Sun's pull. The jerk term, the first left out,
    stays under 2" for a comet at 0.3 au (12k exact solves of `propagate` cost 200 s)."""
    pull = -MU_SUN * r / np.linalg.norm(r, axis=1)[:, None] ** 3
    return r + v * dt_days + pull * dt_days**2 / 2, v + pull * dt_days


def _start(
    target: NDArray[np.float64], alpha: NDArray[np.float64], r0n: NDArray[np.float64]
) -> NDArray[np.float64]:
    """Vallado's first guess for an ellipse; elsewhere the circular-speed one: Laguerre does
    the rest."""
    guess = target / r0n
    ellipse = alpha > 0
    guess[ellipse] = target[ellipse] * alpha[ellipse]
    return guess
