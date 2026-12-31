"""Everything the user said, in one file next to the database (ADR 0017): rewritten after every
write of theirs and after a scan that changed a folder's sample, offered back on a new database."""

import json
import logging
import os
import sqlite3
import threading
from dataclasses import fields
from pathlib import Path
from typing import Any, Final, NamedTuple

from .. import place
from ..clock import now_iso
from ..db import config, troubles
from ..db.transaction import transaction
from ..db.troubles import What
from ..pipeline import roots
from ..pipeline.recognise import SAMPLE_FILES
from ..research import report_issue, report_template
from ..selection import rewrite as selection_rewrite
from . import (
    declarations,
    gear,
    gear_usage,
    night_setup,
    previews,
    project_write,
    rig_filters,
    site_horizon,
    site_requeue,
    solar_projects,
)
from .night_steps import NightStep

log = logging.getLogger(__name__)

# Name of the answers file, next to the database.
FILE_NAME: Final = "risposte.json"
# The user's requests and the end of a scan both write the file, from different threads.
_WRITING = threading.Lock()
VERSION: Final = 1  # Format version of the answers file; another version is not read.

# The whole card (ADR 0021), in one home: a field added to the card travels without a second list.
# A camera's file-told fields are columns the next scan rewrites: the user's word is a declaration.
_INSTRUMENT = ("kind", *gear.INSTRUMENT_FIELDS)
# A site's columns in the file: place, sky, horizon, default.
_SITE = (
    "name", "latitude", "longitude", "coords_source", "elevation_m", "elevation_source",
    "sky_sqm", "sky_source",
    "sky_nights", "horizon_json", "horizon_file", "horizon_read", "horizon_at",
    "horizon_points_json", "horizon_points_file", "horizon_points_at", "horizon_margin_deg",
    "mpc_code", "is_default",
)  # fmt: skip
# "Keep Bortle b0" travels with its site: the class not wanted, or nothing
_SITES = (
    f"SELECT {', '.join('s.' + c for c in _SITE)}, d.bortle AS sky_dismissed FROM sites s"  # noqa: S608
    " LEFT JOIN site_sky_dismissed d ON d.site_id = s.id ORDER BY s.name"
)
# Not in the export: a declared solver path beats the search, and wrong elsewhere it stops it.
_STAYS_HERE: Final = config.SECRETS | {"astap_path"}
# A filter's columns in the file: name, maker, standard, band, colour and specs.
_FILTER = (
    "name", "brand", "model", "standard", "passband", "is_none", "color", *gear.FILTER_SPECS
)  # fmt: skip
# one shot per path: the one on disk, else the last gone (a shot back reuses its older row)
_SAMPLE = (
    "SELECT p.rel_path, s.fingerprint FROM pipeline_files p JOIN frames f ON f.id = p.frame_id"
    " JOIN pipeline_frames s ON s.id = f.id"
    " WHERE p.root_id = ? AND p.id = (SELECT q.id FROM pipeline_files q"
    "  JOIN frames g ON g.id = q.frame_id WHERE q.root_id = p.root_id AND q.rel_path = p.rel_path"
    "  ORDER BY q.state = 'present' DESC, q.id DESC LIMIT 1)"
    " ORDER BY p.rel_path LIMIT ?"
)
# Every scanned folder, retired ones included, with its saved sample.
_ROOTS = "SELECT id, path, name, retired_at, sample_json FROM pipeline_roots ORDER BY id"


# How a row of the file meets the one here.
_REPLACE = "REPLACE"
# Here the row of the database wins: an older file would bring a computer's dead key back (ADR
# 0055); a project of the Solar system equal to the file's keeps its number.
_LEFT_AS_THEY_ARE: Final = frozenset({"nina_computers", "solar_projects"})


class BackupError(ValueError):
    """The file is not a backup this app can read."""


def path_for(db_path: str | Path) -> Path:
    """The answers file beside a database file."""
    return Path(db_path).with_name(FILE_NAME)


def collect(
    conn: sqlite3.Connection, *, this_machine: bool, photos: Path | None = None
) -> dict[str, Any]:
    """Declared tables by stable keys; `this_machine=False`: no service keys, no solver path
    (ADR 0017). `photos`: the previews' folder, for an export carrying the photos themselves."""
    rows = lambda sql: [dict(r) for r in conn.execute(sql)]  # noqa: E731
    return {
        "version": VERSION,
        "written_at": now_iso(),
        "config": {
            r["key"]: r["value"]
            for r in conn.execute("SELECT key, value FROM config")
            if this_machine or r["key"] not in _STAYS_HERE
        },
        "sites": rows(_SITES),
        "folders": [_folder(conn, r) for r in conn.execute(_ROOTS)],
        "instruments": rows(
            f"SELECT {', '.join(_INSTRUMENT)} FROM instruments"  # noqa: S608 - constant columns
            " WHERE detected = 0 ORDER BY kind, name"
        ),
        "filters": [_filter(conn, r) for r in conn.execute("SELECT * FROM filters ORDER BY name")],
        "header_aliases": rows(
            "SELECT kind, header_value, target_key, standard FROM header_aliases"
            " ORDER BY kind, header_value"
        ),
        "declarations": rows(
            "SELECT entity_type, entity_key, field, value, created_at FROM declarations"
            " ORDER BY entity_type, entity_key, field"
        ),
        "camera_biases": rows(
            "SELECT camera, offset, bias_adu FROM pipeline_camera_bias ORDER BY camera, offset"
        ),
        **{
            table: rows(f"SELECT {', '.join(columns)} FROM {table} ORDER BY {', '.join(columns)}")  # noqa: S608
            for table, columns in _SELECTION
            if this_machine or table not in _KEYED  # keys, as the services': they stay here
        },
        "projects": _projects(conn),
        # the file beside the database names each photo, the export carries it
        "previews": previews.for_backup(conn, photos),
    }


def _folder(conn: sqlite3.Connection, row: sqlite3.Row) -> dict[str, Any]:
    """With the files that tell it apart on another machine; a folder not yet read keeps the
    sample it came back with."""
    sample = [list(r) for r in conn.execute(_SAMPLE, (row["id"], SAMPLE_FILES))]
    if not sample and row["sample_json"]:
        sample = json.loads(row["sample_json"])
    return {
        "root_path": row["path"],
        "name": row["name"],
        "retired_at": row["retired_at"],
        "sample": sample,
    }


def _filter(conn: sqlite3.Connection, row: sqlite3.Row) -> dict[str, Any]:
    """A filter for the file: its card fields and its bands."""
    bands = conn.execute(
        "SELECT band, width_nm FROM filter_bands WHERE filter_id = ? ORDER BY band", (row["id"],)
    )
    return {**{c: row[c] for c in _FILTER}, "bands": [dict(b) for b in bands]}


def write(conn: sqlite3.Connection, db_path: str | Path) -> None:
    """Whole and atomic: a crash mid-write leaves the previous file, never half of one. One writer
    at a time, read included: a scan's older read cannot land after the user's answer."""
    target = path_for(db_path)
    tmp = target.with_suffix(".tmp")
    with _WRITING:
        tmp.write_text(json_text(collect(conn, this_machine=True)), encoding="utf-8")
        os.replace(tmp, target)


def write_quietly(conn: sqlite3.Connection, db_path: str | Path) -> None:
    """After the user's answer is saved: a backup that cannot be written is logged, and the answer
    stands."""
    try:
        write(conn, db_path)
    except (OSError, sqlite3.Error):
        log.exception("backup delle risposte: il file non si e' potuto scrivere")
        troubles.note(conn, What.BACKUP, wrong=True)
    else:
        troubles.over(conn, What.BACKUP, "")


def write_if_new_sample(conn: sqlite3.Connection, db_path: str | Path) -> bool:
    """After a scan: rewritten only when a folder's sample is not the file's, so another machine
    recognises a folder read but never answered on. No file, or not a backup: left alone."""
    try:
        old = read(path_for(db_path))
    except BackupError:
        return False
    if old is None:
        return False
    saved = {f["root_path"]: f["sample"] for f in old.get("folders", [])}
    rows = conn.execute(_ROOTS).fetchall()
    if all(saved.get(r["path"]) == _folder(conn, r)["sample"] for r in rows):
        return False
    write_quietly(conn, db_path)
    return True


def json_text(data: dict[str, Any]) -> str:
    """The backup as JSON text, non-ASCII letters kept."""
    return json.dumps(data, ensure_ascii=False)


def checked(data: object) -> dict[str, Any]:
    """The data itself if it is a backup of this version; otherwise raises `BackupError`."""
    if not isinstance(data, dict) or data.get("version") != VERSION:
        raise BackupError("non e' un file di risposte di questa versione")
    return data


def load(text: str) -> dict[str, Any]:
    """A backup parsed from JSON text; text that is not one raises `BackupError`."""
    try:
        return checked(json.loads(text))
    except ValueError as e:
        raise BackupError("non e' un file di risposte") from e


def read(path: Path) -> dict[str, Any] | None:
    """`None` when there is no file; a file that is not a backup raises."""
    if not path.exists():
        return None
    return load(path.read_text(encoding="utf-8"))


def has_answers(data: dict[str, Any]) -> bool:
    """Whether the backup holds at least one answer of any kind."""
    return any(data.get(k) for k in _ANSWERS)


# Sections of the file that hold answers: any one filled makes a backup worth offering.
_ANSWERS: Final = (
    "config", "sites", "folders", "instruments", "filters", "header_aliases", "declarations",
    "camera_biases", "previews", "selection_rules", "selection_formulas", "projects",
    "project_offer_answers", "nina_camera_start", "nina_computers", "rig_night", "rig_filters",
    "register_notes", "report_template", "report_issues", "push_devices", "phones",
    "solar_projects",
)  # fmt: skip


# Sections the offer counts together as answers; the others have a number of their own, or none.
_COUNTED: Final = (
    "declarations", "header_aliases", "camera_biases", "selection_rules", "selection_formulas",
    "projects", "project_offer_answers", "nina_camera_start", "nina_computers", "rig_night",
    "rig_filters", "register_notes", "report_template", "report_issues", "push_devices",
    "phones", "solar_projects",
)  # fmt: skip


def summary(data: dict[str, Any]) -> dict[str, Any]:
    """What the offer says: when, and how many of each."""
    return {
        "written_at": data.get("written_at"),
        "sites": len(data.get("sites", [])),
        "folders": len(data.get("folders", [])),
        "instruments": len(data.get("instruments", [])),
        "filters": len(data.get("filters", [])),
        "answers": sum(len(data.get(k, [])) for k in _COUNTED),
    }


def restore(
    conn: sqlite3.Connection,
    data: dict[str, Any],
    *,
    this_machine: bool = True,
    db_path: str | Path | None = None,
) -> None:
    """Adds and updates, never deletes; ids and rigs re-linked by name. `this_machine=False`: what
    the export leaves out stays out (ADR 0017). Previews come back only with `db_path`."""
    now = now_iso()
    with transaction(conn):
        _restore_config(conn, data, this_machine=this_machine)
        _restore_sites(conn, data.get("sites", []), now)
        for folder in data.get("folders", []):
            _restore_folder(conn, folder, now)
        for instrument in data.get("instruments", []):
            _upsert(conn, _Table("instruments", _INSTRUMENT, ("kind", "name")), instrument, now)
        for f in data.get("filters", []):
            _restore_filter(conn, f, now)
        _restore_answers(conn, data, now, this_machine=this_machine)
        declarations.filters_changed(conn)  # the written names read the answers back
        photos = data.get("previews", [])
        replaced = [] if db_path is None else previews.restore(conn, db_path, photos)
        gear_usage.restore_rigs(conn)
        gear_usage.write_parts(conn)  # chosen parts and filters show without waiting a scan
        project_write.follow(conn)  # the projects that came back hold their frames at once
    selection_rewrite.rewrite(conn)  # the rows and choices that came back judge at once
    if db_path is not None:  # after the commit: a rolled-back import keeps its photos
        previews.drop_unused(conn, db_path, replaced)


def _restore_config(conn: sqlite3.Connection, data: dict[str, Any], *, this_machine: bool) -> None:
    """Settings back from the file: known keys only; raises if the moon rule no longer holds."""
    for key, value in data.get("config", {}).items():
        if key not in config.KEYS or (not this_machine and key in _STAYS_HERE):
            continue
        # a solver path of another machine (a Windows path inside Docker) would stop the search
        if key != "astap_path" or (value and os.path.exists(value)):
            config.write(conn, key, None if value is None else config.KEYS[key].kind(value))
    if not config.moon_rule_holds(config.read(conn)):
        raise config.OutOfRangeError("moon_limit_pct")


def _restore_answers(
    conn: sqlite3.Connection, data: dict[str, Any], now: str, *, this_machine: bool
) -> None:
    """The answers keyed by what they answer, not by a row id."""
    for a in data.get("header_aliases", []):
        conn.execute(
            "INSERT INTO header_aliases(kind, header_value, target_key, standard, created_at)"
            " VALUES(?, ?, ?, ?, ?) ON CONFLICT(kind, header_value)"
            " DO UPDATE SET target_key = excluded.target_key, standard = excluded.standard",
            (a["kind"], a["header_value"], a["target_key"], a.get("standard"), now),
        )
    for d in data.get("declarations", []):
        conn.execute(
            "INSERT OR REPLACE INTO declarations(entity_type, entity_key, field, value,"
            " created_at) VALUES(?, ?, ?, ?, ?)",
            (d["entity_type"], d["entity_key"], d["field"], d["value"], d["created_at"]),
        )
    for b in data.get("camera_biases", []):  # the unique index on camera and offset replaces
        conn.execute(
            "INSERT OR REPLACE INTO pipeline_camera_bias (camera, offset, bias_adu)"
            " VALUES (?, ?, ?)",
            (b["camera"], b["offset"], b["bias_adu"]),
        )
    stays_out = _stays_out(conn, this_machine=this_machine)
    for table, columns in _SELECTION:  # the selection's rows, keyed by setup, filter and group
        if table in stays_out:
            continue
        if table in ("report_template", "report_issues"):
            continue  # checked field by field, below: it may be someone else's
        marks = ", ".join("?" * len(columns))  # segnaposto-ok: the columns, not the rows
        clash = "IGNORE" if table in _LEFT_AS_THEY_ARE else _REPLACE
        conn.executemany(
            f"INSERT OR {clash} INTO {table} ({', '.join(columns)}) VALUES ({marks})",  # noqa: S608
            # a file older than a column lacks it: not written
            [tuple(r.get(c) for c in columns) for r in data.get(table, [])],
        )
    for row in data.get("report_template", []):
        template = report_template.from_backup(row)
        if template is not None:
            report_template.write(conn, template)
    for row in data.get("report_issues", []):
        report_issue.restore(conn, row)
    _restore_projects(conn, data.get("projects", []))


def _stays_out(conn: sqlite3.Connection, *, this_machine: bool) -> frozenset[str]:
    """The sections not taken back. Another machine's keys do not open this one; and browsers that
    said yes to this machine's key would fall silent with the file's."""
    if not this_machine:
        return _KEYED
    here = "SELECT EXISTS (SELECT 1 FROM push_devices) OR EXISTS (SELECT 1 FROM phones)"
    return _PUSH if conn.execute(here).fetchone()[0] else frozenset()


# A project's columns in the file, keyed by object and setup.
_PROJECT: Final = (
    "catalog_slug", "rig_key", "name", "ra_deg", "dec_deg", "rotation_deg", "cols", "rows",
    "overlap_pct", "finished_at", "origin", "priority", "created_at",
)  # fmt: skip
# a file written before a column was added: its value as the schema's default
_PROJECT_DEFAULTS: Final = {"origin": "planner", "priority": "medium"}
# A project goal's columns in the file; a key it no longer names (gain, offset) is ignored.
_GOAL: Final = ("panel", "role", "filter_key", "goal_s", "exposure_s", "binning")
_GOAL_DEFAULTS: Final = {"role": "light"}  # Goal values a file older than the column lacks.
_PROJECT_COLUMNS: Final = ", ".join(f'"{c}"' for c in _PROJECT)  # "rows" is a word of SQL


def _projects(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Keyed by object and rig, each with its goals: the row id stays here."""
    out = []
    projects = conn.execute(
        f"SELECT id, {_PROJECT_COLUMNS} FROM projects ORDER BY catalog_slug, rig_key"  # noqa: S608
    ).fetchall()
    for r in projects:
        goals = conn.execute(
            f"SELECT {', '.join(_GOAL)} FROM project_goals WHERE project_id = ?"  # noqa: S608
            " ORDER BY panel, role, filter_key",
            (r["id"],),
        )
        out.append({**{c: r[c] for c in _PROJECT}, "goals": [dict(g) for g in goals]})
    return out


def _restore_projects(conn: sqlite3.Connection, projects: list[dict[str, Any]]) -> None:
    """Same object and rig: the file's framing and goals win, goals it does not name stay."""
    marks = ", ".join("?" * len(_PROJECT))  # segnaposto-ok: the columns, not the rows
    updates = ", ".join(f'"{c}" = excluded."{c}"' for c in _PROJECT[2:])
    for p in projects:
        project_id = conn.execute(
            f"INSERT INTO projects ({_PROJECT_COLUMNS}) VALUES ({marks})"  # noqa: S608
            f" ON CONFLICT (catalog_slug, rig_key) DO UPDATE SET {updates} RETURNING id",
            tuple(p.get(c, _PROJECT_DEFAULTS.get(c)) for c in _PROJECT),
        ).fetchone()[0]
        conn.executemany(
            f"INSERT OR REPLACE INTO project_goals (project_id, {', '.join(_GOAL)})"  # noqa: S608
            f" VALUES (?, {', '.join('?' * len(_GOAL))})",  # segnaposto-ok: the columns
            [
                (project_id, *(g.get(c, _GOAL_DEFAULTS.get(c)) for c in _GOAL))
                for g in p.get("goals", [])
            ],
        )


# (table, columns) of the keyed answers: selection rules and formulas, offer answers, N.I.N.A.
_SELECTION: Final = (
    ("selection_rules", ("rig_key", "filter_key", "group_key", "draft", "measure", "enabled",
                         "kind", "comparison", "amount")),
    ("selection_formulas", ("rig_key", "filter_key", "group_key", "draft", "text", "enabled")),
    # "Finito" in the first reading's question (ADR 0052)
    ("project_offer_answers", ("catalog_slug", "rig_key", "answered_at")),
    # the Moon, the Sun and the planets saved from the Planner (sistema-solare.md)
    ("solar_projects", (*solar_projects.COLUMNS, "created_at")),
    # Impostazioni > N.I.N.A., by camera name
    ("nina_camera_start", ("camera", "band", "binning")),
    # the computers with N.I.N.A.: the key's hash, so the plugin keeps entering (ADR 0055)
    ("nina_computers", ("name", "key_hash", "key_end", "created_at", "off_at")),
    # Impostazioni > Setup, the setup's night (piano-della-notte.md)
    ("rig_night", ("rig_key", *night_setup.FIELDS)),
    # the setup's N.I.N.A. profile as the plugin last said it: no user answer, so not counted
    ("rig_profile", ("rig_key", *night_setup.PROFILE_FIELDS)),
    # its last nights' steps: no scan reads them again, and the plan's times come from them
    ("night_steps", tuple(f.name for f in fields(NightStep))),
    # the filters of the setup's wheel (attrezzatura.md)
    ("rig_filters", rig_filters.COLUMNS),
    # Ricerca > Statistiche: how the user's report looks
    ("report_template", ("id", "title", "heading", "accent", "letters", "logo", "hidden")),
    # the user's words to who reads the report of a period
    ("report_issues", ("from_night", "to_night", "station", "words", "stars")),
    # Ricerca > Oggetti: what the user wrote on an object, by its name (ricerca-registro.md)
    ("register_notes", ("key", "note", "names", "watched", "priority", "archived", "uncounted")),
    # the notifications' key, then who said yes to it (notifiche.md): one without the other is dead
    ("push_key", ("id", "private_key", "public_key")),
    # the phones first: their devices name them, and here the number is kept with them
    ("phones", ("id", "browser", "system", "key_hash", "added_at")),
    ("push_devices", ("endpoint", "p256dh", "auth", "browser", "system", "added_at", "phone_id")),
    # what was already told, no user answer: told again it would be noise
    ("notices_said", ("alert", "subject", "kind", "episode", "told", "said_at")),
)  # fmt: skip
# The notifications' sections and the phones': they come back together or not at all.
_PUSH: Final = frozenset({"push_key", "phones", "push_devices"})
# This machine's own, keys and alerts told: out of the export, and never taken from another's.
_KEYED: Final = _PUSH | {"nina_computers", "notices_said"}


class _Table(NamedTuple):
    """A table the backup is offered back into: its name, columns and the key a row is updated
    on."""

    name: str
    columns: tuple[str, ...]
    key: tuple[str, ...]


def _upsert(conn: sqlite3.Connection, t: _Table, row: dict[str, Any], now: str) -> int:
    """Row id after inserting, or updating on its key, the columns the row carries."""
    table, key = t.name, t.key
    cols = [c for c in t.columns if c in row]
    sets = ", ".join(f"{c} = excluded.{c}" for c in cols if c not in key)
    conn.execute(
        f"INSERT INTO {table}({', '.join(cols)}, created_at)"
        f" VALUES({', '.join('?' * len(cols))}, ?)"  # segnaposto-ok: the columns, not the rows
        f" ON CONFLICT({', '.join(key)}) DO UPDATE SET {sets}",
        (*(row[c] for c in cols), now),
    )
    where = " AND ".join(f"{k} = ?" for k in key)
    found = conn.execute(f"SELECT id FROM {table} WHERE {where}", tuple(row[k] for k in key))  # noqa: S608
    return found.fetchone()[0]


# A site's coordinates and time zone, by name.
_SITE_WHERE = "SELECT latitude, longitude, timezone FROM sites WHERE name = ?"
# The home site's id.
_HOME = "SELECT id FROM sites WHERE is_default = 1"
# Forgets a site's dismissed Bortle class.
_KEEP_OUT = "DELETE FROM site_sky_dismissed WHERE site_id = ?"


def _restore_sites(conn: sqlite3.Connection, sites: list[dict[str, Any]], now: str) -> None:
    """Home read before the file and after it: the old home may come first in the file (#122)."""
    before = conn.execute(_HOME).fetchone()
    for site in sites:
        _restore_site(conn, site, now)
    after = conn.execute(_HOME).fetchone()
    if before is not None and after is not None and before[0] != after[0]:
        site_requeue.adopt_nights(conn, after[0], before[0])  # as POST /sites/{id}/default


def _restore_site(conn: sqlite3.Connection, site: dict[str, Any], now: str) -> None:
    """The zone is computed again, offline: it follows the coordinates, which are in the file."""
    homeless = conn.execute(_HOME).fetchone() is None
    if site.get("is_default"):
        conn.execute("UPDATE sites SET is_default = 0 WHERE is_default = 1 AND name <> ?",
                     (site["name"],))  # fmt: skip
    if "sky_source" in site:  # the sky is whole: a file older than sky_nights says none
        site = {"sky_nights": None, **site}
    old = conn.execute(_SITE_WHERE, (site["name"],)).fetchone()
    site_id = _upsert(conn, _Table("sites", _SITE, ("name",)), site, now)
    timezone = place.timezone_of(site["latitude"], site["longitude"])
    conn.execute("UPDATE sites SET timezone = ? WHERE id = ?", (timezone, site_id))
    site_horizon.rebuild(conn, site_id)
    near = [(site["latitude"], site["longitude"])]
    if old is not None and (old[0], old[1]) != near[0]:
        # moved, as PATCH /sites/{id} does: its nights cut again (#113), its "Keep" gone (#121)
        site_requeue.requeue_nights_of(conn, site_id, new_zone=timezone != old[2])
        conn.execute(_KEEP_OUT, (site_id,))
        near.append((old[0], old[1]))
    site_requeue.requeue_waiting(
        conn, near=near, homeless=homeless and bool(site.get("is_default"))
    )
    if site.get("sky_dismissed") is not None:
        conn.execute(
            "INSERT OR REPLACE INTO site_sky_dismissed (site_id, bortle) VALUES (?, ?)",
            (site_id, site["sky_dismissed"]),
        )


def _restore_folder(conn: sqlite3.Connection, folder: dict[str, Any], now: str) -> None:
    """Back even if the path is not here: on another machine the move recognises it by its
    sample (`pipeline/recognise.same_files`). A path not usable here is left out."""
    declared = roots.Declared(
        folder["root_path"], folder["name"], folder["retired_at"],
        json.dumps(folder.get("sample", [])),
    )  # fmt: skip
    if roots.restore(conn, declared, now) is None:
        log.warning("backup: folder %s not usable here, left out", folder["root_path"])


# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# Clears "no filter" from the other filters: the file's one wins.
_NONE_MOVES = "UPDATE filters SET is_none = 0 WHERE is_none = 1 AND name <> ?"
# Clears a standard from the other filters: one filter per standard.
_STANDARD_MOVES = "UPDATE filters SET standard = NULL WHERE standard = ? AND name <> ?"
_FILTERS = _Table("filters", _FILTER, ("name",))  # Filters table, restored by name.
_BANDS_OUT = "DELETE FROM filter_bands WHERE filter_id = ?"  # Drops a filter's bands.
# Inserts one band, with its width in nm, on a filter.
_BANDS_IN = "INSERT INTO filter_bands(filter_id, band, width_nm) VALUES(?, ?, ?)"


def _restore_filter(conn: sqlite3.Connection, f: dict[str, Any], now: str) -> None:
    """A filter back by name, bands replaced; the file's "no filter" and standard win."""
    if f.get("is_none"):
        conn.execute(_NONE_MOVES, (f["name"],))
    if f.get("standard"):  # one row per standard: the file's wins, as for "no filter"
        conn.execute(_STANDARD_MOVES, (f["standard"], f["name"]))
    filter_id = _upsert(conn, _FILTERS, f, now)
    conn.execute(_BANDS_OUT, (filter_id,))
    conn.executemany(_BANDS_IN, [(filter_id, b["band"], b["width_nm"]) for b in f.get("bands", [])])
