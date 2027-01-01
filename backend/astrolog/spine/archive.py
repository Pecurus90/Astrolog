"""An Archive page: a row is a group of frames, a confirmed mosaic being one row. Rows and count
share one condition, and nothing from outside becomes SQL (`docs/domini/archivio.md`)."""

import json
import sqlite3
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from ..catalog.family import Family, family_sql, second_family_sql
from ..db import derived_fresh, idlist
from ..frame_type import FrameType
from . import counts, filters_used
from .archive_finished import FINISHED_ROWS
from .declarations import MOSAIC_FIELD, EntityType
from .object_answer import CATALOG, NAME
from .objects import NAME_COLUMNS, subjects_of, subjects_sql, together

# Rows say only who they are; hours are counted after the filter, or the count would pay for them.
# The `NOT IN` uses the partial index; `object_id IS NOT NULL` since one NULL in it fails them all.
_OBJECTS = f"""
SELECT 'o:' || o.id AS row_key, o.id, NULL AS mosaic_key, o.catalog_slug, {NAME_COLUMNS},
       e.constellation, e.type_code, e.common_name, c.catalog, c.designation, NULL AS panels
FROM objects o
LEFT JOIN catalog_entries e ON e.slug = o.catalog_slug
LEFT JOIN catalog_names c ON c.slug = o.catalog_slug AND c.is_primary = 1
WHERE (o.id NOT IN (SELECT f.object_id FROM frames f WHERE f.mosaic_key IS NOT NULL
                    AND {counts.COUNTED} AND f.object_id IS NOT NULL)
       AND o.id NOT IN (SELECT f.object_id FROM project_frames pf
                        JOIN frames f ON f.id = pf.frame_id
                        JOIN projects pj ON pj.id = pf.project_id WHERE pj.finished_at IS NULL))
   OR EXISTS (SELECT 1 FROM frames f WHERE f.object_id = o.id
              AND {counts.COUNTED} AND {counts.ALONE})"""  # noqa: S608 - constant fragments of the spine

# The user's target, slug or written name; as in `read_target`, a blank target is not one.
_SLUG, _NAME = f"substr(d.value, {len(CATALOG) + 1})", f"substr(d.value, {len(NAME) + 1})"
# SQL: the catalog slug of a declared mosaic target, NULL if it is a written name or blank.
OF_SLUG = f"CASE WHEN d.value LIKE '{CATALOG}%' AND TRIM({_SLUG}) <> '' THEN {_SLUG} END"
# SQL: the written name of a declared mosaic target, NULL if it is a slug or blank.
OF_NAME = f"CASE WHEN d.value LIKE '{NAME}%' AND TRIM({_NAME}) <> '' THEN {_NAME} END"

# Grouped first, so the answer is found by mosaic key on the `declarations` index. Constant
# fragments of the spine, hence the `noqa`.
_MOSAICS = f"""
SELECT 'm:' || g.mosaic_key AS row_key, NULL AS id, g.mosaic_key, t.slug AS catalog_slug,
       t.name AS primary_name, e.name AS catalog_name,
       e.constellation, e.type_code, e.common_name, c.catalog, c.designation, g.panels
FROM (SELECT f.mosaic_key, COUNT(DISTINCT f.panel_id) AS panels FROM frames f
      WHERE f.mosaic_key IS NOT NULL AND {counts.COUNTED}
      GROUP BY f.mosaic_key) g
LEFT JOIN (SELECT d.entity_key, d.field, {OF_SLUG} AS slug, {OF_NAME} AS name
           FROM declarations d
           WHERE d.entity_type = '{EntityType.MOSAIC}' AND d.field = '{MOSAIC_FIELD}') t
       ON t.entity_key = g.mosaic_key
LEFT JOIN catalog_entries e ON e.slug = t.slug
LEFT JOIN catalog_names c ON c.slug = t.slug AND c.is_primary = 1"""  # noqa: S608

# Archive rows counted live from the frames: objects alone plus confirmed mosaics, as `r`.
ROWS = f"({_OBJECTS} UNION ALL {_MOSAICS}) r"
# What a row says of itself, live in `ROWS` or written in `archive_rows` (ADR 0048).
ROW_COLUMNS = (
    "row_key", "id", "mosaic_key", "catalog_slug", "primary_name", "catalog_name",
    "constellation", "type_code", "common_name", "catalog", "designation", "panels",
)  # fmt: skip
# What a row counts of its frames: frames, seconds, untimed frames, latest night.
STAT_COLUMNS = ("frames", "integration_s", "untimed", "last_night")
# The row columns as a SELECT list on alias `r`.
BASE = ", ".join(f"r.{c}" for c in ROW_COLUMNS)
# The rows written by `archive_rows`, stats included, as `r`.
_WRITTEN = "archive_rows r"
# Narrowed, the written rows without their stats: those of the scope are counted.
_WRITTEN_BARE = f"(SELECT {', '.join(ROW_COLUMNS)} FROM archive_rows) r"  # noqa: S608
_WRITTEN_STATS = ", ".join(f"r.{c}" for c in STAT_COLUMNS)  # Written stats, SELECT list on `r`.


class Order(StrEnum):
    """How the archive list is sorted: by name, by hours, or by most recent night."""

    NAME = "name"
    HOURS = "hours"
    RECENT = "recent"


# By name is catalog then number, or `M 13` would follow `M 103`; `NOCASE` or `vdB` follows `WR`.
# The row key always closes, or two consecutive pages could repeat or skip a row.
ORDERS = {
    Order.NAME: (
        "ORDER BY (r.catalog_slug IS NULL), r.catalog COLLATE NOCASE,"
        " CAST(r.designation AS INTEGER), r.designation COLLATE NOCASE,"
        " r.primary_name COLLATE NOCASE, r.row_key"
    ),
    Order.HOURS: f"{counts.ORDER_BY_TIME}, r.row_key",
    # a row with no night goes last: it was never shot, or its frames do not say when
    Order.RECENT: "ORDER BY last_night IS NULL, last_night DESC, r.row_key",
}


class Form(StrEnum):
    """How many productions a row has, or whether it is a mosaic (sheet, "Produzioni")."""

    ONE = "one"
    SEVERAL = "several"
    MOSAIC = "mosaic"


# An object row's objects are itself, even without frames, or a catalog filter would lose it;
# panels are looked up only for a mosaic, elsewhere the search would find nothing new.
_ROW_FRAMES = f"{counts.COUNTED} AND {counts.of(counts.Subject.ROW)}"
# SQL: object `o2` is a panel of row `r`'s mosaic.
_IN_ROW_PANELS = (
    "r.mosaic_key IS NOT NULL AND o2.id IN (SELECT f.object_id FROM frames f"  # noqa: S608
    f" WHERE {counts.COUNTED} AND {counts.of(counts.Subject.MOSAIC)})"
)
# SQL: object `o2` is the row's own object or one of its mosaic's panels.
_ROW_OBJECTS = f"(o2.id = r.id OR ({_IN_ROW_PANELS}))"

# One frame is enough: the question is "what did I shoot in Ha", not "mostly in Ha". `{scope}`
# asks it of the frames the row counts: "Lum in 2025" is one frame, not one of each.
_WITH_FILTER = (
    "EXISTS (SELECT 1 FROM frames f JOIN filters x ON x.id = f.filter_id"  # noqa: S608
    f" WHERE {_ROW_FRAMES}{{scope}} AND x.name IN ({{marks}}))"
)
# Narrowed by period, site or gear, a row passes with a frame of its own in it; an object never
# shot has none, and goes.
_IN_SCOPE = f"EXISTS (SELECT 1 FROM frames f WHERE {_ROW_FRAMES}{{scope}})"  # noqa: S608
# For a mosaic, start from its frames (`CROSS JOIN` fixes the order), or SQLite would start from
# the chosen catalog's thousands of entries, for every mosaic.
_FROM_PANELS = (
    "r.mosaic_key IS NOT NULL AND EXISTS (SELECT 1 FROM frames f CROSS JOIN objects o2"  # noqa: S608
    f" CROSS JOIN {{table}} WHERE {counts.COUNTED}"
    " AND " + counts.of(counts.Subject.MOSAIC) +
    " AND o2.id = f.object_id AND {link} AND {column} IN ({marks}))"
)  # fmt: skip
# `catalog_names c2`: the panel table of `_FROM_PANELS` for the catalog criterion.
_NAMES = "catalog_names c2"
# `catalog_entries e2`: the panel table of `_FROM_PANELS` for constellation and type.
_ENTRIES = "catalog_entries e2"
_NAME_LINK = "c2.slug = o2.catalog_slug AND c2.is_primary = 1"  # `c2` to panel `o2`'s primary name
_ENTRY_LINK = "e2.slug = o2.catalog_slug"  # `e2` to panel object `o2`'s catalog entry
# (row column, panel table, panel link, panel column): the row's own value, or a panel's.
_ROW_OR_PANEL = {
    "catalogs": (("r.catalog", _NAMES, _NAME_LINK, "c2.catalog"),),
    "constellations": (("r.constellation", _ENTRIES, _ENTRY_LINK, "e2.constellation"),),
    "types": tuple(
        (said("r.type_code"), _ENTRIES, _ENTRY_LINK, said("e2.type_code"))
        for said in (family_sql, second_family_sql)
    ),
}
# How many optics and camera pairs the row's frames have, as `productions.py` groups them.
PAIR = "COALESCE(pg.optics_id, 0) || ':' || COALESCE(pg.camera_id, 0)"
# SQL: how many optics-camera pairs (`PAIR`) row `r`'s frames have, `{scope}` narrowing them.
PRODUCTIONS = (
    f"(SELECT COUNT(DISTINCT {PAIR})"  # noqa: S608
    f" FROM frames f LEFT JOIN rigs pg ON pg.id = f.rig_id WHERE {_ROW_FRAMES}{{scope}})"
)


class ProjectState(StrEnum):
    """Whether the row has a finished project (tavola v83, filter 'Progetto'): an open one has
    left the Archive."""

    FINISHED = "finished"
    NONE = "none"


# SQL: the row has a finished project.
_FINISHED = f"r.row_key IN ({FINISHED_ROWS})"
# SQL condition for each project state of the 'Progetto' filter.
PROJECT_STATES = {
    ProjectState.FINISHED: _FINISHED,
    ProjectState.NONE: f"NOT {_FINISHED}",
}

# SQL condition for each form: mosaic, one production, several; `{scope}` narrows the frames.
_FORMS = {
    Form.MOSAIC: "r.mosaic_key IS NOT NULL",
    Form.ONE: f"(r.mosaic_key IS NULL AND {PRODUCTIONS} = 1)",
    Form.SEVERAL: f"(r.mosaic_key IS NULL AND {PRODUCTIONS} > 1)",
}


# The latest night of the frames the row counts: the order "Piu' recenti".
_LAST_NIGHT = (
    "(SELECT MAX(n.night_date) FROM frames f JOIN nights n ON n.id = f.night_id"  # noqa: S608
    f" WHERE {_ROW_FRAMES}{{scope}}) AS last_night"
)


def _row_or_panel(field_name: str, chosen: tuple[str, ...]) -> tuple[str, list[Any]]:
    """SQL and values: the row's own catalog, constellation or type is chosen, or a panel's."""
    marks, parts = counts.marks(chosen), []
    for column, table, link, panel_column in _ROW_OR_PANEL[field_name]:
        panels = _FROM_PANELS.format(table=table, link=link, column=panel_column, marks=marks)
        parts.append(f"{column} IN ({marks}) OR ({panels})")
    return f"({' OR '.join(parts)})", [*chosen, *chosen] * len(parts)


def _forms(chosen: tuple[Form, ...], narrowed: str, values: list[Any]) -> tuple[str, list[Any]]:
    """Either form: each with its own sub-select, each with the scope's values."""
    parts, out = [], []
    for form in chosen:
        sql = _FORMS[Form(form)]
        parts.append(sql.format(scope=narrowed))
        out += values * sql.count("{scope}")
    return "(" + " OR ".join(parts) + ")", out


# ASCII only, as SQLite's `LOWER()`: half of a rule that lives on both sides.
_ASCII_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")

# SQL template: column `{}` lower case without spaces matches a `LIKE` pattern.
FOLDED = "REPLACE(LOWER({}), ' ', '') LIKE ? ESCAPE '\\'"
# Any name of object `{o}`, its own or its catalog's designations; the search bar asks it too.
NAMED = (
    "(EXISTS (SELECT 1 FROM object_names n WHERE n.object_id = {o}.id AND "  # noqa: S608
    + FOLDED.format("n.name") + ")"
    " OR EXISTS (SELECT 1 FROM catalog_names k WHERE k.slug = {o}.catalog_slug AND "
    + FOLDED.format("k.catalog || k.designation") + "))"
)  # fmt: skip
# SQL: row `r` matches the search text by a name of its objects, its own name or designation.
_SEARCHED = (
    "(EXISTS (SELECT 1 FROM objects o2 WHERE " + _ROW_OBJECTS +  # noqa: S608
    " AND " + NAMED.format(o="o2") + ")"
    " OR " + FOLDED.format("r.primary_name") +
    " OR EXISTS (SELECT 1 FROM catalog_names k WHERE k.slug = r.catalog_slug AND "
    + FOLDED.format("k.catalog || k.designation") + "))"
)  # fmt: skip
# SQL: row `r` is a mosaic so named, or holds an object so named; JSON lists of keys, of ids.
_NAMED_ROW = (
    "(r.mosaic_key IN (SELECT value FROM json_each(?)) OR EXISTS (SELECT 1 FROM objects o2"  # noqa: S608
    " WHERE " + _ROW_OBJECTS + " AND o2.id IN (SELECT value FROM json_each(?))))"
)
# A row's key, read as `key` and narrowed by `Criteria.key`: a mosaic's, else `objects.stable_key`.
_KEY = "COALESCE(r.mosaic_key, r.catalog_slug, r.primary_name, r.catalog_name)"


def plain(q: str | None) -> str:
    """The typed text as `FOLDED` folds a column: ASCII lower case, no spaces."""
    return (q or "").strip().translate(_ASCII_LOWER).replace(" ", "")


def folded(q: str | None) -> str | None:
    """The `LIKE` pattern for `FOLDED`; `None` for blanks, or `LIKE '%   %'` would find nothing.
    `%` and `_` are escaped: who types them is looking for those signs."""
    typed = plain(q)
    if not typed:
        return None
    return f"%{like_escaped(typed)}%"


def like_escaped(text: str) -> str:
    """For `LIKE ... ESCAPE '\\'`: `%` and `_` as letters."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _searching(q: str | None) -> tuple[str, list[str]]:
    """SQL and values of the text search over every name of the row; empty for a blank text."""
    pattern = folded(q)
    if pattern is None:
        return "", []
    return _SEARCHED, [pattern] * _SEARCHED.count("LIKE ?")


@dataclass(frozen=True)
class Named:
    """What a name found, as the search bar reads it (`search._named`): objects and mosaics."""

    objects: tuple[int, ...] = ()
    mosaics: tuple[str, ...] = ()


@dataclass(frozen=True)
class Criteria:
    """What the bar asks: q, key, catalogs, constellations, types, forms, projects ask the row;
    filters and `scope` its frames. Values of one field are either, fields hold together."""

    q: str | None = None
    key: str | None = None
    named: Named | None = None
    catalogs: tuple[str, ...] = ()
    constellations: tuple[str, ...] = ()
    types: tuple[Family, ...] = ()
    forms: tuple[Form, ...] = ()
    filters: tuple[str, ...] = ()
    projects: tuple[ProjectState, ...] = ()
    scope: counts.Scope = field(default_factory=counts.Scope)


def where(c: Criteria) -> tuple[str, list[Any]]:
    """The one rule a row passes by: the page, its count and every option's count ask it."""
    parts, values = ["1 = 1"], []
    searched, its_values = _searching(c.q)
    if searched:
        parts.append(searched)
        values += its_values
    if c.key:
        parts.append(f"{_KEY} = ?")
        values.append(c.key)
    if c.named is not None:
        parts.append(_NAMED_ROW)
        values += [json.dumps(c.named.mosaics), json.dumps(c.named.objects)]
    for name in ("catalogs", "constellations", "types"):
        chosen = getattr(c, name)
        if chosen:
            part, its_values = _row_or_panel(name, tuple(chosen))
            parts.append(part)
            values += its_values
    if c.projects:
        parts.append("(" + " OR ".join(PROJECT_STATES[ProjectState(p)] for p in c.projects) + ")")
    narrowed, scope_values = c.scope.sql
    if c.forms:
        part, its_values = _forms(c.forms, narrowed, scope_values)
        parts.append(part)
        values += its_values
    if narrowed:
        parts.append(_IN_SCOPE.format(scope=narrowed))
        values += scope_values
    if c.filters:
        parts.append(_WITH_FILTER.format(scope=narrowed, marks=counts.marks(c.filters)))
        values += [*scope_values, *c.filters]
    return " AND ".join(parts), values


def stats(narrowed: str) -> str:
    """Frames, hours, untimed and last night of the frames a row counts; the scope's values go
    four times."""
    return f"{counts.counts_on(counts.Subject.ROW, narrowed)}, {_LAST_NIGHT.format(scope=narrowed)}"


def _rows(conn: sqlite3.Connection) -> str:
    """The written rows while fresh, else counted from the frames (ADR 0048)."""
    return _WRITTEN if derived_fresh.is_fresh(conn) else ROWS


def page(
    conn: sqlite3.Connection,
    *,
    limit: int,
    offset: int,
    sort: Order = Order.NAME,
    **conditions: Any,
) -> tuple[list[dict[str, Any]], int]:
    """The rows and how many pass `Criteria(**conditions)`: the page decides on it whether another
    follows. Hours, and the order by hours, are the scope's."""
    order = ORDERS[sort]  # from a closed list: nothing from outside becomes `ORDER BY`
    criteria = Criteria(**conditions)
    cond, values = where(criteria)
    narrowed, scope_values = criteria.scope.sql
    source = _rows(conn)
    if source == _WRITTEN and narrowed:
        source = _WRITTEN_BARE
    counted = _WRITTEN_STATS if source == _WRITTEN else stats(narrowed)
    rows = conn.execute(
        f"SELECT {BASE}, {_KEY} AS key, {counted} FROM {source}"  # noqa: S608
        f" WHERE {cond} {order} LIMIT ? OFFSET ?",
        (*scope_values * 4, *values, limit, offset),
    )
    total = conn.execute(
        f"SELECT COUNT(*) FROM {_rows(conn)} WHERE {cond}",  # noqa: S608 - `where` are placeholders
        values,
    ).fetchone()[0]
    return [dict(r) for r in rows], total


def found(conn: sqlite3.Connection, **conditions: Any) -> dict[str, int]:
    """Objects and mosaics apart: the on-screen count does not call a mosaic an object."""
    cond, values = where(Criteria(**conditions))
    # `where` are placeholders, hence the `noqa`
    sql = (
        "SELECT COALESCE(SUM(r.mosaic_key IS NULL), 0), COALESCE(SUM(r.mosaic_key IS NOT NULL), 0)"  # noqa: S608
        f" FROM {_rows(conn)} WHERE {cond}"
    )
    n_objects, n_mosaics = conn.execute(sql, values).fetchone()
    return {"objects": n_objects, "mosaics": n_mosaics}


# Frames that belong to a row: an object's alone, or a mosaic's even on a panel without one.
SHOT = (
    f"{counts.COUNTED} AND (f.mosaic_key IS NOT NULL"
    " OR (f.object_id IS NOT NULL AND " + counts.ALONE + "))"
)
# The row a frame belongs to, as `ROWS` keys it.
ROW_OF_FRAME = (
    "CASE WHEN f.mosaic_key IS NOT NULL THEN 'm:' || f.mosaic_key ELSE 'o:' || f.object_id END"
)
# Frames, seconds, untimed and nights of every frame that belongs to a row, counted live.
TOTALS = (
    f"SELECT {counts.AGGREGATE}, {counts.UNTIMED}, COUNT(DISTINCT f.night_id) AS nights"  # noqa: S608
    f" FROM frames f WHERE {SHOT}"
)
# Light frames that no object and no mosaic took: unsolved, or solved on a sky with nothing named.
UNRESOLVED = (
    f"{counts.COUNTED} AND f.image_type = '{FrameType.LIGHT}'"
    " AND f.object_id IS NULL AND f.mosaic_key IS NULL"
)
# Frames, seconds and untimed of the unresolved frames, counted live.
LEFT = f"SELECT {counts.AGGREGATE}, {counts.UNTIMED} FROM frames f WHERE {UNRESOLVED}"  # noqa: S608
# The same, as `archive_rows.write` left them.
_WHOLE = "SELECT frames, integration_s, untimed, nights FROM archive_whole"
# Frames, seconds and untimed of the unresolved frames, as written in `archive_whole`.
_WRITTEN_LEFT = (
    "SELECT left_frames AS frames, left_integration_s AS integration_s, left_untimed AS untimed"
    " FROM archive_whole"
)
# Template: unresolved frames per filter, live or written, in filter order.
_LEFT_BY_FILTER = (
    "SELECT x.name, x.passband, {aggregate} FROM {source}"  # noqa: S608 - constants
    " JOIN filters x ON x.id = f.filter_id WHERE {where}"
    " {group} ORDER BY " + filters_used.order_by("x")
)
# Unresolved frames per filter, counted live from the frames.
_LIVE_LEFT_BY_FILTER = _LEFT_BY_FILTER.format(
    aggregate=f"{counts.AGGREGATE}, {counts.UNTIMED}",
    source="frames f",
    where=UNRESOLVED,
    group="GROUP BY x.id",
)
# Unresolved frames per filter, as `archive_rows.write` left them.
_WRITTEN_LEFT_BY_FILTER = _LEFT_BY_FILTER.format(
    aggregate="f.frames, f.integration_s, f.untimed", source="archive_row_filters f",
    where="f.row_key IS NULL", group="",
)  # fmt: skip


def totals(conn: sqlite3.Connection) -> dict[str, Any]:
    """The whole archive, whatever the bar asks: rows, mosaics among them, frames, nights."""
    rows = found(conn)
    frames = dict(conn.execute(_WHOLE if derived_fresh.is_fresh(conn) else TOTALS).fetchone())
    return {
        "rows": rows["objects"] + rows["mosaics"],
        "mosaics": rows["mosaics"],
        "frames": frames["frames"],
        "integration_s": frames["integration_s"],
        "untimed": frames["untimed"] or 0,
        "nights": frames["nights"],
    }


def unresolved(conn: sqlite3.Connection) -> dict[str, Any] | None:
    """The frames without an object, counted like a row, with filters; None if none."""
    written = derived_fresh.is_fresh(conn)
    head = dict(conn.execute(_WRITTEN_LEFT if written else LEFT).fetchone())
    if not head["frames"]:
        return None
    by_filter = conn.execute(_WRITTEN_LEFT_BY_FILTER if written else _LIVE_LEFT_BY_FILTER)
    return {**head, "filters": [dict(r) for r in by_filter]}


# By framing, with the centre `group` wrote, counted like every row, longest first.
_PANELS = f"""
SELECT f.mosaic_key, f.panel_id, p.ra_deg, p.dec_deg, {counts.AGGREGATE}, {counts.UNTIMED}
FROM frames f JOIN panels p ON p.id = f.panel_id
WHERE f.mosaic_key IN {{listed}} AND {counts.COUNTED}{{scope}}
GROUP BY f.mosaic_key, f.panel_id
{counts.ORDER_BY_TIME}, f.panel_id"""  # noqa: S608 - constant fragments, `listed` a placeholder
# The objects of each panel of the listed mosaics.
_PANEL_OBJECTS = subjects_sql("f.panel_id", where="AND f.mosaic_key IN {listed}")


def panels(
    conn: sqlite3.Connection, keys: list[str], scope: counts.Scope | None = None
) -> dict[Any, list[Any]]:
    """`{mosaic key: [panel]}`, two queries per page; no object, null `object`, no invented name.
    A `scope` keeps the panels shot in it, counted like their row."""
    if not keys:
        return {}  # the page of whoever has no mosaics, nearly all: no query
    with idlist.holding(conn, keys) as held:
        names = subjects_of(conn.execute(_PANEL_OBJECTS.format(listed=held)))
    narrowed, values = (scope or counts.Scope()).sql
    return idlist.grouped(
        conn,
        (_PANELS.format(listed="{listed}", scope=narrowed), values),
        keys,
        "mosaic_key",
        lambda r: {
            "id": r["panel_id"],
            "object": together(names.get(r["panel_id"], [])) or None,
            "ra_deg": r["ra_deg"],
            "dec_deg": r["dec_deg"],
            "frames": r["frames"],
            "integration_s": r["integration_s"],
            "untimed": r["untimed"],
        },
    )
