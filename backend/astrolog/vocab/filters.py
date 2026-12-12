"""The closed domain of a filter's passband and the one road from its bands to it. The written
names a filter has are not here: one list, `pipeline/filters.py` (ADR 0031)."""

from collections.abc import Iterable
from enum import StrEnum
from itertools import combinations
from typing import Literal


# The closed domain of `filters.passband`: deciders compare against members, not hand-written words.
class Passband(StrEnum):
    """The passband a filter lets through: LRGB, narrow lines, dual and multi band, colour, none."""

    L = "L"
    R = "R"
    G = "G"
    B = "B"
    HA = "HA"
    OIII = "OIII"
    SII = "SII"
    HB = "HB"
    DUO_HAOIII = "DUO_HAOIII"
    DUO_SIIOIII = "DUO_SIIOIII"
    TRI_NB = "TRI_NB"
    MULTI_NB = "MULTI_NB"
    OSC_UVIR = "OSC_UVIR"
    OSC = "OSC"
    NO_FILTER = "NONE"
    UNKNOWN = "UNKNOWN"


# Every list of filters in the app, in this order (`docs/domini/notti.md`): broad, narrow, colour,
# the other known bands, unknown, "no filter" last.
DISPLAY_ORDER = (
    Passband.L, Passband.R, Passband.G, Passband.B,
    Passband.HA, Passband.OIII, Passband.SII,
    Passband.OSC, Passband.OSC_UVIR,
    Passband.HB, Passband.DUO_HAOIII, Passband.DUO_SIIOIII, Passband.TRI_NB, Passband.MULTI_NB,
    Passband.UNKNOWN, Passband.NO_FILTER,
)  # fmt: skip


PASSBANDS = frozenset(Passband)  # every passband of the closed domain
# The "no filter" row is born with it, and translating it is the page's job.
NO_FILTER_NAME = "None"


# The PHYSICAL bands a filter lets through, the only ones declared: the other PASSBANDS (duo, tri,
# OSC, no filter) are labels derived from these.
BANDS = (
    Passband.L,
    Passband.R,
    Passband.G,
    Passband.B,
    Passband.HA,
    Passband.HB,
    Passband.OIII,
    Passband.SII,
)
_NARROW = frozenset({Passband.HA, Passband.HB, Passband.OIII, Passband.SII})  # emission lines
# Narrowband (planner.md, "Crepuscolo ammesso", "Luna per oggetto"): the lines alone or together.
NARROWBAND = _NARROW | {
    Passband.DUO_HAOIII, Passband.DUO_SIIOIII, Passband.TRI_NB, Passband.MULTI_NB,
}  # fmt: skip
# Screwed in front of a colour camera a narrowband stays itself; a broad band there is the matrix.
SCREW_ON = NARROWBAND
# Pairs with a name of their own in the closed domain; any other pair is MULTI_NB.
_DUO = {
    frozenset({Passband.HA, Passband.OIII}): Passband.DUO_HAOIII,
    frozenset({Passband.SII, Passband.OIII}): Passband.DUO_SIIOIII,
}


def passband_from_bands(bands: Iterable[str]) -> Passband:
    """The only road from bands to a passband, for whoever declares a filter and whoever reads it
    back, so a duo is not named two ways. Words that are not physical bands are ignored."""
    chosen = [Passband(b) for b in dict.fromkeys(bands) if b in BANDS]
    if not chosen:
        return Passband.UNKNOWN
    if len(chosen) == 1:
        return chosen[0]
    if not set(chosen) <= _NARROW:
        # MULTI_NB and TRI_NB mean NARROW bands: L, R and G together have no label in the domain.
        return Passband.UNKNOWN
    if len(chosen) == 2:
        return _DUO.get(frozenset(chosen), Passband.MULTI_NB)
    return Passband.TRI_NB if len(chosen) == 3 else Passband.MULTI_NB


class MoonBand(StrEnum):
    """The three rows of "Luna per oggetto", strictest first."""

    BROAD = "broad"
    OIII = "oiii"
    NARROW = "narrow"


class Shooting(StrEnum):
    """A night's or a project's kind of shooting: broadband, narrowband, or both (#141)."""

    BROADBAND = "broadband"
    NARROWBAND = "narrowband"
    MIXED = "mixed"


# Declared subset: one stretch of dark is one band or the other; mixed is a whole night's sum.
ShootingBand = Literal[Shooting.BROADBAND, Shooting.NARROWBAND]


def shooting(broadband_s: float, narrowband_s: float) -> Shooting | None:
    """The night's kind from its two parts, the one writer of it (#141); None without either."""
    if broadband_s <= 0:
        return Shooting.NARROWBAND if narrowband_s > 0 else None
    return Shooting.MIXED if narrowband_s > 0 else Shooting.BROADBAND


def moon_band(passband: str | None) -> MoonBand:
    """OIII alone has its own row; any other narrow filter, dual band too, is "Ha, SII, dual
    band"; the rest, unknown included, is broadband."""
    if passband == Passband.OIII:
        return MoonBand.OIII
    return MoonBand.NARROW if passband in NARROWBAND else MoonBand.BROAD


def band_passbands() -> dict[str, Passband]:
    """`passband_from_bands` for every set of bands, keyed by the bands sorted and joined with
    "+": a form colours a filter not saved yet with no rule of its own."""
    return {
        "+".join(sorted(c)): passband_from_bands(c)
        for n in range(1, len(BANDS) + 1)
        for c in combinations(BANDS, n)
    }
