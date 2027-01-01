"""Comets and asteroids recognised by name, since by coordinates they get a confident wrong answer.
The full designation is required: calling a fixed object moving hides it for good."""

import re

# Each branch closes a real false positive: no digit after the comet letter (`3C 273`), and a
# provisional form needs the year (`C 109`) and the end anchor (`2022 IC 1396`).
_MOVING = re.compile(
    r"^\s*("
    # numbered comet: 12P/Pons-Brooks, 12P Pons-Brooks, 12P_Pons-Brooks, 73P-C, 12P
    r"\d{1,4}[PDCI](?:/|[\s_-]+[A-Z][a-z]|-[A-Z](?![0-9A-Za-z])|\s*$)"
    r"|[PDCXAI]/\s*\d{3,4}\b"  # provisional with the slash: C/2023, P/2010
    # without it (illegal in folder names): half-month B, C, M left out, `C 2023 M31` is a folder
    r"|[PDCXAI][\s_-]\s*(?:1[89]|20)\d{2}[\s_-]+[ADEFGHJKLNOPQRSTUVWXY]\d"
    r"|\(\d{1,7}\)"  # numbered asteroid in brackets: (4) Vesta
    r"|\d{4}\s+[A-Z]{2}\d*\s*$"  # asteroid provisional: 2023 DZ2
    r")",
    re.IGNORECASE,
)


# The MPC's own spelling of each form above: "12P", "73P-C", "C/2023 A3", "4", "2023 DZ2".
_NUMBERED_COMET = re.compile(r"^\s*0*(\d{1,4})([PDCI])(-[A-Z]{1,2}(?![a-z]))?", re.IGNORECASE)
# Provisional comet designation: kind letter, year, half-month code, fragment ("C/2023 A3").
_PROVISIONAL_COMET = re.compile(
    r"^\s*([PDCXAI])[/\s_-]\s*(\d{4})[\s_-]*([A-Z]{1,2}\d{0,3})(-[A-Z]{1,2})?(?![0-9A-Za-z])",
    re.IGNORECASE,
)
_NUMBERED_ASTEROID = re.compile(r"^\s*\(0*(\d{1,7})\)")  # asteroid number in brackets: "(4)"
# Provisional asteroid designation, the whole name: year, two letters, number ("2023 DZ2").
_PROVISIONAL_ASTEROID = re.compile(r"^\s*(\d{4})\s+([A-Z]{2}\d*)\s*$", re.IGNORECASE)


def designation_of(name: str | None) -> str | None:
    """The MPC designation a written moving name means, as `minor_bodies` keys it; `None` for a
    name that is no designation. The case and the separators are the writer's, not the MPC's."""
    if not name or not is_moving_designation(name):
        return None
    if m := _NUMBERED_COMET.match(name):
        return f"{m[1]}{m[2]}{m[3] or ''}".upper()
    if m := _PROVISIONAL_COMET.match(name):
        return f"{m[1]}/{m[2]} {m[3]}{m[4] or ''}".upper()
    if m := _NUMBERED_ASTEROID.match(name):
        return m[1]
    if m := _PROVISIONAL_ASTEROID.match(name):
        return f"{m[1]} {m[2]}".upper()
    return None


def written_as(designation: str) -> str:
    """A designation as a name that reads back to it: a numbered asteroid wants its brackets."""
    return f"({designation})" if designation.isdigit() else designation


def is_moving_designation(name: str | None) -> bool:
    """A bare-numbered asteroid (`433 Eros`) is not recognised: it has the shape of a Flamsteed name
    (`104 Herculis`) and of working names (`600 Second Darks`)."""
    return bool(name) and bool(_MOVING.match(name.strip()))
