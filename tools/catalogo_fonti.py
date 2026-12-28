"""The published tables that complete the catalogue (docs/domini/catalogo.md, "Le fonti aggiunte"):
each becomes entries of ours, or sizes for entries we have. Pure: `completa_catalogo.py` fetches."""

import html
import re
import sys
from pathlib import Path

import catalogo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from astrolog.catalog import designation
from astrolog.catalog.load import PARSEC_LY

SECONDS = 60  # arcsec per arcmin

# HASH's own scale: True and Likely are confirmed, Possible is not. [C Le Du et al. 2022, table 1]
CONFIRMED = ("T", "L")

# Entries of ours that a source says are these remnants: Green's own names, where not said else.
SAME_REMNANT = {
    "G74.0-8.5": "Sh2 103",  # one row in Stellarium's catalogue
    "G116.9+0.2": "LBN 576",  # Lynds 1965 on CTB 1; deepskycorner.ch, Medulla Nebula
    "G184.6-5.8": "M 1",
    "G189.1+3.0": "IC 443",
    "G180.0-1.7": "Sh2 240",  # Green: S147, Simeis 147
    "G315.4-2.3": "RCW 86",
    "G320.4-1.2": "RCW 89",
    "G332.4-0.4": "RCW 103",
    "G343.0-6.0": "RCW 114",
}

# The lists older than Gaia, found by eye or on plates: there is something to see. NGC names first.
CLUSTER_ORDER = ("NGC", "IC", "Mel", *designation.CLUSTER_CODES)
CLUSTER_KINDS = {"o": "OPEN_CLUSTER", "g": "GLOBULAR_CLUSTER"}
# Prefixes of Stellarium's names file for the catalogues added here.
NAME_CODES = {"CR": "Cr", "TR": "Tr", "RU": "Ru", "ST": "Stock", "SNRG": "SNR", "HCG": "HCG"}

# Read one by one where no table has them; arcmin.
# [C Fesen et al. 2024, ApJS 272, 36, table 2; Drechsler et al. 2023, RNAAS 7, 1]
BY_HAND = (
    (("SNR", "G107.7-5.1"), "SUPERNOVA_REMNANT", (345.95, 54.55), (162.0, 144.0), "fesen2024"),
    (("SNR", "G209.9-8.2"), "SUPERNOVA_REMNANT", (94.125, -1.05), (108.0, 102.0), "fesen2024"),
    (("SNR", "G210.5+1.3"), "SUPERNOVA_REMNANT", (102.958333, 2.75), (24.0, 18.0), "fesen2024"),
    # 1.2 degrees south-east of M 31's nucleus: the paper gives no coordinates
    (("SDSO", "1"), "NEBULA", (11.8, 40.42), (90.0, 27.0), "drechsler2023"),
    # the Coathanger: stars in line by chance, so no list of true clusters has it
    (("Cr", "399"), "OPEN_CLUSTER", (291.35, 20.1833), (60.0, None), "stellarium_dso"),
)
HAND_NAMES = {("SNR", "G107.7-5.1"): "Nereides Nebula"}


def rows(text):
    """The rows of a VizieR `asu-tsv` answer, by column name: names, units, dashes, then data."""
    lines = [r for r in text.splitlines() if r.strip() and not r.startswith("#")]
    names = lines[0].split("\t")
    # the units' line may be blank, the dashes never are
    dashes = next(i for i, r in enumerate(lines) if not r.strip("-\t "))
    return [
        dict(zip(names, (c.strip() for c in r.split("\t")), strict=False))
        for r in lines[dashes + 1 :]
    ]


def degrees(ra, dec):
    """`"05 34 31"`, `"+22 01"` in degrees."""
    hours = [float(x) for x in ra.split()]
    parts = [abs(float(x)) for x in dec.split()]
    sign = -1 if dec.strip().startswith("-") else 1
    return (
        round(15 * sum(h / 60**i for i, h in enumerate(hours)), 6),
        round(sign * sum(p / 60**i for i, p in enumerate(parts)), 6),
    )


def number(text):
    """A positive number, or None: these tables write an unknown size as empty or zero."""
    value = float(text) if text else 0.0
    return value if value > 0 else None


def entry(names, sky, type_code, source, *, size=(None, None), **more):
    """An entry of ours: designations, degrees, type, where it comes from, arcmin."""
    name = " ".join(names[0])
    made = {
        "slug": re.sub(r"[^a-z0-9.+-]+", "-", name.lower()),
        "name": name, "ra": sky[0], "dec": sky[1], "type_code": type_code,
        "n": [list(n) for n in names],
        "size_major_arcmin": size[0], "size_minor_arcmin": size[1],
        "src": {"_": source}, **more,
    }  # fmt: skip
    return {k: v for k, v in made.items() if v is not None}


def hickson(table):
    """The hundred compact groups. Their total magnitude is red, a band the catalogue lacks."""
    return [
        entry([("HCG", r["HCG"])], degrees(r["_RA.icrs"], r["_DE.icrs"]), "GALAXY_GROUP",
              "hickson1982", size=(number(r["AngSize"]), None))
        for r in rows(table)
    ]  # fmt: skip


def amateur(table):
    """The amateurs' planetary nebulae: what no spectrum confirms is a candidate."""
    made = []
    for r in rows(table):
        named = re.fullmatch(r"(.+?) *(\d+)", r["Name"])
        if named is None:
            continue  # "Mul Pre": a name with no number names nothing
        code, number_ = named.groups()
        name = ("PN St" if code == "St" else code), number_  # `St` alone may be Stock
        sizes = sorted((float(x) for x in re.findall(r"\d+(?:\.\d+)?", r["Size"])), reverse=True)
        sizes += [None, None]
        made.append(
            entry([name], degrees(r["RAJ2000"], r["DEJ2000"]), "PLANETARY_NEBULA",
                  "ledu2022", size=(sizes[0], sizes[1]),
                  candidate=None if r["Status"] in CONFIRMED else True)
        )  # fmt: skip
    return made


def galactic(text):
    """`G074.0-08.5` as it is written in a header: `G74.0-8.5`."""
    lon, sign, lat = re.fullmatch(r"G?(\d+\.\d)([+-])(\d+\.\d)", text).groups()
    return f"G{float(lon):.1f}{sign}{float(lat):.1f}"


def seen_in_light(page):
    """The remnants whose entry in Green's detailed listings has an `Optical` paragraph."""
    text = html.unescape(page).replace("\N{MINUS SIGN}", "-")
    parts = re.split(r'CLASS="TTR">(G\d+\.\d[+-]\d+\.\d)<', text)
    return {
        galactic(name)
        for name, body in zip(parts[1::2], parts[2::2], strict=True)
        if "<B>Optical:</B>" in body
    }


def _remnant_names(place, written):
    """Designations, the radio number first as people write it, and common name, out of Green's
    `Names`; one in brackets is of the region."""
    names, common = [], None
    for name in (n.strip() for n in written.split(",")):
        code = re.fullmatch(rf"({'|'.join(designation.REMNANT_CODES)}) ?(\d+)", name)
        if code:
            names.append(code.groups())
        elif catalogo.e_un_nome(name):
            common = common or name
    return [*names, ("SNR", place)], common


def remnants(table, optical):
    """Green's remnants seen in visible light: a radio one alone cannot be photographed."""
    made = []
    for r in rows(table):
        place = galactic(r["SNR"])
        if place not in optical:
            continue
        names, common = _remnant_names(place, r["Names"])
        made.append(
            entry(names, degrees(r["RAJ2000"], r["DEJ2000"]), "SUPERNOVA_REMNANT", "green2024",
                  size=(number(r["MajDiam"]), number(r["MinDiam"])), common_name=common)
        )  # fmt: skip
    return made


def by_hand():
    """The entries read one by one."""
    return [
        entry([name], sky, kind, source, size=size,
              common_name=HAND_NAMES.get(name))
        for name, kind, sky, size, source in BY_HAND
    ]  # fmt: skip


def cluster_designation(name):
    """`Collinder_121`, `Berkeley 004` as `("Cr", "121")`, `("Berkeley", "4")`; None: not ours."""
    read = designation.parse(name.replace("_", " "))
    return read if read and read[0] in CLUSTER_ORDER else None


def diameters(table):
    """Apparent diameter in arcmin by designation, from the Dias catalogue."""
    found = ((cluster_designation(r["Cluster"]), number(r["Diam"])) for r in rows(table))
    return {name: size for name, size in found if name and size}


def _cluster_names(row):
    """A cluster's older designations, NGC first. Two numbers of one list are two clusters: neither
    is taken, unless it is the row's own name."""
    order = CLUSTER_ORDER
    own = cluster_designation(row["Name"])
    found = {cluster_designation(n) for n in row["AllNames"].split(",")} - {None}
    codes = [code for code, _ in found]
    clear = [n for n in found if n == own or codes.count(n[0]) == 1]
    return sorted(clear, key=lambda n: (order.index(n[0]), n[1]))


def clusters(table, sizes):
    """Clusters Gaia confirms and that carry an older name; an open one only with a diameter
    measured by eye or on plates."""
    made = []
    for r in rows(table):
        names = _cluster_names(r)
        size = next((sizes[n] for n in names if n in sizes), None)
        if not names or r["Type"] not in CLUSTER_KINDS or (r["Type"] == "o" and size is None):
            continue
        sky = float(r["RA_ICRS"]), float(r["DE_ICRS"])
        away = round(float(r["dist50"]) * PARSEC_LY)
        new = entry(
            names, sky, CLUSTER_KINDS[r["Type"]], "hunt2024", size=(size, None), distance_ly=away
        )
        if size is not None:
            new["src"]["size_major_arcmin"] = "dias2002"
        made.append(new)
    return made


def common_names(text):
    """Stellarium's first name, without digits, of the objects of the catalogues added here."""
    names = {}
    for line in text.splitlines():
        found = re.match(r'(\S+) +(\S+) +_\("([^"]+)"\)', line)
        code = NAME_CODES.get(found[1]) if found else None
        if code and catalogo.e_un_nome(found[3]):
            number_ = galactic(found[2]) if code == "SNR" else found[2]
            names.setdefault((code, number_), found[3])
    return names


def planetary_sizes(main, diameter):
    """`[(designation or None, arcmin, degrees)]` from the Strasbourg-ESO catalogue. A limit is no
    size."""
    measured = {r["PNG"]: number(r["oDiam"]) for r in rows(diameter) if not r["l_oDiam"]}
    sizes = []
    for r in rows(main):
        old = re.fullmatch(r"(\d+)([+-]\d+) +(\d+)", r["PK"])
        size = measured.get(r["PNG"])
        if size:
            name = ("PK", f"{old[1]}{old[2]}.{old[3]}") if old else None
            place = degrees(r["_RA.icrs"], r["_DE.icrs"])
            sizes.append((name, round(size / SECONDS, 3), place))
    return sizes
