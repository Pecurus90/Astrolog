"""The same value in two places: named constants, unit values and SQL conditions (44.3.2.2.2).

One tool of `tools/ordine.py`, `costanti`, with three kinds of entry:
  - a distinctive value named by constants in two files, backend and frontend together
    (`200: PAGE = PER_PAGINA`); small integers and common counts are everyone's, not a fact;
  - a value of `units.py` or `levels.py` written by hand in a computation or a comparison
    elsewhere (`dark / 3600`, `lit >= 65`): the constant has a name, the copy forgets it;
  - an SQL condition written by hand in three files or more, whose home is a constant.
Out, on purpose: tests (they repeat expected values), tools/ (tools, not the app). Two values
equal by chance (`SECONDS_PER_HOUR`, `ARCSEC_PER_DEG`) stay together in one entry: the cleanup
answers it, the list only shrinks.
"""

import ast
import re
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path

from voce import ROOT, Entry

BACKEND = "backend/astrolog"
FRONTEND = "frontend/src"
TS_SKIP = ("schema.d.ts",)
PY_CONSTANT = re.compile(r"^_?[A-Z][A-Z0-9_]*$")
TS_CONSTANT = re.compile(
    r"^\s*(?:export\s+)?const\s+([A-Z_][A-Z0-9_]*)\s*(?::[^=]+)?=\s*"
    r"(-?[\d_]+(?:\.\d+)?(?:e-?\d+)?|\"[^\"\\]*\"|'[^'\\]*')\s*(?:as const)?\s*;?\s*$",
    re.MULTILINE,
)
# Values everyone writes for their own reasons: small integers, percent and per-mille bases,
# minutes, hours of a day, a full turn, a half [T].
# Words of a name that say its unit or its bound, not its fact: two names share a fact only
# through another word [T].
GENERIC = frozenset(
    {"MS", "S", "PX", "DEG", "PCT", "MAX", "MIN", "DEFAULT", "LIMIT", "N", "PER", "OF", "TO", "A"}
)
COMMON = frozenset({100.0, 1000.0, 60.0, 24.0, 360.0, 0.5})
SMALL = 10  # integers up to this are counts and indices, not facts [T]
LONG_TEXT = 12  # a string this long or longer is a fact (SQL, a path), not a word [T]
UNIT_FILES = ("backend/astrolog/units.py", "backend/astrolog/levels.py")
OPERATORS = (ast.Mult, ast.Div, ast.FloorDiv, ast.Mod)
TS_COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.DOTALL)
TS_STRING = re.compile(r"`(?:[^`\\]|\\.)*`|\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'")
TS_NUMBER = re.compile(
    r"(?:\*|/|%|<=?|(?<!=)>=?|[=!]==?)\s*(\d[\d_]*(?:\.\d+)?)\b"
    r"|\b(\d[\d_]*(?:\.\d+)?)\s*(?:\*|/|%|<=?|(?<!=)>=?|[=!]==)"
)
SQL_CONDITION = re.compile(
    r"\b(?:WHERE|AND|OR|ON)\s+(.+?)"
    r"(?=\s+(?:AND|OR|WHERE|GROUP|ORDER|LIMIT|HAVING|JOIN|LEFT|INNER|UNION|SET)\b|\)|$)",
    re.DOTALL,
)
SQL_ALIAS = re.compile(r"\b[a-z_]\w*\.(?=[a-z_])")
SQL_TEST = re.compile(r"\bIS\b|\bIN\b|\bLIKE\b|[=<>]")
SQL_LITERAL = re.compile(r"\bNULL\b|'[^']*'|\b\d+(?:\.\d+)?\b", re.IGNORECASE)
SQL_STATEMENT = re.compile(r"\b(SELECT|FROM|UPDATE|INSERT|DELETE)\b")
SQL_FILES = 3  # a condition in this many files has lost its home [T]


def _shown(value: float | str) -> str:
    if isinstance(value, str):
        return repr(value)
    return str(int(value)) if float(value).is_integer() else repr(value)


def _distinctive(value: float | str) -> bool:
    if isinstance(value, str):
        return len(value) >= LONG_TEXT
    if value in COMMON:
        return False
    return not (float(value).is_integer() and abs(value) <= SMALL)


def _python_files(root: Path) -> list[Path]:
    return sorted(p for p in (root / BACKEND).rglob("*.py") if "__pycache__" not in p.parts)


def _ts_files(root: Path) -> list[Path]:
    paths = [*(root / FRONTEND).rglob("*.ts"), *(root / FRONTEND).rglob("*.tsx")]
    return sorted(p for p in paths if p.name not in TS_SKIP)


def _literal(node: ast.AST) -> float | str | None:
    if isinstance(node, ast.Constant) and not isinstance(node.value, bool):
        if isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node.value, str):
            return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        inner = _literal(node.operand)
        return -inner if isinstance(inner, float) else None
    return None


def _python_constants(rel: str, tree: ast.Module) -> Iterator[tuple[str, str, float | str]]:
    for node in tree.body:
        targets = node.targets if isinstance(node, ast.Assign) else []
        if isinstance(node, ast.AnnAssign) and node.value is not None:
            targets = [node.target]
        value = _literal(node.value) if targets else None  # type: ignore[union-attr]
        for target in targets:
            if isinstance(target, ast.Name) and PY_CONSTANT.match(target.id) and value is not None:
                yield rel, target.id, value


def _ts_constants(rel: str, text: str) -> Iterator[tuple[str, str, float | str]]:
    for name, raw in TS_CONSTANT.findall(text):
        value = raw[1:-1] if raw[0] in "\"'" else float(raw.replace("_", ""))
        yield rel, name, value


def _trees(root: Path) -> dict[str, ast.Module]:
    return {
        p.relative_to(root).as_posix(): ast.parse(p.read_text(encoding="utf-8"))
        for p in _python_files(root)
    }


def _named(root: Path, trees: dict[str, ast.Module]) -> list[tuple[str, str, float | str]]:
    named = [c for rel, tree in trees.items() for c in _python_constants(rel, tree)]
    for path in _ts_files(root):
        named += _ts_constants(path.relative_to(root).as_posix(), path.read_text(encoding="utf-8"))
    return named


def _words(name: str) -> set[str]:
    return {w for w in name.strip("_").split("_") if w and w not in GENERIC}


def _same_fact(value: float | str, found: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Constants that say the same fact: a copy of a unit value, or a word shared with another
    file's name, or a long text. The same number for two facts (`ZENITH_DEG`, `WRAP_HOURS`) is
    chance."""
    if isinstance(value, str) or any(rel in UNIT_FILES for rel, _ in found):
        return found
    return [
        (rel, name)
        for rel, name in found
        if any(r != rel and _words(name) & _words(n) for r, n in found)
    ]


def _same_values(named: list[tuple[str, str, float | str]]) -> list[Entry]:
    groups: dict[float | str, list[tuple[str, str]]] = defaultdict(list)
    for rel, name, value in named:
        if _distinctive(value):
            groups[value].append((rel, name))
    entries = []
    for value, all_found in groups.items():
        found = _same_fact(value, all_found)
        files = tuple(sorted({rel for rel, _ in found}))
        if len(files) > 1:
            names = " = ".join(sorted({name for _, name in found}))
            entries.append(Entry("costanti", files, f"{_shown(value)}: {names}"))
    return entries


def _unit_values(named: list[tuple[str, str, float | str]]) -> dict[float, list[str]]:
    units: dict[float, list[str]] = defaultdict(list)
    for rel, name, value in named:
        if rel in UNIT_FILES and isinstance(value, float) and _distinctive(value):
            units[value].append(f"{Path(rel).stem}.{name}")
    return {value: sorted(names) for value, names in units.items()}


def _python_numbers(tree: ast.Module) -> set[float]:
    """Numbers inside functions that a product, a quotient or a comparison takes."""
    found = set()
    for top in tree.body:
        if not isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        for node in ast.walk(top):
            operands: list[ast.AST] = []
            if isinstance(node, ast.BinOp) and isinstance(node.op, OPERATORS):
                operands = [node.left, node.right]
            elif isinstance(node, ast.Compare):
                operands = [node.left, *node.comparators]
            found |= {v for o in operands if isinstance(v := _literal(o), float)}
    return found


def _ts_numbers(text: str) -> set[float]:
    code = TS_STRING.sub('""', TS_COMMENT.sub("", text))
    return {float((a or b).replace("_", "")) for a, b in TS_NUMBER.findall(code)}


def _by_hand(root: Path, trees: dict[str, ast.Module], units: dict) -> list[Entry]:
    numbers = {rel: _python_numbers(tree) for rel, tree in trees.items() if rel not in UNIT_FILES}
    for path in _ts_files(root):
        numbers[path.relative_to(root).as_posix()] = _ts_numbers(path.read_text(encoding="utf-8"))
    return [
        Entry("costanti", (rel,), f"{_shown(value)} a mano: {', '.join(units[value])}")
        for rel, found in numbers.items()
        for value in sorted(found & units.keys())
    ]


def _strings(node: ast.AST) -> Iterator[str]:
    """Strings of the code, docstrings out: SQL keywords are written in capitals, prose not."""
    docs = {
        id(n.value)
        for n in ast.walk(node)
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
    }
    for child in ast.walk(node):
        if (
            isinstance(child, ast.Constant)
            and isinstance(child.value, str)
            and id(child) not in docs
        ):
            yield child.value


def _conditions(text: str) -> set[str]:
    found = set()
    for raw in SQL_CONDITION.findall(text):
        condition = SQL_ALIAS.sub("", " ".join(raw.split()))
        if "?" not in condition and SQL_TEST.search(condition) and SQL_LITERAL.search(condition):
            found.add(condition)
    return found


def _sql_by_hand(trees: dict[str, ast.Module]) -> list[Entry]:
    """Conditions written in three files or more; the file holding one as a constant is home."""
    inline: dict[str, set[str]] = defaultdict(set)
    homes: set[tuple[str, str]] = set()
    for rel, tree in trees.items():
        for top in tree.body:
            in_function = isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            for text in _strings(top):
                if not in_function and not SQL_STATEMENT.search(text):
                    # a constant of bare conditions (`COUNTED`) is their home
                    homes |= {(rel, c) for c in _conditions("WHERE " + text)}
                for condition in _conditions(text):
                    inline[condition].add(rel)
    return [
        Entry("costanti", (rel,), f"SQL a mano: {condition}")
        for condition, files in inline.items()
        if len(files) >= SQL_FILES
        for rel in sorted(files)
        if (rel, condition) not in homes
    ]


def constants(root: Path = ROOT) -> list[Entry]:
    """Every entry of `costanti`: named values twice, unit values by hand, SQL by hand."""
    trees = _trees(root)
    named = _named(root, trees)
    entries = _same_values(named)
    entries += _by_hand(root, trees, _unit_values(named))
    entries += _sql_by_hand(trees)
    return sorted(set(entries), key=Entry.line)
