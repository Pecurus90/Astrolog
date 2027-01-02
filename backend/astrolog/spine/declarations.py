"""User declarations and learned rules, read here too: several stages read them, and a stage may
not import another. A declaration hangs on a key that survives a reset, never a row id."""

import sqlite3
from collections.abc import Callable, Mapping
from enum import StrEnum
from typing import Any

from ..clock import now_iso
from ..db.declared import declared as declared  # the stages read it from here
from ..pipeline import filters as filter_words
from ..pipeline.filters import FORMS as FORMS
from ..pipeline.filters import StandardFilter as StandardFilter  # the spine reads the enum here
from ..pipeline.filters import filter_key as filter_key  # the spine reads the one list here
from ..pipeline.filters import meaning as meaning
from ..pipeline.filters import standard_of as standard_of
from ..site_of import COORDINATES as COORDINATES_ENTITY
from ..site_of import COORDINATES_SITE
from ..vocab.header_value import normalize_header_value
from ..vocab.instruments import InstrumentKind
from ..vocab.object_label import clean_object_name
from . import counts

# The kinds the spine creates from a header: without a rule, a renamed piece comes back doubled on
# the next night. `filter` and `object` stay out: they map a spelling, never merge two.
ALIAS_KINDS = (
    InstrumentKind.OPTICS,
    InstrumentKind.CAMERA,
    InstrumentKind.MOUNT,
    *counts.ON_THE_FRAME,
)


class UnknownTargetError(ValueError):
    """The answer points at a catalog entry that does not exist."""


class EntityType(StrEnum):
    """The words of the `declarations.entity_type` CHECK."""

    OBJECT = "object"
    RIG = "rig"
    INSTRUMENT = "instrument"
    NIGHT = "night"
    SESSION = "session"
    COORDINATES = COORDINATES_ENTITY  # site_of reads it below both pipelines
    # answers on a folder, keyed by its path
    FOLDER = "folder"
    # the target on frames with no name and no sky, keyed by the frame's fingerprint: the group's
    # key carries the night, which moves with home's zone
    FRAME = "frame"
    MOSAIC = "mosaic"
    # the gear the files leave out, keyed by the header signature (`spine/signature.py`)
    SIGNATURE = "signature"


def write_declaration(  # noqa: PLR0913
    conn: sqlite3.Connection,
    entity_type: EntityType,
    entity_key: str,
    field: str,
    value: Any,
    now: str | None = None,
) -> None:
    """The one home for writes that replace the value; rewriting updates it."""
    conn.execute(
        "INSERT INTO declarations(entity_type, entity_key, field, value, created_at)"
        " VALUES(?, ?, ?, ?, ?)"
        " ON CONFLICT(entity_type, entity_key, field) DO UPDATE SET value = excluded.value",
        (entity_type, entity_key, field, value, now or now_iso()),
    )


def forget(conn: sqlite3.Connection, entity_type: EntityType, entity_key: str, field: str) -> int:
    """How many went: the question opens again."""
    return conn.execute(
        "DELETE FROM declarations WHERE entity_type = ? AND entity_key = ? AND field = ?",
        (entity_type, entity_key, field),
    ).rowcount


def answer_key(kind: str, value: object) -> str:
    """A filter matches exact, case and blanks aside (ADR 0031): `Filter (2)` is not `Filter`.
    Instruments drop dots and ASCOM indexes (`normalize_header_value`)."""
    if kind == "filter":
        return filter_words.filter_key(str(value)) if value is not None else ""
    return normalize_header_value(value)


def alias_target(conn: sqlite3.Connection, kind: str, header_value: str) -> str | None:
    """`header_value` already keyed by `answer_key`."""
    row = conn.execute(
        "SELECT target_key FROM header_aliases WHERE kind = ? AND header_value = ?",
        (kind, header_value),
    ).fetchone()
    return None if row is None else row["target_key"]


class SpellingTakenError(ValueError):
    """That name is already a spelling of another filter of yours: the scan takes it there."""


def refuse_filter_key_taken(
    conn: sqlite3.Connection, name: str, filter_id: int | None = None
) -> None:
    """Two filters on one key (`Antlia 3nm`, `ANTLIA  3nm`) would split its frames: refused."""
    key = answer_key("filter", name)
    for row in conn.execute("SELECT id, name FROM filters WHERE id IS NOT ?", (filter_id,)):
        # the same name exactly: the unique index refuses it, as `name_taken`
        if row["name"] != name and answer_key("filter", row["name"]) == key:
            raise SpellingTakenError(f"{name} e' il tuo {row['name']}")


def filters_changed(conn: sqlite3.Connection, now: str | None = None) -> None:
    """A filter or a filter answer changed: the written names are read again (`resolve`)."""
    filter_words.refresh(conn, now or now_iso())


# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# Forgets every answer on a setup.
_FORGET_RIG = "DELETE FROM declarations WHERE entity_type = ? AND entity_key = ?"
# Forgets every header spelling tied to a filter.
_FORGET_FILTER = "DELETE FROM header_aliases WHERE kind = 'filter' AND target_key = ?"
# Points a kind's header spellings at a new name.
_RENAME = "UPDATE header_aliases SET target_key = ? WHERE kind = ? AND target_key = ?"


def forget_filter(conn: sqlite3.Connection, name: str, now: str | None = None) -> None:
    """The answers naming a filter that goes: its spellings are questions again."""
    conn.execute(_FORGET_FILTER, (name,))
    filters_changed(conn, now)


def instrument_name(conn: sqlite3.Connection, kind: InstrumentKind, raw: str | None) -> str | None:
    """Learned rule, else the name as written. `normalize` and the gear question both read it: two
    readings would propose a renamed piece's old name and give birth to a second one."""
    key = normalize_header_value(raw)
    return _named(raw, alias_target(conn, kind, key)) if key else None


def instrument_namer(
    conn: sqlite3.Connection,
) -> Callable[[InstrumentKind, str | None], str | None]:
    """`instrument_name` for many raw values: the camera and optics rules read in one query."""
    rules = {
        (r["kind"], r["header_value"]): r["target_key"]
        for r in conn.execute(
            "SELECT kind, header_value, target_key FROM header_aliases WHERE kind IN (?, ?)",
            (InstrumentKind.CAMERA, InstrumentKind.OPTICS),
        )
    }

    def name(kind: InstrumentKind, raw: str | None) -> str | None:
        key = normalize_header_value(raw)
        return _named(raw, rules.get((kind, key))) if key else None

    return name


def _named(raw: str | None, rule: str | None) -> str:
    """The name a rule gives a header value, else the value itself trimmed."""
    return rule or (raw or "").strip()


def instrument_names(
    conn: sqlite3.Connection, raws: Mapping[InstrumentKind, str | None]
) -> dict[InstrumentKind, str | None]:
    """`instrument_name` of one raw value per kind, the rules read in one query."""
    keys = {kind: key for kind, raw in raws.items() if (key := normalize_header_value(raw))}
    rules: dict[str, str] = {}
    if keys:
        pairs = ", ".join("(?, ?)" for _ in keys)  # segnaposto-ok: one pair per kind, not per frame
        # S608: only placeholders
        sql = (
            "SELECT kind, target_key FROM header_aliases"  # noqa: S608
            f" WHERE (kind, header_value) IN (VALUES {pairs})"
        )
        args = [v for pair in keys.items() for v in pair]
        rules = {r["kind"]: r["target_key"] for r in conn.execute(sql, args)}
    return {
        kind: _named(raw, rules.get(kind)) if kind in keys else None for kind, raw in raws.items()
    }


def instrument_id(conn: sqlite3.Connection, kind: InstrumentKind, name: str | None) -> int | None:
    """Here, not in `gear`: `rigs` needs it too, and `gear` imports `rigs`."""
    row = conn.execute(
        "SELECT id FROM instruments WHERE kind = ? AND name = ?", (kind, name)
    ).fetchone()
    return None if row is None else row["id"]


def instrument_ids(conn: sqlite3.Connection, names: Mapping[InstrumentKind, str]) -> dict[str, int]:
    """`instrument_id` of one name per kind, in one query; a kind with no piece is left out."""
    if not names:
        return {}
    pairs = ", ".join("(?, ?)" for _ in names)  # segnaposto-ok: one pair per kind, not per frame
    # S608: only placeholders
    sql = f"SELECT kind, id FROM instruments WHERE (kind, name) IN (VALUES {pairs})"  # noqa: S608
    args = [v for pair in names.items() for v in pair]
    return {r["kind"]: r["id"] for r in conn.execute(sql, args)}


def instrument_key(kind: InstrumentKind, name: str) -> str:
    """An instrument's declaration key: `kind|name`."""
    return f"{kind}|{name}"


# Camera fields the files can also tell: the user's word lives here, since the column is detected
# and the spine recomputes it.
CAMERA_SPECS = ("camera_type", "pixel_size_um", "width_px", "height_px", "cooled")


class CameraType(StrEnum):
    """The words of the `instruments.camera_type` CHECK: the sensor. What sat in front when the file
    is silent is the signature's answer (`spine/signature.py`)."""

    MONO = "mono"
    COLOR = "color"


# The field of each entity type's answer.
SIGNATURE_GEAR = "gear"
FRAME_OBJECT = "object"  # Field of a frame's answer on what object it shows.
FRAME_HOURS = "hours"  # Field of the answer on the hours of a frame left without files.
FRAME_FIELDS = frozenset({FRAME_OBJECT, FRAME_HOURS})  # Every answer a frame can carry.
MOSAIC_FIELD = "answer"  # Field of the user's answer on a proposed mosaic.
# Whether frames that do not say what file they are are a light or a calibration.
FOLDER_TYPE = "image_type"


class TypeAnswer(StrEnum):
    """The user's answer on frames that do not say their type: lights or calibration."""

    LIGHT = "light"
    CALIBRATION = "calibration"


class HoursAnswer(StrEnum):
    """The user's answer on the hours of frames left without files: out of the counts, or kept."""

    DROP = "drop"
    KEEP = "keep"


class MosaicAnswer(StrEnum):
    """A no is an answer, or accepting would silence a wrong proposal; a yes is written as the
    target (`object_answer.target_value`). Not in `mosaic`: proposals must not import geometry."""

    YES = "yes"
    NO = "no"


# The "not the same piece" answer on a camera: one field per other camera, its name in field and
# value, so it follows a rename or merge (`follow_not_same_as`).
NOT_SAME_AS = "not_same_as:"


def not_same_as(other_name: str) -> str:
    """The declaration field saying a camera is not the same piece as `other_name`."""
    return NOT_SAME_AS + other_name


def follow_not_same_as(conn: sqlite3.Connection, old_name: str, new_name: str) -> None:
    """Without it the pair would ask again under the new name. A no already pointing at the new
    name is kept, and the old one goes."""
    conn.execute(
        "UPDATE OR IGNORE declarations SET field = ?, value = ?"
        " WHERE entity_type = 'instrument' AND field = ?",
        (not_same_as(new_name), new_name, not_same_as(old_name)),
    )
    conn.execute(
        "DELETE FROM declarations WHERE entity_type = 'instrument' AND field = ?",
        (not_same_as(old_name),),
    )


def declare_instrument_spec(  # noqa: PLR0913
    conn: sqlite3.Connection,
    kind: InstrumentKind,
    name: str,
    field: str,
    value: Any,
    now: str | None = None,
) -> None:
    """Writes the user's value of one field on an instrument's card."""
    write_declaration(conn, EntityType.INSTRUMENT, instrument_key(kind, name), field, value, now)


def rig_key(optics_name: str | None, camera_name: str | None, focal_mm: float | None) -> str:
    """A setup's key by name: `optics|camera|focal mm`, blanks for the missing parts."""
    return f"{optics_name or ''}|{camera_name or ''}|{'' if focal_mm is None else focal_mm}"


def rig_key_parts(key: str) -> tuple[str | None, str | None, float | None] | None:
    """`None` when unreadable: a name with a bar in it makes more than three parts, and where to
    cut is not guessed."""
    parts = key.split("|")
    if len(parts) != 3:
        return None
    optics, camera, focal = parts
    return optics or None, camera or None, float(focal) if focal else None


# Answers keyed by a setup's or a filter's name (#125): one list, followed on rename and merge.
# Table -> the key columns it carries. The project's hours are derived but meet on a merge too.
_BOTH = ("rig_key", "filter_key")  # Both name keys: the setup's and the filter's.
# Answer tables keyed by name, each with the key columns it carries.
NAME_KEYED: dict[str, tuple[str, ...]] = {
    "projects": ("rig_key",),
    "solar_projects": ("rig_key",),
    "project_goals": ("filter_key",),
    "project_hours": ("filter_key",),
    "project_announced": ("filter_key",),
    "project_offer_answers": ("rig_key",),
    "rig_night": ("rig_key",),
    "rig_profile": ("rig_key",),
    "rig_filters": _BOTH,
    "night_plans": ("rig_key",),
}
# No key to collide: a rename requeues nothing, so every row follows at once.
# `project_offers` is not here: a merge would collide on its key, and `project_frames` rewrites it.
NAME_KEYED_DERIVED: dict[str, tuple[str, ...]] = {
    "announced_frames": ("filter_key",),
    "night_steps": ("rig_key",),
}


def renamed_rig_key(key: str, old_name: str, new_name: str) -> str | None:
    """The key with the piece renamed; `None` when the piece is not its optics or camera."""
    parts = rig_key_parts(key)
    if parts is None or old_name not in parts[:2]:
        return None
    optics, camera = (new_name if p == old_name else p for p in parts[:2])
    return rig_key(optics, camera, parts[2])


def name_keyed_rigs(conn: sqlite3.Connection) -> set[str]:
    """Every setup key that some name-keyed answer or derived row still uses."""
    tables = [t for t, cs in (NAME_KEYED | NAME_KEYED_DERIVED).items() if "rig_key" in cs]
    return {r[0] for t in tables for r in conn.execute(f"SELECT rig_key FROM {t}")}  # noqa: S608


def forget_rig(conn: sqlite3.Connection, key: str) -> None:
    """Every answer on a setup that goes: its card's declarations and what hangs on its key."""
    conn.execute(_FORGET_RIG, (EntityType.RIG, key))
    for table in (t for t, cs in (NAME_KEYED | NAME_KEYED_DERIVED).items() if "rig_key" in cs):
        conn.execute(f"DELETE FROM {table} WHERE rig_key = ?", (key,))  # noqa: S608


def follow_key(conn: sqlite3.Connection, column: str, old: str, new: str) -> None:
    """`column` is `rig_key` or `filter_key`. The kept key's own rows win, as for the name: a
    project merged onto a kept one goes, its goals with it."""
    if old == new:
        return
    for table in (t for t, cs in NAME_KEYED.items() if column in cs):
        conn.execute(f"UPDATE OR IGNORE {table} SET {column} = ? WHERE {column} = ?", (new, old))  # noqa: S608
        conn.execute(f"DELETE FROM {table} WHERE {column} = ?", (old,))  # noqa: S608
    for table in (t for t, cs in NAME_KEYED_DERIVED.items() if column in cs):
        conn.execute(f"UPDATE {table} SET {column} = ? WHERE {column} = ?", (new, old))  # noqa: S608


def follow_filter_key(conn: sqlite3.Connection, old_name: str, new_name: str) -> None:
    """Moves the answers keyed by a filter's name to its new name."""
    follow_key(
        conn, "filter_key", filter_words.filter_key(old_name), filter_words.filter_key(new_name)
    )


# A fact about the place, not a night, so it holds for nights to come: keyed by rounded coordinates
# (`place.coordinates_key`); read by `site_of.site_for_coordinates`, below both pipelines.


def declare_coordinates(
    conn: sqlite3.Connection, coordinates_key: str, site_name: str, now: str | None = None
) -> None:
    """The site's name, not its id: ids are reused. A rename carries it along
    (`follow_site_rename`); a deleted site leaves it hooking nothing, and the app asks again."""
    write_declaration(
        conn, EntityType.COORDINATES, coordinates_key, COORDINATES_SITE, site_name, now
    )


def follow_site_rename(conn: sqlite3.Connection, old_name: str, new_name: str) -> None:
    """A rename is another word, not another place (`domini/sito.md`)."""
    conn.execute(
        "UPDATE declarations SET value = ? WHERE entity_type = ? AND field = ? AND value = ?",
        (new_name, EntityType.COORDINATES, COORDINATES_SITE, old_name),
    )


def learn(
    conn: sqlite3.Connection,
    kind: str,
    header_value: str | None,
    target: str | StandardFilter,
    now: str | None = None,
) -> None:
    """Keyed once here, as the readers expect: a raw spelling would never match. A filter's
    target is your filter's name or a standard form; a standard spelling needs no answer."""
    if kind == "object":
        # cleaned of palette words as `identify` looks it up, here so write and read cannot diverge
        header_value = clean_object_name(header_value)
    key = answer_key(kind, header_value)
    if kind not in (*ALIAS_KINDS, "filter", "object") or not key:
        return
    if kind == "filter" and key in filter_words.FORMS:
        return  # the standard row carries it, through renames and merges (`filters.standard`)
    standard = target if isinstance(target, StandardFilter) else None
    conn.execute(
        "INSERT INTO header_aliases(kind, header_value, target_key, standard, created_at)"
        " VALUES(?, ?, ?, ?, ?) ON CONFLICT(kind, header_value)"
        " DO UPDATE SET target_key = excluded.target_key, standard = excluded.standard",
        (kind, key, None if standard else target, standard, now or now_iso()),
    )
    if kind == "filter":
        filters_changed(conn, now)


def rename(
    conn: sqlite3.Connection, kind: str, old_name: str, new_name: str, now: str | None = None
) -> None:
    """Unlike `learn`, the rules leading to the old name follow: a rule points at a name, and one
    left behind points at nobody. Rename and merge are the same gesture here."""
    learn(conn, kind, old_name, new_name, now)
    conn.execute(_RENAME, (new_name, kind, old_name))
    if kind == "filter":
        filters_changed(conn, now)
