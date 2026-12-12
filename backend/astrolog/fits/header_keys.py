"""Reading an ASTAP `.wcs`: the typed getters. The frame's own fields: `pipeline/card.py`."""

import math
from typing import Any, Protocol


class HeaderLike(Protocol):
    """The cards of an ASTAP `.wcs`: only `.get`."""

    def get(self, key: str, default: Any = None, /) -> Any:
        """The value of a header key, or the default when the key is absent."""


def first(header: HeaderLike, *keys: str) -> Any:
    """The first present, non-blank value among `keys`, raw."""
    for k in keys:
        v = header.get(k)
        if v is None:
            continue
        if isinstance(v, str) and not v.strip():
            continue
        return v
    return None


def as_float(v: Any) -> float | None:
    """A header value as a finite float; missing, not a number, NaN or infinite: None."""
    if v is None:
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    if math.isnan(x) or math.isinf(x):
        return None
    return x
