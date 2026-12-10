"""The selection's starts, in Impostazioni (selezione.md): a row per setup, filter and measure that
leaves the code's start, the formula per setup. Each save rewrites the selection: no Applica."""

import sqlite3
from dataclasses import dataclass
from typing import Any

from ..db.transaction import transaction
from ..pipeline.frame_rules import LOW_EXTENDED_DEG, LOW_STAR_DEG
from ..spine.rigs import titles
from . import rewrite
from .formula import parse
from .rules import Origin, Rule, setup_layered, starts_of


def object_low() -> tuple[float, float]:
    """The altitude row's start, extended and star (ADR 0039), for the line under it."""
    return LOW_EXTENDED_DEG, LOW_STAR_DEG


# Each setup and filter of the selection's groups: rig id, filter name, passband, whether arcsec.
_SETUPS = """
SELECT g.rig_key, MIN(g.rig_id) AS rig_id, g.filter_key, MIN(fl.name) AS filter_name,
       MIN(fl.passband) AS passband, MAX(g.arcsec) AS arcsec
FROM selection_groups AS g LEFT JOIN filters AS fl ON fl.id = g.filter_id
GROUP BY g.rig_key, g.filter_key ORDER BY g.rig_key, MIN(fl.name) IS NULL, MIN(fl.name)
"""
# Setups with a start saved in Impostazioni: a setup rule row or a setup formula.
_CHANGED = """
SELECT rig_key FROM selection_rules WHERE group_key = '' UNION
SELECT rig_key FROM selection_formulas WHERE group_key = ''
"""


def setups(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Every setup of the selection's groups with its filters; changed: a start saved here."""
    names = titles(conn)
    changed = {r[0] for r in conn.execute(_CHANGED)}
    out: dict[str, dict[str, Any]] = {}
    for rig_key, rig_id, filter_key, filter_name, passband, arcsec in conn.execute(_SETUPS):
        setup = out.setdefault(rig_key, {
            "key": rig_key, "name": names.get(rig_id), "changed": rig_key in changed,
            "filters": [],
        })  # fmt: skip
        setup["filters"].append({
            "key": filter_key, "name": filter_name, "passband": passband, "arcsec": bool(arcsec),
        })  # fmt: skip
    return sorted(out.values(), key=lambda s: (s["name"] is None, s["name"] or "", s["key"]))


# Whether a setup has any selection group.
_KNOWN_RIG = "SELECT 1 FROM selection_groups WHERE rig_key = ? LIMIT 1"
# Whether a setup and filter have a selection group.
_KNOWN_FILTER = "SELECT 1 FROM selection_groups WHERE rig_key = ? AND filter_key = ? LIMIT 1"


def known(conn: sqlite3.Connection, rig_key: str, filter_key: str | None = None) -> bool:
    """Whether the setup (and filter, when given) has a group in the selection."""
    if filter_key is None:
        return conn.execute(_KNOWN_RIG, (rig_key,)).fetchone() is not None
    return conn.execute(_KNOWN_FILTER, (rig_key, filter_key)).fetchone() is not None


@dataclass(frozen=True)
class Starts:
    rules: list[dict[str, Any]]
    expression: tuple[str, bool] | None


def starts(conn: sqlite3.Connection, rig_key: str, filter_key: str) -> Starts:
    """The rows for the setup and filter in the board's order, the setup's formula."""
    rules, first = [], starts_of(conn)
    for m, (rule, origin) in setup_layered(conn, rig_key, filter_key).items():
        start = first[m]
        rules.append({
            "measure": m.value, "enabled": rule.enabled, "kind": rule.kind.value,
            "comparison": rule.comparison.value, "amount": rule.amount,
            "start": {"enabled": start.enabled, "kind": start.kind.value,
                      "comparison": start.comparison.value, "amount": start.amount},
            "changed": origin is Origin.SETUP and rule != start,
        })  # fmt: skip
    row = conn.execute(_SETUP_EXPRESSION, (rig_key,)).fetchone()
    return Starts(rules, None if row is None else (row[0], bool(row[1])))


# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# A setup's applied formula for all its filters and groups.
_SETUP_EXPRESSION = (
    "SELECT text, enabled FROM selection_formulas WHERE rig_key = ? AND filter_key = ''"
    " AND group_key = '' AND draft = 0"
)
# Deletes a setup and filter's row for one measure.
_RULE_GOES = (
    "DELETE FROM selection_rules WHERE rig_key = ? AND filter_key = ? AND group_key = ''"
    " AND measure = ?"
)
# Writes a setup and filter's row, applied: measure, on/off, kind, comparison, amount.
_RULE_IN = "INSERT INTO selection_rules VALUES (?, ?, '', 0, ?, ?, ?, ?, ?)"
# Deletes the setup's formula.
_EXPRESSION_GOES = (
    "DELETE FROM selection_formulas WHERE rig_key = ? AND filter_key = '' AND group_key = ''"
)
# Writes the setup's formula, applied: text and on/off.
_EXPRESSION_IN = "INSERT INTO selection_formulas VALUES (?, '', '', 0, ?, ?)"
_TABLES = ("selection_rules", "selection_formulas")  # where a setup's starts are written


def save_rule(conn: sqlite3.Connection, rig_key: str, filter_key: str, rule: Rule) -> None:
    """The row replaces the setup and filter's; one equal to the code's start leaves no row."""
    with transaction(conn):
        conn.execute(_RULE_GOES, (rig_key, filter_key, rule.measure.value))
        if rule != starts_of(conn)[rule.measure]:
            conn.execute(
                _RULE_IN,
                (rig_key, filter_key, rule.measure.value, int(rule.enabled), rule.kind.value,
                 rule.comparison.value, rule.amount),
            )  # fmt: skip
    rewrite.rewrite(conn)


def save_expression(conn: sqlite3.Connection, rig_key: str, text: str, enabled: bool) -> None:
    """The setup's formula, for every filter; blank leaves none. ExpressionError: not saved."""
    text = text.strip()
    if text:
        parse(text)
    with transaction(conn):
        conn.execute(_EXPRESSION_GOES, (rig_key,))
        if text:
            conn.execute(_EXPRESSION_IN, (rig_key, text, int(enabled)))
    rewrite.rewrite(conn)


def reset(conn: sqlite3.Connection, rig_key: str) -> None:
    """Rimetti i valori di partenza: every filter of the setup and its formula, the groups' own
    rows apart."""
    with transaction(conn):
        for table in _TABLES:
            conn.execute(
                f"DELETE FROM {table} WHERE rig_key = ? AND group_key = ''",  # noqa: S608
                (rig_key,),
            )
    rewrite.rewrite(conn)
