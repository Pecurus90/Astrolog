"""The user's selection gestures (selezione.md): Scarta/Tieni, the draft, Applica, Annulla,
Ripristina. Each writes what was said, then the selection is rewritten whole."""

import json
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from ..db.transaction import transaction
from ..spine.declarations import EntityType, forget, write_declaration
from . import rewrite
from .formula import parse
from .rules import Rule, starts_of, stored_amount

type GroupKeys = tuple[str, str, str]  # rig_key, filter_key, group_key of selection_rules
CHOICE_FIELD = "choice"  # declaration field of a frame's Scarta/Tieni by hand


class Choice(StrEnum):
    DISCARD = "discard"  # Scarta
    KEEP = "keep"  # Tieni


@dataclass(frozen=True)
class Draft:
    rules: list[Rule]
    expression: tuple[str, bool] | None  # text and on/off; None: the formula stays as it is


def keys_of(text: str) -> GroupKeys | None:
    """The page's key: a JSON array of the three; None when it does not read."""
    try:
        found = json.loads(text)
    except ValueError:
        return None
    if not (isinstance(found, list) and len(found) == 3 and all(isinstance(k, str) for k in found)):
        return None
    return found[0], found[1], found[2]


def key_text(keys: Iterable[str]) -> str:
    """A group's keys as the page's key: a JSON array, accents kept; `keys_of` reads it back."""
    return json.dumps(list(keys), ensure_ascii=False)


# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

# Fingerprint (header identity) of a frame in the applied selection: the key its Scarta/Tieni
# is declared on.
_FINGERPRINT = (
    "SELECT p.fingerprint FROM selection_frames AS s JOIN pipeline_frames AS p"
    " ON p.id = s.frame_id WHERE s.frame_id = ? AND s.draft = 0"
)
# Inserts a group's draft rule: group keys, measure, on/off, kind, comparison, amount.
_DRAFT_RULE = "INSERT INTO selection_rules VALUES (?, ?, ?, 1, ?, ?, ?, ?, ?)"
# Inserts a group's draft formula: group keys, text, on/off.
_DRAFT_EXPRESSION = "INSERT INTO selection_formulas VALUES (?, ?, ?, 1, ?, ?)"


def set_choice(conn: sqlite3.Connection, frame_id: int, choice: Choice | None, now: str) -> bool:
    """False when the frame is not in the selection; None takes the hand back."""
    row = conn.execute(_FINGERPRINT, (frame_id,)).fetchone()
    if row is None:
        return False
    fingerprint = row[0]
    with transaction(conn):
        if choice is None:
            forget(conn, EntityType.FRAME, fingerprint, CHOICE_FIELD)
        else:
            write_declaration(conn, EntityType.FRAME, fingerprint, CHOICE_FIELD, choice.value, now)
    rewrite.rewrite(conn)
    return True


_WHERE = "rig_key = ? AND filter_key = ? AND group_key = ?"  # SQL condition: one group's rows


def save_draft(conn: sqlite3.Connection, keys: GroupKeys, draft: Draft) -> None:
    """Replaces the group's draft; raises ExpressionError for a formula that does not read."""
    if draft.expression is not None:
        parse(draft.expression[0])
    with transaction(conn):
        tables = _TABLES if draft.expression is not None else _TABLES[:1]  # null keeps it
        _drop(conn, keys, draft=True, tables=tables)
        first = starts_of(conn)
        conn.executemany(
            _DRAFT_RULE,
            [(*keys, r.measure.value, int(r.enabled), r.kind.value, r.comparison.value,
              stored_amount(r, first[r.measure])) for r in draft.rules],
        )  # fmt: skip
        if draft.expression is not None:
            text, enabled = draft.expression
            conn.execute(_DRAFT_EXPRESSION, (*keys, text.strip(), int(enabled)))
    rewrite.rewrite(conn)


def apply(conn: sqlite3.Connection, keys: GroupKeys) -> None:
    """The draft becomes the group's rows; the rows it does not name stay."""
    with transaction(conn):
        conn.execute(_APPLIED_RULES_GO, (*keys, *keys))
        conn.execute(_APPLIED_EXPRESSION_GOES, (*keys, *keys))
        for table in _TABLES:
            conn.execute(
                f"UPDATE {table} SET draft = 0 WHERE {_WHERE} AND draft = 1",  # noqa: S608
                keys,
            )
    rewrite.rewrite(conn)


# On Applica: the applied rules of the measures the draft names are deleted.
_APPLIED_RULES_GO = f"""
DELETE FROM selection_rules WHERE {_WHERE} AND draft = 0 AND measure IN
  (SELECT measure FROM selection_rules WHERE {_WHERE} AND draft = 1)
"""  # noqa: S608 - constant fragments
# On Applica: the applied formula is deleted when the draft has one.
_APPLIED_EXPRESSION_GOES = f"""
DELETE FROM selection_formulas WHERE {_WHERE} AND draft = 0 AND EXISTS
  (SELECT 1 FROM selection_formulas WHERE {_WHERE} AND draft = 1)
"""  # noqa: S608 - constant fragments


def cancel(conn: sqlite3.Connection, keys: GroupKeys) -> None:
    """Annulla: the draft goes, the rows stay."""
    with transaction(conn):
        _drop(conn, keys, draft=True)
    rewrite.rewrite(conn)


def restore(conn: sqlite3.Connection, keys: GroupKeys) -> None:
    """Ripristina: the group goes back to the setup's rows, its draft too."""
    with transaction(conn):
        _drop(conn, keys, draft=True)
        _drop(conn, keys, draft=False)
    rewrite.rewrite(conn)


_TABLES = ("selection_rules", "selection_formulas")  # where a group's rows and drafts live


def _drop(
    conn: sqlite3.Connection, keys: GroupKeys, *, draft: bool, tables: tuple[str, ...] = _TABLES
) -> None:
    """Deletes a group's draft rows, or its applied rows, from the tables given."""
    for table in tables:
        conn.execute(
            f"DELETE FROM {table} WHERE {_WHERE} AND draft = ?",  # noqa: S608 - our tables
            (*keys, int(draft)),
        )
