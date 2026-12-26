"""The values the N.I.N.A. plugin sends back (notte-col-plugin.md par. 8). Only `id` can refuse a
body: a 4xx would lose it, so a value that cannot be read is null and an unknown text stays."""

import datetime as dt
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, Field

from ..clock import iso_z, parse_iso

# Past this a number is an error of the sender, and SQLite could not keep it as an integer.
_HUGE = 1e15  # [T] a guard
# The longest exposure believed.
_DAY = dt.timedelta(days=1)  # [T] a guard


def _text(value: object) -> str | None:
    """Trimmed text, a character no file can hold replaced; None when blank or not a text."""
    if not isinstance(value, str):
        return None
    return value.encode(errors="replace").decode().strip() or None


def _number(value: object) -> float | None:
    """A finite number, None for anything else."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if abs(value) < _HUGE else None  # NaN and infinite too


def _whole(value: object) -> int | None:
    """A whole number, None for anything else."""
    number = _number(value)
    return int(number) if number is not None and number.is_integer() else None


def group(value: object) -> Any:
    """A group of fields; None for anything that is not one."""
    return value if isinstance(value, dict) else None


def _flag(value: object) -> bool | None:
    """Yes or no, None for anything else."""
    return value if isinstance(value, bool) else None


def _positive(value: object) -> float | None:
    """A number of zero or more, None for anything else."""
    number = _number(value)
    return number if number is not None and number >= 0 else None


def _exposure(value: object) -> float | None:
    """Seconds of an exposure, None past a day: no night holds it."""
    number = _positive(value)
    return number if number is not None and number <= _DAY.total_seconds() else None


def _instant(value: object) -> str | None:
    """An instant in the database's form; without its offset it is not one (the plugin sends Z)."""
    moment = parse_iso(value)
    if moment is None or moment.tzinfo is None:
        return None
    try:
        iso_z(moment + _DAY)  # room for the longest exposure after it
        return iso_z(moment)
    except OverflowError:  # year 1 or 9999 pushed past the calendar
        return None


Id = Annotated[str, BeforeValidator(_text)]
Text = Annotated[str | None, BeforeValidator(_text)]
Number = Annotated[float | None, BeforeValidator(_number)]
Positive = Annotated[float | None, BeforeValidator(_positive)]
Exposure = Annotated[float | None, BeforeValidator(_exposure)]
Flag = Annotated[bool | None, BeforeValidator(_flag)]
Whole = Annotated[int | None, BeforeValidator(_whole)]
Instant = Annotated[str | None, BeforeValidator(_instant)]


class Taken(BaseModel):
    """Answer to what the plugin sends back: taken, and whether it was the first time."""

    id: str
    new: bool = Field(description="False: this id had already arrived, nothing changed.")
