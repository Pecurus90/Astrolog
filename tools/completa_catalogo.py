"""Completes the shipped catalogue with published tables, and rewrites the file.

    python tools/completa_catalogo.py --tables <folder> [--mirror <VizieR host>]

The tables are fetched once in the folder and read from there afterwards. Run by hand, never by the
app. It fills gaps and adds entries, it overwrites no value (docs/domini/catalogo.md)."""

import argparse
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

import arricchisci_catalogo as shipped
import catalogo
import catalogo_fonti as sources
from astrolog.units import angular_separation_deg
from simbad import USER_AGENT

VIZIER = "https://vizier.cds.unistra.fr"
TIMEOUT_S = 200
PAUSE_S = 1.0  # between two requests to a public service
# File name -> VizieR table and the columns asked; none: all of them.
TABLES = {
    "hickson": ("VII/213/groups", ()),
    "amateur-seen": ("J/A+A/666/A152/table1", ()),
    "amateur-waiting": ("J/A+A/666/A152/table2", ()),
    "remnants": ("VII/297/snrs", ()),
    "clusters": (
        "J/A+A/686/A42/clusters",
        ("Name", "AllNames", "Type", "RA_ICRS", "DE_ICRS", "dist50"),
    ),
    "diameters": ("B/ocl/clusters", ("Cluster", "Diam")),
    "planetary": ("V/84/main", ("PNG", "PK", "Name", "_RA.icrs", "_DE.icrs")),
    "planetary-diameters": ("V/84/diam", ()),
    "rcw": ("VII/216/rcw", ("RCW", "IDs")),
}
# Green's detailed listings, one page per stretch of the galactic plane.
GREEN = "https://www.mrao.cam.ac.uk/surveys/snrs/snrs.{}.html"
GREEN_PAGES = ("1stA", "1stB", "2nd", "3rd", "4thA", "4thB")
STELLARIUM = "https://raw.githubusercontent.com/Stellarium/stellarium/v26.3/nebulae/default/{}"
# What each source is, for the file's header.
VERSIONS = {
    "hickson": "VII/213", "amateur_nebulae": "J/A+A/666/A152", "remnants": "VII/297, 2024-10",
    "clusters": "J/A+A/686/A42", "cluster_diameters": "B/ocl", "planetary_diameters": "V/84",
    "planetary_names": "V/84", "gum": "VII/216", "unexplored_nebulae": "2005-12-19",
}  # fmt: skip

# The family of use of the types added, as the catalogue writes it.
KINDS = {
    "GALAXY_GROUP": "galaxy_cluster",
    "PLANETARY_NEBULA": "planetary",
    "SUPERNOVA_REMNANT": "supernova_remnant",
    "OPEN_CLUSTER": "star_cluster",
    "GLOBULAR_CLUSTER": "star_cluster",
    "NEBULA": "emission",
    "HII_REGION": "emission",
    "REFLECTION_NEBULA": "reflection",
}
SIZES = ("size_major_arcmin", "size_minor_arcmin")
# The same name further apart than this, or than the object itself, is not the same object.
SAME_PLACE_DEG = 0.5
SAME_NEBULA_DEG = 15 / 3600  # one planetary nebula measured twice
SAME_CELL_DEG = 2 / 60  # V/84 flags places known only to the arcminute


def fetch(url, file):
    """The page at `url`, kept in `file`: asked once."""
    if not file.exists():
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})  # noqa: S310
        with urllib.request.urlopen(request, timeout=TIMEOUT_S) as answer:  # noqa: S310
            file.write_bytes(answer.read())
        time.sleep(PAUSE_S)
    return file.read_text(encoding="utf-8", errors="replace")


def tables(folder, mirror):
    """Every table's text by name, and Green's pages joined under `optical`."""
    folder.mkdir(parents=True, exist_ok=True)
    found = {}
    for name, (source, columns) in TABLES.items():
        asked = [("-source", source), ("-out.max", "unlimited")]
        asked += [("-out", c) for c in columns] or [("-out.all", "")]
        url = f"{mirror}/viz-bin/asu-tsv?{urllib.parse.urlencode(asked)}"
        found[name] = fetch(url, folder / f"{name}.tsv")
    pages = [fetch(GREEN.format(p), folder / f"green-{p}.html") for p in GREEN_PAGES]
    names = fetch(STELLARIUM.format("names.dat"), folder / "names.dat")
    sky = fetch(STELLARIUM.format("catalog.txt"), folder / "catalog.txt")
    return {**found, "optical": "\n".join(pages), "names": names, "stellarium": sky}


def _place(entry):
    return entry["ra"], entry["dec"]


def _two_of_one_list(new, old):
    """Whether one catalogue numbers them apart: then they are two objects."""
    codes = {c for c, _ in new["n"]} & {c for c, _ in old["n"]}
    return any(
        {n for c, n in new["n"] if c == code}.isdisjoint(n for c, n in old["n"] if c == code)
        for code in codes
    )


def same_object(new, by_name):
    """Our entry with one of the new one's designations, near enough to be it; else None."""
    names = [f"{c} {n}" for c, n in new["n"]]
    names += [sources.SAME_REMNANT[n] for _, n in new["n"] if n in sources.SAME_REMNANT]
    for name in names:
        old = by_name.get(name.upper())
        if old is None or _two_of_one_list(new, old):
            continue
        reach = max(SAME_PLACE_DEG, (old.get("size_major_arcmin") or 0) / 60)
        if angular_separation_deg(*_place(new), *_place(old)) <= reach:
            return old
    return None


def join(old, new, by_name):
    """The new entry's free designations go to ours, and its values only where ours has none."""
    src = new.get("src") or {}
    for c, n in new["n"]:
        if f"{c} {n}".upper() not in by_name:
            old["n"].append([c, n])
            by_name[f"{c} {n}".upper()] = old
    filled = ["common_name", "distance_ly"]
    if old.get("size_major_arcmin") is None:
        filled += SIZES  # a minor axis alone would be of another ellipse
    for field in filled:
        if old.get(field) is None and new.get(field) is not None:
            old[field] = new[field]
            old.setdefault("src", {})[field] = src.get(field, src.get("_"))


def add(entries, found, constellation):
    """`(entries, counts)`: each found one joins the entry it names, or becomes one."""
    entries = [{**e, "n": [list(n) for n in e["n"]], "src": dict(e.get("src") or {})}
               for e in entries]  # fmt: skip
    by_name = {f"{c} {n}".upper(): e for e in entries for c, n in e["n"]}
    counts = Counter()
    for new in found:
        old, source = same_object(new, by_name), new["src"]["_"]
        if old is not None:
            join(old, new, by_name)
            counts[f"{source}: joined"] += 1
            continue
        free = [n for n in new["n"] if f"{n[0]} {n[1]}".upper() not in by_name]
        if new["n"][0] not in free:
            counts[f"{source}: name taken elsewhere"] += 1
            continue
        made = {**new, "n": free, "kind": KINDS[new["type_code"]],
                "constellation": constellation(*_place(new))}  # fmt: skip
        entries.append(made)
        by_name.update({f"{c} {n}".upper(): made for c, n in free})
        counts[f"{source}: added"] += 1
    return entries, counts


def _planetary_size(e, planetary):
    """The diameter of the planetary nebula with this entry's number, else of the one at its place:
    half of the catalogue's rows have no number of ours."""
    if e["type_code"] not in ("PLANETARY_NEBULA", "UNKNOWN"):
        return None
    names = [tuple(n) for n in e["n"]]
    for name, size, place in planetary:
        apart = angular_separation_deg(*place, *_place(e))
        if apart <= SAME_NEBULA_DEG or (name in names and apart <= SAME_PLACE_DEG):
            return size
    return None


def fill_sizes(entries, planetary, diameters):
    """Diameters for the entries without one; how many, by source."""
    counts = Counter()
    for e in entries:
        if e.get("size_major_arcmin") is not None:
            continue
        size = next((diameters[n] for n in map(tuple, e["n"]) if n in diameters), None)
        source = "dias2002"
        if size is None:
            size, source = _planetary_size(e, planetary), "acker1992"
        if size is not None:
            e["size_major_arcmin"], e["src"]["size_major_arcmin"] = size, source
            counts[f"{source}: size filled"] += 1
    return counts


def _this_planetary(pk, cell, place, entries):
    """The entry with this PK number, or at the place, or a little off it with a PK number that
    starts the same; None: we lack it."""
    near = [(angular_separation_deg(*place, *_place(e)), i) for i, e in enumerate(entries)]
    for apart, i in sorted(near):
        if apart > SAME_PLACE_DEG:
            return None
        numbers = [n for c, n in entries[i]["n"] if c == "PK"]
        alike = apart <= SAME_CELL_DEG and any(n.startswith(cell) for n in numbers)
        if apart <= SAME_NEBULA_DEG or alike or (pk and pk[1] in numbers):
            return entries[i]
    return None


def name_planetaries(entries, names):
    """The names in use on our planetary nebulae: main one where there was only the PK number, which
    nobody writes. How many."""
    counts = Counter()
    taken = {f"{c} {n}".upper() for e in entries for c, n in e["n"]}
    ours = [e for e in entries if e["type_code"] in ("PLANETARY_NEBULA", "UNKNOWN")
            or any(c == "PK" for c, _ in e["n"])]  # fmt: skip
    for (code, number), pk, cell, place in names:
        written = f"{code} {number}"
        e = _this_planetary(pk, cell, place, ours)
        if e is None or written.upper() in taken:
            counts["acker1992: name not used"] += 1
            continue
        taken.add(written.upper())
        counts["acker1992: named"] += 1
        if e["type_code"] == "STAR":  # Stellarium gives the central star's type
            e["type_code"], e["kind"] = "PLANETARY_NEBULA", "planetary"
            e["src"]["type_code"] = "acker1992"
            counts["acker1992: star to nebula"] += 1
        if e["n"][0][0] == "PK":
            e["n"].insert(0, [code, number])
            e["name"], e["src"]["name"] = written, "acker1992"
        else:
            e["n"].append([code, number])
    return counts


def name_gum(entries, names):
    """Gum's numbers on the RCW entries they are. How many."""
    by_name = {tuple(n): e for e in entries for n in e["n"]}
    counts = Counter()
    for gum, rcw in names.items():
        if rcw in by_name and gum not in by_name:
            by_name[rcw]["n"].append(list(gum))
            counts["rodgers1960: named"] += 1
    return counts


def named(found, names):
    """The found entries with Stellarium's name, the one the rest of the catalogue uses."""
    for e in found:
        name = next((names[n] for n in map(tuple, e["n"]) if n in names), None)
        if name:
            e["common_name"], e["src"]["common_name"] = name, "stellarium"
    return found


def complete(entries, texts, constellation):
    """The whole round over the tables' texts: `(entries, counts)`."""
    diameters = sources.diameters(texts["diameters"])
    found = [
        *sources.hickson(texts["hickson"]),
        *sources.remnants(texts["remnants"], sources.seen_in_light(texts["optical"])),
        *sources.clusters(texts["clusters"], diameters),
        *sources.amateur(texts["amateur-seen"]),
        *sources.amateur(texts["amateur-waiting"]),
        *sources.by_hand(),
        *sources.dwb(texts["stellarium"]),
    ]
    found = named(found, sources.common_names(texts["names"]))
    entries, counts = add(entries, found, constellation)
    # before the sizes: a star that is a nebula has one
    known = sources.pk_numbers(texts["stellarium"])
    counts += name_planetaries(entries, sources.planetary_names(texts["planetary"], known))
    counts += name_gum(entries, sources.gum(texts["rcw"]))
    counts += fill_sizes(
        entries,
        sources.planetary_sizes(texts["planetary"], texts["planetary-diameters"], known),
        diameters,
    )
    curated = json.loads(shipped.CORREZIONI.read_text(encoding="utf-8"))["correzioni"]
    entries, counts["corrections applied"] = catalogo.correggi(entries, curated)
    return sorted(entries, key=lambda e: e["slug"]), counts


def iau_constellation(ra, dec):
    """The three letters of the constellation at a place, from the IAU boundaries."""
    from astropy.coordinates import SkyCoord

    return str(SkyCoord(ra=ra, dec=dec, unit="deg").get_constellation(short_name=True))


def main(argv=None):
    """Fetches, completes, writes, and says what changed."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("--tables", type=Path, required=True)
    ask.add_argument("--mirror", default=VIZIER)
    asked = ask.parse_args(argv)

    path = shipped.catalogo_corrente()
    head, before = catalogo.leggi(path)
    texts = tables(asked.tables, asked.mirror)
    after, counts = complete(before, texts, iau_constellation)
    body = json.dumps(after, separators=(",", ":"), ensure_ascii=False).encode()
    print_of = hashlib.sha256(body).hexdigest()[:8]
    head["version"] = f"{head['version'].split('-')[0]}-{print_of}"
    head["sources"] = {**head["sources"], **VERSIONS}
    new = path.with_name(f"catalogo-{head['version']}.json")
    catalogo.scrivi(new, head, after)
    if new != path:
        path.unlink()  # two files in the folder are a fault

    old, now = catalogo.copertura(before), catalogo.copertura(after)
    print(f"{new.name}: {len(before)} -> {len(after)} entries")
    for field in ("size_major_arcmin", "common_name", "distance_ly", "candidate"):
        print(f"  {field:20} {old[field]:7} {now[field]:7}")
    for what, many in sorted(counts.items()):
        print(f"  {what:34} {many:5}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
