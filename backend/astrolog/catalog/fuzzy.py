"""Typo tolerance for common names, ported from old catalogs/fuzzy.py: only to offer a choice the
user makes, never to link a name by itself."""

import re
import unicodedata


def loose(text: str | None) -> str:
    """Case, accents and spaces folded, both on the query and on the names it meets."""
    if not text:
        return ""
    bare = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", bare).strip().casefold()


def within_one_edit(a: str, b: str) -> bool:
    """Levenshtein distance at most 1, in one pass: one substitution, insertion or deletion."""
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b, strict=True)) <= 1
    short, long = (a, b) if len(a) < len(b) else (b, a)
    i = j = 0
    skipped = False
    while i < len(short) and j < len(long):
        if short[i] == long[j]:
            i += 1
        elif skipped:
            return False
        else:
            skipped = True
        j += 1
    return True
