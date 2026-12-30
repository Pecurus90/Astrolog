"""The photographed sky (carta.md, ADR 0006, 0057): eight HiPS maps of the CDS, whose tiles stay on
disk only where the user has looked. Hosts fixed here, names only those a HiPS has."""

import contextlib
import os
import re
import threading
import time
import urllib.error
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from . import net

# The doors to the network and to the clock, that the tests replace.
_download = net.download
_clock = time.monotonic

# [T] all the maps together: 10 MB an object looked at closely, 70 in the dust's FITS
CEILING_BYTES = 2 * 1024**3
_ROOM = 0.9  # [T] share kept when the ceiling is passed: not one deletion per tile
SILENCE_S = 15  # [T] after a failure the other tiles do not wait their own timeout
# [T] a survey is published once and for all; a month in the browser, for good on our disk
KEPT_S = 30 * 86400
_HIPS = "https://alasky.cds.unistra.fr/"  # the CDS server all the maps are asked from


class SkyMap(StrEnum):
    """The maps to choose from, in the page's order (carta.md, "Mappe a scelta")."""

    DSS2 = "dss2"
    PANSTARRS = "panstarrs"
    HA = "ha"
    OIII = "oiii"
    SII = "sii"
    OHS = "ohs"
    HA_SOUTH = "ha_south"
    DUST = "dust"


class Miss(StrEnum):
    """Why a file is not given: the map has none there, or the CDS does not answer."""

    NO_TILE = "no_tile"
    UNREACHABLE = "map_unreachable"


@dataclass(frozen=True, slots=True)
class Look:
    """How Aladin Lite draws a map of measures: the values black and white, the curve between."""

    low: float
    high: float
    stretch: str  # as Aladin names it


@dataclass(frozen=True, slots=True)
class Source:
    """One map at the CDS: folder, deepest order, tile format, sky covered, credit, look."""

    folder: str
    order: int
    format: str  # as Aladin names it: jpeg, png, fits
    credit: str
    dec_min: float = -90.0  # [T] the sphere: no limit
    dec_max: float = 90.0  # [T] the sphere: no limit
    look: Look | None = None  # None: its tiles are pictures already

    @property
    def suffix(self) -> str:
        """The tiles' file extension."""
        return "jpg" if self.format == "jpeg" else self.format


# The narrowband survey's authors and licence, wanted beside the map (carta.md).
_NSNS = "Northern Sky Narrowband Survey, S. Ziegenbalg \u00b7 CC BY-NC-SA 4.0"
# [M CDS MocServer, four right ascensions] ends between -16.9 and -17.5: whole degree inside
_NSNS_SOUTH = -16.0
# The dust, as the survey stores it: its faintest and its brightest keep their greys.
# [M twelve fields: 2 is the darkest 1% near M 81, 2545 the brightest 1% in Cygnus]
_DUST = Look(0.0, 6000.0, "log")
# Where each map is and what it holds, in the page's order.
# [C each map's `properties` at the CDS: hips_order, hips_tile_format, obs_copyright]
SOURCES = {
    SkyMap.DSS2: Source("DSS/DSSColor", 9, "jpeg", "Digitized Sky Survey \u00b7 STScI/NASA, CDS"),
    # [M CDS MocServer, four right ascensions] it ends between -30.9 and -32.1
    SkyMap.PANSTARRS: Source(
        "Pan-STARRS/DR1/color-i-r-g", 11, "jpeg", "Pan-STARRS \u00b7 PS1 Science Consortium", -30.0
    ),
    SkyMap.HA: Source("simg.de/simg.de_P_NSNS_DR0_2_halpha8", 6, "png", _NSNS, _NSNS_SOUTH),
    SkyMap.OIII: Source("simg.de/simg.de_P_NSNS_DR0_2_oiii8", 6, "png", _NSNS, _NSNS_SOUTH),
    SkyMap.SII: Source("simg.de/simg.de_P_NSNS_DR0_2_sii8", 6, "png", _NSNS, _NSNS_SOUTH),
    SkyMap.OHS: Source("simg.de/simg.de_P_NSNS_DR0_2_ohs8", 6, "png", _NSNS, _NSNS_SOUTH),
    # [C its obs_description: "declinations less than +15 degrees"]
    SkyMap.HA_SOUTH: Source(
        "SHASSA-H3", 4, "jpeg", "SHASSA \u00b7 Swarthmore College", dec_max=15.0
    ),
    # its jpeg flatten the faint cirrus to a few greys: the measures instead
    SkyMap.DUST: Source(
        "WSSA", 7, "fits", "WISE 12 \u00b5m \u00b7 Meisner & Finkbeiner 2014", look=_DUST
    ),
}

# Tiles in one folder. [C IVOA HiPS 1.0, 4.1: NorderK/DirD/NpixN, D = (N / 10000) * 10000]
_PER_FOLDER = 10_000
# A tile's path, or the preview of a whole order. [C IVOA HiPS 1.0, 4.1 and 4.3.2]
_TILE = re.compile(
    r"Norder(?P<k>\d{1,2})/(?:Allsky|Dir(?P<d>\d{1,9})/Npix(?P<n>\d{1,9}))\.(?P<ext>jpg|png|fits)"
)
_CARD = "properties"  # the map's own description, the first file Aladin asks
_COVERAGE = "Moc.fits"  # where the map has sky
_PART = ".part"  # a file still coming from the CDS
# How each file begins, or it is a hotel's login page. [C ISO/IEC 10918-1; PNG 3rd ed., 5.2; FITS
# 4.0, 4.4.1]
_BEGINS = {".jpg": b"\xff\xd8", ".png": b"\x89PNG\r\n\x1a\n", ".fits": b"SIMPLE"}


def covers(sky_map: SkyMap, dec_deg: float) -> bool:
    """Whether the map has sky at this declination."""
    source = SOURCES[sky_map]
    return source.dec_min <= dec_deg <= source.dec_max


def _is_tile(source: Source, path: str) -> bool:
    """A tile of this map: its format, an order it reaches, a cell that order has, its folder."""
    m = _TILE.fullmatch(path)
    if m is None or m["ext"] != source.suffix or int(m["k"]) > source.order:
        return False
    if m["n"] is None:
        return True
    cell = int(m["n"])
    cells = 12 * 4 ** int(m["k"])  # [C Gorski et al. 2005: a HEALPix sphere has 12 Nside^2 cells]
    return cell < cells and int(m["d"]) == cell // _PER_FOLDER * _PER_FOLDER


def address(sky_map: SkyMap, path: str) -> str | None:
    """Where the CDS keeps this file of the map; None when a HiPS has no such file."""
    source = SOURCES[sky_map]
    if path not in (_CARD, _COVERAGE) and not _is_tile(source, path):
        return None
    return f"{_HIPS}{source.folder}/{path}"


def _is_whole(file: Path, path: str) -> bool:
    """What arrived is what was asked, by its first bytes."""
    content = file.read_bytes()
    if path == _CARD:
        return bool(content) and not content.lstrip().startswith(b"<")
    return content.startswith(_BEGINS[Path(path).suffix])


class Tiles:
    """The maps' files on disk, brought the first time they are asked."""

    def __init__(self, folder: Path) -> None:
        """Nothing is read or made until the first file."""
        self.folder = folder
        self._silent_until = 0.0
        self._lock = threading.Lock()
        self._bytes: int | None = None  # what the folder holds; None: not counted yet

    def read(self, sky_map: SkyMap, path: str) -> bytes | Miss:
        """A file of the map, from the disk or from the CDS, or why there is none."""
        url = address(sky_map, path)
        if url is None:
            return Miss.NO_TILE
        file = self.folder / sky_map.value / path
        try:
            content = file.read_bytes()
            os.utime(file)  # seen now: the ceiling takes away the ones seen longest ago
        except OSError:
            return self.bring(url, file, path)
        return content

    def bring(self, url: str, file: Path, path: str, named: str | None = None) -> bytes | Miss:
        """From the CDS to the disk. In the silence after a failure only the map's card asks."""
        if path != _CARD and _clock() < self._silent_until:
            return Miss.UNREACHABLE
        file.parent.mkdir(parents=True, exist_ok=True)
        part = file.with_name(f"{file.name}.{threading.get_ident()}{_PART}")
        try:
            brought = net.ask(lambda u: _fetched(u, part, path), url, named)
            if brought is None:
                self._silent_until = _clock() + SILENCE_S
                return Miss.UNREACHABLE
            self._silent_until = 0.0
            if not brought:
                return Miss.NO_TILE
            content = part.read_bytes()
            with contextlib.suppress(OSError):  # not kept: asked again the next time
                part.replace(file)
        finally:
            part.unlink(missing_ok=True)
        self._keep_the_ceiling(len(content))
        return content

    def _keep_the_ceiling(self, added: int) -> None:
        """Counted once, then by what is written; past the ceiling the oldest seen go."""
        with self._lock:
            if self._bytes is not None:
                self._bytes += added
                if self._bytes <= CEILING_BYTES:
                    return
            seen = self._files()
            total = sum(s.st_size for _, s in seen)
            if total > CEILING_BYTES:
                for f, s in sorted(seen, key=lambda x: x[1].st_mtime):
                    with contextlib.suppress(OSError):  # in use, on Windows: the next one goes
                        f.unlink()
                        total -= s.st_size
                    if total <= CEILING_BYTES * _ROOM:
                        break
            self._bytes = total

    def _files(self) -> list[tuple[Path, os.stat_result]]:
        """What is kept, with size and last look; a file still coming is another request's."""
        kept = (f for f in self.folder.rglob("*") if f.suffix != _PART and f.is_file())
        return [(f, f.stat()) for f in kept]


def _fetched(url: str, part: Path, path: str) -> bool:
    """Whether the CDS has the file, now in `part`. A 404 is an answer: no sky there."""
    try:
        _download(url, part, timeout_s=net.WATCHED_TIMEOUT_S)
    except urllib.error.HTTPError as err:
        if err.code == 404:
            return False
        raise
    if not _is_whole(part, path):  # a page in its place: as if the CDS did not answer
        raise ValueError
    return True
