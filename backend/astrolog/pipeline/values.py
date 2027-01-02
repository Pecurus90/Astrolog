"""Header values read as numbers, counts, names: broken or out of range is None."""

import math
import re
import struct
import unicodedata

from ..units import sexagesimal

Value = str | int | float | bool

_DECIMAL = re.compile(r"[+-]?\d{1,3}(\.\d*)?")  # degrees as text

# Range of an integer SQLite can store.
SQLITE_MIN, SQLITE_MAX = -(2**63), 2**63 - 1  # [C SQLite: 64-bit signed integers]


def as_number(written: Value | None, at_least: float = -math.inf) -> float | None:
    """bool is an int to Python: `T` is not 1. float32 tail cut (_without_float32_tail)."""
    if isinstance(written, bool) or not isinstance(written, int | float):
        return None
    if not math.isfinite(written) or written < at_least:
        return None
    return _without_float32_tail(float(written))


def as_degrees(written: Value | None, positive: str, negative: str) -> float | None:
    """Number, or text: decimal or sexagesimal, hemisphere letter last. Letter against a written
    sign: unknown."""
    if not isinstance(written, str):
        return as_number(written)
    text = written.strip().upper()
    letter = text[-1:] if text.endswith((positive, negative)) else ""
    body = text.removesuffix(letter).rstrip()
    degrees = float(body) if _DECIMAL.fullmatch(body) else sexagesimal(body)
    if degrees is None or not letter:
        return degrees
    if body[0] == ("+" if letter == negative else "-"):
        return None
    return -abs(degrees) if letter == negative else degrees


def as_count(written: Value | None, at_least: int) -> int | None:
    """Past SQLite INTEGER (64 bit): unknown, else whole scan fails."""
    if isinstance(written, bool) or not isinstance(written, int):
        return None
    return written if at_least <= written <= SQLITE_MAX else None


def _without_float32_tail(number: float) -> float:
    """Driver float32 printed at 15 digits (DBL_DIG): 3.75999999046326 is 3.76.
    Only when number is that float32; true double untouched."""
    try:
        single = struct.unpack("f", struct.pack("f", number))[0]
    except OverflowError:
        return number
    if f"{single:.15g}" != f"{number:.15g}":
        return number
    for digits in range(1, 9):
        short = float(f"{single:.{digits}g}")
        if struct.unpack("f", struct.pack("f", short))[0] == single:
            return short
    return float(f"{single:.9g}")  # 9 digits round-trip any float32 (IEEE 754 binary32)


def as_name(written: Value | None) -> str | None:
    """Stripped, no control character (Unicode Cc: NUL, tab), one visible at least (not format
    Cf, not separator Z*: zero-width space, BOM): else broken value."""
    if not isinstance(written, str):
        return None
    name = written.strip()
    if any(unicodedata.category(ch) == "Cc" for ch in name):
        return None
    seen = any(
        unicodedata.category(ch)[0] != "Z" and unicodedata.category(ch) != "Cf" for ch in name
    )
    return name if seen else None


def as_positive(written: Value | None) -> float | None:
    """-0.0 and 0 too: unknown."""
    number = as_number(written, at_least=0)
    return number if number else None


def as_percent(written: Value | None) -> float | None:
    """ASCOM ObservingConditions: 0.0 - 100.0."""
    number = as_number(written, at_least=0)
    return number if number is not None and number <= 100 else None


COLDEST_C = -273.15  # [C NIST SP 811 4.2.1.1: T0 = 273.15 K] below it: broken value


def as_celsius(written: Value | None) -> float | None:
    """A header temperature in degrees C; None when not a number or below absolute zero."""
    return as_number(written, at_least=COLDEST_C)


def frame_size(cards: dict[str, Value]) -> tuple[Value | None, Value | None]:
    """(width, height) as written. Compressed: ZNAXISn (FITS 4.0 sec. 10)."""
    return cards.get("NAXIS1", cards.get("ZNAXIS1")), cards.get("NAXIS2", cards.get("ZNAXIS2"))
