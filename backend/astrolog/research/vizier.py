"""VizieR's catalogues as tab-separated text: one question, the first server that answers."""

from collections.abc import Callable, Iterator
from contextlib import suppress

from . import lists

# VizieR's servers, the CDS first, then its mirrors: Harvard and South Africa.
SERVERS = (
    "https://vizier.cds.unistra.fr",
    "https://vizier.cfa.harvard.edu",
    "https://vizier.idia.ac.za",
)


def ask(fetch: Callable[[str], object], query: str) -> str:
    """The answer to a query, from the first server that gives one."""
    *others, last = SERVERS
    for server in others:
        with suppress(lists.StoppedError):
            return str(lists.ask(fetch, server + query))
    return str(lists.ask(fetch, last + query))


def rows(text: str) -> Iterator[dict[str, str]]:
    """The rows of a tab-separated answer: names, units and dashes, then the data."""
    lines = [r for r in text.splitlines() if r.strip() and not r.startswith("#")]
    if not lines:
        return
    names = [n.strip() for n in lines[0].split("\t")]
    for line in lines[3:]:
        values = [v.strip() for v in line.split("\t")]
        if len(values) == len(names):
            yield dict(zip(names, values, strict=True))
