"""The MPC's orbit lines read by column: comets (iau/info/CometOrbitFormat.html, "Ephemerides
and Orbital Elements Format") and minor planets (iau/info/MPOrbitFormat.html). Pure."""

import math
from dataclasses import dataclass
from enum import StrEnum

from ..units import JULIAN_YEAR_D

# Century of a packed date's first letter.
# [C MPC MPOrbitFormat.html: packed dates, century letter I=1800, J=1900, K=2000]
_CENTURY = {"I": 1800, "J": 1900, "K": 2000}
# Packed month and day digits: the position of the character is the value.
# [C MPC: packed month/day digits 1-9, then A=10 ... V=31]
_PACKED_DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUV"


class Kind(StrEnum):
    """Which kind of minor body an MPC orbit describes: comet or asteroid."""

    COMET = "comet"
    ASTEROID = "asteroid"


@dataclass(frozen=True, slots=True)
class Orbit:
    """Heliocentric osculating elements, ecliptic and equinox J2000, times in TT Julian days.
    `slope` is G for an asteroid, K for a comet; `perturbed` False: the MPC's own two-body fit."""

    designation: str  # "12P", "C/2023 A3", "4": what the slug carries
    name: str  # the MPC's full name: "12P/Pons-Brooks", "(4) Vesta"
    kind: Kind
    q_au: float
    e: float
    perihelion_arg_deg: float
    node_deg: float
    incl_deg: float
    perihelion_jd: float
    epoch_jd: float
    perturbed: bool
    h: float | None
    slope: float | None


def julian_day(year: int, month: int, day: float) -> float:
    """Gregorian date to Julian Day: Meeus, *Astronomical Algorithms*, 2nd ed., ch. 7."""
    if month <= 2:
        year, month = year - 1, month + 12
    century = year // 100
    leap = 2 - century + century // 4
    return (
        math.floor(JULIAN_YEAR_D * (year + 4716))
        + math.floor(30.6001 * (month + 1))
        + day
        + leap
        - 1524.5
    )


def _number(text: str) -> float | None:
    """A fixed-width column as a float; blank: None."""
    text = text.strip()
    return float(text) if text else None


def comet(line: str) -> Orbit | None:
    """One line of AllCometEls; `None` for a line too short to hold the elements."""
    if len(line) < 103:  # [C CometOrbitFormat: elements end at column 100, name from 103]
        return None
    name = line[102:158].strip()
    numbered = line[0:4].strip()
    # "12P/Pons-Brooks" -> "12P"; "C/2023 A3 (Tsuchinshan-ATLAS)" -> "C/2023 A3"
    designation = name.split("/")[0] if numbered else name.split(" (")[0]
    perihelion = julian_day(int(line[14:18]), int(line[19:21]), float(line[22:29]))
    epoch_text = line[81:89].strip()
    epoch = (
        julian_day(int(epoch_text[:4]), int(epoch_text[4:6]), int(epoch_text[6:8]))
        if epoch_text
        else perihelion
    )
    return Orbit(
        designation=designation,
        name=name,
        kind=Kind.COMET,
        q_au=float(line[30:39]),
        e=float(line[41:49]),
        perihelion_arg_deg=float(line[51:59]),
        node_deg=float(line[61:69]),
        incl_deg=float(line[71:79]),
        perihelion_jd=perihelion,
        epoch_jd=epoch,
        perturbed=bool(epoch_text),
        h=_number(line[91:95]),
        slope=_number(line[96:100]),
    )


def packed_epoch(text: str) -> float:
    """ "K2669" -> 2026 June 9.0 TT."""
    year = _CENTURY[text[0]] + int(text[1:3])
    return julian_day(year, _PACKED_DIGITS.index(text[3]), _PACKED_DIGITS.index(text[4]))


def asteroid(line: str) -> Orbit | None:
    """One line of MPCORB; `None` for a header line or one without its readable name."""
    if len(line) < 194 or not line[20:25].strip():  # [C MPOrbitFormat: name at 167-194]
        return None
    readable = line[166:194].strip()
    # "(4) Vesta" -> "4"; "2024 YR4" stays itself
    designation = readable[1 : readable.index(")")] if readable.startswith("(") else readable
    a = float(line[92:103])
    e = float(line[70:79])
    mean_anomaly = float(line[26:35])
    daily_motion = float(line[80:91])
    epoch = packed_epoch(line[20:25])
    # the nearest perihelion to the epoch: M taken in (-180, 180]
    since = (mean_anomaly + 180) % 360 - 180
    return Orbit(
        designation=designation,
        name=readable,
        kind=Kind.ASTEROID,
        q_au=a * (1 - e),
        e=e,
        perihelion_arg_deg=float(line[37:46]),
        node_deg=float(line[48:57]),
        incl_deg=float(line[59:68]),
        perihelion_jd=epoch - since / daily_motion,
        epoch_jd=epoch,
        perturbed=True,
        h=_number(line[8:13]),
        slope=_number(line[14:19]),
    )
