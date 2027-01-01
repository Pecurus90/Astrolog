"""Frames whose files are in no registered folder any more (spina-scan.md, "Un file che sparisce"):
one question per object on their hours; the yes takes them out of every count."""

import json
import sqlite3
from dataclasses import dataclass

from ..db.replace_table import replace_rows
from ..db.transaction import transaction
from ..pipeline import night_measures, roots
from ..pipeline.changes import PASSING
from . import archive_criteria, counts, gear_usage, typeless_folders
from . import declarations as decl
from . import objects as obj

# Originals with a copy's file on the disk: not without files.
_COPY_PRESENT = """
SELECT c.copy_of FROM frames AS c JOIN pipeline_files AS cp ON cp.frame_id = c.id
WHERE cp.gone_scan_id IS NULL AND c.copy_of IS NOT NULL
"""

# Out of the hours: the user said so, and no file of the frame or of a copy came back.
_MARK = f"""
UPDATE frames SET set_aside = CASE
  WHEN EXISTS (SELECT 1 FROM pipeline_frames AS fr JOIN declarations AS dc
      ON dc.entity_type = '{decl.EntityType.FRAME}' AND dc.entity_key = fr.fingerprint
      AND dc.field = '{decl.FRAME_HOURS}'
      WHERE fr.id = frames.id AND dc.value = '{decl.HoursAnswer.DROP}')
    AND NOT EXISTS (SELECT 1 FROM pipeline_files AS p WHERE p.frame_id = frames.id
      AND p.gone_scan_id IS NULL)
    AND frames.id NOT IN ({_COPY_PRESENT}) THEN 'gone'
END
WHERE id IN (SELECT fr.id FROM declarations AS dc JOIN pipeline_frames AS fr
    ON fr.fingerprint = dc.entity_key WHERE dc.entity_type = '{decl.EntityType.FRAME}'
    AND dc.field = '{decl.FRAME_HOURS}'
  UNION SELECT id FROM frames WHERE set_aside IS NOT NULL)
"""  # noqa: S608 - constants of declarations

_OUT = "SELECT id FROM frames WHERE set_aside IS NOT NULL"  # The frames out of the hours.

_PASSING = ", ".join(f"'{why}'" for why in sorted(PASSING))  # Skips read again, as SQL text.

# The file name of a path with `/`, case ignored: of a receipt's list, and of a file's row.
_LISTED, _OWN = (
    f"lower(substr({path}, length(rtrim({path}, replace({path}, '/', ''))) + 1))"
    for path in ("j.value", "p.rel_path")
)

# Files a folder's last scan saw and did not read, by name: a lost frame may be one of them.
# `unnamed`: some are not named there (list cut, or just written: new with no row yet).
_UNREAD = f"""
latest AS (
  SELECT s.id, s.root_id, s.new, s.left_out, s.left_out_more FROM pipeline_scans AS s
  WHERE s.id IN (
    SELECT MAX(l.id) FROM pipeline_scans AS l JOIN pipeline_roots AS r ON r.id = l.root_id
    WHERE r.{roots.ACTIVE} AND l.finished = 1 AND l.reachable = 1 GROUP BY l.root_id)),
unread AS (
  SELECT {_LISTED} AS name FROM latest, json_each(latest.left_out, '$.online_only') AS j
  UNION SELECT {_LISTED} FROM latest, json_each(latest.left_out, '$.unlooked') AS j
  UNION SELECT {_OWN} FROM pipeline_files AS p
    JOIN pipeline_roots AS r ON r.id = p.root_id
    WHERE r.{roots.ACTIVE} AND p.gone_scan_id IS NULL AND p.frame_id IS NULL
    AND p.skip_reason IN ({_PASSING})),
unnamed AS (
  SELECT 1 FROM latest WHERE json_extract(latest.left_out_more, '$.online_only') > 0
  OR json_extract(latest.left_out_more, '$.unlooked') > 0
  OR latest.new > (SELECT COUNT(*) FROM pipeline_files AS p WHERE p.arrived_scan_id = latest.id))
"""  # noqa: S608 - constants of roots and changes

# A subfolder that does not open now and did before scan `s`: the file may be there. One closed
# already then (a NAS's service folders) does not hold the question for good.
_CLOSED = """
SELECT 1 FROM latest, json_each(latest.left_out, '$.unreachable') AS j
WHERE j.value NOT IN (SELECT b.value FROM json_each((
  SELECT w.left_out FROM pipeline_scans AS w WHERE w.root_id = latest.root_id
  AND w.finished = 1 AND w.reachable = 1 AND w.id < s.id
  AND (s.gesture IS NULL OR w.gesture IS NOT s.gesture)
  ORDER BY w.id DESC LIMIT 1), '$.unreachable') AS b)
"""

# Without a present file of its own or of a copy. Asked once every folder was read in the gesture
# that saw it go, or after; not for another disk under the folder (nothing of before found there).
_GONE = f"""
WITH lost AS (
  SELECT frame_id, MAX(gone_scan_id) AS scan_id FROM pipeline_files
  GROUP BY frame_id HAVING COUNT(gone_scan_id) = COUNT(*)),
{_UNREAD},
sure AS (
  SELECT s.id FROM pipeline_scans AS s WHERE s.id IN (SELECT scan_id FROM lost)
  AND NOT (s.volume_changed = 1 AND s.unchanged = 0)
  AND NOT EXISTS ({_CLOSED})
  AND NOT EXISTS (SELECT 1 FROM pipeline_roots AS r WHERE r.{roots.ACTIVE}
    AND NOT EXISTS (SELECT 1 FROM pipeline_scans AS l WHERE l.root_id = r.id
      AND l.finished = 1 AND l.reachable = 1 AND (l.id >= s.id OR l.gesture = s.gesture))))
SELECT f.id, dc.value FROM lost
JOIN frames AS f ON f.id = lost.frame_id
JOIN pipeline_frames AS fr ON fr.id = f.id
LEFT JOIN declarations AS dc ON dc.entity_type = '{decl.EntityType.FRAME}'
  AND dc.entity_key = fr.fingerprint AND dc.field = '{decl.FRAME_HOURS}'
WHERE f.asks_type = 0 AND ({counts.COUNTED} OR dc.value = '{decl.HoursAnswer.DROP}')
  AND f.id NOT IN ({_COPY_PRESENT})
  AND (dc.value IS NOT NULL OR (lost.scan_id IN (SELECT id FROM sure)
    AND NOT EXISTS (SELECT 1 FROM unnamed)
    AND NOT EXISTS (SELECT 1 FROM pipeline_files AS p WHERE p.frame_id = f.id
      AND {_OWN} IN (SELECT name FROM unread))))
"""  # noqa: S608 - constants of roots, counts and declarations

_COLUMNS = ("frame_id", "answer")  # Columns of the table of frames without files.

# The questions and answers: a later loss on the same object is a question of its own.
_GROUPS = f"""
SELECT g.answer, o.id, o.catalog_slug, {obj.NAME_COLUMNS}, {counts.AGGREGATE}, {counts.UNTIMED},
  json_group_array(DISTINCT f.local_night) AS nights
FROM gone_frames AS g JOIN frames AS f ON f.id = g.frame_id
LEFT JOIN objects AS o ON o.id = f.object_id
GROUP BY g.answer, o.id
"""  # noqa: S608 - constant fragments of the spine

# The fingerprints of one group's frames.
_PRINTS = """
SELECT fr.fingerprint FROM gone_frames AS g JOIN frames AS f ON f.id = g.frame_id
JOIN pipeline_frames AS fr ON fr.id = g.frame_id
WHERE g.answer IS ? AND f.object_id IS ?
"""


@dataclass
class GoneGroup:
    """The frames of one object left without files, by the answer they carry."""

    key: str
    object: str | None
    answer: str | None
    frames: int
    integration_s: float
    untimed: int
    nights: list[str]


def mark(conn: sqlite3.Connection) -> bool:
    """Caller's transaction. True: a frame left the hours or came back."""
    before = set(conn.execute(_OUT).fetchall())
    conn.execute(_MARK)
    return set(conn.execute(_OUT).fetchall()) != before


def rewrite(conn: sqlite3.Connection) -> None:
    """Which frames are out and which to ask, after a scan, a stage or an answer; the hours the
    pages read are written again only when a frame left them or came back."""
    with transaction(conn):
        recount = mark(conn)
        replace_rows(conn, "gone_frames", _COLUMNS, conn.execute(_GONE).fetchall())
    if recount:
        _recount(conn)


def _recount(conn: sqlite3.Connection) -> None:
    """The same writers as the end of a stage round, without waiting for one."""
    with transaction(conn):
        gear_usage.write(conn)
        typeless_folders.write(conn)
    with transaction(conn):  # a writer between its reads would leave stale counts fresh
        archive_criteria.write(conn)
    night_measures.rebuild(conn)


def _key(row: sqlite3.Row) -> str:
    """What one answers with: the answer it carries and the object's stable key, never a row id."""
    about = "" if row["id"] is None else obj.stable_key(row)
    return f"{row['answer'] or 'open'}:{about}"


def by_object(conn: sqlite3.Connection) -> list[GoneGroup]:
    """Open questions first, then the most frames."""
    groups = [
        GoneGroup(
            key=_key(r),
            object=obj.label(r) or None,  # no object: no name
            answer=r["answer"],
            frames=r["frames"],
            integration_s=r["integration_s"],
            untimed=r["untimed"],
            nights=sorted(n for n in json.loads(r["nights"]) if n),
        )
        for r in conn.execute(_GROUPS)
    ]
    return sorted(groups, key=lambda g: (g.answer is not None, -g.frames, g.key))


def answer(conn: sqlite3.Connection, key: str, said: decl.HoursAnswer, now: str) -> None:
    """Caller's transaction; the hours follow with `rewrite`. LookupError: no longer asked."""
    group = next((r for r in conn.execute(_GROUPS) if _key(r) == key), None)
    if group is None:
        raise LookupError(f"frame senza file {key}")
    for (print_,) in conn.execute(_PRINTS, (group["answer"], group["id"])).fetchall():
        decl.write_declaration(conn, decl.EntityType.FRAME, print_, decl.FRAME_HOURS, said, now)
