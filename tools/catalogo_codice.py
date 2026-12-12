"""Catalogue of the code (piano 44.3.2.2): every function, component and constant of the app.

Uso: python tools/catalogo_codice.py           esce 1 se una voce non ha descrizione o la pagina e'
                                               vecchia
     python tools/catalogo_codice.py --scrivi  riscrive docs/catalogo-codice.md (mai con voci
                                               senza descrizione)

Items: top-level functions, classes and UPPER_CASE constants of backend/astrolog, and each
class's methods as `Class.method`; top-level functions, components (capitalised, in .tsx),
constants, classes with their methods, interfaces, type aliases and enums of frontend/src.
A class or type carries its own fields (a subclass that reuses another's fields is the cure, not
a copy): names it assigns, a string enum's values, the members of an interface or object type,
the strings of a union of literals. A class's body leaves its methods out: each is its own item.
Every rule of the sheets of frontend/src, read by catalogo_css.py, with its declarations as fields;
a comment is required in the app's sheet, not in Design's, read and never edited.

Out, on purpose: nested functions and types, which live inside one item and enter its body and
its comparison; tools/ and tests, which are not the app and are read by whoever works on them.
The description is the docstring's first paragraph, or the
constant's own end-of-line comment, or the comment right above it; a group comment over a run of
constants describes only the first (inherited, it gave constants words not theirs). A source tag
such as [T] alone, or a lint directive, describes nothing.
"""

import ast
import io
import json
import re
import subprocess
import sys
import tokenize
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

import catalogo_css

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs" / "catalogo-codice.md"
BACKEND = ROOT / "backend" / "astrolog"
FRONTEND_SRC = ROOT / "frontend" / "src"
TS_READER = ROOT / "frontend" / "catalogo-codice.cjs"

PY_CONSTANT = re.compile(r"^_?[A-Z][A-Z0-9_]*$")
SOURCE_TAG = re.compile(r"\[[CUDMPT]\b[^\]]*\]")
DIRECTIVE = re.compile(
    # a noqa's reason excuses the lint: it goes with it, to the end of the comment
    r"\b(noqa\b.*|type:\s*ignore\S*|pyright:\s*\S+|"
    r"fmt:\s*\w+|eslint-disable\S*(\s+[\w/@-]+(,\s*[\w/@-]+)*)?|jscpd:\S*|segnaposto-ok|software-ok)"
)


class Kind(StrEnum):
    FUNCTION = "funzione"
    COMPONENT = "componente"
    CONSTANT = "costante"
    CLASS = "classe"
    METHOD = "metodo"
    TYPE = "tipo"
    RULE = "regola"


PLURAL = {
    Kind.FUNCTION: "funzioni",
    Kind.COMPONENT: "componenti",
    Kind.CONSTANT: "costanti",
    Kind.CLASS: "classi",
    Kind.METHOD: "metodi",
    Kind.TYPE: "tipi",
    Kind.RULE: "regole",
}
# A rule of Design's sheets without comment: catalogued as it is, the gap goes to Design.
DESIGN_BARE = "(di Design, senza commento)"
TS_KINDS = {
    "function": Kind.FUNCTION,
    "component": Kind.COMPONENT,
    "constant": Kind.CONSTANT,
    "class": Kind.CLASS,
    "method": Kind.METHOD,
    "type": Kind.TYPE,
}
# Pydantic's settings, not a field of the shape.
NOT_FIELDS = frozenset({"model_config"})


@dataclass(frozen=True)
class Item:
    """One catalogue entry: where it lives, what it is, what it says, its code, its fields."""

    file: str
    name: str
    kind: Kind
    description: str
    body: str
    fields: frozenset[str] = frozenset()


def clean(text: str) -> str:
    """Comment or docstring text without source tags, lint directives and extra spaces."""
    text = DIRECTIVE.sub("", SOURCE_TAG.sub("", text))
    return re.sub(r"\s+", " ", text).strip(" -:;,")


def _first_paragraph(docstring: str | None) -> str:
    return clean(docstring.strip().split("\n\n")[0]) if docstring else ""


def _python_comments(source: str) -> tuple[dict[int, str], dict[int, str]]:
    """Whole-line comments and end-of-line comments, by 1-based line."""
    whole: dict[int, str] = {}
    trailing: dict[int, str] = {}
    lines = source.splitlines()
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type != tokenize.COMMENT:
            continue
        row, col = token.start
        alone = not lines[row - 1][:col].strip()
        (whole if alone else trailing)[row] = token.string.lstrip("#").strip()
    return whole, trailing


def _comment_above(start: int, comment_of: dict[int, str]) -> str:
    """The comment block right above line `start` (1-based)."""
    row = start - 1
    block: list[str] = []
    while row >= 1 and row in comment_of:
        block.insert(0, comment_of[row])
        row -= 1
    return clean(" ".join(block))


def _constant_names(node: ast.stmt) -> list[str]:
    """UPPER_CASE names an assignment binds, `A, B = ...` included; none if any is not one."""
    if isinstance(node, ast.Assign):
        target = node.targets[0]
    elif isinstance(node, ast.AnnAssign):
        target = node.target
    else:
        return []
    found = target.elts if isinstance(target, ast.Tuple) else [target]
    names = [t.id for t in found if isinstance(t, ast.Name)]
    ok = len(names) == len(found) and all(PY_CONSTANT.match(n) for n in names)
    return names if ok else []


def _is_enum(node: ast.ClassDef) -> bool:
    return any(ast.unparse(base).endswith("Enum") for base in node.bases)


def _class_fields(node: ast.ClassDef) -> frozenset[str]:
    """Names the class body assigns; a string enum by its values, which the API sends."""
    found: set[str] = set()
    for statement in node.body:
        if isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name):
            found.add(statement.target.id)
        elif isinstance(statement, ast.Assign):
            value = statement.value
            if _is_enum(node) and isinstance(value, ast.Constant) and isinstance(value.value, str):
                found.add(value.value)
                continue
            found.update(t.id for t in statement.targets if isinstance(t, ast.Name))
    return frozenset(n for n in found if n not in NOT_FIELDS and not n.startswith("__"))


def _start(node: ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """First line of a definition, decorators included."""
    return min([node.lineno, *(d.lineno for d in node.decorator_list)])


def _class_items(file: str, node: ast.ClassDef, lines: list[str]) -> list[Item]:
    """A class without its methods, then each method as `Class.method`."""
    methods = [s for s in node.body if isinstance(s, ast.FunctionDef | ast.AsyncFunctionDef)]
    dropped = {row for m in methods for row in range(_start(m), (m.end_lineno or m.lineno) + 1)}
    end = node.end_lineno or node.lineno
    kept = [lines[row - 1] for row in range(_start(node), end + 1) if row not in dropped]
    if len(methods) == len(node.body):
        # a class of methods alone: its header still parses
        kept.append(" " * node.body[0].col_offset + "...")
    described = _first_paragraph(ast.get_docstring(node))
    items = [Item(file, node.name, Kind.CLASS, described, "\n".join(kept), _class_fields(node))]
    for method in methods:
        body = "\n".join(lines[method.lineno - 1 : method.end_lineno])
        own = _first_paragraph(ast.get_docstring(method))
        items.append(Item(file, f"{node.name}.{method.name}", Kind.METHOD, own, body))
    return items


def python_items(file: str, source: str) -> list[Item]:
    """Top-level functions, classes with their methods, and UPPER_CASE constants of a module."""
    tree = ast.parse(source)
    lines = source.splitlines()
    whole, trailing = _python_comments(source)
    items: list[Item] = []
    for node in tree.body:
        body = "\n".join(lines[node.lineno - 1 : node.end_lineno])
        if isinstance(node, ast.ClassDef):
            items += _class_items(file, node, lines)
            continue
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            described = _first_paragraph(ast.get_docstring(node))
            items.append(Item(file, node.name, Kind.FUNCTION, described, body))
            continue
        names = _constant_names(node)
        if not names:
            continue
        # its own end-of-line words first, the comment right above after
        end_note = clean(trailing.get(node.lineno, "") or trailing.get(node.end_lineno or 0, ""))
        above = _comment_above(node.lineno, whole)
        items += [Item(file, name, Kind.CONSTANT, end_note or above, body) for name in names]
    return items


def _ts_comment_lines(lines: list[str]) -> dict[int, str]:
    """Whole-line // and /** */ comment lines, by 1-based line, markers stripped."""
    comments: dict[int, str] = {}
    inside = False
    for row, line in enumerate(lines, start=1):
        text = line.strip()
        if inside or text.startswith("/*"):
            inside = not text.endswith("*/")
            comments[row] = re.sub(r"^/\*+|\*+/$|^\*", "", text).strip()
        elif text.startswith("//"):
            comments[row] = text.lstrip("/").strip()
    return comments


def typescript_items(paths: Iterable[Path], root: Path = ROOT) -> list[Item]:
    """Top-level items of TypeScript files and their classes' methods, read by tsc's parser."""
    names = [p.relative_to(root).as_posix() for p in paths]
    if not names:
        return []
    done = subprocess.run(
        ["node", str(TS_READER), *names],
        cwd=root,
        capture_output=True,
        encoding="utf-8",
        check=True,
    )
    texts: dict[str, list[str]] = {}
    items: list[Item] = []
    for found in json.loads(done.stdout):
        file = found["file"]
        if file not in texts:
            texts[file] = (root / file).read_text(encoding="utf-8").splitlines()
        lines = texts[file]
        kind = TS_KINDS[found["kind"]]
        comments = _ts_comment_lines(lines)
        # as in Python: a constant's own end-of-line words first
        end_note = clean(found["trailing"]) if kind in {Kind.CONSTANT, Kind.TYPE} else ""
        described = end_note or _comment_above(found["start"], comments)
        skipped = {row for start, end in found.get("skip", []) for row in range(start, end + 1)}
        rows = range(found["start"], found["end"] + 1)
        body = "\n".join(lines[row - 1] for row in rows if row not in skipped)
        fields = frozenset(found.get("fields", []))
        items.append(Item(file, found["name"], kind, described, body, fields))
    return items


def _python_files() -> list[Path]:
    return sorted(p for p in BACKEND.rglob("*.py") if "__pycache__" not in p.parts)


def _typescript_files() -> list[Path]:
    found = [*FRONTEND_SRC.rglob("*.ts"), *FRONTEND_SRC.rglob("*.tsx")]
    return sorted(p for p in found if not p.name.endswith(".d.ts"))


def css_items(file: str, text: str) -> list[Item]:
    """Every rule of a sheet: selector, comment above, declarations as `property:value` fields."""
    items = []
    for rule in catalogo_css.rules(file, text):
        described = clean(rule.comment) if catalogo_css.described(rule) else ""
        if not described and catalogo_css.is_design(file):
            described = DESIGN_BARE
        items.append(Item(file, rule.name, Kind.RULE, described, rule.body, rule.declarations))
    return items


def collect() -> list[Item]:
    """Every item of backend/astrolog and frontend/src, the rules of its sheets included."""
    items: list[Item] = []
    for path in _python_files():
        items += python_items(path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf-8"))
    for path in catalogo_css.sheets():
        items += css_items(path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf-8"))
    return items + typescript_items(_typescript_files())


def page(items: list[Item]) -> str:
    """docs/catalogo-codice.md: one section per file, one line per item, no line numbers."""
    counts = ", ".join(f"{PLURAL[k]} {sum(1 for i in items if i.kind == k)}" for k in Kind)
    out = [
        "# Catalogo del codice",
        "",
        "Generato da `tools/catalogo_codice.py --scrivi`: non si scrive a mano. Si legge prima di",
        "scrivere codice nuovo; `python tools/simili.py` mostra le 5 voci piu' simili a ogni",
        "voce nuova del diff, e per classi, tipi e regole CSS anche quelle con meta' dei campi",
        "in comune (per una regola, le dichiarazioni). Le regole dei fogli di Design senza",
        "commento si leggono come sono: cio' che manca va a Design (handoff/per-design.md).",
        "Fuori: funzioni e tipi annidati (stanno nel corpo della loro voce), tools/ e test.",
        "",
        f"Voci: {len(items)} ({counts}).",
    ]
    current = None
    for item in sorted(items, key=lambda i: (i.file, i.name)):
        if item.file != current:
            current = item.file
            out += ["", f"## {item.file}", ""]
        out.append(f"- `{item.name}` {item.kind}: {item.description}")
    return "\n".join(out) + "\n"


def main(argv: list[str], items: list[Item] | None = None, page_path: Path = PAGE) -> int:
    """Exit 1 on an item without description or a stale page; --scrivi rewrites the page."""
    items = collect() if items is None else items
    bare = [i for i in items if not i.description]
    for item in bare:
        print(f"senza descrizione: {item.file} {item.name} ({item.kind})")
    if bare:
        print("Una docstring o un commento sopra la voce dice cosa fa (in inglese, max 2 righe).")
        return 1
    fresh = page(items)
    if "--scrivi" in argv:
        page_path.write_text(fresh, encoding="utf-8", newline="\n")
        return 0
    current = page_path.read_text(encoding="utf-8") if page_path.exists() else ""
    if current.replace("\r\n", "\n") != fresh:
        print("docs/catalogo-codice.md e' vecchio: python tools/catalogo_codice.py --scrivi")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
