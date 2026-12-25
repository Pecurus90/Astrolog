"""The names of asteroids and comets as the Minor Planet Center packs them in its records, written
out as people read them. [C MPC, Packed Provisional and Permanent Designations]"""

import re
import string

# The digits of a packed number: ten is A, thirty-six is a. [C MPC PackedDes: base 62]
_DIGITS = string.digits + string.ascii_uppercase + string.ascii_lowercase
# The century of a packed year. [C the same: I = 18, J = 19, K = 20]
_CENTURIES = {"I": "18", "J": "19", "K": "20"}
# The first number that no longer fits a letter and four digits. [C the same]
_TILDE_FROM = 620_000
# The old surveys: "PLS2040" is 2040 P-L. [C the same]
_SURVEYS = {"PLS": "P-L", "T1S": "T-1", "T2S": "T-2", "T3S": "T-3"}
# How each of them is packed.
_NUMBER = re.compile(r"[0-9A-Za-z]\d{4}")  # "03202", "A0345"
_TILDE = re.compile(r"~[0-9A-Za-z]{4}")  # "~000z"
_PERIODIC = re.compile(r"(\d{4})([PDI])")  # "0002P"
# A name of an old survey.
_SURVEY = re.compile(r"(PLS|T[123]S)(\d{4})")
_MINOR = re.compile(r"([IJK])(\d\d)([A-HJ-Y])([0-9A-Za-z])(\d)([A-HJ-Z])")  # "J98SA8Q"
_COMET = re.compile(r"([IJK])(\d\d)([A-HJ-Y])([0-9A-Za-z])(\d)([0a-z])")  # "J94P01b"


def permanent(packed: str) -> str | None:
    """'03202' is '(3202)', '0003I' is '3I'; None: not a number the Center gives."""
    comet = _PERIODIC.fullmatch(packed)
    if comet is not None:
        return f"{int(comet[1])}{comet[2]}"
    if _NUMBER.fullmatch(packed):
        return f"({_DIGITS.index(packed[0]) * 10_000 + int(packed[1:])})"
    if _TILDE.fullmatch(packed):
        over = 0
        for ch in packed[1:]:
            over = over * len(_DIGITS) + _DIGITS.index(ch)
        return f"({_TILDE_FROM + over})"
    return None


def provisional(packed: str, orbit: str = "") -> str | None:
    """'J98SA8Q' is '1998 SQ108'; with the letter of a comet's orbit 'J94P01b' is 'P/1994 P1-B'.
    None: a name the observer gave, or one packed in another way."""
    survey = _SURVEY.fullmatch(packed)
    if survey is not None:
        return f"{survey[2]} {_SURVEYS[survey[1]]}"
    minor, comet = _MINOR.fullmatch(packed), _COMET.fullmatch(packed)
    found = minor or comet
    if found is None:
        return None
    century, year, half, tens, units, last = found.groups()
    order = _DIGITS.index(tens) * 10 + int(units)
    before = f"{orbit}/" if orbit else ""
    if minor is not None:
        return f"{before}{_CENTURIES[century]}{year} {half}{last}{order or ''}"
    piece = "" if last == "0" else f"-{last.upper()}"
    return f"{before}{_CENTURIES[century]}{year} {half}{order}{piece}"
