"""The trial of a setup's times (notte-col-plugin.md par. 8): a few pointings chosen here, the last
one just before its meridian, so that N.I.N.A.'s own flip comes minutes later. Never saved."""

import datetime as dt
import math
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from itertools import pairwise

import numpy as np

from ..clock import iso_z
from ..db import config
from ..ephemeris import CIVIL_DEG, NAUTICAL_DEG, many, moon, sun
from ..ephemeris.grid import night_grid
from ..ephemeris.horizon import FULL_TURN
from ..site_of import Site
from ..units import angular_separations_deg
from ..vocab.filters import MoonBand
from . import night_frame, night_sky
from .night_setup import FLIP_FIELDS, NightSetup
from .night_sky import Where

# Dithers asked: enough for a mean, a few minutes in all.
DITHERS = 5  # [T] the plugin takes 1 to 10
# From the ask to the start: the user still has to start the sequence.
_LEAD = dt.timedelta(minutes=5)  # [T]
# Seconds given to each step, or the setup's own number when longer: short, a step is cut.
# [T] over the real nights of par. 8: slews 45-95 s, dithers 35-61
_AT_LEAST_S = {
    "open_s": 120, "unpark_s": 30, "slew_s": 180, "focus_s": 300, "filter_s": 15, "dither_s": 45,
    "flip_s": 300, "park_s": 60, "close_s": 120,
}  # fmt: skip
# PHD2 may have to calibrate before it guides.
_GUIDE_S = 240  # [T]
# Spare time after a slew, and before the flip and after it.
_SPARE_S, _FLIP_SPARE_S = 60, 120  # [T]
# A roof of zero seconds is no roof.
_ROOF = ("open_s", "close_s")

# The darkest sky the night has, and the Sun nobody moves over: stars to solve and to guide on.
# [C USNO, Rise Set and Twilight Definitions: nautical twilight, Sun at -12; civil, at -6]
_SKIES = ((sun.Sky.ASTRONOMICAL, NAUTICAL_DEG), (sun.Sky.NAUTICAL, CIVIL_DEG))

# Pointings tried: hour angles two hours or more from the meridian, no flip comes near.
_HOURS_DEG = (-30, -45, -60, -75, 30, 45, 60, 75)  # [T] the first one wins a tie
_DECS_DEG = tuple(range(-75, 76, 15))  # [T] nearer the pole a slew is no usual one
# Declinations tried on the meridian, where one hour angle is all there is.
_FLIP_DECS_DEG = tuple(range(-75, 76, 5))  # [T]
# Near the zenith a dome and an altazimuth mount turn all the way round.
_HIGHEST_DEG = 80.0  # [T]
# The two slews wanted, a short one and a long one, and the least that is one.
_SHORT_DEG, _LONG_DEG, _LEAST_DEG = 30.0, 60.0, 15.0  # [T]
# Passes that settle a right ascension from its hour angle, precession in.
_PASSES = 3  # [T] the second already moves it by arcseconds


class Word(StrEnum):
    """What the plugin shows of a trial cut short, or of none: ready Italian sentences."""

    NO_DARK = "Niente prova: stanotte non resta abbastanza buio."
    COVERED = "Niente prova: nessun punto del cielo abbastanza alto e libero dagli ostacoli."
    FLIP_UNKNOWN = (
        "Il flip non si misura: mancano i minuti del flip al meridiano del profilo di N.I.N.A."
    )
    NO_ROOM_TO_FLIP = "Il flip non si misura: stanotte al meridiano manca il posto o il tempo."


type Span = tuple[dt.timedelta, dt.timedelta]


@dataclass(frozen=True, slots=True)
class Schedule:
    """The trial's blocks from its start; the last one's meridian; when all is parked and shut."""

    spans: tuple[Span, ...]
    transit: dt.timedelta | None  # None: no flip
    closed: dt.timedelta


@dataclass(frozen=True, slots=True)
class Pointing:
    """A block: where, J2000 degrees, from when to when; `flip`: N.I.N.A. flips in it."""

    ra_deg: float
    dec_deg: float
    start: dt.datetime
    end: dt.datetime
    flip: bool


@dataclass(frozen=True, slots=True)
class Trial:
    """The night's trial; no pointings, none to do, and a word says why."""

    night: str
    start: dt.datetime | None
    sun_deg: float
    pointings: tuple[Pointing, ...]
    words: tuple[Word, ...]


# Places of the sky, the best first: a row of right ascensions, one of declinations, J2000 degrees.
type Points = np.ndarray


def _from_first(points: Points, others: Points) -> np.ndarray:
    """How far each is from the best of another set."""
    return angular_separations_deg(*points, *others[:, 0])


def _step_s(ns: NightSetup, name: str) -> float:
    """Seconds given to a step of the night."""
    known = getattr(ns, name)
    if known == 0 and name in _ROOF:
        return 0.0
    return _AT_LEAST_S[name] if known is None else max(_AT_LEAST_S[name], known)


def schedule(ns: NightSetup, filters: int, *, flip: bool) -> Schedule:
    """The first block does everything on one field, the others are slews; with `flip` the last
    stays until N.I.N.A.'s flip, `flip_after_min` past the meridian, is over."""
    slew = _step_s(ns, "slew_s")
    on_field = _step_s(ns, "focus_s") + filters * _step_s(ns, "filter_s")
    on_field += _GUIDE_S + DITHERS * _step_s(ns, "dither_s")
    lengths = [slew + on_field, slew + _SPARE_S, slew + _SPARE_S]
    transit = None
    if flip:
        to_meridian = slew + _FLIP_SPARE_S + (ns.flip_pause_min or 0.0) * 60
        after = (ns.flip_after_min or 0.0) * 60 + _step_s(ns, "flip_s") + _FLIP_SPARE_S
        lengths[-1] = to_meridian + after
        transit = sum(lengths[:-1]) + to_meridian
    first = _step_s(ns, "open_s") + _step_s(ns, "unpark_s")
    edges = [first + sum(lengths[:k]) for k in range(len(lengths) + 1)]
    closed = edges[-1] + _step_s(ns, "park_s") + _step_s(ns, "close_s")
    at = [dt.timedelta(seconds=math.ceil(x)) for x in edges]
    return Schedule(
        tuple(pairwise(at)),
        None if transit is None else dt.timedelta(seconds=first + transit),
        dt.timedelta(seconds=closed),
    )


def _start(
    bands: Sequence[sun.SkyBand], now: dt.datetime, length: dt.timedelta
) -> tuple[dt.datetime, float] | None:
    """The first whole minute with room for the trial in the darkest sky that has it, and the Sun's
    altitude there; None: no room."""
    minute = dt.timedelta(minutes=1)
    for kind, sun_deg in _SKIES:
        for dusk, dawn in sun.sky_spans(bands, kind):
            at = max(dusk, now + _LEAD).astimezone(dt.UTC)
            at = at.replace(second=0, microsecond=0) + minute
            if at + length <= dawn - minute:
                return at, sun_deg
    return None


def _points(site: Site, hours: Sequence[float], decs: Sequence[float], at: dt.datetime) -> Points:
    """Every declination at every hour angle at an instant, nearest the celestial equator first:
    there PHD2 calibrates best."""
    hour, dec = (x.ravel() for x in np.meshgrid(hours, sorted(decs, key=abs)))
    ra = np.zeros(len(dec))
    for _ in range(_PASSES):
        seen = many.fixed_altaz_many(ra, dec, [at], site.latitude, site.longitude)
        ra = (ra + seen.ha[0] - hour) % FULL_TURN
    return np.stack([ra, dec])


def _free(where: Where, points: Points, start: dt.datetime, end: dt.datetime) -> Points:
    """Those high enough and clear of the site's edges all through; away from the Moon, if any."""
    site = where.site
    instants = night_grid(start, hours=(end - start) / dt.timedelta(hours=1), step_min=1)
    ra, dec = points
    seen = many.fixed_altaz_many(ra, dec, instants, site.latitude, site.longitude)
    up, _, _ = night_sky.open_sky(seen.alt.ravel(), seen.az.ravel(), site, where.prefs)
    fit = (up.reshape(seen.alt.shape) & (seen.alt < _HIGHEST_DEG)).all(axis=0)
    return _off_the_moon(where, points[:, fit], start)


def _off_the_moon(where: Where, points: Points, at: dt.datetime) -> Points:
    """Those as far from the Moon, when it is up, as a narrowband filter goes; none, all with the
    farthest first."""
    sky, prefs = where.sky, where.prefs
    i = sky.index(at)
    if sky.moon_alt[i] <= config.moon_rule(prefs).floor_deg:
        return points
    ra, dec = points
    away = angular_separations_deg(ra, dec, sky.moon_ra[i], sky.moon_dec[i])
    far = away >= moon.avoidance_deg(*config.moon_avoidance(prefs, MoonBand.NARROW), sky.moon_age)
    return points[:, far if far.any() else np.argsort(-away)]


def _between(points: Points, first: Points, last: Points) -> Points:
    """The one place a short slew from the first and a long one from the last; none, no slew."""
    short, long = _from_first(points, first), _from_first(points, last)
    slews = (short >= _LEAST_DEG) & (long >= _LEAST_DEG)
    off = np.abs(short - _SHORT_DEG) + np.abs(long - _LONG_DEG)
    return points[:, slews][:, np.argsort(off[slews])[:1]]


def _pointings(where: Where, start: dt.datetime, steps: Schedule) -> tuple[Pointing, ...]:
    """One place per block; the middle one is left out when it has none. Empty: the first or the
    last has none."""
    spans = [(start + a, start + z) for a, z in steps.spans]
    first, middle, last = (
        _free(where, _points(where.site, _HOURS_DEG, _DECS_DEG, a), a, z) for a, z in spans
    )
    whole, slewed, flipped = spans
    if steps.transit is not None:
        meridian = _points(where.site, (0.0,), _FLIP_DECS_DEG, start + steps.transit)
        last = _free(where, meridian, *flipped)
    if not first.size:
        return ()
    last = last[:, _from_first(last, first) >= _LEAST_DEG]
    if not last.size:
        return ()
    found = [(first, whole, False), (_between(middle, first, last), slewed, False)]
    found.append((last, flipped, steps.transit is not None))
    return tuple(
        Pointing(float(p[0, 0]), float(p[1, 0]), *span, flip) for p, span, flip in found if p.size
    )


def plan(  # noqa: PLR0913
    site: Site,
    day: str,
    now: dt.datetime,
    ns: NightSetup,
    prefs: config.Preferences,
    filters: int,
) -> Trial:
    """The trial of the night `day` for a setup whose wheel has `filters` places: with the flip if
    its numbers are known and it fits, else without."""
    frame = night_frame.frame(site, day, ns)
    where = Where(night_sky.night_sky(site, frame), site, prefs)
    flips = all(getattr(ns, f) is not None for f in FLIP_FIELDS)
    why = Word.NO_DARK
    for flip in (True, False) if flips else (False,):
        steps = schedule(ns, filters, flip=flip)
        found = _start(frame.bands, now, steps.closed)
        if found is None:
            continue
        why = Word.COVERED
        pointings = _pointings(where, found[0], steps)
        if pointings:
            words = () if flip else (Word.NO_ROOM_TO_FLIP if flips else Word.FLIP_UNKNOWN,)
            return Trial(day, *found, pointings, words)
    return Trial(day, None, NAUTICAL_DEG, (), (why,))


def answer(t: Trial, notes: Sequence[str]) -> dict:
    """The trial as the plugin reads it: no project, no bands, nothing the camera shoots."""
    return {
        "notte": {
            "tipo": "prova",
            "night_id": t.night,
            "inizio": None if t.start is None else iso_z(t.start),
            "fine": iso_z(t.pointings[-1].end) if t.pointings else None,
            "sole_max_deg": t.sun_deg,
            "dither_n": DITHERS,
            "camera": None,
            "limite_guida": None,
        },
        "blocchi": [
            {
                "tipo": "prova",
                "progetto_id": None,
                "nome": f"Prova {k}",
                "ra_deg": round(p.ra_deg, 4),
                "dec_deg": p.dec_deg,
                "inizio": iso_z(p.start),
                "fine": iso_z(p.end),
                "flip": p.flip,
            }
            for k, p in enumerate(t.pointings, start=1)
        ],
        "flat": False,
        "flat_cielo": None,
        "avvisi": [*notes, *t.words],
    }
