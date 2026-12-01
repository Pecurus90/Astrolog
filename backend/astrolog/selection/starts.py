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
from .rules import STARTS, Origin, Rule, layered


def object_low() -> tuple[float, float]:
    """The altitude row's start, extended and star (ADR 0039), for the line under it."""
    return LOW_EXTENDED_DEG, LOW_STAR_DEG


_SETUPS = """
SELECT g.rig_key, MIN(g.rig_id) AS rig_id, g.filter_key, MIN(fl.name) AS filter_name,
       MIN(fl.passband) AS passband, MAX(g.arcsec) AS arcsec
FROM selection_groups AS g LEFT JOIN filters AS fl ON fl.id = g.filter_id
GROUP BY g.rig_key, g.filter_key ORDER BY g.rig_key, MIN(fl.name) IS NULL, MIN(fl.name)
"""
_CHANGED = """
SELECT rig_key FROM selection_rules WHERE group_key = '' UNION
SELECT rig_key FROM selection_formulas WHERE group_key = ''
"""


def setups(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Every setup of the selection's groups with its filters; changed: a start saved here."""
    names = titles(conn)
    changed = {r[0] for r in conn.execute(_CHANGED)}
    out: dict[str, dict[str, Any]] = {}
    for r in conn.execute(_SETUPS):
        setup = out.setdefault(r["rig_key"], {
            "key": r["rig_key"], "name": names.get(r["rig_id"]),
            "changed": r["rig_key"] in changed, "filters": [],
        })  # fmt: skip
        setup["filters"].append({
            "key": r["filter_key"], "name": r["filter_name"], "passband": r["passband"],
            "arcsec": bool(r["arcsec"]),
        })  # fmt: skip
    return sorted(out.values(), key=lambda s: (s["name"] is None, s["name"] or "", s["key"]))


def known(conn: sqlite3.Connection, rig_key: str, filter_key: str | None = None) -> bool:
    sql = "SELECT 1 FROM selection_groups WHERE rig_key = ?"
    args: tuple[str, ...] = (rig_key,)
    if filter_key is not None:
        sql, args = sql + " AND filter_key = ?", (rig_key, filter_key)
    return conn.execute(sql + " LIMIT 1", args).fetchone() is not None


@dataclass(frozen=True)
class Starts:
    rules: list[dict[str, Any]]
    expression: tuple[str, bool] | None


def starts(conn: sqlite3.Connection, rig_key: str, filter_key: str) -> Starts:
    """The rows for the setup and filter in the board's order, the setup's formula."""
    rules = []
    for m, (rule, origin) in layered(conn, rig_key, filter_key, "", draft=False).items():
        start = STARTS[m]
        rules.append({
            "measure": m.value, "enabled": rule.enabled, "kind": rule.kind.value,
            "comparison": rule.comparison.value, "amount": rule.amount,
            "start": {"enabled": start.enabled, "kind": start.kind.value,
                      "comparison": start.comparison.value, "amount": start.amount},
            "changed": origin is Origin.SETUP and rule != start,
        })  # fmt: skip
    row = conn.execute(
        "SELECT text, enabled FROM selection_formulas WHERE rig_key = ? AND filter_key = ''"
        " AND group_key = '' AND draft = 0",
        (rig_key,),
    ).fetchone()
    return Starts(rules, None if row is None else (row["text"], bool(row["enabled"])))


def save_rule(conn: sqlite3.Connection, rig_key: str, filter_key: str, rule: Rule) -> None:
    """The row replaces the setup and filter's; one equal to the code's start leaves no row."""
    with transaction(conn):
        conn.execute(
            "DELETE FROM selection_rules WHERE rig_key = ? AND filter_key = ? AND group_key = ''"
            " AND measure = ?",
            (rig_key, filter_key, rule.measure.value),
        )
        if rule != STARTS[rule.measure]:
            conn.execute(
                "INSERT INTO selection_rules VALUES (?, ?, '', 0, ?, ?, ?, ?, ?)",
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
        conn.execute(
            "DELETE FROM selection_formulas WHERE rig_key = ? AND filter_key = ''"
            " AND group_key = ''",
            (rig_key,),
        )
        if text:
            conn.execute(
                "INSERT INTO selection_formulas VALUES (?, '', '', 0, ?, ?)",
                (rig_key, text, int(enabled)),
            )
    rewrite.rewrite(conn)


def reset(conn: sqlite3.Connection, rig_key: str) -> None:
    """Rimetti i valori di partenza: every filter of the setup and its formula, the groups' own
    rows apart."""
    with transaction(conn):
        for table in ("selection_rules", "selection_formulas"):
            conn.execute(
                f"DELETE FROM {table} WHERE rig_key = ? AND group_key = ''",  # noqa: S608
                (rig_key,),
            )
    rewrite.rewrite(conn)
