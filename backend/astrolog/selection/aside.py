"""`frames.set_aside` from what the app did on the disk (selezione.md, "Le ore"): written after each
Sposta, Riporta, Elimina, and at each `rewrite`, which sees what a scan found moved by hand."""

import sqlite3
from enum import StrEnum


class SetAside(StrEnum):
    """How a frame is set aside by the app: moved to the discard folder, or deleted."""

    MOVED = "moved"  # in "scartate": no file of the frame left outside
    DELETED = "deleted"


# Deleted until a file of the frame comes back after (restored from the trash: its move row says
# where it is). Moved while a file went there and no present one is anywhere else.
_MARK = """
UPDATE frames SET set_aside = CASE
  WHEN EXISTS (SELECT 1 FROM selection_deletions AS d WHERE d.frame_id = frames.id
    AND NOT EXISTS (SELECT 1 FROM pipeline_files AS p WHERE p.frame_id = d.frame_id
      AND p.state = 'present' AND p.arrived_scan_id > d.scan_id)) THEN 'deleted'
  WHEN EXISTS (SELECT 1 FROM pipeline_files AS p JOIN selection_moves AS m ON m.file_id = p.id
      WHERE p.frame_id = frames.id)
    AND NOT EXISTS (SELECT 1 FROM pipeline_files AS p WHERE p.frame_id = frames.id
      AND p.state = 'present' AND p.id NOT IN (SELECT file_id FROM selection_moves))
    THEN 'moved'
END
WHERE id IN (SELECT frame_id FROM selection_deletions
  UNION SELECT p.frame_id FROM selection_moves AS m JOIN pipeline_files AS p ON p.id = m.file_id
  UNION SELECT id FROM frames WHERE set_aside IS NOT NULL)
"""


_ASIDE = "SELECT id, set_aside FROM frames WHERE set_aside IS NOT NULL"  # frames out, and how


def mark(conn: sqlite3.Connection) -> bool:
    """Caller's transaction. True: a frame left the hours, came back, or turned moved <-> deleted
    (a deleted one leaves the Misure's medians too, #141)."""
    before = set(conn.execute(_ASIDE).fetchall())
    conn.execute(_MARK)
    return set(conn.execute(_ASIDE).fetchall()) != before
