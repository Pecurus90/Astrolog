"""VizieR's catalogues as tab-separated text: one question, the first server that answers."""

from collections.abc import Callable, Iterator

from . import lists

# VizieR's servers, the CDS first, then its official mirror.
SERVERS = ("https://vizier.cds.unistra.fr", "https://vizier.cfa.harvard.edu")


def ask(fetch: Callable[[str], object], query: str) -> str:
    """The answer to a query, from the mirror when the CDS does not give one."""
    first, last = SERVERS
    try:
        return str(lists.ask(fetch, first + query))
    except lists.StoppedError:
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
