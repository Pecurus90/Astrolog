"""Which ASTAP the app solves with: the path in Settings, the variable, the search. One home for the
pipeline's run and for the warnings, or they would disagree on whether ASTAP is there."""

import os
import sqlite3
from pathlib import Path
from typing import Final

from . import astap
from .db import config
from .db.paths import data_root

# ASTAP without its star catalogue starts and recognises nothing: one word for the reason and for
# the `missing` line that warns before a whole scan.
NO_STAR_DATABASE: Final = astap.Reason.NO_STAR_DATABASE

# The word `GET /settings` lists among what is missing.
NO_SOLVER = "no_solver"


def declared_path(conn: sqlite3.Connection) -> str | None:
    """The path written in Settings; on a NAS (a data root) none: anyone on the LAN writes Settings,
    so only whoever starts the container picks the solver, with `ASTROLOG_ASTAP` (#95)."""
    return None if data_root() else config.read(conn).astap_path


def solver_path(conn: sqlite3.Connection) -> str | None:
    """The declared path wins over the automatic search."""
    return astap.find_exe(declared_path(conn))


def solver_where(conn: sqlite3.Connection) -> tuple[str | None, astap.Source | None]:
    """`(path, channel)`, so the user can say "not that one" (`astap.where_exe`)."""
    return astap.where_exe(declared_path(conn))


def solver_wrong_env(conn: sqlite3.Connection) -> str | None:
    """The variable that stops the run; a written preference beats it, so then none."""
    return None if declared_path(conn) else astap.wrong_env()


def databases_next_to(exe: str | Path | None) -> tuple[str, ...]:
    """The executable is passed because the question is also asked of a proposed one."""
    return astap.star_databases(exe)


def solver_found() -> tuple[str | None, astap.Source | None]:
    """What the search finds ignoring the preferences; why it only proposes: `api/settings`."""
    found = astap.where_exe(None)
    if found[0] is None and astap.wrong_env():
        # a wrong variable stops the run, not the proposal: adopted, the preference beats it
        found = astap.where_exe(None, {k: v for k, v in os.environ.items() if k != astap.ENV_EXE})
    return found
