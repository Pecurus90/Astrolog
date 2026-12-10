"""Many fixed objects in one pass: a rotation ICRS->horizon per instant plus aberration, within 1"
of Skyfield's `observe(Star).apparent()` (light bending left out: milliarcseconds off the Sun)."""

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from skyfield.api import wgs84
from skyfield.constants import C_AUDAY

from . import bodies
from .horizon import FULL_TURN, Point

# [T] instants x objects per block: a few float64 arrays of it stay near 10 MB each.
_BLOCK = 1_000_000


@dataclass(frozen=True, slots=True)
class Sky:
    """Instants by objects, in degrees: geometric altitude, azimuth east of north, hour angle
    from -180 to 180."""

    alt: np.ndarray
    az: np.ndarray
    ha: np.ndarray


def _unit(ra_deg: np.ndarray, dec_deg: np.ndarray) -> np.ndarray:
    """Unit vectors of many sky positions in degrees, stacked as rows x, y, z."""
    ra, dec = np.radians(ra_deg), np.radians(dec_deg)
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])


def fixed_altaz_many(
    ra_deg: np.ndarray,
    dec_deg: np.ndarray,
    instants: Sequence[dt.datetime],
    latitude: float,
    longitude: float,
) -> Sky:
    """Points fixed on the ICRS sky (J2000 catalogue coordinates, no proper motion)."""
    beta, rot = _motion(instants, latitude, longitude)
    shape = (len(instants), len(ra_deg))
    alt, az, ha = np.empty(shape), np.empty(shape), np.empty(shape)
    block = max(1, _BLOCK // max(1, len(instants)))
    for lo in range(0, len(ra_deg), block):
        unit = _unit(np.asarray(ra_deg[lo : lo + block]), np.asarray(dec_deg[lo : lo + block]))
        hi = lo + unit.shape[1]
        seen = unit[:, None, :] + beta[:, :, None]  # xyz, instant, object
        sky = _horizontal(
            np.einsum("ijt,jtn->itn", rot, seen / np.linalg.norm(seen, axis=0)), latitude
        )
        alt[:, lo:hi], az[:, lo:hi], ha[:, lo:hi] = sky.alt, sky.az, sky.ha
    return Sky(alt, az, ha)


def fixed_altaz_paired(
    ra_deg: np.ndarray,
    dec_deg: np.ndarray,
    instants: Sequence[dt.datetime],
    latitude: float,
    longitude: float,
) -> Sky:
    """Point k at instant k, one site: the frames of a site, each at its own time; 1-D arrays."""
    beta, rot = _motion(instants, latitude, longitude)
    seen = _unit(np.asarray(ra_deg), np.asarray(dec_deg)) + beta  # xyz, frame
    return _horizontal(np.einsum("ijt,jt->it", rot, seen / np.linalg.norm(seen, axis=0)), latitude)


def _motion(
    instants: Sequence[dt.datetime], latitude: float, longitude: float
) -> tuple[np.ndarray, np.ndarray]:
    """Per instant: observer's velocity over c (aberration) and the ICRS to north-east-up turn.
    Outside DE421 (a wrong clock) no aberration, under 21": the Earth still turns (ADR 0046)."""
    times = bodies.as_times(instants)
    place = wgs84.latlon(latitude, longitude)
    beta = np.zeros((3, len(instants)))
    inside = [k for k, t in enumerate(instants) if bodies.covers(t)]
    if inside:
        moving = (bodies.kernel()["earth"] + place).at(times[inside])  # pyright: ignore[reportAttributeAccessIssue]
        beta[:, inside] = np.asarray(moving.velocity.au_per_d, dtype=float) / C_AUDAY  # pyright: ignore[reportOptionalMemberAccess]
    return beta, np.asarray(place.rotation_at(times), dtype=float)


def _horizontal(neu: np.ndarray, latitude: float) -> Sky:
    """North, east, up components as altitude, azimuth and hour angle in degrees."""
    north, east, up = neu
    lat = np.radians(latitude)
    # hour angle westward from the upper meridian, the pole at (cos lat, 0, sin lat)
    angle = np.degrees(np.arctan2(-east, np.cos(lat) * up - np.sin(lat) * north))
    return Sky(
        np.degrees(np.arcsin(np.clip(up, -1, 1))),
        np.degrees(np.arctan2(east, north)) % FULL_TURN,
        (angle + 180) % FULL_TURN - 180,
    )


def fixed_altaz(
    ra_deg: float,
    dec_deg: float,
    instants: Sequence[dt.datetime],
    latitude: float,
    longitude: float,
) -> tuple[list[float], list[float], list[float]]:
    """One object: the catalogue and a single target count with the same code."""
    sky = fixed_altaz_many(np.array([ra_deg]), np.array([dec_deg]), instants, latitude, longitude)
    return sky.alt[:, 0].tolist(), sky.az[:, 0].tolist(), sky.ha[:, 0].tolist()


def horizon_many(points: Sequence[Point], azimuths: np.ndarray) -> np.ndarray:
    """`horizon.altitude_at` on an array: the same broken line, modulo a turn."""
    az, alt = zip(*points, strict=True)
    turned = np.where((azimuths >= 0) & (azimuths <= FULL_TURN), azimuths, azimuths % FULL_TURN)
    return np.interp(turned, np.asarray(az), np.asarray(alt))


def _seconds(instants: Sequence[dt.datetime]) -> np.ndarray:
    """Seconds of each instant since the first."""
    first = instants[0]
    return np.array([(t - first).total_seconds() for t in instants])


def visible_s_many(
    instants: Sequence[dt.datetime],
    margins: np.ndarray,
    sky: Sequence[tuple[dt.datetime, dt.datetime]],
) -> np.ndarray:
    """Seconds with a positive margin inside the allowed sky, per object: the margin straight
    between samples, as `target._above` interpolates its edges."""
    t = _seconds(instants)
    first = instants[0]
    total = np.zeros(margins.shape[1])
    for lo_at, hi_at in sky:
        lo, hi = (lo_at - first).total_seconds(), (hi_at - first).total_seconds()
        for i in range(len(t) - 1):
            a, b = max(t[i], lo), min(t[i + 1], hi)
            if a >= b:
                continue
            step = t[i + 1] - t[i]
            m0, m1 = margins[i], margins[i + 1]
            start_m = m0 + (m1 - m0) * (a - t[i]) / step
            end_m = m0 + (m1 - m0) * (b - t[i]) / step
            total += _positive(start_m, end_m, b - a)
    return np.round(total)


def _positive(start_m: np.ndarray, end_m: np.ndarray, width: float) -> np.ndarray:
    """How much of a straight stretch from `start_m` to `end_m`, `width` long, is above zero."""
    up_a, up_b = start_m > 0, end_m > 0
    with np.errstate(divide="ignore", invalid="ignore"):
        zero = width * start_m / (start_m - end_m)
    return np.where(up_a & up_b, width, np.where(up_a, zero, np.where(up_b, width - zero, 0.0)))


# An hour angle jumping by more than this between two samples is the wrap at 180, not a transit.
_WRAP_DEG = 90.0  # [T]


def transits(instants: Sequence[dt.datetime], ha: np.ndarray) -> list[dt.datetime | None]:
    """Per object, the local hour angle passing zero from east to west, interpolated; None if
    it does not inside the instants."""
    rising = (ha[:-1] < 0) & (ha[1:] >= 0) & (ha[1:] - ha[:-1] < _WRAP_DEG)
    out: list[dt.datetime | None] = []
    for k in range(ha.shape[1]):
        hit = np.flatnonzero(rising[:, k])
        if not len(hit):
            out.append(None)
            continue
        i = int(hit[0])
        h0, h1 = float(ha[i, k]), float(ha[i + 1, k])
        out.append(instants[i] + (instants[i + 1] - instants[i]) * (-h0 / (h1 - h0)))
    return out


Top = tuple[dt.datetime, float]


def highest_many(
    instants: Sequence[dt.datetime],
    alt: np.ndarray,
    sky: Sequence[tuple[dt.datetime, dt.datetime]],
) -> list[Top | None]:
    """Per object, the highest inside the allowed sky: the edges of each stretch, the samples
    inside, and a parabola through the top one, which on a 3-minute grid sits up to a sample off."""
    t = _seconds(instants)
    first = instants[0]
    best_alt = np.full(alt.shape[1], -np.inf)
    best_s = np.zeros(alt.shape[1])
    for lo_at, hi_at in sky:
        lo, hi = (lo_at - first).total_seconds(), (hi_at - first).total_seconds()
        edges = [(lo, _at(t, alt, lo)), (hi, _at(t, alt, hi))]
        for at, value in [*edges, *_inner_top(t, alt, lo, hi)]:
            better = value > best_alt
            best_alt = np.where(better, value, best_alt)
            best_s = np.where(better, at, best_s)
    return [
        None if not np.isfinite(a) else (first + dt.timedelta(seconds=float(s)), float(a))
        for a, s in zip(best_alt, best_s, strict=True)
    ]


def _at(t: np.ndarray, alt: np.ndarray, at: float) -> np.ndarray:
    """The altitude straight between the two samples around `at`."""
    i = min(max(int(np.searchsorted(t, at, side="right")) - 1, 0), len(t) - 2)
    return alt[i] + (alt[i + 1] - alt[i]) * (at - t[i]) / (t[i + 1] - t[i])


def _inner_top(
    t: np.ndarray, alt: np.ndarray, lo: float, hi: float
) -> list[tuple[np.ndarray, np.ndarray]]:
    """The top sample strictly inside (lo, hi), moved onto its parabola when it is a peak."""
    inside = (t > lo) & (t < hi)
    if not inside.any():
        return []
    masked = np.where(inside[:, None], alt, -np.inf)
    k = np.argmax(masked, axis=0)
    cols = np.arange(alt.shape[1])
    y1 = alt[k, cols]
    at, value = t[k], y1.copy()
    inner = (k > 0) & (k < len(t) - 1)
    around = np.clip(k, 1, len(t) - 2)
    y0, y2 = alt[around - 1, cols], alt[around + 1, cols]
    bend = y0 - 2 * y1 + y2
    peak = inner & (y1 >= y0) & (y1 >= y2) & (bend < 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        offset = np.where(peak, 0.5 * (y0 - y2) / bend, 0.0)
    moved = t[k] + (t[np.clip(k + 1, 0, len(t) - 1)] - t[k]) * offset
    keep = peak & (moved >= lo) & (moved <= hi)
    at = np.where(keep, moved, at)
    value = np.where(keep, y1 - 0.25 * (y0 - y2) * offset, value)
    return [(at, np.where(np.isfinite(masked[k, cols]), value, -np.inf))]
