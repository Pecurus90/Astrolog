"""Pulsating variables into `periodic_stars`: Miras, semiregulars and the fast HADS and SX Phe of
the VSX, with the last maximum known, the period and the range between which they change."""

import math
from urllib.parse import quote

from .. import net
from ..orbits.fetch import EVERY_DAYS
from ..vocab.variables import FAST, SLOW
from . import lists, vizier
from .lists import Star

KIND = "variabile"  # the blocks' kind, the plugin's word for it
_CREDIT = "AAVSO VSX (Watson et al. 2006), VizieR"  # who the list comes from
# At their brightest over this many are never measured by a small telescope at their faintest.
FAINTEST_MAX = 11.0  # [T] some 2700 stars, five magnitudes over a 10 cm telescope's reach
# Under a magnitude of change a visit says little of where the star is in its cycle.
LEAST_CHANGE = 1.0  # [T] ten times and more the error of a visit
# The same two for the fast ones, whose whole curve is measured.
FAST_FAINTEST_MAX = 13.0  # [T] a 10 cm telescope still measures them at their faintest
# The least change of a fast one.
FAST_LEAST_CHANGE = 0.3  # [D six times the error a frame may have: the maximum stands out]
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
    fast = row["Type"] in FAST
    if not (fast or row["Type"] in SLOW) or row["n_max"] != "V" or row["l_max"] or not row["Name"]:
        return None
    keys = ("max", "min", "Epoch", "Period", "_RAJ2000", "_DEJ2000")
    try:
        brightest, faintest, epoch, period, ra, dec = (float(row[k]) for k in keys)
    except ValueError:
        return None
    if row["f_min"]:  # an amplitude
        faintest += brightest
    if (
        faintest - brightest < (FAST_LEAST_CHANGE if fast else LEAST_CHANGE)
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


def _read() -> list[Star]:
    """The list as the VSX has it now."""
    return variables(*(vizier.ask(lambda u: _fetch(u, timeout_s=_TIMEOUT_S), q) for q in QUERIES))


# The variables as `research.lists` downloads them.
LIST = lists.Listed("variables", KIND, _CREDIT, EVERY_DAYS, _read)
