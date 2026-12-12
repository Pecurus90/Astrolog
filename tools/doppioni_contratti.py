"""A contract that says what the code no longer does (piano 44.3.2.2.2, misura 8).

One tool of `tools/ordine.py`, whose list only shrinks:
  contratti  in `docs/domini/*.md`, a term in backticks that names the code: a file
             (`spine/counts.py`, `Notti.tsx`) that is gone, a name of a module (`counts.counts_on`)
             or a column of a table (`frames.found_key`) that is gone, and a constant
             (`MOON_FLOOR_DEG`) said in the same sentence with a number the code does not hold.
A term whose head is no module and no table (`notte.fine`, a key of the settings) is no code:
out. Numbers with a source are bound by `tools/registro.py`; here only the named constants.
"""

import ast
import re
from pathlib import Path

import doppioni_dati
from voce import ROOT, Entry

DOMAINS = "docs/domini"
# the map of the old project: its terms name old/, which lives only on Marco's disk
HISTORY = ("ereditato.md",)
CODE_DIRS = ("backend", "frontend/src", "frontend/tests", "tools", ".claude", "docs", "handoff")
SKIP_DIRS = {"node_modules", "__pycache__", ".venv", "dist"}
TERM = re.compile(r"`([^`\s]+)`")
FILE_TERM = re.compile(r"^[\w./-]+\.(py|tsx?|sql|css|js|json|toml|ya?ml|md)$")
DOTTED = re.compile(r"^([a-z_][a-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)$")
CONSTANT = re.compile(r"^[A-Z][A-Z0-9_]{2,}$")
# a number after the constant, before the sentence ends: `NAME` (30 gradi), `NAME` vale 25
SAID_NUMBER = re.compile(r"^[^.;`\n]{0,40}?(?<![\w.,])(\d+(?:,\d+)?)(?![\w,])")
# a number just before the constant in brackets: sopra 22 (`GOOD_SQM`)
SAID_BEFORE = re.compile(r"(?<![\w.,])(\d+(?:,\d+)?)\s*\(\s*$")
DEFINED = r"^\s*(?:async def|def|class)\s+{0}\b|^\s*{0}\s*[:=]"


def _files(root: Path) -> list[str]:
    found = []
    for top in CODE_DIRS:
        for path in (root / top).rglob("*"):
            if path.is_file() and not SKIP_DIRS & set(path.parts):
                found.append(path.relative_to(root).as_posix())
    return found


def _file_exists(term: str, files: list[str]) -> bool:
    path = term.split(":")[0]
    return any(f == path or f.endswith("/" + path) for f in files)


def _modules(files: list[str]) -> dict[str, list[str]]:
    by_stem: dict[str, list[str]] = {}
    for rel in files:
        if rel.endswith(".py"):
            by_stem.setdefault(Path(rel).stem, []).append(rel)
    return by_stem


def _constants(root: Path, files: list[str]) -> dict[str, set[float]]:
    """Numbers of the module constants of the backend, by name."""
    found: dict[str, set[float]] = {}
    for rel in files:
        if not (rel.startswith("backend/astrolog/") and rel.endswith(".py")):
            continue
        for node in ast.parse((root / rel).read_text(encoding="utf-8")).body:
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
                value = node.value.value
                if isinstance(value, int | float) and not isinstance(value, bool):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            found.setdefault(target.id, set()).add(float(value))
    return found


class _Code:
    """What the code holds, read once: files, modules, tables, constants."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.files = _files(root)
        self.modules = _modules(self.files)
        schema = root / doppioni_dati.SCHEMA
        text = schema.read_text(encoding="utf-8") if schema.is_file() else ""
        self.tables = {name: set(cols) for name, (cols, _, _) in doppioni_dati.raw(text).items()}
        self.constants = _constants(root, self.files)
        # keys of the translations and fields of the answers: `review.inHand` is no module's
        self.frontend = "\n".join(
            (root / rel).read_text(encoding="utf-8")
            for rel in self.files
            if rel.startswith("frontend/src/") and rel.endswith((".ts", ".tsx"))
        )

    def defines(self, module: str, name: str) -> bool:
        pattern = re.compile(DEFINED.format(re.escape(name)), re.MULTILINE)
        homes = self.modules[module]
        # a backend module is the one a contract names; a namesake in tools/ is another
        homes = [r for r in homes if r.startswith("backend/")] or homes
        for rel in homes:
            if pattern.search((self.root / rel).read_text(encoding="utf-8")):
                return True
            if (self.root / rel).with_suffix("").joinpath(f"{name}.py").is_file():
                return True
        return False

    def gone(self, term: str) -> str | None:
        """Why a term of the code is no longer true, or None."""
        if term.startswith("old/"):
            return None
        if FILE_TERM.match(term.split(":")[0]):
            return None if _file_exists(term, self.files) else "nessun file"
        if dotted := DOTTED.match(term):
            head, name = dotted.groups()
            if name in self.tables.get(head, ()) or term in self.frontend:
                return None
            if head in self.modules and self.defines(head, name):
                return None
            if head in self.tables:
                return "nessuna colonna"
            if head in self.modules:
                return "nessun nome"
        return None


def _said_numbers(code: _Code, text: str) -> list[str]:
    found = []
    for match in TERM.finditer(text):
        name = match.group(1)
        said = SAID_BEFORE.search(text[max(0, match.start() - 20) : match.start()])
        said = said or SAID_NUMBER.match(text[match.end() :])
        if not (CONSTANT.match(name) and name in code.constants and said):
            continue
        number = float(said.group(1).replace(",", "."))
        if number not in code.constants[name]:
            held = ", ".join(f"{v:g}" for v in sorted(code.constants[name]))
            found.append(f"`{name}` {said.group(1)}: nel codice {held}")
    return found


def contracts(root: Path = ROOT) -> list[Entry]:
    code = _Code(root)
    entries = set()
    for path in sorted((root / DOMAINS).glob("*.md")):
        if path.name in HISTORY:
            continue
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        for term in set(TERM.findall(text)):
            if why := code.gone(term):
                entries.add(Entry("contratti", (rel,), f"`{term}`: {why}"))
        entries |= {Entry("contratti", (rel,), said) for said in _said_numbers(code, text)}
    return sorted(entries, key=Entry.line)
