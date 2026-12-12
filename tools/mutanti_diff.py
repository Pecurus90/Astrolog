"""Mutants of the functions a push changed (ADR 0054 point 2, Google arXiv 2102.11378: mutants on
the changed code, not a score): mutmut runs only on them, with only the tests importing their
modules, so the job fits the push CI's ten minutes. A survivor fails unless written down as
equivalent in mutanti_equivalenti.txt with the hash of its function's body, so a changed function
is judged again.

    python tools/mutanti_diff.py plan <base> <pyproject> <patterns>   (in backend/)
    mutmut results --all true | python tools/mutanti_diff.py check <patterns>
"""

import ast
import hashlib
import re
import subprocess
import sys
from pathlib import Path
from typing import TextIO

from mutation_shards import DETECTED, INVALID_OR_IGNORED, MISSED, MUTANT, extend_mutmut, names_of

ROOT = Path(__file__).resolve().parent.parent
EQUIVALENTS = Path(__file__).resolve().parent / "mutanti_equivalenti.txt"
SOURCE_DIR = "backend/astrolog/"
HUNK = re.compile(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
# mutmut 3.8.1 file_mutation.py:342: a decorated function is not mutated, bar these two
KEPT_DECORATORS = {"staticmethod", "classmethod"}
SEPARATOR = "\u01c1"  # mutmut joins class and method with it
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def changed_lines(diff: str) -> dict[str, set[int]]:
    """New-side lines of a `git diff -U0`; a pure deletion marks the line it left behind."""
    out: dict[str, set[int]] = {}
    current = None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            path = line[4:]
            current = path[2:] if path.startswith("b/") else None
        elif current and (hunk := HUNK.match(line)):
            start, count = int(hunk[1]), int(hunk[2]) if hunk[2] is not None else 1
            span = range(start, start + count) if count else range(max(start, 1), start + 1)
            out.setdefault(current, set()).update(span)
    return out


def _mutated(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    kept = [d for d in node.decorator_list if isinstance(d, ast.Name) and d.id in KEPT_DECORATORS]
    return len(node.decorator_list) == len(kept) <= 1


def _hit(node: ast.stmt, lines: set[int]) -> bool:
    return any(node.lineno <= n <= (node.end_lineno or node.lineno) for n in lines)


def _functions(tree: ast.Module) -> list[tuple[str, ast.FunctionDef | ast.AsyncFunctionDef]]:
    """Mutmut's mangled name of each function it mutates: top level and methods."""
    out: list[tuple[str, ast.FunctionDef | ast.AsyncFunctionDef]] = []
    for node in tree.body:
        if isinstance(node, FUNCTIONS) and _mutated(node):
            out.append((f"x_{node.name}", node))
        elif isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, FUNCTIONS) and _mutated(item):
                    out.append((f"x{SEPARATOR}{node.name}{SEPARATOR}{item.name}", item))
    return out


def _docstring_lines(node: ast.FunctionDef | ast.AsyncFunctionDef) -> set[int]:
    """Lines of the function's docstring: no mutant lives there."""
    first = node.body[0]
    if not (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)):
        return set()
    if not isinstance(first.value.value, str):
        return set()
    return set(range(first.lineno, (first.end_lineno or first.lineno) + 1))


def touched(source: str, lines: set[int]) -> list[str]:
    """Functions mutmut mutates with a changed line outside their docstring."""
    return [
        name
        for name, node in _functions(ast.parse(source))
        if _hit(node, lines - _docstring_lines(node))
    ]


def targets(changes: dict[str, set[int]], root: Path) -> tuple[list[str], list[str]]:
    """Mutant patterns of the touched functions, and their files as only_mutate takes them."""
    package = root / SOURCE_DIR
    patterns: list[str] = []
    files: list[str] = []
    for path, lines in sorted(changes.items()):
        file = root / path
        if not (path.startswith(SOURCE_DIR) and path.endswith(".py") and file.is_file()):
            continue
        names = touched(file.read_text(encoding="utf-8"), lines)
        if names:
            # mutmut drops `.__init__` from the names it runs (format_utils.get_mutant_name)
            module = names_of(file, package)[-1]
            patterns += [f"{module}.{name}__mutmut_*" for name in names]
            files.append(file.relative_to(package.parent).as_posix())
    return patterns, files


def _imports(source: str) -> set[str]:
    out: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            out.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            out.add(node.module)
            out.update(f"{node.module}.{alias.name}" for alias in node.names)
    return out


def importing_tests(modules: set[str], tests: Path) -> list[str]:
    """Test files importing one of the modules, relative to the tests' parent."""
    found = []
    for file in sorted(tests.glob("test_*.py")):
        names = _imports(file.read_text(encoding="utf-8"))
        if any(n == m or n.startswith(f"{m}.") for n in names for m in modules):
            found.append(file.relative_to(tests.parent).as_posix())
    return found


def configure(pyproject: Path, files: list[str], tests: list[str]) -> int:
    return extend_mutmut(
        pyproject, {"only_mutate": files, "pytest_add_cli_args_test_selection": tests}
    )


def plan(changes: dict[str, set[int]], root: Path, pyproject: Path, out: Path, err: TextIO) -> int:
    patterns, files = targets(changes, root)
    out.write_text("".join(f"{p}\n" for p in patterns), encoding="utf-8")
    if not patterns:
        err.write("no function mutmut mutates was changed\n")
        return 0
    modules = {p.rsplit(".", 1)[0] for p in patterns}
    tests = importing_tests(modules, root / "backend" / "tests")
    untested = sorted(m for m in modules if not importing_tests({m}, root / "backend" / "tests"))
    if untested:
        err.write(f"no test file imports {', '.join(untested)}: mutants cannot be mapped\n")
        return 1
    err.write(f"{len(patterns)} functions in {len(files)} files, {len(tests)} test files\n")
    return configure(pyproject, files, tests)


def function_hash(root: Path, function: str) -> str:
    """First ten hex digits of the sha256 of the function's source; '' if it is gone."""
    module, _, name = function.rpartition(".")
    base = root / "backend" / Path(*module.split("."))
    for file in (base.with_suffix(".py"), base / "__init__.py"):
        if file.is_file():
            source = file.read_text(encoding="utf-8")
            for mangled, node in _functions(ast.parse(source)):
                if mangled == name:
                    body = ast.get_source_segment(source, node) or ""
                    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:10]
    return ""


def check(
    results: TextIO, patterns: list[str], equivalents: list[str], root: Path, err: TextIO
) -> int:
    """Fails on a survivor or a mutant without tests of the patterns, bar a still-valid
    equivalent; mutants the time limit left unrun are counted, not failed (the night runs them)."""
    import fnmatch

    written: dict[str, str] = {}
    for line in equivalents:
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split(maxsplit=2)
        if len(parts) < 3:
            err.write(f"an equivalent needs its name, hash and reason: {line}\n")
            return 2
        written[parts[0]] = parts[1]
    failed, not_run = [], 0
    for line in results:
        name, _, status = line.strip().partition(": ")
        if not MUTANT.fullmatch(name) or not any(fnmatch.fnmatchcase(name, p) for p in patterns):
            continue
        if status in MISSED:
            function = name.rpartition("__mutmut_")[0]
            digest = function_hash(root, function)
            if written.get(name) == digest:
                continue
            stale = " (equivalent written, function changed since)" if name in written else ""
            failed.append(f"{name}: {status}{stale} hash {digest}")
        elif status not in DETECTED | INVALID_OR_IGNORED:
            not_run += 1
    err.writelines(f"{line}\n" for line in failed)
    err.write(f"{len(failed)} to kill or write as equivalent, {not_run} not run\n")
    return 1 if failed else 0


def main(argv: list[str], stdin: TextIO = sys.stdin) -> int:
    if len(argv) == 5 and argv[1] == "plan":
        diff = subprocess.run(
            ["git", "diff", "-U0", argv[2], "HEAD", "--", SOURCE_DIR],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        ).stdout
        return plan(changed_lines(diff), ROOT, Path(argv[3]), Path(argv[4]), sys.stderr)
    if len(argv) == 3 and argv[1] == "check":
        patterns = Path(argv[2]).read_text(encoding="utf-8").split()
        equivalents = EQUIVALENTS.read_text(encoding="utf-8").splitlines()
        return check(stdin, patterns, equivalents, ROOT, sys.stderr)
    sys.stderr.write(__doc__ or "")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
