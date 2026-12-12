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
I18N = "frontend/src/i18n"
I18N_ENTRY = re.compile(r'^\s*"([\w.]+)":\s*"((?:[^"\\]|\\.)*)",?\s*$', re.MULTILINE)
TEXT_WORDS = 3  # shorter texts ("Riprova", "Notti") are words of the UI, one per page [T]
# Where the method lives: the rules, the recipes, the skills, the agents, the hooks, the
# configurations of the checks. ADRs are history (Nygard): out.
METHOD_FILES = (
    "CLAUDE.md",
    ".pre-commit-config.yaml",
    "ruff.toml",
    "frontend/eslint.config.js",
    "frontend/eslint.ordine.config.js",
    "tools/commenti.py",
    "tools/tetti.py",
)
METHOD_GLOBS = (".claude/agents/*.md", ".claude/commands/*.md", ".claude/skills/*/SKILL.md")
METHOD_GLOBS += (".claude/hooks/*.py",)
SAID = re.compile(r"\b(\d+)\s+(righe|minuti|worker|giri|revisori|secondi|caratteri|parole)\b")
CONFIGURED = (
    (re.compile(r"--max-module-lines=(\d+)"), "righe"),
    (re.compile(r"\"max-lines\"\D{0,40}?(\d+)"), "righe"),
    (re.compile(r"\bMAX_LINES\s*=\s*(\d+)"), "righe"),
    (re.compile(r"\bcomplexity\"?:\s*\[\"error\",\s*(\d+)"), "di complessita'"),
    (re.compile(r"\"max-params\":\s*\[\"error\",\s*(\d+)"), "parametri"),
    (re.compile(r"\"max-statements\":\s*\[\"error\",\s*(\d+)"), "istruzioni"),
)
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


def _italian_texts(root: Path) -> dict[str, list[tuple[str, str, str]]]:
    """Italian texts by their spoken form (spaces and capitals aside): (file, key, text)."""
    found: dict[str, list[tuple[str, str, str]]] = {}
    for path in sorted((root / I18N).glob("it*.ts")):
        rel = path.relative_to(root).as_posix()
        for key, raw in I18N_ENTRY.findall(path.read_text(encoding="utf-8")):
            text = " ".join(raw.split())
            if len(text.split()) >= TEXT_WORDS:
                found.setdefault(text.casefold(), []).append((rel, key, text))
    return found


def texts(root: Path = ROOT) -> list[Entry]:
    """One Italian text under two keys: one thing said twice, or two things said alike."""
    entries = []
    for same in _italian_texts(root).values():
        if len(same) > 1:
            files = tuple(sorted({rel for rel, _, _ in same}))
            keys = " = ".join(sorted(key for _, key, _ in same))
            entries.append(Entry("testi", files, f"{same[0][2]!r}: {keys}"))
    return sorted(entries, key=Entry.line)


def _method_files(root: Path) -> list[Path]:
    paths = [root / name for name in METHOD_FILES]
    for pattern in METHOD_GLOBS:
        paths += root.glob(pattern)
    return sorted(p for p in paths if p.is_file())


def _numbers_of(text: str) -> set[tuple[str, str]]:
    found = {(n, unit) for n, unit in SAID.findall(text)}
    for pattern, unit in CONFIGURED:
        found |= {(n, unit) for n in pattern.findall(text)}
    return found


def method(root: Path = ROOT) -> list[Entry]:
    """A number of the method (`1000 righe`, `10 minuti`) said in two homes: rule, recipe, skill,
    agent, hook or configuration. One home says it, the others point at it."""
    homes: dict[tuple[str, str], set[str]] = {}
    for path in _method_files(root):
        rel = path.relative_to(root).as_posix()
        for fact in _numbers_of(path.read_text(encoding="utf-8")):
            homes.setdefault(fact, set()).add(rel)
    return sorted(
        (
            Entry("metodo", tuple(sorted(files)), f"{n} {unit}")
            for (n, unit), files in homes.items()
            if len(files) > 1
        ),
        key=Entry.line,
    )


def libraries(root: Path = ROOT) -> list[Entry]:
    """Pairs of dependencies, per manifest, that do the same trade."""
    entries = []
    for manifest, names in ((PYPROJECT, _python_names(root)), (PACKAGE, _node_names(root))):
        for trade, known in sorted(TRADES.items()):
            same = sorted((names & known) - ORACLES)
            if len(same) > 1:
                entries.append(Entry("librerie", (manifest,), f"{trade}: {', '.join(same)}"))
    return sorted(entries, key=Entry.line)
