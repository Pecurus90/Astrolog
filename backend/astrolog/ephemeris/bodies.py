"""Where a solar-system body stands, from the Earth's centre or from a site: shared by the Moon,
the Sun and the planets, so the most delicate computation exists once (ADR 0046)."""

import atexit
import datetime as dt
import functools
from collections.abc import Mapping, Sequence
from importlib.resources import files
from typing import Literal, get_args

import numpy as np
from skyfield.api import EarthSatellite, load, load_file, wgs84
from skyfield.jpllib import SpiceKernel
from skyfield.nutationlib import iau2000b_radians
from skyfield.positionlib import Apparent, Astrometric
from skyfield.timelib import Time, Timescale

from ..units import SECONDS_PER_HOUR
from . import GRID_STEP_MIN
from .grid import night_grid, require_zone

Body = Literal[
    "sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune"
]  # fmt: skip
ALL: tuple[Body, ...] = get_args(Body)  # every body, in the order above

# A day in seconds.
_DAY_S = 24 * SECONDS_PER_HOUR  # [C ISO 8601: a day is 24 hours]
# How fast the sky turns over a site, degrees an hour. [C IERS Conventions 2010, eq. 5.15]
_SKY_DEG_H = 360 * 1.00273781191135448 / 24
# DE421 has the giants only as barycentres; their moons move them by milliarcseconds.
_TARGET = {"sun": "sun", "moon": "moon", "mercury": "mercury", "venus": "venus", "mars": "mars",
           "jupiter": "jupiter barycenter", "saturn": "saturn barycenter",
           "uranus": "uranus barycenter", "neptune": "neptune barycenter"}  # fmt: skip


@functools.cache
def kernel() -> SpiceKernel:
    """DE421 from the skyfield-data wheel: no download, no folder. Path built by hand, since
    `get_skyfield_data_path` warns about a file of the wheel the app never reads."""
    opened = load_file(str(files("skyfield_data") / "data" / "de421.bsp"))
    atexit.register(opened.close)  # else an unclosed-file warning at every exit
    return opened


@functools.cache
def covered() -> tuple[dt.datetime, dt.datetime]:
    """The span every DE421 segment holds, a day in from each edge for the light time. Outside
    it the kernel raises: a caller asks only inside."""
    segments = [s.spk_segment for s in kernel().segments]  # pyright: ignore[reportAttributeAccessIssue]
    first = max(s.start_jd for s in segments) + 1
    last = min(s.end_jd for s in segments) - 1
    return tuple(timescale().tt_jd(jd).utc_datetime() for jd in (first, last))  # pyright: ignore[reportReturnType]


def covers(instant: dt.datetime) -> bool:
    """A frame's date comes from its header, and a wrong clock says 1970 or 2099."""
    start, end = covered()
    return start <= instant <= end


@functools.cache
def timescale() -> Timescale:
    """Skyfield's time scale, built once from its bundled tables."""
    # Bundled Earth-rotation table and delta T; past its end, the long-term parabola.
    return load.timescale(builtin=True)


def as_times(instants: Sequence[dt.datetime]) -> Time:
    """One `Time` for the whole list. An instant without a zone is refused, never read as UTC.
    Nutation IAU 2000B: half the cost of 2000A, within 1 mas (IERS Conventions 2010, 5.5.1)."""
    for instant in instants:
        require_zone(instant)
    times = timescale().from_datetimes(list(instants))
    # Skyfield docs, "Accuracy and efficiency": the pattern to skip the full 2000A series.
    times._nutation_angles_radians = iau2000b_radians(times)  # pyright: ignore[reportAttributeAccessIssue]
    return times


def tt_times(jd: Sequence[float] | np.ndarray) -> Time:
    """Julian days in TT, the scale of orbital elements: no zone to check."""
    return timescale().tt_jd(np.asarray(jd, dtype=float))


def satellite(omm: Mapping[str, str]) -> EarthSatellite:
    """An artificial one on SGP4, from the fields of an Orbit Mean-elements Message (CCSDS 502.0);
    `KeyError` or `ValueError` when they do not read."""
    return EarthSatellite.from_omm(timescale(), dict(omm))


def barycentre_au(instants: Sequence[dt.datetime]) -> np.ndarray:
    """From the Earth's centre to the solar system's barycentre, au: x, y, z by instant."""
    return -np.asarray(kernel()["earth"].at(as_times(instants)).position.au)


def heliocentric(body: str, t_jd: float) -> tuple[np.ndarray, np.ndarray]:
    """Place (au) and speed (au a day) of the Earth or of a planet from the Sun, ICRS axes."""
    at = tt_times([t_jd])
    here, sun = kernel()[_TARGET.get(body, body)].at(at), kernel()["sun"].at(at)  # pyright: ignore[reportAttributeAccessIssue]
    place = np.asarray(here.position.au) - np.asarray(sun.position.au)
    speed = np.asarray(here.velocity.au_per_d) - np.asarray(sun.velocity.au_per_d)
    return place[:, 0], speed[:, 0]


def tdb_ahead_s(instant: dt.datetime) -> float:
    """Seconds barycentric dynamical time is ahead of UTC: TDB - TT, then TT - UT1 and UT1 - UTC."""
    t = as_times([instant])
    tdb_tt = np.asarray(t.tdb_fraction)[0] - np.asarray(t.tt_fraction)[0]
    return float(tdb_tt * _DAY_S + np.asarray(t.delta_t)[0] + np.asarray(t.dut1)[0])


def astrometric(
    body: Body, instants: Sequence[dt.datetime], site: tuple[float, float] | None = None
) -> Astrometric:
    """Light time in, aberration not: from the site (lat, lon East +) when given, else
    geocentric."""
    earth = kernel()["earth"]
    observer = earth if site is None else earth + wgs84.latlon(site[0], site[1])
    return observer.at(as_times(instants)).observe(kernel()[_TARGET[body]])  # pyright: ignore[reportAttributeAccessIssue]


def observed(
    body: Body, instants: Sequence[dt.datetime], site: tuple[float, float] | None = None
) -> Apparent:
    """Apparent: aberration and light bending in too. The call every altitude and phase goes
    through."""
    return astrometric(body, instants, site).apparent()


def altaz(
    body: Body, instants: Sequence[dt.datetime], latitude: float, longitude: float
) -> tuple[list[float], list[float]]:
    """Topocentric (the Moon's parallax is nearly a degree), geometric: no refraction."""
    alt, az, _ = observed(body, instants, (latitude, longitude)).altaz()
    return [float(a) for a in alt.degrees], [float(a) for a in az.degrees]  # pyright: ignore[reportOptionalIterable, reportGeneralTypeIssues]


def culminations(
    planet: Body, instants: Sequence[dt.datetime], latitude: float, longitude: float
) -> list[dt.datetime]:
    """The passage on the site's meridian nearest to each instant, to a couple of minutes, as a
    planet moves among the stars. Not for the Moon, which runs."""
    if not instants:
        return []
    angle, _, _ = observed(planet, instants, (latitude, longitude)).hadec()
    return [t - dt.timedelta(hours=p / _SKY_DEG_H)
            for t, p in zip(instants, np.asarray(angle.degrees).tolist(), strict=True)]  # fmt: skip


def body_altitudes(
    body: Body, instants: Sequence[dt.datetime], latitude: float, longitude: float
) -> list[float]:
    """Refraction lives in `RISESET_DEG`, a threshold, not in the altitude."""
    return altaz(body, instants, latitude, longitude)[0]


def body_azimuths(
    body: Body, instants: Sequence[dt.datetime], latitude: float, longitude: float
) -> list[float]:
    """Degrees east of north."""
    return altaz(body, instants, latitude, longitude)[1]


def sampled_night(
    body: Body, start: dt.datetime, latitude: float, longitude: float, hours: float
) -> tuple[list[dt.datetime], list[float]]:
    """The grid of a night and the body's altitude on it, in UTC: the one costly step."""
    instants = night_grid(start, hours=hours, step_min=GRID_STEP_MIN)
    return instants, body_altitudes(body, instants, latitude, longitude)
