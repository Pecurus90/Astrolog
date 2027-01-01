"""`frames.set_aside` from what the app did on the disk and the user's yes on frames left without
files (`gone.py`): after each gesture, and at `rewrite`, which sees files moved by hand."""

import sqlite3
from enum import StrEnum


class SetAside(StrEnum):
    """How a frame is set aside by the app: moved to the discard folder, or deleted."""

    MOVED = "moved"  # in "scartate": no file of the frame left outside
    DELETED = "deleted"  # or gone by itself, and the user said its hours go too


# Originals with a copy's file on the disk: not without files, here and in `gone.py`.
COPY_PRESENT = """
SELECT c.copy_of FROM frames AS c JOIN pipeline_files AS cp ON cp.frame_id = c.id
WHERE cp.state = 'present' AND c.copy_of IS NOT NULL
"""

# Deleted until a file of the frame comes back after (restored from the trash: its move row says
# where it is). Moved while a file went there and no present one is anywhere else.
_MARK = f"""
UPDATE frames SET set_aside = CASE
  WHEN EXISTS (SELECT 1 FROM selection_deletions AS d WHERE d.frame_id = frames.id
    AND NOT EXISTS (SELECT 1 FROM pipeline_files AS p WHERE p.frame_id = d.frame_id
      AND p.state = 'present' AND p.arrived_scan_id > d.scan_id)) THEN 'deleted'
  WHEN EXISTS (SELECT 1 FROM pipeline_frames AS fr JOIN declarations AS dc
      ON dc.entity_type = 'frame' AND dc.entity_key = fr.fingerprint AND dc.field = 'hours'
      WHERE fr.id = frames.id AND dc.value = 'drop')
    AND NOT EXISTS (SELECT 1 FROM pipeline_files AS p WHERE p.frame_id = frames.id
      AND p.state = 'present')
    AND frames.id NOT IN ({COPY_PRESENT}) THEN 'deleted'
  WHEN EXISTS (SELECT 1 FROM pipeline_files AS p JOIN selection_moves AS m ON m.file_id = p.id
      WHERE p.frame_id = frames.id)
    AND NOT EXISTS (SELECT 1 FROM pipeline_files AS p WHERE p.frame_id = frames.id
      AND p.state = 'present' AND p.id NOT IN (SELECT file_id FROM selection_moves))
    THEN 'moved'
END
WHERE id IN (SELECT frame_id FROM selection_deletions
  UNION SELECT p.frame_id FROM selection_moves AS m JOIN pipeline_files AS p ON p.id = m.file_id
  UNION SELECT fr.id FROM declarations AS dc JOIN pipeline_frames AS fr
    ON fr.fingerprint = dc.entity_key WHERE dc.entity_type = 'frame' AND dc.field = 'hours'
  UNION SELECT id FROM frames WHERE set_aside IS NOT NULL)
"""  # noqa: S608 - our constant


_ASIDE = "SELECT id, set_aside FROM frames WHERE set_aside IS NOT NULL"  # frames out, and how


def mark(conn: sqlite3.Connection) -> bool:
    """Caller's transaction. True: a frame left the hours, came back, or turned moved <-> deleted
    (a deleted one leaves the Misure's medians too, #141)."""
    before = set(conn.execute(_ASIDE).fetchall())
    conn.execute(_MARK)
    return set(conn.execute(_ASIDE).fetchall()) != before
