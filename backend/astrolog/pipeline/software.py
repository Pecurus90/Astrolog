"""Only the two verified programs get a canonical name (ADR 0029); anything else stays in
`software_raw`. Substring search in order: "nina" and "n.i.n.a" before anything containing them."""

from enum import StrEnum


# One member per name: a rule elsewhere names it instead of repeating the string.
class Software(StrEnum):
    """The capture programs whose files the app reads: N.I.N.A. and ASIAIR."""

    NINA = "N.I.N.A."
    ASIAIR = "ASIAIR"


# Lowercase substring and the program it names, searched in this order
SOFTWARE_PATTERNS = (
    ("nina", Software.NINA),
    ("n.i.n.a", Software.NINA),
    ("asiair", Software.ASIAIR),
    ("2600air", Software.ASIAIR),  # the ASIAIR inside the ASI2600MC Air: `ZWO 2600AIR` (#184)
)


def telescope_is_mount(software: str | None) -> bool:
    """The ASIAIR writes the mount in `TELESCOP` and the optics nowhere: whoever reads `TELESCOP`
    asks here, or one place takes it for optics and another for a mount."""
    return software == Software.ASIAIR


def normalize_software(raw: str | None) -> Software | None:
    """The verified program a written software name contains, case ignored; None for others."""
    if not raw:
        return None
    low = str(raw).lower()
    for needle, canonical in SOFTWARE_PATTERNS:
        if needle in low:
            return canonical
    return None
