"""The street map under a satellite's strip (eventi.md): OpenStreetMap's tiles, brought only where
the user looks and kept on disk as their policy asks. Host fixed here, only tiles that exist."""

import time
from pathlib import Path

from . import sky_maps
from .sky_maps import Miss

# The door to the clock, that the tests replace.
_now = time.time

# Where a tile is; the app names itself when it asks.
# [C operations.osmfoundation.org/policies/tiles: "Use exactly" this address]
_TILE = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
# [C the same policy: "cache each tile for at least 7 days"] a month, as the sky's
KEPT_S = 30 * 86400
# How the log calls it: a tile's address says where the user lives, and the log is sent around.
_NAMED = "https://tile.openstreetmap.org"
# How near one may look: a country, a house. [T] no wider: a strip is a few hundred km
ZOOMS = range(5, 18)
# Who made the map, and the page to link. [C openstreetmap.org/copyright]
CREDIT = "\u00a9 OpenStreetMap contributors"
# What the credit links to. [C openstreetmap.org/copyright]
CREDIT_URL = "https://www.openstreetmap.org/copyright"


class Tiles:
    """The tiles on disk, asked again after a month; an old one stays when nobody answers."""

    def __init__(self, folder: Path) -> None:
        """Nothing is read or made until the first tile."""
        self.folder = folder
        self._store = sky_maps.Tiles(folder)

    def read(self, z: int, x: int, y: int) -> bytes | Miss:
        """A tile, from the disk or from OpenStreetMap, or why there is none."""
        # the zoom first: two to any number asked would fill the memory
        if z not in ZOOMS or not (0 <= x < 1 << z and 0 <= y < 1 << z):
            return Miss.NO_TILE
        path = f"{z}/{x}/{y}.png"
        file = self.folder / path
        old = None
        try:
            old = file.read_bytes()
            if _now() - file.stat().st_mtime < KEPT_S:
                return old
        except OSError:
            pass
        brought = self._store.bring(_TILE.format(z=z, x=x, y=y), file, path, _NAMED)
        return old if brought is Miss.UNREACHABLE and old is not None else brought
