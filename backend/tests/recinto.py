"""The suite fence's pieces that must stay one object even when pytest runs twice in one process
(mutmut does) and conftest is loaded again: its error, and the SQL and row-key watch."""

import re
import sqlite3
from typing import Any


class SuiteInRete(BaseException):
    """Una prova ha chiamato un servizio vero senza fingerlo (`dentro_il_recinto`)."""


# SQLite ignores case, so a mutant that only re-cases SQL or a row key changes nothing: the suite
# holds the house style instead. Keywords from https://sqlite.org/lang_keywords.html.
_KEYWORDS = """ABORT ACTION ADD AFTER ALL ALTER ALWAYS ANALYZE AND AS ASC ATTACH AUTOINCREMENT
    BEFORE BEGIN BETWEEN BY CASCADE CASE CAST CHECK COLLATE COLUMN COMMIT CONFLICT CONSTRAINT
    CREATE CROSS CURRENT CURRENT_DATE CURRENT_TIME CURRENT_TIMESTAMP DATABASE DEFAULT DEFERRABLE
    DEFERRED DELETE DESC DETACH DISTINCT DO DROP EACH ELSE END ESCAPE EXCEPT EXCLUDE EXCLUSIVE
    EXISTS EXPLAIN FAIL FILTER FIRST FOLLOWING FOR FOREIGN FROM FULL GENERATED GLOB GROUP
    GROUPS HAVING IF IGNORE IMMEDIATE IN INDEX INDEXED INITIALLY INNER INSERT INSTEAD INTERSECT
    INTO IS ISNULL JOIN KEY LAST LEFT LIKE LIMIT MATCH MATERIALIZED NATURAL NO NOT NOTHING
    NOTNULL NULL NULLS OF OFFSET ON OR ORDER OTHERS OUTER OVER PARTITION PLAN PRAGMA PRECEDING
    PRIMARY QUERY RAISE RANGE RECURSIVE REFERENCES REGEXP REINDEX RELEASE RENAME REPLACE
    RESTRICT RETURNING RIGHT ROLLBACK ROW ROWS SAVEPOINT SELECT SET TABLE TEMP TEMPORARY THEN
    TIES TO TRANSACTION TRIGGER UNBOUNDED UNION UNIQUE UPDATE USING VACUUM VALUES VIEW VIRTUAL
    WHEN WHERE WINDOW WITH WITHOUT"""
SQL_KEYWORDS = frozenset(_KEYWORDS.split())
SQL_KEYWORD_NAMES = frozenset({"filter", "key", "offset", "replace", "rows"})  # columns, replace()
# types, functions, PRAGMA values, a bound infinity, aliases named as FITS cards
_UPPER = """Inf ANY BLOB INTEGER REAL TEXT STRICT ROWID NEW OLD NOCASE AVG COALESCE COUNT
    GROUP_CONCAT LOWER MAX MIN ROUND SUM TRIM NORMAL OFF TRUNCATE WAL BAYERPAT PEDESTAL
    ROWORDER XBAYROFF YBAYROFF"""
SQL_UPPER_WORDS = frozenset(_UPPER.split())
_LITERAL = re.compile(r"'(?:[^']|'')*'|\"(?:[^\"]|\"\")*\"|--[^\n]*|/\*.*?\*/", re.S)
_WORD = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]+\b")


def sql_off_style(sql: str) -> list[str]:
    """Words of a statement against the house style: keywords in capitals, names in lower case."""
    bad = []
    for w in _WORD.findall(_LITERAL.sub(" ", sql)):
        if w.upper() in SQL_KEYWORDS:
            ok = w.isupper() or w in SQL_KEYWORD_NAMES
        else:
            ok = w.islower() or w in SQL_UPPER_WORDS or not w.isalpha() and w.upper() == w.lower()
        if not ok:
            bad.append(w)
    return bad


class StrictRow(sqlite3.Row):
    """A row read by its exact key: `r["NAME"]` is an error, as for a dict."""

    def __getitem__(self, key: Any) -> Any:
        if isinstance(key, str) and key not in self.keys():
            raise IndexError(f"nessuna colonna {key!r}: {self.keys()}")
        return super().__getitem__(key)


SQL_SEEN: list[str] = []  # statements off style, emptied by each test


def _watch(sql: str) -> None:
    if sql_off_style(sql):
        SQL_SEEN.append(sql)


_real_connect = sqlite3.connect


def _connect(*args: object, **kwargs: object) -> sqlite3.Connection:
    conn = _real_connect(*args, **kwargs)  # type: ignore[arg-type]
    conn.set_trace_callback(_watch)
    return conn


def watch_sql() -> None:
    """Every connection the suite opens has its SQL watched and its rows read by exact key."""
    sqlite3.connect = _connect  # type: ignore[assignment]
    sqlite3.Row = StrictRow  # type: ignore[misc]


def unwatched(monkeypatch: Any) -> None:
    """For a test that times the program: the watch costs 5x on the catalog load."""
    monkeypatch.setattr(sqlite3, "connect", _real_connect)
    monkeypatch.setattr(sqlite3, "Row", StrictRow.__base__)
