"""The rewrite mark: a file rewritten after the camera, never by whom; alone it takes nothing.
The scan writes it from the card's header; `spine/copies.py` picks the original with it."""

import re
from collections.abc import Callable, Iterator, Mapping
from enum import StrEnum
from typing import Any

from .software import normalize_software


class RewriteMark(StrEnum):
    """The words of `frames.rewrite_mark`."""

    CALIBRATED = "calibrated"
    REWRITTEN = "rewritten"


# Who ACQUIRED the file and who WROTE it: the second is the only trace of a processing program.
# SWMODIFY: *FITS File Header Definitions*, Diffraction Limited (MaxIm DL help). software-ok: source
ACQUISITION_KEYS = ("SWCREATE", "CREATOR")
WRITER_KEYS = ("PROGRAM", "SWMODIFY")  # Header keys naming the program that last wrote the file.

_SEPARATORS = re.compile(r"[\s_\-]+", re.ASCII)  # spaces, underscores, dashes in a CALSTAT value
# CALSTAT is letters (B bias, D dark, F flat); CALIBRAT is a FITS logical, where `F` means false.
# *FITS File Header Definitions*, Diffraction Limited (MaxIm DL help). software-ok: the source
_CALIBRATION_LETTERS = "bdf"
_YES_WORDS = frozenset({"t", "true", "yes", "y"})  # Calibration words read as yes, casefolded.


def text(value: Any) -> str | None:
    """Strips only the quote pair wrapping the value: quotes inside belong to the name, as in
    `Barnard's Loop`."""
    if value is None:
        return None
    cleaned = str(value).strip()
    if len(cleaned) > 1 and cleaned[0] == cleaned[-1] == "'":
        cleaned = cleaned[1:-1].strip()
    return cleaned or None


def _as_flag(value: str | None, word_rule: Callable[[str], bool]) -> bool:
    """A number or a missing key is a flag; a word goes to the key's own rule. It arrives as
    `text`, with wrapping quotes removed: otherwise `'T'` and `'F'` swap answers."""
    if value is None:
        return False
    try:
        return bool(float(value))
    except ValueError:
        return word_rule(value.casefold())


def _calibration_letters(word: str) -> bool:
    """Closed alphabet: true only for convention letters alone (spaces, `-`, `_`; not `BDX`, not
    `B,D,F`) or a logical yes. A letter found anywhere would read `uncalibrated` as calibrated."""
    if word in _YES_WORDS:
        return True
    letters = _SEPARATORS.sub("", word)
    return bool(letters) and all(c in _CALIBRATION_LETTERS for c in letters)


def says_calibrated(header: Mapping[str, Any]) -> bool:
    """A wrong mark is worse than none: it would pass a real frame off as a copy."""
    # CALIBRAT is a yes/no and nothing else: `F` is the FITS false, not the flat letter.
    return _as_flag(text(header.get("CALSTAT")), _calibration_letters) or _as_flag(
        text(header.get("CALIBRAT")), _YES_WORDS.__contains__
    )


def _named(header: Mapping[str, Any], keys: tuple[str, ...]) -> Iterator[str]:
    """The non-empty program names the header writes under these keys, in key order."""
    return (n for n in (text(header.get(k)) for k in keys) if n)


def rewrite_mark(header: Mapping[str, Any]) -> RewriteMark | None:
    """`calibrated`, or `rewritten` when two programs the names tell apart are named and one is a
    writer key: one name alone is how some acquiring programs sign their raw."""
    if says_calibrated(header):
        return RewriteMark.CALIBRATED
    writers = tuple(_named(header, WRITER_KEYS))
    if not writers:
        return None
    programs = {normalize_software(n) for n in (*_named(header, ACQUISITION_KEYS), *writers)}
    return RewriteMark.REWRITTEN if len(programs) > 1 else None
