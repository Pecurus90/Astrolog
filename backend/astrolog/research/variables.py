"""Pulsating variables of the VSX into `periodic_stars`, slow and fast, with the last maximum known,
the period and the range between which they change; Gaia dates the RR Lyrae."""

import math
import sqlite3
from bisect import bisect_left, bisect_right
from collections.abc import Sequence
from dataclasses import dataclass, replace
from urllib.parse import quote

from .. import net
from ..orbits.fetch import EVERY_DAYS
from ..units import ARCSEC_PER_DEG
from ..vocab.variables import FAST, PEAKED, RED, SLOW
from . import lists, vizier
from .lists import Star

KIND = "variabile"  # the blocks' kind, the plugin's word for it
# Who the list comes from.
_CREDIT = "AAVSO VSX (Watson et al. 2006), Gaia DR3 (Clementini et al. 2023), VizieR"
# At their brightest over this many are never measured by a small telescope at their faintest.
FAINTEST_MAX = 11.0  # [T] some 2700 stars, five magnitudes over a 10 cm telescope's reach
# Under a magnitude of change a visit says little of where a red one is: it keeps no strict pace.
RED_LEAST_CHANGE = 1.0  # [T] ten times and more the error of a visit
# The same for the fast ones, whose whole curve is measured.
FAST_FAINTEST_MAX = 13.0  # [T] a 10 cm telescope still measures them at their faintest
# The least change of the others.
LEAST_CHANGE = 0.3  # [D six times the error a frame may have: the maximum stands out]
# A page of apology is an answer too: fewer stars than this is not the list.
LEAST_STARS = 1000  # [T] less than half of what the VSX holds
# Confirmed variables of those types with a period, magnitudes and place in decimal degrees.
# [C VSX, VizieR B/vsx: V 0 a variable, f_min an amplitude in place of the minimum, l_ a limit]
_QUERY = (
    "/viz-bin/asu-tsv?-source=B/vsx/vsx&-out.max=unlimited&-oc.form=dec"
    "&-out=Name,Type,l_max,max,n_max,f_min,min,Epoch,Period,_RAJ2000,_DEJ2000"
    "&V=0&Type={}&max={}&Period=%3E0"
)
# The slow ones, then the fast ones.
QUERIES = tuple(
    _QUERY.format(quote("=," + ",".join(types)), quote(f"<={faintest:g}"))
    for types, faintest in ((SLOW, FAINTEST_MAX), (FAST, FAST_FAINTEST_MAX))
)
# Gaia's RR Lyrae: period of the fundamental mode or of the first overtone, and a maximum.
# [C Gaia DR3 vari_rrlyrae, VizieR I/358: epochs in days from JD 2455197.5]
DR3_QUERY = (
    "/viz-bin/asu-tsv?-source=I/358/vrrlyr&-out.max=unlimited&-oc.form=dec"
    "&-out=PF,e_PF,P1O,e_P1O,EpochG,RA_ICRS,DE_ICRS,Gmagavg&Gmagavg=%3C%3D"
    f"{FAST_FAINTEST_MAX + 1:g}"
)
# Where Gaia's days start from.
_DR3_EPOCH_JD = 2455197.5  # [C the same table]
# The two lists' places of one star differ by no more: proper motions since 2000 in.
SAME_ARCSEC = 8.0  # [T] 827 of 2121 found, none twice
# Gaia's period is of three years: the VSX's, of decades, is kept while Gaia does not deny it.
DENIED_SIGMAS = 3  # [C three standard deviations]
# The columns read, by which a changed answer is known.
_COLUMNS = frozenset(
    [
        "Name",
        "Type",
        "l_max",
        "max",
        "n_max",
        "f_min",
        "min",
        "Epoch",
        "Period",
        "_RAJ2000",
        "_DEJ2000",
    ]
)

# VizieR reads the whole VSX for each question.
_TIMEOUT_S = 60  # [P 25/12: 14 to 19 s from the mirror]

_fetch = net.fetch


def _star(row: dict[str, str]) -> Star | None:
    """A star with all a visit needs, its range in V; None without a number, or changing little."""
    known = row["Type"] in SLOW or row["Type"] in FAST
    if not known or row["n_max"] != "V" or row["l_max"] or not row["Name"]:
        return None
    keys = ("max", "min", "Epoch", "Period", "_RAJ2000", "_DEJ2000")
    try:
        brightest, faintest, epoch, period, ra, dec = (float(row[k]) for k in keys)
    except ValueError:
        return None
    if row["f_min"]:  # an amplitude
        faintest += brightest
    if (
        faintest - brightest < (RED_LEAST_CHANGE if row["Type"] in RED else LEAST_CHANGE)
        or not 0 < period < math.inf
    ):
        return None
    return Star(
        kind=KIND, name=" ".join(row["Name"].split()), t0_jd=epoch, t0_err_d=None,
        period_d=period, period_err_d=None, ra_deg=ra, dec_deg=dec, mag_max=brightest,
        mag_min=faintest, duration_d=None, type=row["Type"],
    )  # fmt: skip


def variables(*answers: str) -> list[Star]:
    """Every star of the answers worth a visit. ValueError when too few: a changed format or a page
    that is not the list."""
    rows = [r for text in answers for r in vizier.rows(text)]
    if any(not r.keys() >= _COLUMNS for r in rows):
        raise ValueError("VSX: colonne diverse")
    found = {s.name: s for r in rows if (s := _star(r)) is not None}
    if len(found) < LEAST_STARS:
        raise ValueError(f"solo {len(found)} variabili")
    return list(found.values())


# What Gaia's answer has, by which a changed one is known.
_PULSE_COLUMNS = {"PF", "e_PF", "P1O", "e_P1O", "EpochG", "RA_ICRS", "DE_ICRS", "Gmagavg"}


@dataclass(frozen=True, slots=True)
class _Pulse:
    """An RR Lyrae of Gaia: where it is, a maximum of 2014-2017 and its period."""

    ra_deg: float
    dec_deg: float
    max_jd: float
    period_d: float
    error_d: float


def _pulse(row: dict[str, str]) -> _Pulse | None:
    """A star of Gaia's table by its main period; None without one, or without its error."""
    mode = "PF" if row["PF"] else "P1O"
    try:
        ra, dec, epoch, period, error = (
            float(row[k]) for k in ("RA_ICRS", "DE_ICRS", "EpochG", mode, f"e_{mode}")
        )
    except ValueError:
        return None
    return _Pulse(ra, dec, _DR3_EPOCH_JD + epoch, period, error)


def dated(stars: Sequence[Star], answer: str) -> list[Star]:
    """The stars with the RR Lyrae on Gaia's maximum: the VSX's is decades old, and hours off. One
    Gaia does not have is left out. ValueError: a changed format."""
    rows = list(vizier.rows(answer))
    if not rows or not rows[0].keys() >= _PULSE_COLUMNS:
        raise ValueError("Gaia: colonne diverse")
    pulses = sorted((p for r in rows if (p := _pulse(r))), key=lambda p: p.dec_deg)
    decs = [p.dec_deg for p in pulses]
    reach = SAME_ARCSEC / ARCSEC_PER_DEG
    out = []
    for s in stars:
        if s.type not in PEAKED:
            out.append(s)
            continue
        near = pulses[bisect_left(decs, s.dec_deg - reach) : bisect_right(decs, s.dec_deg + reach)]
        same = [p for p in near if _apart_deg(s, p) <= reach]
        if same:
            p = min(same, key=lambda p: _apart_deg(s, p))
            denied = abs(p.period_d - s.period_d) > DENIED_SIGMAS * p.error_d
            out.append(replace(s, t0_jd=p.max_jd, period_d=p.period_d if denied else s.period_d))
    return out


def _apart_deg(s: Star, p: _Pulse) -> float:
    """Degrees between the two places, on a plane: they are seconds of arc apart."""
    ra = abs(s.ra_deg - p.ra_deg)
    return math.hypot(min(ra, 360 - ra) * math.cos(math.radians(s.dec_deg)), s.dec_deg - p.dec_deg)


def _read(_conn: sqlite3.Connection) -> list[Star]:
    """The list as the VSX has it now, its RR Lyrae as Gaia dates them."""
    found, pulses = (
        [vizier.ask(lambda u: _fetch(u, timeout_s=_TIMEOUT_S), q) for q in asked]
        for asked in (QUERIES, (DR3_QUERY,))
    )
    return dated(variables(*found), pulses[0])


# The variables as `research.lists` downloads them.
LIST = lists.Listed("variables", KIND, _CREDIT, EVERY_DAYS, _read)
