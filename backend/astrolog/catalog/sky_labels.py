"""Which objects the photographed sky names, and from how far (carta.md, "Cosa c'e' qui"): as a road
map, the largest and brightest of each group first, the others as there is room for them."""

import math
from collections.abc import Sequence
from enum import StrEnum
from typing import Any

import numpy as np

# How far the first of a group is from who comes before it: nobody, the whole sky away.
WHOLE_SKY_DEG = 180.0  # [T] the sphere


class SkyGroup(StrEnum):
    """The legend's groups, in the order that decides for an object of many catalogues."""

    MESSIER = "messier"
    NGC = "ngc"
    IC = "ic"
    SHARPLESS = "sharpless"
    LBN = "lbn"
    VDB = "vdb"
    DARK = "dark"
    RECENT = "recent"
    OTHER = "other"


# Sources of the new discoveries (catalogo.md): their entries are a group of their own.
_RECENT_SOURCES = frozenset({
    "ledu2022", "fesen2024", "drechsler2023", "corradi2014", "fesen2023", "mandel2005",
})  # fmt: skip


# Each group's catalogue codes, the one that gives the label first.
_CODES: dict[SkyGroup, tuple[str, ...]] = {
    SkyGroup.MESSIER: ("M",),
    SkyGroup.NGC: ("NGC",),
    SkyGroup.IC: ("IC",),
    SkyGroup.SHARPLESS: ("Sh2", "RCW"),
    SkyGroup.LBN: ("LBN",),
    SkyGroup.VDB: ("vdB", "Ced"),
    SkyGroup.DARK: ("B", "LDN"),
}


def label_of(entry: dict[str, Any]) -> tuple[SkyGroup, str]:
    """A file entry's group and its designation there; in none, its main name."""
    numbers: dict[str, str] = {}
    for code, number in entry.get("n") or ():
        numbers.setdefault(code, number)
    for group, codes in _CODES.items():
        for code in codes:
            if code in numbers:
                return group, f"{code} {numbers[code]}"
    if (entry.get("src") or {}).get("_") in _RECENT_SOURCES:
        return SkyGroup.RECENT, entry["name"]
    return SkyGroup.OTHER, entry["name"]


def _below(values: np.ndarray) -> np.ndarray:
    """Share of the known values under each one, 0 to 1."""
    return np.searchsorted(np.sort(values), values, side="left") / len(values)


def _order(entries: Sequence[dict[str, Any]]) -> np.ndarray:
    """Indexes, first the largest and brightest: the mean of the two shares. Without a magnitude
    the size alone; a common name breaks a tie."""
    size = np.array([e.get("size_major_arcmin") or 0.0 for e in entries])
    light = np.array([math.nan if e.get("magnitude") is None else -e["magnitude"] for e in entries])
    score = _below(size)
    lit = ~np.isnan(light)
    if lit.any():
        score[lit] = (score[lit] + _below(light[lit])) / 2
    unnamed = np.array([not e.get("common_name") for e in entries])
    return np.lexsort((unnamed, -score))


def _spacing(entries: Sequence[dict[str, Any]]) -> np.ndarray:
    """Degrees from each entry to the nearest one that comes before it."""
    order = _order(entries)
    ra = np.radians([entries[i]["ra"] for i in order])
    dec = np.radians([entries[i]["dec"] for i in order])
    at = np.column_stack((np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)))
    out = np.full(len(entries), WHOLE_SKY_DEG)
    for place in range(1, len(order)):
        nearest = float((at[:place] @ at[place]).max())
        out[order[place]] = math.degrees(math.acos(max(-1.0, min(1.0, nearest))))
    return out


def labels(entries: Sequence[dict[str, Any]]) -> list[tuple[SkyGroup, str, float]]:
    """Group, label and spacing in degrees of every entry: an object shows where the screen gives
    that many degrees the room of a label, so zooming in only adds."""
    named = [label_of(e) for e in entries]
    spacing = np.empty(len(entries))
    for group in SkyGroup:
        mine = [i for i, (g, _) in enumerate(named) if g is group]
        if mine:
            spacing[mine] = _spacing([entries[i] for i in mine])
    return [(g, label, float(d)) for (g, label), d in zip(named, spacing, strict=True)]
