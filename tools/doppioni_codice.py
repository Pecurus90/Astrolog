"""One fact, one home in the code: measures of the same fact in two places (piano 44.3.2.2.2).

Each function gives entries for `tools/ordine.py`, whose list only shrinks:
  gemelle    two classes of two files with the same fields (one shape, two homes).
  grandezze  a quantity of the glossary (`docs/domini/glossario.md`, column `casa`) computed
             outside its home: an assignment, a keyword, a dict key or a TS field with the
             quantity's code name and a value that is not a read; a home that does not exist;
             a NewType of a home built outside the module that defines it.
Out, on purpose: tests (they repeat expected values), tools/ (tools, not the app); a nested
function counts as its parent, with which it lives.
A formula renamed (the same hours under another name) the AST cannot see: `simili` catches it on
the touched items.
"""

import ast
import itertools
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import simili
from voce import ROOT, Entry

GLOSSARY = "docs/domini/glossario.md"
TIED = "backend/tests/test_models_match_dataclasses.py"
TIED_PAIR = re.compile(r"\((models\w*)\.(\w+), (\w+)\.(\w+),")
BACKEND = "backend/astrolog"
FRONTEND = "frontend/src"
CODE = re.compile(r"`([^`]+)`")
IDENT = re.compile(r"^[a-z_][a-z0-9_]*$")
# Casts of one read keep it a read: `int(row["dark_s"])` copies, it does not compute.
CASTS = frozenset({"int", "float", "str", "bool", "round"})
BRACKETS = re.compile(r"\([^)]*\)")
# The frontend formats: a value computes only with arithmetic, Math, a sum or a statistic.
TS_COMPUTES = re.compile(
    r"[\w)\]]\s*[-+*/%]\s*[\w(]|\bMath\.|\.reduce\(|\.length\b|statistic|media|mediana|somma"
)
TS_SKIP = ("schema.d.ts",)
# `<expression> AS <name>` in an SQL string; the expression starts after SELECT or a comma.
# A bracket is one item only past what a character can read, a comma or SELECT (CodeQL py/redos).
SQL_ALIAS = re.compile(
    r"(?:SELECT|,)\s+((?:(?!\bSELECT\b)[^,]|\((?=[^()]*?(?:,|\bSELECT\b))[^()]*\))+?)"
    r"\s+AS\s+(\w+)\b",
    re.I,
)
SQL_READ = re.compile(r"^[\w.]+$")
TS_COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.DOTALL)
# A formatter keyed by the field (`{ sqm: (v) => ... }`) writes text, not the quantity.
TS_ARROW = re.compile(r"^(async\s+)?(\([^)]*\)|\w+)\s*(:\s*[\w<>\[\]| ]+)?\s*=>|^function\b")


@dataclass(frozen=True)
class Home:
    """A glossary row with a home: its code names and the function that alone computes them."""

    names: tuple[str, ...]
    home: str


def _code_names(cell: str) -> tuple[str, ...]:
    """Code names of a row; the words in brackets are its values (`under`, `over`), not names."""
    names = []
    for token in CODE.findall(BRACKETS.sub("", cell)):
        last = token.split(".")[-1]
        if IDENT.match(last) and last not in names and not token.endswith(".py"):
            names.append(last)
    return tuple(names)


def homes(text: str) -> list[Home]:
    """Rows of the glossary whose fifth column names a home."""
    found = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        if not line.startswith("| ") or len(cells) < 5 or cells[0] == "cosa e'":
            continue
        home = CODE.findall(cells[4])
        names = _code_names(cells[1])
        if home and names:
            found.append(Home(names, home[0]))
    return found


def _home_place(root: Path, home: str) -> tuple[str, str]:
    """The file of a home (`astrolog.sun.night_dark`) and the function's name in it."""
    parts = home.split(".")
    for cut in range(len(parts) - 1, 0, -1):
        module = Path("backend", *parts[:cut])
        for candidate in (module.with_suffix(".py"), module / "__init__.py"):
            if (root / candidate).exists():
                return candidate.as_posix(), ".".join(parts[cut:])
    return Path("backend", *parts[:-1]).with_suffix(".py").as_posix(), parts[-1]


def _units(tree: ast.Module) -> Iterator[tuple[str, ast.AST]]:
    """Top-level functions and methods, by qualified name; nested ones live inside them."""
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield node.name, node
        elif isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    yield f"{node.name}.{item.name}", item


def _called(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    return func.attr if isinstance(func, ast.Attribute) else ""


def _call_key(node: ast.Call) -> str:
    """`f` for `f(...)`, `m.f` for `m.f(...)`: how a file calls what it imported."""
    func = node.func
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        return f"{func.value.id}.{func.attr}"
    return _called(node)


def _is_module(imported: str, dotted: str) -> bool:
    """An import's module (relative dots dropped) names the home's module: its parts end it."""
    parts = [p for p in imported.split(".") if p]
    return bool(parts) and dotted.split(".")[-len(parts) :] == parts


def _home_calls(tree: ast.Module, rel: str, places: dict[str, tuple]) -> frozenset[str]:
    """How this file calls a home: its bare name in the home's module, or as it imported it."""
    keys = set()
    for file, func in places.values():
        dotted = file.removeprefix("backend/").removesuffix(".py").removesuffix("/__init__")
        dotted = dotted.replace("/", ".")
        if rel == file:
            keys.add(func)
        for node in ast.walk(tree):
            if not isinstance(node, ast.ImportFrom):
                continue
            for alias in node.names:
                used = alias.asname or alias.name
                if alias.name == func and _is_module(node.module or "", dotted):
                    keys.add(used)
                elif _is_module(f"{node.module or ''}.{alias.name}", dotted):
                    keys.add(f"{used}.{func}")
    return frozenset(keys)


def _reads(node: ast.AST | None, home_funcs: frozenset[str]) -> bool:
    """A value that copies what is there: a name, a field, a constant, a cast, the home's call."""
    if node is None or isinstance(node, (ast.Constant, ast.Name)):
        return True
    if isinstance(node, (ast.Attribute, ast.Subscript)):
        return _reads(node.value, home_funcs)
    if isinstance(node, ast.BoolOp):
        return all(_reads(v, home_funcs) for v in node.values)
    if isinstance(node, ast.IfExp):
        return _reads(node.body, home_funcs) and _reads(node.orelse, home_funcs)
    if isinstance(node, ast.Call):
        if _call_key(node) in home_funcs:
            return True
        name = _called(node)
        return name in CASTS and len(node.args) == 1 and _reads(node.args[0], home_funcs)
    return False


def _target_name(target: ast.AST) -> str:
    if isinstance(target, ast.Name):
        return target.id
    if isinstance(target, ast.Attribute):
        return target.attr
    if isinstance(target, ast.Subscript) and isinstance(target.slice, ast.Constant):
        return str(target.slice.value)
    return ""


def class_fields(trees: list[ast.Module]) -> dict[str, list[str]]:
    """Annotated fields of every class, in order: a positional argument fills one of them."""
    fields: dict[str, list[str]] = {}
    for tree in trees:
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                fields[node.name] = [
                    item.target.id
                    for item in node.body
                    if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name)
                ]
    return fields


def _writes(
    node: ast.AST, fields: dict[str, list[str]] | None = None
) -> Iterator[tuple[str, ast.AST | None]]:
    """(name, value) of every place a node gives a value to a name."""
    if isinstance(node, ast.Call) and fields:
        names = fields.get(_called(node), [])
        yield from zip(names, node.args, strict=False)
    if isinstance(node, ast.Assign):
        for target in node.targets:
            yield _target_name(target), node.value
    elif isinstance(node, ast.AnnAssign) and node.value is not None:
        yield _target_name(node.target), node.value
    elif isinstance(node, ast.AugAssign):
        yield _target_name(node.target), node
    elif isinstance(node, ast.Call):
        yield from ((k.arg or "", k.value) for k in node.keywords)
    elif isinstance(node, ast.Dict):
        for key, value in zip(node.keys, node.values, strict=True):
            if isinstance(key, ast.Constant):
                yield str(key.value), value


def _python_files(root: Path) -> list[Path]:
    return sorted(p for p in (root / BACKEND).rglob("*.py") if "__pycache__" not in p.parts)


def _computes(
    unit: ast.AST, names: dict[str, Home], home_funcs: frozenset[str], fields: dict
) -> set[str]:
    return {
        name
        for node in ast.walk(unit)
        for name, value in _writes(node, fields)
        if name in names and not _reads(value, home_funcs)
    }


def _sql_computes(unit: ast.AST, names: dict[str, Home]) -> set[str]:
    """Names an SQL string computes: `SUM(...) AS dark_s`, not `n.dark_s AS dark_s`."""
    found = set()
    for node in ast.walk(unit):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            for expression, name in SQL_ALIAS.findall(node.value):
                if name in names and not SQL_READ.match(expression):
                    found.add(name)
    return found


def _module_level(tree: ast.Module) -> ast.Module:
    """The statements outside functions and classes: constants, SQL among them."""
    kinds = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    return ast.Module(body=[n for n in tree.body if not isinstance(n, kinds)], type_ignores=[])


def _python_entries(root: Path, by_name: dict[str, Home], places: dict[str, tuple]) -> list:
    """The home's module is its house: helpers and SQL of the home live there."""
    trees = {
        path.relative_to(root).as_posix(): ast.parse(path.read_text(encoding="utf-8"))
        for path in _python_files(root)
    }
    fields = class_fields(list(trees.values()))
    entries = []
    # a module that imports a home passes it on: `inspection` re-exports `levels.sampling_class`
    relays = {
        f"{rel}#{key}": (rel, key)
        for rel, tree in trees.items()
        for key in _home_calls(tree, rel, places)
        if "." not in key
    }
    for rel, tree in trees.items():
        home_funcs = _home_calls(tree, rel, {**places, **relays})
        units = [*_units(tree), ("modulo", _module_level(tree))]
        for unit_name, unit in units:
            computed = _computes(unit, by_name, home_funcs, fields) | _sql_computes(unit, by_name)
            for name in sorted(computed):
                home_file = places[by_name[name].home][0]
                if rel == home_file:
                    continue
                files = tuple(sorted({rel, home_file}))
                entries.append(Entry("grandezze", files, f"{name} in {unit_name}"))
    return entries


def _ts_value(text: str, start: int) -> str:
    """The expression after `:` or `=` up to a comma, a brace or a line end at depth zero."""
    depth, end = 0, start
    while end < len(text):
        char = text[end]
        if char in "([{":
            depth += 1
        elif char in ")]}" and depth == 0 or char in ",;\n" and depth == 0:
            break
        elif char in ")]}":
            depth -= 1
        end += 1
    return text[start:end].strip()


def _frontend_entries(root: Path, by_name: dict[str, Home], places: dict[str, tuple]) -> list:
    entries = []
    paths = sorted([*(root / FRONTEND).rglob("*.ts"), *(root / FRONTEND).rglob("*.tsx")])
    for path in paths:
        if path.name in TS_SKIP:
            continue
        text = TS_COMMENT.sub("", path.read_text(encoding="utf-8"))
        rel = path.relative_to(root).as_posix()
        for name, home in by_name.items():
            for match in re.finditer(rf"(?<![\w$.]){name}\s*\??\s*[:=](?![=>])", text):
                value = _ts_value(text, match.end())
                if TS_COMPUTES.search(value) and not TS_ARROW.match(value):
                    files = tuple(sorted({rel, places[home.home][0]}))
                    entries.append(Entry("grandezze", files, f"{name} = {' '.join(value.split())}"))
    return entries


def _missing_homes(root: Path, places: dict[str, tuple], by_home: dict[str, Home]) -> list:
    entries = []
    for home, (file, func) in places.items():
        path = root / file
        if path.exists():
            tree = ast.parse(path.read_text(encoding="utf-8"))
            if func in dict(_units(tree)):
                continue
        files = tuple(sorted({file, GLOSSARY}))
        name = by_home[home].names[0]
        entries.append(Entry("grandezze", files, f"casa {home} di {name} non esiste"))
    return entries


def _newtypes(root: Path) -> list[Entry]:
    """NewTypes of the app, each built only in the module that defines it."""
    defined: dict[str, str] = {}
    trees = {}
    for path in _python_files(root):
        rel = path.relative_to(root).as_posix()
        trees[rel] = ast.parse(path.read_text(encoding="utf-8"))
        for node in trees[rel].body:
            if (
                isinstance(node, ast.Assign)
                and isinstance(node.value, ast.Call)
                and _called(node.value) == "NewType"
            ):
                defined.update({t.id: rel for t in node.targets if isinstance(t, ast.Name)})
    entries = []
    for rel, tree in trees.items():
        for unit_name, unit in _units(tree):
            built = {_called(n) for n in ast.walk(unit) if isinstance(n, ast.Call)} & defined.keys()
            for kind in sorted(k for k in built if defined[k] != rel):
                files = tuple(sorted({rel, defined[kind]}))
                entries.append(Entry("grandezze", files, f"{kind} costruito in {unit_name}"))
    return entries


def twins(root: Path = ROOT) -> list[Entry]:
    """Classes of two files with the same fields: the API model copied from the computation's
    dataclass, or the other way round. One shape, one home: the other inherits or is it. A pair
    tied by `test_models_match_dataclasses.py` is a copy kept on purpose, field by field."""
    tied_text = (root / TIED).read_text(encoding="utf-8") if (root / TIED).exists() else ""
    tied = {frozenset({(m, a), (n, b)}) for m, a, n, b in TIED_PAIR.findall(tied_text)}
    shapes: dict[frozenset[str], list[tuple[str, str]]] = {}
    for path in _python_files(root):
        rel = path.relative_to(root).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for name, fields in class_fields([tree]).items():
            if len(fields) >= simili.MIN_FIELDS:
                key = frozenset(map(simili.field_key, fields))
                shapes.setdefault(key, []).append((rel, name))
    entries = []
    for group in shapes.values():
        for (rel_a, a), (rel_b, b) in itertools.combinations(sorted(group), 2):
            pair = frozenset({(Path(rel_a).stem, a), (Path(rel_b).stem, b)})
            if rel_a != rel_b and pair not in tied:
                entries.append(Entry("gemelle", tuple(sorted({rel_a, rel_b})), f"{a} = {b}"))
    return sorted(entries, key=Entry.line)


def quantities(root: Path = ROOT, rows: list[Home] | None = None) -> list[Entry]:
    """Quantities of the glossary computed outside their home, and homes that are gone."""
    if rows is None:
        rows = homes((root / GLOSSARY).read_text(encoding="utf-8"))
    places = {row.home: _home_place(root, row.home) for row in rows}
    by_name = {name: row for row in rows for name in row.names}
    by_home = {row.home: row for row in rows}
    entries = _missing_homes(root, places, by_home)
    entries += _python_entries(root, by_name, places)
    entries += _frontend_entries(root, by_name, places)
    entries += _newtypes(root)
    return sorted(set(entries), key=Entry.line)
