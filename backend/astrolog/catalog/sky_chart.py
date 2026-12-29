"""The dome's fixed sky, shipped with the app (carta.md, "La cupola"): stars, constellation figures,
the ecliptic and the Milky Way. Made by `tools/cielo_cupola.py`, sources in its NOTICE."""

import hashlib
from enum import StrEnum
from functools import cache
from pathlib import Path

# The two files and their NOTICE.
FOLDER = Path(__file__).with_name("sky")


class SkyFile(StrEnum):
    """The two files of the fixed sky."""

    CHART = "chart.json"
    MILKY_WAY = "milky-way.png"


# Looked up, never joined from what a request says.
PATHS: dict[SkyFile, Path] = {file: FOLDER / file for file in SkyFile}


def read(file: SkyFile) -> bytes:
    """A file of the fixed sky, as shipped."""
    return PATHS[file].read_bytes()


@cache
def digest(path: Path) -> str:
    """The fingerprint of any file shipped with the app, by which a page knows it has it already:
    it changes only with the app."""
    return hashlib.sha256(path.read_bytes()).hexdigest()
