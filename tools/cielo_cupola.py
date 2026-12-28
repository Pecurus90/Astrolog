"""Builds the fixed sky of the dome: stars, constellation figures, ecliptic, Milky Way.

    python tools/cielo_cupola.py --sources <folder>

Run by hand, never by the app. The three sources are fetched once in the folder (57 MB) and read
from there afterwards; sources and licences in `backend/astrolog/catalog/sky/NOTICE`."""

import argparse
import csv
import gzip
import json
import math
import os
import re
import sys
import urllib.request
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from simbad import USER_AGENT

OUT = Path(__file__).resolve().parent.parent / "backend" / "astrolog" / "catalog" / "sky"
TIMEOUT_S = 600
HYG = "https://codeberg.org/astronexus/hyg/media/branch/main/data/hyg/CURRENT/hyg_v44.csv.gz"
FIGURES = "https://raw.githubusercontent.com/Stellarium/stellarium/v26.3/skycultures/modern_iau/"
NASA = "https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004800/a004851/"
SOURCES = {
    "hyg_v44.csv.gz": HYG,
    "modern_iau.json": FIGURES + "index.json",
    "milkyway_2020_4k.exr": NASA + "milkyway_2020_4k.exr",
}
VERSION = "HYG 4.4, Stellarium 26.3 modern_iau, NASA SVS 4851"

MAG_LIMIT = 6.5  # [C carta.md, La cupola: HYG down to 6.5]
# Xi Ursae Majoris: HYG has it as two Gliese stars, without the HIP number the figure uses.
HD_OF_HIP = {"55203": "98231"}
OBLIQUITY_DEG = 84381.406 / 3600  # [C IAU 2006, J2000 mean obliquity 84381.406"]
ECLIPTIC_STEP_DEG = 5
WIDTH, HEIGHT = 1024, 512
# Black: the map's median, the sky away from the Milky Way. White: its brightest thousandth.
BLACK_PCT, WHITE_PCT = 50, 99.9
GAMMA = 1 / 2.2  # the linear map as a screen shows it

type Point = tuple[float, float]


def fetch(folder: Path) -> None:
    """Each source missing from the folder, from its public address."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, url in SOURCES.items():
        file = folder / name
        if file.exists():
            continue
        ask = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})  # noqa: S310
        with urllib.request.urlopen(ask, timeout=TIMEOUT_S) as reply:  # noqa: S310
            file.write_bytes(reply.read())


def place(row: dict[str, str]) -> Point:
    """A star's right ascension (HYG writes hours) and declination in degrees, to 4"."""
    return round(float(row["ra"]) * 15, 3) % 360, round(float(row["dec"]), 3)


def is_name(proper: str) -> bool:
    """A proper name, not a number ("96 G. Psc") nor a companion ("Alula Australis B")."""
    return bool(proper) and not re.search(r"\d|\s[A-Z]$", proper)


def stars(rows: Sequence[dict[str, str]]) -> dict[str, list]:
    """The stars the eye sees, the brightest first, a list per quantity; names by position."""
    seen = [r for r in rows if r["id"] != "0" and float(r["mag"]) <= MAG_LIMIT]  # 0: the Sun
    seen.sort(key=lambda r: (float(r["mag"]), int(r["id"])))
    places = [place(r) for r in seen]
    return {
        "ra_deg": [p[0] for p in places],
        "dec_deg": [p[1] for p in places],
        "magnitude": [round(float(r["mag"]), 2) for r in seen],
        "color_bv": [round(float(r["ci"]), 2) if r["ci"] else None for r in seen],
        "names": [
            {"star": i, "name": r["proper"]} for i, r in enumerate(seen) if is_name(r["proper"])
        ],
    }


def vector(p: Point) -> np.ndarray:
    """A sky position as a unit vector."""
    ra, dec = np.radians(p)
    return np.array([math.cos(dec) * math.cos(ra), math.cos(dec) * math.sin(ra), math.sin(dec)])


def middle(points: Sequence[Point]) -> Point:
    """The middle of some places on the sphere, across 0 hours and at the poles too."""
    x, y, z = sum((vector(p) for p in points), np.zeros(3))
    ra = math.degrees(math.atan2(y, x))
    return round(ra, 2) % 360, round(math.degrees(math.atan2(z, math.hypot(x, y))), 2)


def largest_piece(lines: Sequence[Sequence[int]]) -> set[int]:
    """The stars of the figure's largest connected piece: Serpens has two, with Ophiuchus
    between."""
    pieces: list[set[int]] = []
    for line in lines:
        joined = set(line).union(*(p for p in pieces if p & set(line)))
        pieces = [p for p in pieces if not p & set(line)] + [joined]
    return max(pieces, key=len)


def constellations(figures: Sequence[dict], rows: Sequence[dict[str, str]]) -> list[dict]:
    """The 88 figures: IAU code, where the name goes, brightest star, polylines."""
    by_hip = {int(r["hip"]): r for r in rows if r["hip"]}
    by_hd = {r["hd"]: r for r in rows if r["hd"]}
    by_hip |= {int(hip): by_hd[hd] for hip, hd in HD_OF_HIP.items()}
    out = []
    for figure in figures:
        lines = figure["lines"]
        ra, dec = middle([place(by_hip[h]) for h in sorted(largest_piece(lines))])
        out.append(
            {
                "code": figure["id"].split()[-1],
                "label_ra_deg": ra,
                "label_dec_deg": dec,
                "brightest": round(min(float(by_hip[h]["mag"]) for ln in lines for h in ln), 2),
                "lines": [[place(by_hip[h]) for h in line] for line in lines],
            }
        )
    return sorted(out, key=lambda c: c["code"])


def ecliptic() -> list[Point]:
    """The Sun's yearly path, a closed line on the J2000 sky."""
    out = []
    for lon in range(0, 360 + ECLIPTIC_STEP_DEG, ECLIPTIC_STEP_DEG):
        a, eps = math.radians(lon % 360), math.radians(OBLIQUITY_DEG)
        ra = math.degrees(math.atan2(math.sin(a) * math.cos(eps), math.cos(a))) % 360
        out.append((round(ra, 3), round(math.degrees(math.asin(math.sin(a) * math.sin(eps))), 3)))
    return out


def milky_way(light: np.ndarray) -> np.ndarray:
    """NASA's linear map as a grey picture: right ascension 0 to 360 from left to right, north on
    top. The map has 0 h in the middle and grows to the left."""
    rows, cols = light.shape
    small = light.reshape(HEIGHT, rows // HEIGHT, WIDTH, cols // WIDTH).mean(axis=(1, 3))
    turned = np.roll(small[:, ::-1], -WIDTH // 2, axis=1)
    black, white = np.percentile(turned, [BLACK_PCT, WHITE_PCT])
    return np.round(255 * np.clip((turned - black) / (white - black), 0, 1) ** GAMMA).astype("u1")


def main(argv: Sequence[str] | None = None) -> int:
    """Fetches what is missing and writes `chart.json` and `milky-way.png`."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    folder = parser.parse_args(argv).sources
    fetch(folder)
    os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"  # read by cv2 at import
    import cv2

    with gzip.open(folder / "hyg_v44.csv.gz", "rt", encoding="utf-8") as text:
        rows = list(csv.DictReader(text))
    figures = json.loads((folder / "modern_iau.json").read_text(encoding="utf-8"))
    chart = {
        "version": VERSION,
        "stars": stars(rows),
        "constellations": constellations(figures["constellations"], rows),
        "ecliptic": ecliptic(),
    }
    light = cv2.imread(str(folder / "milkyway_2020_4k.exr"), cv2.IMREAD_UNCHANGED)
    if light is None:
        print("this OpenCV cannot read OpenEXR: 4.13.0 does")
        return 1
    grey = milky_way(np.asarray(light).mean(axis=2))
    OUT.mkdir(exist_ok=True)
    text = json.dumps(chart, ensure_ascii=False, separators=(",", ":"))
    (OUT / "chart.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    cv2.imwrite(str(OUT / "milky-way.png"), grey, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print(f"{len(chart['stars']['ra_deg'])} stars, {len(chart['constellations'])} constellations")
    return 0


if __name__ == "__main__":
    sys.exit(main())
