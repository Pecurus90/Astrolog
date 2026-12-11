"""The hours the pages read, written again when a frame leaves them or comes back (selezione.md,
"Le ore"): the same writers as the end of a stage round, without waiting for one."""

import sqlite3

from ..db.transaction import transaction
from ..pipeline import frame_judgments, frame_suggestions, night_measures
from ..spine import archive_criteria, gear_usage, typeless_folders


def rewrite(conn: sqlite3.Connection) -> None:
    """After the caller's transaction: each writer takes its own, as `group` does at its end."""
    with transaction(conn):
        gear_usage.write(conn)
        typeless_folders.write(conn)
    with transaction(conn):  # a writer between its reads would leave stale counts fresh
        archive_criteria.write(conn)
    night_measures.rebuild(conn)
    frame_judgments.rebuild(conn)  # a deleted frame votes in no median (#141)
    frame_suggestions.rebuild(conn)
