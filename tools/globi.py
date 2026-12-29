"""Builds the maps the Planner wraps on the bodies of the Solar system, and the names of the Moon.

    python tools/globi.py --sources <folder>

Run by hand, never by the app. The sources are fetched once in the folder (840 MB, nearly all of it
Mercury) and read from there afterwards; licences in `backend/astrolog/catalog/globes/NOTICE`.
Every map comes out alike: north up, longitude -180 on the left growing east, centric latitude."""

import argparse
import io
import json
import struct
import sys
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

from simbad import USER_AGENT

OUT = Path(__file__).resolve().parent.parent / "backend" / "astrolog" / "catalog" / "globes"
TIMEOUT_S = 1800
SVS = "https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720/"
USGS = "https://planetarymaps.usgs.gov/mosaic/"
OPAL = "https://archive.stsci.edu/missions/hlsp/opal/cycle32/jupiter/"
SCOPE = "https://www.solarsystemscope.com/textures/download/"
SOURCES = {
    "moon.tif": SVS + "lroc_color_poles_4k.tif",
    "mercury.tif": USGS + "Mercury_MESSENGER_MDIS_Basemap_MD3Color_Mosaic_Global_665m.tif",
    "mars.tif": USGS + "Mars_MGS_TES_Albedo_mosaic_global_7410m.tif",
    "jupiter.tif": OPAL
    + "hlsp_opal_hst_wfc3-uvis_jupiter-2025a_f395n-f502n-f631n_v1_globalmap.tif",
    "saturn.jpg": SCOPE + "2k_saturn.jpg",
    "rings.png": SCOPE + "2k_saturn_ring_alpha.png",
    "moon-names.zip": "https://asc-planetarynames-data.s3.us-west-2.amazonaws.com/"
    "MOON_nomenclature_center_pts.zip",
}
# Polar over equatorial radius of Jupiter: OPAL's latitudes are graphic. [C IAU WGCCRE 2015]
JUPITER_AXES = 66854 / 71492
# Hubble sees no further toward the poles, but dark and coloured noise.
JUPITER_SEEN_DEG = 77
# Where the Red Spot is looked for, and how much of a turn it may take.
SPOT_LATITUDES = (-28, -17)
SPOT_WIDTH_DEG = 12
# The features a click on the Moon may mean: round ones. A ridge or a chain of mountains is a line,
# and the circle of its length holds places that are not its own.
MOON_KINDS = (
    "Crater", "Mare", "Oceanus", "Sinus", "Lacus", "Palus", "Mons", "Promontorium", "Albedo",
)  # fmt: skip
# Mars as measured: albedo from its darkest to its brightest ground, tinted here. [M TES 1-99%]
MARS_ALBEDO = (0.09, 0.31)
MARS_DARK, MARS_BRIGHT = (0.33, 0.22, 0.17), (0.92, 0.66, 0.44)
QUALITY = 86


def fetch(folder: Path) -> None:
    """The sources not yet in the folder."""
    for name, url in SOURCES.items():
        if (folder / name).exists():
            continue
        print("scarico", name, file=sys.stderr)
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})  # noqa: S310
        with urllib.request.urlopen(request, timeout=TIMEOUT_S) as answer:  # noqa: S310
            (folder / name).write_bytes(answer.read())


def picture(path: Path, width: int) -> np.ndarray:
    """A colour map at twice as wide as high, 0 to 1."""
    with Image.open(path) as im:
        small = im.convert("RGB").resize((width, width // 2), Image.Resampling.LANCZOS)
    return np.asarray(small, dtype=float) / 255


def without_holes(a: np.ndarray, hole: np.ndarray) -> np.ndarray:
    """Holes take the mean of their row; a row all holes, the nearest row's that has something."""
    out = a.copy()
    seen = ~hole
    whole = np.flatnonzero(seen.mean(axis=1) > 0.5)
    means = {r: a[r][seen[r]].mean(axis=0) for r in whole}
    for r in range(len(a)):
        near = int(whole[np.argmin(np.abs(whole - r))])
        out[r][hole[r]] = means[near]
        if r != near:
            out[r] = means[near]
    return out


def mercury(path: Path) -> np.ndarray:
    """In grey: its colours are filters the eye does not have. Softened, as the eye sees it."""
    a = picture(path, 2048)
    grey = without_holes(a.mean(axis=2, keepdims=True), a.max(axis=2) < 0.02)
    low, high = np.percentile(grey, (0.5, 99.7))
    level = np.clip((grey - low) / (high - low), 0, 1) ** 0.7
    return np.repeat(0.22 + 0.68 * level, 3, axis=2) * np.array([1.0, 0.97, 0.93])


def mars(path: Path) -> np.ndarray:
    """The measured albedo with the planet's two colours."""
    with Image.open(path) as im:
        albedo = np.asarray(im, dtype=float)
    level = (albedo - MARS_ALBEDO[0]) / (MARS_ALBEDO[1] - MARS_ALBEDO[0])
    level = without_holes(np.clip(level, 0, 1)[..., None], (albedo <= 0.01) | (albedo >= 1))
    dark, bright = np.array(MARS_DARK), np.array(MARS_BRIGHT)
    tinted = Image.fromarray(np.uint8(255 * (dark + (bright - dark) * level)))
    return np.asarray(tinted.resize((2048, 1024), Image.Resampling.LANCZOS)) / 255


def jupiter(path: Path) -> np.ndarray:
    """Rows moved from graphic to centric latitude, columns turned until the Red Spot, that drifts,
    is at longitude 0: the app puts it where the settings say."""
    a = picture(path, 3600)
    height, width = a.shape[:2]
    latitude = 90 - (np.arange(height) + 0.5) / height * 180
    a = without_holes(a, (a.max(axis=2) < 0.06) | (np.abs(latitude) > JUPITER_SEEN_DEG)[:, None])
    graphic = np.degrees(np.arctan(np.tan(np.radians(latitude)) / JUPITER_AXES**2))
    a = a[np.clip(((90 - graphic) / 180 * height).astype(int), 0, height - 1)]
    top, bottom = ((90 - lat) / 180 * height for lat in reversed(SPOT_LATITUDES))
    red = (a[int(top) : int(bottom), :, 0] - a[int(top) : int(bottom), :, 2]).mean(axis=0)
    half = round(SPOT_WIDTH_DEG / 360 * width / 2)
    around = np.convolve(np.concatenate([red[-half:], red, red[:half]]), np.ones(2 * half + 1))
    spot = int(np.argmax(around[2 * half : 2 * half + width]))
    print(f"Macchia Rossa alla colonna {spot} di {width}", file=sys.stderr)
    turned = np.roll(a, width // 2 - spot, axis=1)
    small = Image.fromarray(np.uint8(255 * turned)).resize((2048, 1024), Image.Resampling.LANCZOS)
    return np.asarray(small) / 255


def rings(path: Path) -> Image.Image:
    """One line of the strip, from the inner edge outward: colour and how much light it stops."""
    with Image.open(path) as im:
        strip = im.convert("RGBA")
    return strip.crop((0, 60, strip.width, 61)).resize((1024, 1), Image.Resampling.BOX)


def moon_names(path: Path) -> list[list[object]]:
    """Name, latitude, longitude eastward from -180, diameter in km: the round features with
    a name of their own, without the lettered craters around them."""
    with zipfile.ZipFile(path) as z:
        table = z.read(next(n for n in z.namelist() if n.endswith(".dbf")))
    count, header, row = struct.unpack("<IHH", table[4:12])
    fields, at, offset = {}, 32, 1
    while table[at] != 0x0D:
        name = table[at : at + 11].split(b"\0")[0].decode()
        fields[name] = (offset, table[at + 16])
        offset += table[at + 16]
        at += 32

    def value(i: int, field: str) -> str:
        start, size = fields[field]
        begin = header + i * row + start
        return table[begin : begin + size].decode("utf-8", "replace").strip()

    out: list[list[object]] = []
    for i in range(count):
        name = value(i, "name")
        if not value(i, "type").startswith(MOON_KINDS) or name.startswith("Montes"):
            continue
        lon = (float(value(i, "center_lon")) + 180) % 360 - 180
        out.append([name, round(float(value(i, "center_lat")), 3), round(lon, 3),
                    round(float(value(i, "diameter")), 1)])  # fmt: skip
    return sorted(out, key=lambda r: str(r[0]))


def save(name: str, a: np.ndarray) -> None:
    """One map as WebP."""
    image = Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255 + 0.5))
    image.save(OUT / name, quality=QUALITY, method=6)


def main(argv: list[str]) -> int:
    """Everything again, from the sources in the folder."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    folder = parser.parse_args(argv).sources
    Image.MAX_IMAGE_PIXELS = None  # Mercury is 23040 x 11520, and the address is ours
    fetch(folder)
    OUT.mkdir(exist_ok=True)
    save("moon.webp", picture(folder / "moon.tif", 4096))
    save("mercury.webp", mercury(folder / "mercury.tif"))
    save("mars.webp", mars(folder / "mars.tif"))
    save("jupiter.webp", jupiter(folder / "jupiter.tif"))
    save("saturn.webp", picture(folder / "saturn.jpg", 1024))
    buffer = io.BytesIO()
    rings(folder / "rings.png").save(buffer, "PNG", optimize=True)
    (OUT / "rings.png").write_bytes(buffer.getvalue())
    names = moon_names(folder / "moon-names.zip")
    text = json.dumps(names, ensure_ascii=False, separators=(",", ":")).replace("],[", "],\n[")
    (OUT / "moon-names.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    for file in sorted(OUT.iterdir()):
        print(f"{file.name}\t{file.stat().st_size}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
