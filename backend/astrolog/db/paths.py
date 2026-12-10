"""Environment variables are the only deploy configuration (`ASTROLOG_DATA_DIR=/data` in the
container), `platformdirs` the default. `ASTROLOG_DATA_ROOT` confines the FITS folders."""

import os
from pathlib import Path

from platformdirs import user_data_dir

APP_NAME = "AstroLog"  # folder name under the platform's user data directory


def data_dir() -> Path:
    """The app's data folder, created if missing: `ASTROLOG_DATA_DIR`, else the platform's."""
    override = os.environ.get("ASTROLOG_DATA_DIR")
    base = Path(override) if override else Path(user_data_dir(APP_NAME, appauthor=False))
    base.mkdir(parents=True, exist_ok=True)
    return base


def db_path() -> Path:
    """Path of the SQLite database file in the data folder."""
    return data_dir() / "astrolog.db"


def _subdir(name: str) -> Path:
    """A named folder inside the data folder, created if missing."""
    d = data_dir() / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def cache_dir() -> Path:
    """Folder of rebuildable files: ASTAP's results, downloaded orbits."""
    return _subdir("cache")


def log_dir() -> Path:
    """Folder of the app's log files."""
    return _subdir("log")


def data_root() -> str | None:
    """The canonical root the FITS folders must live under (the mounted volume on a NAS);
    None means no confinement, as on a desktop."""
    raw = os.environ.get("ASTROLOG_DATA_ROOT")
    if not raw:
        return None
    return os.path.realpath(os.path.normpath(raw))
