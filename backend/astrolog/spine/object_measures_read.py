"""An Archive row's measures, read: the sets `night_measures.py` wrote for it, its nights as the
groups, and its frames one by one. Nothing computed here."""

import sqlite3
from typing import Any

from ..pipeline.night_measures import JOINS
from . import counts, filters_used
from .night_measures_read import SERIES, SERIES_ORDER, SERIES_WHERE, filters, frame, sets
from .object_detail import frames_of


def object_measures(
    conn: sqlite3.Connection, row: dict[str, Any], scope: counts.Scope
) -> dict[str, Any]:
    """`row` is `archive.page`'s; `scope` one of its productions or of its panels, or all."""
    production = scope.production
    on_g, values = _where(row, scope)
    groups = conn.execute(_GROUPS.format(on_g=on_g), values).fetchall()
    rows = conn.execute(_MEASURES.format(on_g=on_g), values).fetchall()
    nights = conn.execute(_NIGHTS.format(on_g=on_g), values).fetchall()
    found = conn.execute(_FILTERS.format(on_g=on_g), values).fetchall()
    names = {r[_ID]: r[_NAME] for r in found if not r[_UNFILTERED]}
    series = _series(conn, row, scope, names)
    whole = next((g for g in groups if _is_whole(g)), None)
    # not written yet (a scan still running): every frame is still to be measured
    frames, pending = (len(series),) * 2 if whole is None else (whole[_FRAMES], whole[_PENDING])
    return {
        "key": row["key"],
        "frames": frames,
        "pending": pending,
        "one_production": production is not None or _productions(conn, row) <= 1,
        "groups": [
            {"key": str(night), "name": None, "night_date": date, "frames": n, "pending": left}
            for night, n, left, date in nights
        ],
        "filters": filters(found),
        "sets": sets(groups, rows, _NIGHT, _night_key, names),
        "series": series,
    }


# module level: mutmut upper-cases SQL and row keys in functions, and SQLite ignores case

_ID, _NAME, _NIGHT, _FILTER = "id", "name", "night_id", "filter_id"  # Measure group row keys.
_UNFILTERED, _FRAMES, _PENDING = "unfiltered", "frames", "pending"  # Measure group row keys.
# An Archive row's measure groups, `{on_g}` from `_where`.
_GROUPS = "SELECT * FROM object_measure_groups g WHERE {on_g}"
# An Archive row's written measure sets.
_MEASURES = "SELECT * FROM object_measures g WHERE {on_g}"
# The row's per-night groups over all filters, with the night date, in date order.
_NIGHTS = (
    "SELECT g.night_id, g.frames, g.pending, n.night_date FROM object_measure_groups g"
    " JOIN nights n ON n.id = g.night_id WHERE {on_g}"
    " AND g.filter_id IS NULL AND g.unfiltered = 0 ORDER BY n.night_date, g.night_id"
)
# The row's per-filter groups over all nights, with filter name and passband, unfiltered last.
_FILTERS = (
    "SELECT g.frames, g.unfiltered, x.id, x.name, x.passband FROM object_measure_groups g"  # noqa: S608 - ours
    " LEFT JOIN filters x ON x.id = g.filter_id WHERE {on_g}"
    " AND g.night_id IS NULL AND (g.filter_id IS NOT NULL OR g.unfiltered = 1)"
    f" ORDER BY g.unfiltered, {filters_used.order_by('x')}"
)


def _is_whole(g: sqlite3.Row) -> bool:
    """The object's set over every night and filter."""
    return g[_NIGHT] is None and g[_FILTER] is None and not g[_UNFILTERED]


def _night_key(g: sqlite3.Row) -> str | None:
    """A measure group's night id as text, None for a group over every night."""
    return None if g[_NIGHT] is None else str(g[_NIGHT])


def _owner(row: dict[str, Any]) -> tuple[int | None, str | None]:
    """(object id, mosaic key) owning a row's measures: the mosaic if it is one, else the object."""
    return (None, row["mosaic_key"]) if row["mosaic_key"] else (row["id"], None)


def _where(row: dict[str, Any], scope: counts.Scope) -> tuple[str, list[Any]]:
    """On `object_measures` or its groups, as `g`."""
    production = scope.production
    where = "g.object_id IS ? AND g.mosaic_key IS ? AND g.panel_id IS ? AND g.every_production = ?"
    values: list[Any] = [*_owner(row), scope.panel, int(production is None)]
    if production is not None:
        where += " AND g.optics_id IS ? AND g.camera_id IS ?"
        values += list(production)
    return where, values


def _productions(conn: sqlite3.Connection, row: dict[str, Any]) -> int:
    """How many productions (optics and camera) have a measure set for the whole row."""
    return conn.execute(
        "SELECT COUNT(*) FROM object_measure_groups WHERE object_id IS ? AND mosaic_key IS ?"
        " AND panel_id IS NULL AND every_production = 0 AND night_id IS NULL AND filter_id IS NULL"
        " AND unfiltered = 0",
        _owner(row),
    ).fetchone()[0]


def _series(
    conn: sqlite3.Connection,
    row: dict[str, Any],
    scope: counts.Scope,
    names: dict[int, str],
) -> list[dict[str, Any]]:
    """The row's frames one by one with their measures, with its night and its site's time zone."""
    narrowed, values = frames_of(row, scope)
    found = conn.execute(
        f"{SERIES}, s.timezone FROM frames f{JOINS}"
        " JOIN nights n ON n.id = f.night_id JOIN sites s ON s.id = n.site_id"
        f" WHERE {SERIES_WHERE}{narrowed} {SERIES_ORDER}",
        values,
    )
    return [frame(r, str(r["night_id"]), names, r["timezone"]) for r in found]
