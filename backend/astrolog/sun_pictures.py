"""The Sun of today, photographed (sistema-solare.md, "Le immagini"): white light and H-alpha from
Helioviewer, asked at most once an hour and kept on disk, so the last one shows without network."""

import contextlib
import datetime as dt
import os
import threading
import urllib.parse
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from . import net
from .clock import iso_z

# The doors to the network, that the tests replace.
_fetch = net.fetch
_download = net.download

# The service's address.
_API = "https://api.helioviewer.org/v2/"
# The pictures come every few minutes and some hours late: nothing is lost by asking once an hour.
ASKED_EVERY = dt.timedelta(hours=1)
# After a failure the page's next try does not wait for the service again. [T]
SILENCE = dt.timedelta(minutes=1)
# A square that holds the disc and the prominences: its side in pixels and arcsec per pixel. [T]
SIDE_PX, _SCALE = 1024, 2
# The Sun's radius in the service's pictures, always as from one astronomical unit.
# [C SunPy constants: 959.63 arcsec at 1 au] [M both pictures: 960 px across]
_RADIUS_ARCSEC = 959.63
# How much of the picture's side the disc takes: diameter over side. [T]
DISC_FRACTION = 2 * _RADIUS_ARCSEC / (SIDE_PX * _SCALE)
_STAMP = "%Y%m%d%H%M%S"  # a picture's instant in its file's name
_SUFFIX, _PART = ".png", ".part"  # a picture's file, and one still coming
_KEPT = 2  # [T] the one before too: a page may have just been given its address
# How a PNG begins, or it is a page in its place.
_PNG = b"\x89PNG\r\n\x1a\n"  # [C PNG 3rd ed., 5.2]


class SunLight(StrEnum):
    """The two lights a Sun's picture is asked in."""

    WHITE = "white"
    HA = "ha"


@dataclass(frozen=True, slots=True)
class _Source:
    """A light at the service: its number there and the credit its observatory wants."""

    number: int
    credit: str


# Each light at the service. [C Helioviewer API v2, data sources: 18 HMI continuum, 94 GONG H-alpha]
SOURCES = {
    SunLight.WHITE: _Source(
        18, "Courtesy of NASA/SDO and the AIA, EVE, and HMI science teams \u00b7 Helioviewer"
    ),
    SunLight.HA: _Source(94, "GONG \u00b7 NISP/NSO/AURA/NSF, NOAA \u00b7 Helioviewer"),
}


@dataclass(frozen=True, slots=True)
class SunPicture:
    """A picture kept on disk and the instant it was taken."""

    file: Path
    at: dt.datetime


def _instant(file: Path) -> dt.datetime:
    """When it was taken, from its name."""
    return dt.datetime.strptime(file.stem, _STAMP).replace(tzinfo=dt.UTC)


class SunPictures:
    """The last picture of each light, brought when someone looks at the Sun."""

    def __init__(self, folder: Path) -> None:
        """Nothing is read or made until the first look."""
        self.folder = folder
        self._silent_until: dict[SunLight, dt.datetime] = {}
        self._lock = threading.Lock()

    def kept(self, light: SunLight) -> SunPicture | None:
        """The one on disk; None before the first."""
        files = _pictures(self.folder / light)
        return SunPicture(files[-1], _instant(files[-1])) if files else None

    def latest(self, light: SunLight, now: dt.datetime) -> SunPicture | None:
        """The last one, asked again after an hour; the kept one when the service does not answer,
        None when there is none either."""
        with self._lock:  # two pages looking at once ask once
            silent = light in self._silent_until and now < self._silent_until[light]
            if not silent and not self._asked_lately(light, now):
                # a minute at least, whatever comes of it; an answer then lasts its hour
                self._silent_until[light] = now + SILENCE
                self._bring(light, now)
            return self.kept(light)

    def _asked_lately(self, light: SunLight, now: dt.datetime) -> bool:
        """Within the hour, also by a run before this one: the kept file's own time says when. A
        clock set back asks again."""
        kept = self.kept(light)
        if kept is None:
            return False
        asked = dt.datetime.fromtimestamp(kept.file.stat().st_mtime, dt.UTC)
        return dt.timedelta() <= now - asked < ASKED_EVERY

    def _bring(self, light: SunLight, now: dt.datetime) -> None:
        """The service's closest picture to now, unless it is the kept one; nothing changes when it
        does not answer."""
        number = SOURCES[light].number
        found = net.ask(_fetch, f"{_API}getClosestImage/?date={iso_z(now)}&sourceId={number}")
        try:
            at = dt.datetime.fromisoformat(found["date"] + "+00:00")
        except (TypeError, KeyError, ValueError):  # no answer, or not the one it documents
            return
        file = self.folder / light / f"{at.strftime(_STAMP)}{_SUFFIX}"
        if not file.exists() and not _brought(number, at, file):
            return
        os.utime(file, (now.timestamp(), now.timestamp()))
        for old in _pictures(file.parent)[:-_KEPT]:
            with contextlib.suppress(OSError):  # being read, on Windows: the next time
                old.unlink()


def _pictures(folder: Path) -> list[Path]:
    """The kept ones, the oldest first; a file still coming is not one."""
    return sorted(folder.glob("*" + _SUFFIX))


def _brought(number: int, at: dt.datetime, file: Path) -> bool:
    """Whether the picture of that instant is now in `file`."""
    query = urllib.parse.urlencode({
        "date": iso_z(at), "imageScale": _SCALE, "layers": f"[{number},1,100]", "x0": 0, "y0": 0,
        "width": SIDE_PX, "height": SIDE_PX, "display": "true", "watermark": "false",
    })  # fmt: skip
    file.parent.mkdir(parents=True, exist_ok=True)
    part = file.with_suffix(_PART)
    try:
        if net.ask(lambda u: _picture(u, part), f"{_API}takeScreenshot/?{query}") is None:
            return False
        part.replace(file)
    finally:
        part.unlink(missing_ok=True)
    return True


def _picture(url: str, part: Path) -> Path:
    """The picture in `part`; a page in its place is as no answer."""
    _download(url, part, timeout_s=net.WATCHED_TIMEOUT_S)
    if not part.read_bytes().startswith(_PNG):
        raise ValueError
    return part
