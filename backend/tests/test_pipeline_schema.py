"""Schema of new pipeline against its code: labels, CHECK lists, columns as dataclass fields."""

import re
import sqlite3
from dataclasses import fields
from enum import StrEnum
from pathlib import Path

import pytest

from astrolog.frame_type import FrameType
from astrolog.pipeline.card import Card, Conditions
from astrolog.pipeline.filters import StandardFilter
from astrolog.pipeline.roots import add_root
from astrolog.pipeline.scan import scan_root
from astrolog.pipeline.scanner import Skip
from astrolog.pipeline.sky import PointingSource
from astrolog.pipeline.software import Software
from astrolog.spine.frame_filter import STANDARD_ROWS
from conftest import NOW, nina_light

_ALL = Path(__file__).parents[1].joinpath("astrolog", "schema.sql").read_text("utf-8")
SCHEMA = _ALL[_ALL.index("PIPELINE NUOVA") :]


def _table(name: str) -> str:
    table = SCHEMA[SCHEMA.index(f"CREATE TABLE {name} (") :]
    return table[: table.index(") STRICT;")]


def test_every_pipeline_table_says_who_writes_it():
    """Testata dello schema: DICHIARATO (utente) o RILEVATO (app, si ricalcola)."""
    blocks = re.findall(r"((?:--[^\n]*\n)+)CREATE TABLE (pipeline_\w+)", SCHEMA)
    assert blocks
    for comment, name in blocks:
        assert comment.startswith(("-- DICHIARATO", "-- RILEVATO")), name


@pytest.mark.parametrize(
    ("table", "column", "enum"),
    [
        ("pipeline_headers", "program", Software),
        ("pipeline_cards", "frame_type", FrameType),
        ("pipeline_cards", "pointing_source", PointingSource),
        ("pipeline_files", "skip_reason", Skip),
    ],
)
def test_a_check_lists_every_member_of_its_enum(table: str, column: str, enum: type[StrEnum]):
    listed = re.search(rf"{column} IN \(([^)]*)\)", _table(table))
    assert listed is not None
    assert set(re.findall(r"'([^']+)'", listed.group(1))) == {m.value for m in enum}


@pytest.mark.parametrize(
    ("table", "row"), [("pipeline_cards", Card), ("pipeline_conditions", Conditions)]
)
def test_the_columns_are_the_dataclass_fields(table: str, row: type):
    """INSERT nasce dai campi della dataclass: stessi nomi, stesso ordine."""
    columns = re.findall(r"^  ([a-z_\d]+) ", _table(table), re.MULTILINE)
    assert columns == ["file_id", *(f.name for f in fields(row))]


# test-tolto: test_every_filter_check_lists_every_member[band] -- `Band` and pipeline_filter_bands
# gone: bands live in filter_bands, no CHECK.
_STANDARDS = {m.value for m in StandardFilter}


@pytest.mark.parametrize(
    ("table", "members"),
    [
        ("pipeline_filter_spellings", _STANDARDS),
        ("header_aliases", _STANDARDS),
        ("filters", set(STANDARD_ROWS)),  # no "none" (is_none says it), plus the colour matrix
    ],
)
def test_every_filter_check_lists_every_member(table: str, members: set[str]):
    """Lo standard sta in piu' tabelle: ognuna elenca tutto."""
    whole = _ALL[_ALL.index(f"CREATE TABLE {table} (") :]
    listed = re.search(r"standard\s+TEXT[^,]*?IN \(([^)]*)\)", whole[: whole.index(") STRICT;")])
    assert listed is not None
    assert set(re.findall(r"'([^']+)'", listed.group(1))) == members


def test_the_schema_refuses_a_start_in_another_form(conn, tmp_path):
    nina_light(tmp_path / "a.fits", 1)
    scan_root(conn, add_root(conn, tmp_path, NOW), NOW)
    for bad in ("2025-06-29T21:11:33.412+00:00", "2025-06-29T21:11:33.412000"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("UPDATE pipeline_cards SET start_utc = ?", (bad,))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE pipeline_cards SET exposure_s = -1.0")


def test_the_schema_refuses_a_receipt_that_contradicts_itself(conn, tmp_path):
    """Fuori elencato sse radice raggiunta: muta non giudica niente."""
    nina_light(tmp_path / "a.fits", 1)
    scan_root(conn, add_root(conn, tmp_path, NOW), NOW)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE pipeline_scans SET left_out = NULL")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE pipeline_scans SET reachable = 0")


def test_the_schema_refuses_paths_left_out_without_how_many_more(conn, tmp_path):
    """Primi percorsi e quanti altri vanno insieme: mai uno senza l'altro."""
    nina_light(tmp_path / "a.fits", 1)
    scan_root(conn, add_root(conn, tmp_path, NOW), NOW)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE pipeline_scans SET left_out_more = NULL")


def test_the_schema_refuses_a_header_that_is_not_a_json_object(conn, tmp_path):
    nina_light(tmp_path / "a.fits", 1)
    scan_root(conn, add_root(conn, tmp_path, NOW), NOW)
    for bad in ("[1, 2]", '{"CCD-TEMP": NaN}'):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("UPDATE pipeline_headers SET header = ?", (bad,))
