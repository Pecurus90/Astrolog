"""The file name as a hint (ADR 0026): ASIAIR's whole form only, `<Type>_<target>_<exp>s_Bin<n>_`.
N.I.N.A. lets the user pick its pattern and always writes OBJECT: no rule on its names."""

import re

# Real names: pixls.us t/36633, AstroBin forum 62638. Exposure in s, ms (flats) or us (bias);
# binning `1x1` before `Bin1`, on 2020 files (#185).
_ASIAIR = re.compile(
    r"^(?P<kind>light|dark|flat|bias)_(?:(?P<target>.+?)_)?\d+(?:\.\d+)?[mu]?s_(?:bin\d+|\d+x\d+)_",
    re.IGNORECASE,
)


def kind(name: str) -> str | None:
    """The type's word, casefolded, as IMAGETYP would say it. Prefix alone is not enough:
    `Dark_Nebula_LDN1234.fit` is an object."""
    found = _ASIAIR.match(name)
    return found["kind"].casefold() if found else None


def target(name: str) -> str | None:
    """Only a light names what it took; a calibration has no object."""
    found = _ASIAIR.match(name)
    if not found or found["kind"].casefold() != "light" or found["target"] is None:
        return None
    return found["target"].strip() or None
