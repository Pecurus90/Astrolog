"""One fact, one home outside the code: libraries (piano 44.3.2.2.2).

One function per tool of `tools/ordine.py`, whose list only shrinks:
  librerie  two dependencies of one manifest (frontend/package.json, backend/pyproject.toml,
            runtime and dev together) doing the same trade. The trades are written here, with
            the libraries known for each; a library of no listed trade is no entry.
"""

import json
import re
import tomllib
from pathlib import Path

from voce import ROOT, Entry

PACKAGE = "frontend/package.json"
PYPROJECT = "backend/pyproject.toml"
TRADES = {
    "date": {"dayjs", "date-fns", "moment", "luxon", "pendulum", "arrow", "python-dateutil"},
    "grafici": {"chart.js", "recharts", "d3", "plotly", "echarts", "victory", "matplotlib"},
    "http": {"axios", "ky", "openapi-fetch", "requests", "httpx", "urllib3", "aiohttp"},
    "effemeridi": {"skyfield", "pyerfa", "astropy", "ephem", "jplephem"},
    "immagini": {"pillow", "opencv-python", "scikit-image", "imageio"},
    "fusi dalle coordinate": {"tzfpy", "timezonefinder"},
    "stato del frontend": {"@tanstack/react-query", "swr", "redux", "zustand", "jotai", "mobx"},
    "router": {"react-router", "@tanstack/react-router", "wouter"},
    "test del frontend": {"vitest", "jest", "mocha"},
    "test del backend": {"pytest", "nose2"},
    "fit": {"scipy", "lmfit"},
    "stelle": {"sep", "photutils"},
}
# astropy checks our ephemeris and FITS reading in the tests, never in the app [T]
ORACLES = frozenset({"astropy"})
REQUIREMENT = re.compile(r"^\s*([A-Za-z0-9_.\-\[\]]+?)\s*(\[.*\])?\s*([<>=!~;].*)?$")


def _python_names(root: Path) -> set[str]:
    project = tomllib.loads((root / PYPROJECT).read_text(encoding="utf-8"))["project"]
    found = list(project.get("dependencies", []))
    for extra in project.get("optional-dependencies", {}).values():
        found += extra
    return {m.group(1).lower() for r in found if (m := REQUIREMENT.match(r))}


def _node_names(root: Path) -> set[str]:
    package = json.loads((root / PACKAGE).read_text(encoding="utf-8"))
    return {*package.get("dependencies", {}), *package.get("devDependencies", {})}


def libraries(root: Path = ROOT) -> list[Entry]:
    """Pairs of dependencies, per manifest, that do the same trade."""
    entries = []
    for manifest, names in ((PYPROJECT, _python_names(root)), (PACKAGE, _node_names(root))):
        for trade, known in sorted(TRADES.items()):
            same = sorted((names & known) - ORACLES)
            if len(same) > 1:
                entries.append(Entry("librerie", (manifest,), f"{trade}: {', '.join(same)}"))
    return sorted(entries, key=Entry.line)
