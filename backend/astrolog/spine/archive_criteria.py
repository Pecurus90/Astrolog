"""The Archive's ten criteria (archivio.md): each option counted by `archive.where`, the other
choices on; offered from two options up, or while one is chosen."""

import sqlite3
from dataclasses import replace
from enum import StrEnum
from typing import Any

from ..catalog.family import Family, family_sql, second_family_sql
from ..db import derived_fresh
from ..db.replace_table import replace_rows
from . import archive, archive_rows, counts, filters_used
from .archive import Criteria, Form, ProjectState


class Key(StrEnum):
    """In the sheet's order (Archivio.dc.html 133, 'Progetto' last since v83)."""

    YEAR = "year"
    TYPE = "type"
    CONSTELLATION = "constellation"
    FILTER = "filter"
    FORM = "form"
    SITE = "site"
    OPTICS = "optics"
    CAMERA = "camera"
    CATALOG = "catalog"
    PROJECT = "project"


# Asked of a frame of the row: one pass over the frames, by option and row (`_frame_counts`).
_ON_FRAMES = {Key.YEAR, Key.SITE, Key.OPTICS, Key.CAMERA, Key.FILTER}
# Field of `Criteria.scope` each period, site or gear key chooses.
_IN_SCOPE = {Key.YEAR: "years", Key.SITE: "sites", Key.OPTICS: "optics", Key.CAMERA: "cameras"}
# Field of `Criteria` each other key chooses.
_IN_CRITERIA = {
    Key.TYPE: "types",
    Key.CONSTELLATION: "constellations",
    Key.FILTER: "filters",
    Key.FORM: "forms",
    Key.CATALOG: "catalogs",
    Key.PROJECT: "projects",
}

# (value, label, order, owner, link) of what the frames carry: the small table that holds the
# value, and how a frame `f` reaches it.
_FRAME_FACTS = {
    Key.YEAR: (
        "substr(n.night_date, 1, 4)", "NULL", "1 DESC", "nights n", "f.night_id = n.id",
    ),
    Key.SITE: (
        "CAST(s.id AS TEXT)", "s.name", "s.name COLLATE NOCASE, s.id",
        "sites s JOIN nights n ON n.site_id = s.id", "f.night_id = n.id",
    ),
    Key.OPTICS: (
        "CAST(i.id AS TEXT)", "i.name", "i.name COLLATE NOCASE, i.id",
        "instruments i JOIN rigs g ON g.optics_id = i.id", "f.rig_id = g.id",
    ),
    Key.CAMERA: (
        "CAST(i.id AS TEXT)", "i.name", "i.name COLLATE NOCASE, i.id",
        "instruments i JOIN rigs g ON g.camera_id = i.id", "f.rig_id = g.id",
    ),
    Key.FILTER: (
        "x.name", "NULL", filters_used.order_by("x"), "filters x", "f.filter_id = x.id",
    ),
}  # fmt: skip

# The frames of the rows, one line per row, night, rig and filter: everything a frame-level
# option asks, read once for the ten criteria instead of once per criterion.
_SHOT_GROUPS = (
    f"shot AS MATERIALIZED (SELECT {archive.ROW_OF_FRAME} AS row_key,"  # noqa: S608 - constants
    f" f.night_id, f.rig_id, f.filter_id FROM frames f WHERE {archive.SHOT} GROUP BY 1, 2, 3, 4)"
)

# A row's own value, and its panels' for a mosaic, as `archive._row_or_panel` asks them. `CROSS
# JOIN` starts from the mosaics' frames, or SQLite walks every object's frames.
_PANEL_FRAMES = (
    "FROM frames f CROSS JOIN objects o2 ON o2.id = f.object_id {join}"
    f" WHERE f.mosaic_key IS NOT NULL AND {counts.COUNTED}"
)
# (row column, panel column, panel join) of what a row says of itself, per key.
_ROW_FACTS = {
    Key.CATALOG: ((
        "r.catalog", "c2.catalog",
        "JOIN catalog_names c2 ON c2.slug = o2.catalog_slug AND c2.is_primary = 1",
    ),),
    Key.CONSTELLATION: ((
        "r.constellation", "e2.constellation",
        "JOIN catalog_entries e2 ON e2.slug = o2.catalog_slug",
    ),),
    Key.TYPE: tuple(
        (said("r.type_code"), said("e2.type_code"),
         "JOIN catalog_entries e2 ON e2.slug = o2.catalog_slug")
        for said in (family_sql, second_family_sql)
    ),
}  # fmt: skip
# The Archive rows counted live from the frames, as `r`.
_ROWS = archive.ROWS


def _form(is_mosaic: str, made: str) -> str:
    """The form, as `archive._FORMS` says it; `made` (the productions) asked once."""
    return (
        f"CASE WHEN {is_mosaic} THEN '{Form.MOSAIC}' ELSE CASE MIN({made}, 2)"
        f" WHEN 1 THEN '{Form.ONE}' WHEN 2 THEN '{Form.SEVERAL}' END END"
    )


def choosing(criteria: Criteria, key: Key, values: tuple[str, ...]) -> Criteria:
    """`criteria` with `values` in place of what `key` chose: ids read as numbers."""
    if key in _IN_SCOPE:
        typed = values if key == Key.YEAR else tuple(int(v) for v in values)
        return replace(criteria, scope=replace(criteria.scope, **{_IN_SCOPE[key]: typed}))
    return replace(criteria, **{_IN_CRITERIA[key]: values})


def chosen_of(criteria: Criteria, key: Key) -> tuple[str, ...]:
    """The values `key` has chosen in `criteria`, as text."""
    if key in _IN_SCOPE:
        return tuple(str(v) for v in getattr(criteria.scope, _IN_SCOPE[key]))
    return tuple(str(v) for v in getattr(criteria, _IN_CRITERIA[key]))


def _frame_universe(conn: sqlite3.Connection, key: Key, written: bool) -> list[dict[str, Any]]:
    """From the small table: a value is held as soon as one frame of a row reaches it. `written`:
    the held values are `archive_options`', label and order still the small table's."""
    value, label, order, owner, link = _FRAME_FACTS[key]
    held = (
        f"{value} IN (SELECT a.value FROM archive_options a WHERE a.key = '{key}')"  # noqa: S608
        if written
        else f"EXISTS (SELECT 1 FROM frames f WHERE {link} AND {archive.SHOT})"  # noqa: S608
    )
    sql = (
        f"SELECT {value} AS value, {label} AS label FROM {owner}"  # noqa: S608 - constants
        f" WHERE {value} IS NOT NULL AND {held} GROUP BY 1 ORDER BY {order}"
    )
    return [dict(r) for r in conn.execute(sql)]


_A_MOSAIC = "substr(f.row_key, 1, 2) = 'm:'"  # the key `archive.ROW_OF_FRAME` gives a mosaic


def _frame_branch(key: Key, criteria: Criteria) -> tuple[str, list[Any]]:
    """Every option of a frame-level key, over `shot`: an option's frames of a row are the scope
    `where` would narrow to, so filter and form are asked of them, as `where` asks them."""
    value, _, _, owner, link = _FRAME_FACTS[key]
    others = choosing(criteria, key, ())
    narrowed, scope_values = others.scope.sql
    asked = others.filters if key != Key.FILTER else ()
    forms = others.forms if key != Key.FILTER else ()
    # a filter does not move the scope: the rest of `where` holds as it is
    rest = others if key == Key.FILTER else replace(others, filters=(), forms=())
    cond, values = archive.where(rest)
    with_filter = (
        f"f.filter_id IN (SELECT x.id FROM filters x WHERE x.name IN ({counts.marks(asked)}))"  # noqa: S608
        if asked
        else "1"
    )
    in_form = (
        f"{_form(_A_MOSAIC, f'COUNT(DISTINCT {archive.PAIR})')} IN ({counts.marks(forms)})"
        if forms
        else "1"
    )
    sql = (
        f"SELECT '{key}' AS key, value, COUNT(*) AS rows FROM (SELECT {value} AS value,"  # noqa: S608
        f" f.row_key, {in_form} AS in_form, MAX({with_filter}) AS with_filter"
        f" FROM {owner}, shot f LEFT JOIN rigs pg ON pg.id = f.rig_id"
        f" WHERE {link} AND {value} IS NOT NULL{narrowed}"
        f" AND f.row_key IN (SELECT r.row_key FROM {_ROWS} WHERE {cond})"
        f" GROUP BY 1, 2) WHERE with_filter AND in_form GROUP BY value"
    )
    return sql, [*forms, *asked, *scope_values, *values]


type Counted = dict[Key, dict[str, int]]


def _frame_counts(conn: sqlite3.Connection, criteria: Criteria, written: Counted | None) -> Counted:
    """The five frame-level keys in one statement, over the frames read once; a key with nothing
    else chosen reads `written` when there is one."""
    out: Counted = {key: {} for key in Key if key in _ON_FRAMES}
    asked = [k for k in out if written is None or choosing(criteria, k, ()) != Criteria()]
    if written is not None:
        out |= {k: written[k] for k in out if k not in asked}
    if not asked:
        return out
    branches = [_frame_branch(key, criteria) for key in asked]
    sql = f"WITH {_SHOT_GROUPS} " + " UNION ALL ".join(s for s, _ in branches)
    for key, value, rows in conn.execute(sql, [v for _, values in branches for v in values]):
        out[Key(key)][value] = rows
    return out


def _written(conn: sqlite3.Connection) -> Counted | None:
    """`archive_options` by key, or `None` if a write since has made it stale (ADR 0048)."""
    if not derived_fresh.is_fresh(conn):
        return None
    out: Counted = {key: {} for key in Key}
    for key, value, rows in conn.execute("SELECT key, value, rows FROM archive_options"):
        out[Key(key)][value] = rows
    return out


def write(conn: sqlite3.Connection) -> None:
    """Whole, nothing chosen, with `archive_rows`: after a round moving frames, rows or names,
    inside BEGIN IMMEDIATE (no writer between the reads). Frame-level value held by none: zero."""
    held = _frame_counts(conn, Criteria(), None)
    rows: list[tuple[str, str, int]] = []
    for key in Key:
        if key in _ON_FRAMES:
            universe = _frame_universe(conn, key, False)
            rows += [(key, o["value"], held[key].get(o["value"], 0)) for o in universe]
        else:
            rows += [(key, v, n) for v, n in _row_counts(conn, key, Criteria()).items()]
    replace_rows(conn, "archive_options", ("key", "value", "rows"), rows)
    archive_rows.write(conn)
    derived_fresh.mark_fresh(conn)


def _row_values(key: Key, criteria: Criteria) -> tuple[str, list[Any]]:
    """`(row_key, value)` of every row, for a row-level key; the form reads the scope."""
    if key == Key.FORM:
        narrowed, values = criteria.scope.sql
        form = _form("r.mosaic_key IS NOT NULL", archive.PRODUCTIONS.format(scope=narrowed))
        return f"SELECT r.row_key, {form} AS value FROM {_ROWS}", values  # noqa: S608
    if key == Key.PROJECT:
        finished, yes, no = archive.PROJECT_STATES[ProjectState.FINISHED], *ProjectState
        state = f"CASE WHEN {finished} THEN '{yes}' ELSE '{no}' END"
        return f"SELECT r.row_key, {state} AS value FROM {_ROWS}", []  # noqa: S608
    sql = " UNION ".join(
        f"SELECT r.row_key, {own} AS value FROM {_ROWS} UNION"  # noqa: S608 - constants
        f" SELECT 'm:' || f.mosaic_key, {panel} " + _PANEL_FRAMES.format(join=join)
        for own, panel, join in _ROW_FACTS[key]
    )
    return sql, []


def _row_counts(conn: sqlite3.Connection, key: Key, criteria: Criteria) -> dict[str, int]:
    """Every option of a row-level key in one query: rows passing the others, by their values."""
    others = choosing(criteria, key, ())
    cond, where_values = archive.where(others)
    facts, fact_values = _row_values(key, criteria)
    sql = (
        f"SELECT v.value, COUNT(DISTINCT r.row_key) FROM {_ROWS} JOIN ({facts}) v"  # noqa: S608
        f" ON v.row_key = r.row_key WHERE v.value IS NOT NULL AND {cond} GROUP BY v.value"
    )
    return dict(conn.execute(sql, [*fact_values, *where_values]).fetchall())


# Fixed option order of the keys with a closed vocabulary; the rest go by name.
_ORDERS: dict[Key, list[str]] = {
    Key.TYPE: list(Family), Key.FORM: list(Form), Key.PROJECT: list(ProjectState),
}  # fmt: skip


def _options(
    conn: sqlite3.Connection,
    key: Key,
    criteria: Criteria,
    on_frames: Counted,
    written: Counted | None,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """The options the archive holds, in order, and each one's rows under `criteria`."""
    if key in _ON_FRAMES:
        return _frame_universe(conn, key, written is not None), on_frames[key]
    held_rows = written[key] if written is not None else _row_counts(conn, key, Criteria())
    order: list[str] = _ORDERS.get(key, [])
    values = sorted(held_rows, key=lambda v: (order.index(v) if v in order else 0, v.casefold()))
    # nothing else chosen: the counts are what the archive holds, already asked
    alone = choosing(criteria, key, ()) == Criteria()
    rows = held_rows if alone else _row_counts(conn, key, criteria)
    return [{"value": v, "label": None} for v in values], rows


def offered(conn: sqlite3.Connection, criteria: Criteria) -> list[dict[str, Any]]:
    """`[{key, options: [{value, label, passband, rows, chosen}]}]`: a chosen option nobody holds
    stays listed, chosen, at zero, or it could not be taken off."""
    passbands = {r[0]: r[1] for r in conn.execute("SELECT name, passband FROM filters")}
    written = _written(conn)
    on_frames = _frame_counts(conn, criteria, written)
    out = []
    for key in Key:
        held, rows = _options(conn, key, criteria, on_frames, written)
        chosen = chosen_of(criteria, key)
        held_values = {o["value"] for o in held}
        listed = held + [{"value": v, "label": None} for v in chosen if v not in held_values]
        if len(listed) < 2 and not chosen:
            continue
        out.append(
            {
                "key": key,
                "options": [
                    {
                        **o,
                        "passband": passbands.get(o["value"]) if key == Key.FILTER else None,
                        "rows": rows.get(o["value"], 0),
                        "chosen": o["value"] in chosen,
                    }
                    for o in listed
                ],
            }
        )
    return out
