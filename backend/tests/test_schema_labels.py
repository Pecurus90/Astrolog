"""Ogni tabella di `schema.sql` dice in testa se e' DICHIARATO o RILEVATO, con quelle sole
due parole: la regola sta nella testa dello schema."""

import re

from astrolog.db.connect import SCHEMA_PATH

LABELS = ("-- DICHIARATO.", "-- RILEVATO.")
OTHER_LABELS = re.compile(r"\b(DERIVATO|RICAVATO)\b")
TABLE = re.compile(r"^CREATE TABLE (\w+)")


def _comment_above(lines: list[str], index: int) -> list[str]:
    block: list[str] = []
    for text in reversed(lines[:index]):
        if not text.startswith("--"):
            break
        block.append(text)
    return block


def test_every_table_says_declared_or_detected() -> None:
    lines = SCHEMA_PATH.read_text(encoding="utf-8").splitlines()
    unlabelled = [
        match.group(1)
        for index, text in enumerate(lines)
        if (match := TABLE.match(text))
        and not any(line.startswith(LABELS) for line in _comment_above(lines, index))
    ]
    assert unlabelled == []


def test_no_label_but_the_two() -> None:
    text = SCHEMA_PATH.read_text(encoding="utf-8")
    assert OTHER_LABELS.findall(text) == []
