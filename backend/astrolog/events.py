"""What a run yields to the board, and its closing receipt: shared by spine and pipeline."""

from collections.abc import Callable, Generator, Iterable, Mapping
from typing import Any

type Event = dict[str, Any]
type Factory = Callable[[], Generator[Event]]


def receipt(
    status: str,
    reason: str | None,
    counts: Mapping[str, int],
    errors: Iterable[Mapping[str, Any]],
    **extra: object,
) -> Event:
    """The board stops at the first event with `done`."""
    return {
        "done": True,
        "status": status,
        "reason": reason,
        **counts,
        "errors_detail": list(errors),
        **extra,
    }
