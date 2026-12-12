"""Sesame of the CDS (step 41.5): a name the catalog lacks, asked online when the user clicks.
Ported from old/backend/astrolog/catalogs/sesame.py; the first source with coordinates wins."""

import urllib.parse

# expat >= 2.4.1 refuses entity bombs, etree expands no external entity
# [C Python docs, XML vulnerabilities]
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from enum import StrEnum

from .. import net

# -oxp: XML in degrees; SNV: Simbad, then NED, then VizieR [C CDS Sesame doc, nph-sesame].
URL = "https://cds.unistra.fr/cgi-bin/nph-sesame/-oxp/SNV"
_fetch = net.fetch


class Resolver(StrEnum):
    """The Sesame service that answered a name: SIMBAD, NED or VizieR."""

    SIMBAD = "simbad"
    NED = "ned"
    VIZIER = "vizier"


@dataclass(frozen=True)
class Found:
    """A name resolved by Sesame: main name, coordinates, object type and the resolver that
    answered."""

    oname: str  # the source's main name, spaces collapsed; the asked name if it gives none
    ra_deg: float
    dec_deg: float
    type_code: str | None  # the catalog's codes (schema.sql, catalog_entries.type_code)
    resolver: Resolver


# SIMBAD's object types in the catalog's codes [C SIMBAD otypedef table, TAP]: the whole
# `G` branch is a galaxy; a candidate (`?`) or anything else is no code.
_GALAXIES = ("G", "AGN", "BLL", "BiC", "Bla", "EmG", "GiC", "GiG", "GiP", "H2G", "LIN", "LSB")
# SIMBAD object type -> the catalog's type code.
_TYPES: dict[str, str] = {
    **dict.fromkeys((*_GALAXIES, "QSO", "SBG", "Sy1", "Sy2", "SyG", "bCG", "rG"), "GALAXY"),
    **dict.fromkeys(("PaG", "IG"), "GALAXY_PAIR"),
    **dict.fromkeys(("GrG", "CGG"), "GALAXY_GROUP"),
    "ClG": "GALAXY_CLUSTER",
    "HII": "HII_REGION",
    "GNe": "NEBULA",
    "RNe": "REFLECTION_NEBULA",
    "DNe": "DARK_NEBULA",
    "PN": "PLANETARY_NEBULA",
    "SNR": "SUPERNOVA_REMNANT",
    "OpC": "OPEN_CLUSTER",
    "GlC": "GLOBULAR_CLUSTER",
    "Cl*": "STAR_CLUSTER",
    "*": "STAR",
    "**": "DOUBLE_STAR",
    **dict.fromkeys(("WR*", "No*"), "NOVA_WR"),
}


def type_code_of(otype: str | None) -> str | None:
    """The catalog's type code of a SIMBAD object type; None when unknown or absent."""
    return _TYPES.get(otype.strip()) if otype else None


def resolve(name: str | None, fetch: net.Fetch | None = None) -> Found | net.Failure | None:
    """`None`: Sesame answered and nobody knows the name. An empty name never goes out."""
    asked = (name or "").strip()
    if not asked:
        return None
    url = f"{URL}?{urllib.parse.quote(asked)}"
    body, failure = net.ask_why(
        fetch or (lambda u: _fetch(u, timeout_s=net.WATCHED_TIMEOUT_S)), url
    )
    if failure is not None:
        return failure
    try:
        root = ET.fromstring(body) if isinstance(body, str) else None  # noqa: S314 - as above
    except ET.ParseError:
        root = None
    if root is None:
        return net.Failure.UNREACHABLE  # a service answering garbage is a service down
    target = root.find("Target")
    for el in target.findall("Resolver") if target is not None else []:
        found = _found(el, asked)
        if found is not None:
            return found
    return None


def _found(el: ET.Element, asked: str) -> Found | None:
    """One Sesame resolver's answer as a found object; None without a known resolver or position."""
    resolver = _resolver_of(el.get("name"))
    ra, dec = _number(el.findtext("jradeg")), _number(el.findtext("jdedeg"))
    if resolver is None or ra is None or dec is None:
        return None
    oname = " ".join((el.findtext("oname") or "").split()) or asked
    return Found(oname, ra, dec, type_code_of(el.findtext("otype")), resolver)


def _resolver_of(label: str | None) -> Resolver | None:
    """By containment: a CDS cache hit says `Sca=Simbad (CfA, via client/server)`."""
    if not label:
        return None
    return next((r for r in Resolver if r.value in label.lower()), None)


def _number(text: str | None) -> float | None:
    """Text as a float; empty or not a number: None."""
    try:
        return float(text) if text else None
    except ValueError:
        return None
