"""The diary of a saved night (notte-col-plugin.md par. 8): the same lines the control tower had,
for the setups that worked at the night's site."""

import sqlite3

from . import rigs, tower
from .tower import Entry

# The setups with news on the night's date, but those whose plan was for another site.
_SETUPS = (
    "SELECT DISTINCT x.setup_id FROM nights AS n JOIN (SELECT setup_id, night_date FROM"
    " announced_frames UNION SELECT setup_id, night_date FROM night_events) AS x"
    " ON x.night_date = n.night_date LEFT JOIN asked_plans AS p"
    " ON p.setup_id = x.setup_id AND p.night_date = n.night_date"
    " WHERE n.id = ? AND (p.site_id IS NULL OR p.site_id = n.site_id)"
)
# A night's date and its site's zone.
_NIGHT = (
    "SELECT n.night_date, s.timezone FROM nights AS n JOIN sites AS s ON s.id = n.site_id"
    " WHERE n.id = ?"
)


def of(
    conn: sqlite3.Connection, night_id: int
) -> tuple[str | None, dict[int, str], list[tuple[int, Entry]]] | None:
    """The site's zone, the living setups by name and their lines, the latest first; None: no such
    night."""
    night = conn.execute(_NIGHT, (night_id,)).fetchone()
    if night is None:
        return None
    names = rigs.titles(conn)
    setups = {r[0]: names[r[0]] for r in conn.execute(_SETUPS, (night_id,)) if r[0] in names}
    lines = [(s, e) for s in setups for e in tower.diary_of(conn, s, night["night_date"])]
    lines.sort(key=lambda x: x[1].at, reverse=True)
    return night["timezone"], setups, lines
