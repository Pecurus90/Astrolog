"""Sky flats at dawn (notte-col-plugin.md par. 6, `flat_cielo`): from when the Sun rises to the
setup's altitude until sunrise, the scope away from the Sun; the plugin shoots them."""

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from ..ephemeris import bodies
from ..ephemeris.grid import first_crossing
from ..ephemeris.horizon import FULL_TURN

# Sun altitude the dawn flats start at, when the setup writes none.
# [C GOTO, Dyer et al. 2020, arXiv 2003.06317 par. 4.3.4: morning flats once the Sun reaches -10]
SUN_DEG = -10.0
# Pointing altitude, opposite the Sun: the flattest twilight sky.
# [C pyobs, Husser et al. 2022, arXiv 2203.12642 par. 5.3.2, after Chromey & Hasselbacher 1996]
ALTITUDE_DEG = 80.0


class FlatMiss(StrEnum):
    """Why tonight has no sky flats: the Sun never goes below the altitude, never rises above it,
    or reaches it before the night starts; the sky opposite it is behind the site's edges."""

    NEVER_BELOW = "never_below"
    NEVER_ABOVE = "never_above"
    BEFORE_START = "before_start"
    COVERED = "covered"


@dataclass(frozen=True, slots=True)
class SkyFlats:
    """Tonight's sky flats: the setup's Sun altitude, from when to when, where; or why none."""

    sun_deg: float
    start: dt.datetime | None  # the Sun rises to `sun_deg`; None with `miss`
    end: dt.datetime | None  # sunrise, or the window's edge
    azimuth_deg: float  # opposite the Sun at `start`, east of north
    miss: FlatMiss | None


def sun_deg(flat_on: bool | None, panel: bool | None, written: float | None) -> float | None:
    """The Sun altitude of tonight's sky flats; None: no sky flats (flats off, or the profile has
    a panel). An unknown panel is none: the plugin decides from its profile anyway."""
    if not flat_on or panel:
        return None
    return SUN_DEG if written is None else written


def rise(
    instants: Sequence[dt.datetime],
    alts: Sequence[float],
    deg: float,
    night_start: dt.datetime | None,
) -> dt.datetime | FlatMiss:
    """The LAST rise through `deg` (dawn: a dark split far from solar noon rises twice), or why
    there is none."""
    if min(alts) >= deg:
        return FlatMiss.NEVER_BELOW
    if max(alts) < deg:
        return FlatMiss.NEVER_ABOVE
    # Backwards in time a rise is a fall: the first one found is the last rise.
    t = first_crossing(instants[::-1], alts[::-1], deg, "down")
    if t is None:
        return FlatMiss.NEVER_ABOVE  # only below at the end of the window: no dawn tonight
    if night_start is not None and t <= night_start:
        return FlatMiss.BEFORE_START
    return t


def sky_flats(  # noqa: PLR0913
    instants: Sequence[dt.datetime],
    alts: Sequence[float],
    deg: float,
    night_start: dt.datetime | None,
    sunrise: dt.datetime,
    where: tuple[float, float],
) -> SkyFlats:
    """Tonight's sky flats at `where` (lat, lon): pointed opposite the Sun as they start."""
    t = rise(instants, alts, deg, night_start)
    if isinstance(t, FlatMiss):
        return SkyFlats(deg, None, None, 0.0, t)
    (sun_az,) = bodies.body_azimuths("sun", [t], *where)
    away = round((sun_az + FULL_TURN / 2) % FULL_TURN, 1) % FULL_TURN  # 359.96 rounds to 360
    return SkyFlats(deg, t, max(t, sunrise), away, None)
