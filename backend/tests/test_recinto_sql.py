"""La guardia della suite sullo stile SQL e sulle chiavi di riga (`recinto`): un mutante che cambia
solo le maiuscole, che SQLite ignora, deve far fallire la prova che lo esegue."""

import sqlite3

import pytest

from recinto import SQL_SEEN, StrictRow, sql_off_style


def test_house_style_passes():
    sql = "SELECT COUNT(*), COALESCE(SUM(x.integration_s), 0) FROM frames x WHERE x.key = 'Ha b'"
    assert sql_off_style(sql) == []


def test_lowered_keywords_are_off_style():
    assert sql_off_style("delete from gear_usage where id = ?") == ["delete", "from", "where"]


def test_raised_names_are_off_style():
    assert sql_off_style("DELETE FROM GEAR_USAGE WHERE ID = ?") == ["GEAR_USAGE", "ID"]


def test_literals_and_comments_are_not_read():
    assert sql_off_style("SELECT 'Mixed Case' AS label -- Nota\nFROM t /* Altro */") == []


def test_row_key_is_exact():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT 1 AS kind").fetchone()
    assert isinstance(row, StrictRow)
    assert row["kind"] == 1
    assert row[0] == 1
    with pytest.raises(IndexError):
        row["KIND"]


def test_a_suite_connection_reports_off_style_sql():
    conn = sqlite3.connect(":memory:")
    conn.execute("select 1")
    assert SQL_SEEN == ["select 1"]
    SQL_SEEN.clear()
