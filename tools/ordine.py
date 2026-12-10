"""Order checks with a list that only shrinks (piano 44.3.2.1).

Uso: python tools/ordine.py [file ...]   esce 1 se una voce e' nuova o sparita dall'elenco
     python tools/ordine.py --riscrivi   toglie dall'elenco le voci sparite (mai ne aggiunge)

Five tools; each finding becomes one line of `tools/ordine_elenco.txt`, without line numbers:
  jscpd      copied blocks in backend/astrolog, frontend/src, tools, backend/tests/test_pipeline_*
  knip       frontend files, exports and dependencies nobody uses (frontend/knip.jsonc)
  vulture    backend functions, classes and methods never called (routes and validators out)
  stile      style= with fixed values only (frontend/eslint.ordine.config.js)
  stylelint  duplicate selectors and properties in the app sheets (frontend/stylelint.ordine.json)
Design's sheets are out of every tool: they are reported to Design, not edited here.
With files, only their tools run and only entries on those files compare; without, all of it.
"""

import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"
BASELINE = Path(__file__).resolve().parent / "ordine_elenco.txt"
NODE_MODULES = FRONTEND / "node_modules"

# A touched file among these changes what every tool sees: the whole list compares.
WHOLE_RUN = re.compile(
    r"^(tools/ordine(_elenco\.txt|\.py)|frontend/(package\.json|knip\.jsonc|"
    r"eslint\.ordine\.config\.js|stylelint\.ordine\.json)|\.pre-commit-config\.yaml)$"
)
DESIGN_SHEETS = re.compile(r"^frontend/src/stili/(astrolog\.css|consegna/)")

JSCPD_PATHS = ["backend/astrolog", "frontend/src", "tools", "backend/tests"]
# backend/tests: only test_pipeline_*.py (jscpd takes no glob as a path)
JSCPD_IGNORE = (
    "**/schema.d.ts,**/__pycache__/**,**/stili/astrolog.css,**/stili/consegna/**,"
    "**/backend/tests/[!t]*,**/backend/tests/*/**,**/backend/tests/test_[!p]*,"
    "**/backend/tests/test_p[!i]*"
)
VULTURE_DECORATORS = "@router.*,@app.*,@*_validator,@*validator,@*serializer,@*.middleware"
# Variables and attributes are model fields and library setters: noise, not dead code.
VULTURE_KINDS = ("function", "class", "method", "property", "import")
VULTURE_LINE = re.compile(r"^(.+?):\d+: unused (\w+) '([^']+)'")
STYLELINT_LINE_REF = re.compile(r",? first used at line \d+")


@dataclass(frozen=True)
class Entry:
    """One finding: the tool, the files it sits on, and what it is."""

    tool: str
    files: tuple[str, ...]
    text: str

    def line(self) -> str:
        return f"{self.tool}\t{' | '.join(self.files)}\t{self.text}"


def relative(path: str) -> str:
    """Repo-relative POSIX path from what a tool prints (absolute, Windows, long-path prefix)."""
    path = path.removeprefix("\\\\?\\").replace("\\", "/")
    candidate = Path(path)
    if candidate.is_absolute():
        return candidate.resolve().relative_to(ROOT).as_posix()
    return path


def run(command: list[str], cwd: Path = ROOT, ok_codes: Iterable[int] = (0, 1)) -> str:
    """Stdout of a tool; a code outside ok_codes is a broken tool, not a finding."""
    result = subprocess.run(
        command, cwd=cwd, capture_output=True, text=True, encoding="utf-8", check=False
    )
    if result.returncode not in ok_codes:
        raise RuntimeError(f"{command[1]} uscito con {result.returncode}: {result.stderr[-2000:]}")
    return result.stdout


def node(script: str, *args: str) -> list[str]:
    return ["node", str(NODE_MODULES / script), *args]


def parse_jscpd(report: dict) -> list[Entry]:
    entries = []
    for clone in report["duplicates"]:
        pair = sorted(relative(clone[side]["name"]) for side in ("firstFile", "secondFile"))
        entries.append(Entry("jscpd", tuple(pair), clone["format"]))
    return entries


def jscpd() -> list[Entry]:
    with tempfile.TemporaryDirectory() as out:
        command = node("jscpd/run-jscpd.js", "--min-tokens", "60", "--absolute", "--silent")
        command += ["--reporters", "json", "--output", out, "--ignore", JSCPD_IGNORE]
        run(command + JSCPD_PATHS, ok_codes=(0,))
        report = (Path(out) / "jscpd-report.json").read_text(encoding="utf-8")
    return parse_jscpd(json.loads(report))


def parse_knip(report: dict) -> list[Entry]:
    entries = []
    for issue in report["issues"]:
        file = "frontend/" + issue["file"]
        for kind, found in issue.items():
            if not isinstance(found, list):
                continue
            entries += [Entry("knip", (file,), f"{kind} {item['name']}") for item in found]
    return entries


def knip() -> list[Entry]:
    output = run(node("knip/bin/knip.js", "--reporter", "json", "--no-progress"), cwd=FRONTEND)
    return parse_knip(json.loads(output))


def parse_vulture(output: str) -> list[Entry]:
    entries = []
    for line in output.splitlines():
        match = VULTURE_LINE.match(line)
        if match and match.group(2) in VULTURE_KINDS:
            file, kind, name = match.groups()
            entries.append(Entry("vulture", (relative(file),), f"{kind} {name}"))
    return entries


def vulture() -> list[Entry]:
    command = [sys.executable, "-m", "vulture", "backend/astrolog", "--min-confidence", "60"]
    command += ["--ignore-decorators", VULTURE_DECORATORS]
    return parse_vulture(run(command, ok_codes=(0, 3)))


def parse_style(report: list[dict]) -> list[Entry]:
    entries = []
    for result in report:
        if not result["messages"]:
            continue
        lines = Path(result["filePath"]).read_text(encoding="utf-8").splitlines()
        for message in result["messages"]:
            if message.get("ruleId") != "no-restricted-syntax":
                raise RuntimeError(f"stile: {message['message']}")
            first, last = message["line"] - 1, message["endLine"] - 1
            source = "\n".join(lines[first : last + 1])
            start = message["column"] - 1
            end = len(source) - len(lines[last]) + message["endColumn"] - 1
            text = " ".join(source[start:end].split())
            entries.append(Entry("stile", (relative(result["filePath"]),), text))
    return entries


def style() -> list[Entry]:
    command = node("eslint/bin/eslint.js", "-c", "eslint.ordine.config.js", "--no-inline-config")
    output = run(command + ["--format", "json", "src"], cwd=FRONTEND)
    return parse_style(json.loads(output))


def parse_stylelint(report: list[dict]) -> list[Entry]:
    entries = []
    for result in report:
        file = relative(result["source"])
        for warning in result["warnings"]:
            text = f"{warning['rule']} {STYLELINT_LINE_REF.sub('', warning['text'])}"
            entries.append(Entry("stylelint", (file,), text))
    return entries


def stylelint() -> list[Entry]:
    command = node("stylelint/bin/stylelint.mjs", "--config", "stylelint.ordine.json")
    with tempfile.TemporaryDirectory() as out:
        output = Path(out) / "stylelint.json"
        command += ["--formatter", "json", "--output-file", str(output), "src/**/*.css"]
        run(command, cwd=FRONTEND, ok_codes=(0, 2))
        report = output.read_text(encoding="utf-8")
    return parse_stylelint(json.loads(report))


Tool = Callable[[], list[Entry]]
TOOLS: dict[str, Tool] = {
    "jscpd": jscpd,
    "knip": knip,
    "vulture": vulture,
    "stile": style,
    "stylelint": stylelint,
}
# Which tools a touched file can change.
TOOL_FILES = {
    "jscpd": re.compile(
        r"^(backend/astrolog/.*\.(py|sql)|frontend/src/.*\.(ts|tsx|css)|tools/.*\.py|"
        r"backend/tests/test_pipeline_.*\.py)$"
    ),
    "knip": re.compile(r"^frontend/(src|tests)/.*\.(ts|tsx)$"),
    "vulture": re.compile(r"^backend/astrolog/.*\.py$"),
    "stile": re.compile(r"^frontend/src/.*\.tsx$"),
    "stylelint": re.compile(r"^frontend/src/.*\.css$"),
}


def scope(argv: list[str]) -> tuple[set[str] | None, list[str]]:
    """Touched files (None: everything) and the tools they can change."""
    touched = {file.replace("\\", "/") for file in argv}
    if not touched or any(WHOLE_RUN.match(file) for file in touched):
        return None, list(TOOLS)
    touched = {file for file in touched if not DESIGN_SHEETS.match(file)}
    return touched, [name for name, files in TOOL_FILES.items() if any(map(files.match, touched))]


def read_baseline(path: Path = BASELINE) -> Counter[str]:
    if not path.exists():
        return Counter()
    lines = path.read_text(encoding="utf-8").splitlines()
    return Counter(line for line in lines if line and not line.startswith("#"))


def on_touched(line: str, touched: set[str] | None, tools: list[str]) -> bool:
    tool, files, _ = line.split("\t", 2)
    if tool not in tools:
        return False
    return touched is None or bool(touched & set(files.split(" | ")))


def compare(
    found: Counter[str], baseline: Counter[str], touched: set[str] | None, tools: list[str]
) -> tuple[list[str], list[str]]:
    """New lines (red: fix them) and gone lines (red: drop them with --riscrivi)."""
    kept = Counter({line: n for line, n in baseline.items() if on_touched(line, touched, tools)})
    found = Counter({line: n for line, n in found.items() if on_touched(line, touched, tools)})
    return sorted((found - kept).elements()), sorted((kept - found).elements())


def measure(tools: list[str]) -> Counter[str]:
    return Counter(entry.line() for name in tools for entry in TOOLS[name]())


def rewrite(found: Counter[str], path: Path = BASELINE) -> int:
    """Keeps only the baseline lines still found; returns how many went."""
    baseline = read_baseline(path)
    kept = baseline & found
    header = [
        line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("#")
    ]
    path.write_text(
        "\n".join(header + sorted(kept.elements())) + "\n", encoding="utf-8", newline="\n"
    )
    return sum((baseline - kept).values())


def report(new: list[str], gone: list[str]) -> None:
    if new:
        print("Voci nuove (si sistema il codice, l'elenco non cresce):")
        print("\n".join(f"  {line}" for line in new))
    if gone:
        print("Voci sparite (python tools/ordine.py --riscrivi le toglie):")
        print("\n".join(f"  {line}" for line in gone))


def main(argv: list[str]) -> int:
    if argv == ["--riscrivi"]:
        print(f"Tolte {rewrite(measure(list(TOOLS)))} voci da {BASELINE.name}.")
        return 0
    touched, tools = scope(argv)
    new, gone = compare(measure(tools), read_baseline(), touched, tools)
    report(new, gone)
    return 1 if new or gone else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
