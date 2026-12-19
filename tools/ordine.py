"""Order checks with a list that only shrinks (piano 44.3.2.1).

Uso: python tools/ordine.py [file ...]   esce 1 se una voce e' nuova o sparita dall'elenco
     python tools/ordine.py --riscrivi   toglie dall'elenco le voci sparite (mai ne aggiunge)
     python tools/ordine.py --misura-iniziale STRUMENTO   scrive la prima misura di uno strumento
                                         nuovo; rifiuta uno strumento che ha gia' voci

Each tool's finding becomes one line of `tools/ordine_elenco.txt`, without line numbers:
  jscpd      copied blocks in backend/astrolog, frontend/src, tools, backend/tests/test_pipeline_*
  knip       frontend files, exports and dependencies nobody uses (frontend/knip.jsonc)
  vulture    backend functions, classes and methods never called (routes and validators out)
  stylelint  duplicate selectors and properties in the app sheets (frontend/stylelint.ordine.json)
From 44.3.2.2.1, the frontend as the backend (one ESLint run of frontend/eslint.ordine.config.js):
  stile      style= setting anything but CSS custom properties: a class of the sheet
  conti      reduce, sort, Math.max/min, means in a .tsx: the component formats only
  limiti     complexity, parameters, statements, depth over ruff's limits
and the sheets: fogli (a sheet or a sheet import outside Design's delivery), classi (a class of
the app's sheet no file writes), regole (an app rule with another's declarations, two or more),
forme (a hand-written TS type with exactly the fields of a backend class).
From 44.3.2.2.2, one fact in one home (tools/doppioni_codice.py): grandezze (a quantity of the
glossary computed outside its home), gemelle (two classes with the same fields);
tools/doppioni_valori.py: costanti (a value named twice, a
unit value or an SQL condition written by hand); tools/doppioni_testi.py: librerie (two
dependencies of one trade); tools/doppioni_dati.py: colonne (two tables keyed alike with one
column), rotte (two GET routes with one answer's shape); tools/doppioni_testi.py also: testi (one
Italian text under two keys, words outside t()), metodo (a number of the method in two homes);
tools/doppioni_contratti.py: contratti (a term of docs/domini naming code that is gone).
Design's sheets in frontend/src are out of every tool but fogli-severi. The desktop boards are
ours (Marco 14/12): tavole-foglio (stylelint.tavole.json on their sheet: the strict rules plus
few steps per scale, piano 44.3.2.8.1), tavole-stili (style=
and <style> on a board, html-validate), tavole-copie (copied blocks of boards and sheet, jscpd);
fogli-severi (the same strict rules on every sheet of frontend/src, Design's delivery included);
tavole-codice (the boards' scripts under the app's limits, colours written in code: ESLint).
With files, only their tools run and only entries on those files compare; without, all of it.
"""

import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import replace
from functools import cache
from pathlib import Path

import catalogo_codice
import catalogo_css
import controlli_veste
import doppioni_codice
import doppioni_contratti
import doppioni_dati
import doppioni_testi
import doppioni_valori
import simili
from voce import ROOT, Entry, relative

FRONTEND = ROOT / "frontend"
BASELINE = Path(__file__).resolve().parent / "ordine_elenco.txt"
NODE_MODULES = FRONTEND / "node_modules"

# A touched file among these changes what every tool sees: the whole list compares.
WHOLE_RUN = re.compile(
    r"^(tools/ordine(_elenco\.txt|\.py)|frontend/(package\.json|knip\.jsonc|"
    r"eslint\.ordine\.config\.js|stylelint\.(ordine|severo)\.json|htmlvalidate\.tavole\.json|eslint\.tavole\.config\.js)|\.pre-commit-config\.yaml|"
    r"tools/(catalogo_css|catalogo_codice|simili|controlli_veste|voce|doppioni_codice|doppioni_valori|doppioni_testi|doppioni_dati|doppioni_contratti)\.py)$"
)

JSCPD_PATHS = ["backend/astrolog", "frontend/src", "tools", "backend/tests"]
# backend/tests: only test_pipeline_*.py (jscpd takes no glob as a path)
JSCPD_IGNORE = (
    "**/schema.d.ts,**/__pycache__/**,**/stili/astrolog.css,**/stili/consegna/**,**/stili/vecchio/**,**/tools/*.txt,"
    "**/backend/tests/[!t]*,**/backend/tests/*/**,**/backend/tests/test_[!p]*,"
    "**/backend/tests/test_p[!i]*"
)
VULTURE_DECORATORS = "@router.*,@app.*,@*_validator,@*validator,@*serializer,@*.middleware"
# Variables and attributes are model fields and library setters: noise, not dead code.
VULTURE_KINDS = ("function", "class", "method", "property", "import")
VULTURE_LINE = re.compile(r"^(.+?):\d+: unused (\w+) '([^']+)'")
STYLELINT_LINE_REF = re.compile(r",? (first used )?at line \d+")
# a selector inside @scope comes with its resolved form: the same finding (piano 44.3.2.5)
STYLELINT_SCOPED = re.compile(r' \(":where\(:scope\) .*?"\)')
SRC = FRONTEND / "src"
LIMIT_RULES = frozenset({"complexity", "max-params", "max-statements", "max-depth"})
# A call's head: `rows.reduce((sum, r) =>` names it, its callback is not the entry
CALL_TEXT = 80
# vecchio: the v58 delivery kept for pages not yet moved (piano 44.3.2.5)
CONSEGNA = re.compile(r"^frontend/src/stili/(consegna|vecchio)/")
CSS_IMPORT = re.compile(r"""^import\s+["']([^"']+\.css)["']""", re.MULTILINE)
CSS_CLASS = re.compile(r"\.(-?[A-Za-z_][\w-]*)")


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


def _flagged(lines: list[str], message: dict) -> str:
    """The source ESLint flagged, on one line."""
    first, last = message["line"] - 1, message["endLine"] - 1
    source = "\n".join(lines[first : last + 1])
    start = message["column"] - 1
    end = len(source) - len(lines[last]) + message["endColumn"] - 1
    return " ".join(source[start:end].split())


def _limit(message: dict) -> str:
    """A limit's rule and message, numbers out: the entry stays while the function grows."""
    said = message["message"].split(". Maximum")[0]
    return f"{message['ruleId']} {re.sub(r'\d+', 'N', said)}"


def _eslint_entry(path: str, lines: list[str], message: dict) -> Entry:
    """stile and conti by their message's prefix; limiti by rule, numbers out of the text."""
    rule = message.get("ruleId")
    file = relative(path) if rule else path
    if rule in LIMIT_RULES:
        return Entry("limiti", (file,), _limit(message))
    tool = message["message"].split(":")[0]
    if rule != "no-restricted-syntax" or tool not in {"stile", "conti", "testi"}:
        raise RuntimeError(f"eslint: {message['message']}")
    text = _flagged(lines, message)
    # a sum's callback can run for lines: its head names it
    return Entry(tool, (file,), text if tool != "conti" else text[:CALL_TEXT])


def parse_eslint(report: list[dict]) -> list[Entry]:
    """Entries of stile, conti and limiti from one ESLint run of eslint.ordine.config.js."""
    entries = []
    for result in report:
        if not result["messages"]:
            continue
        lines = Path(result["filePath"]).read_text(encoding="utf-8").splitlines()
        entries += [
            _eslint_entry(result["filePath"], lines, message) for message in result["messages"]
        ]
    return entries


@cache
def _eslint() -> tuple[Entry, ...]:
    command = node("eslint/bin/eslint.js", "-c", "eslint.ordine.config.js", "--no-inline-config")
    output = run(command + ["--format", "json", "src"], cwd=FRONTEND)
    return tuple(parse_eslint(json.loads(output)))


def style() -> list[Entry]:
    """style= setting more than CSS custom properties: a class of the sheet."""
    return [e for e in _eslint() if e.tool == "stile"]


def sums() -> list[Entry]:
    """reduce, sort, Math.max/min and means inside a component."""
    return [e for e in _eslint() if e.tool == "conti"]


def texts() -> list[Entry]:
    """One Italian text under two keys, and words for the user written outside t()."""
    return doppioni_testi.texts() + [e for e in _eslint() if e.tool == "testi"]


def limits() -> list[Entry]:
    """Functions over the backend's limits: complexity, parameters, statements, depth."""
    return [e for e in _eslint() if e.tool == "limiti"]


def sheets() -> list[Entry]:
    """Sheets outside Design's delivery, and the imports of any sheet but the delivery's."""
    entries = [
        Entry("fogli", (rule_file,), "foglio fuori dalla consegna")
        for rule_file in (relative(str(p)) for p in catalogo_css.sheets())
        if not CONSEGNA.match(rule_file)
    ]
    for path in sorted([*SRC.rglob("*.ts"), *SRC.rglob("*.tsx")]):
        for spec in CSS_IMPORT.findall(path.read_text(encoding="utf-8")):
            target = relative(str((path.parent / spec).resolve()))
            if spec.startswith(".") and not CONSEGNA.match(target):
                entries.append(Entry("fogli", (relative(str(path)),), f"import {spec}"))
    return entries


def unused_classes() -> list[Entry]:
    """Classes of the app's sheets that no source file writes."""
    used, _ = controlli_veste.classi_usate(str(ROOT), "")
    entries = []
    for rule in catalogo_css.collect():
        if catalogo_css.is_design(rule.file):
            continue
        for name in sorted(set(CSS_CLASS.findall(rule.name)) - used):
            entries.append(Entry("classi", (rule.file,), f".{name}"))
    return sorted(set(entries), key=Entry.line)


def same_shapes(items: list[catalogo_codice.Item] | None = None) -> list[Entry]:
    """Hand-written TS types with exactly the fields of a backend class: the API's shape twice."""
    items = catalogo_codice.collect() if items is None else items
    shaped = [i for i in items if len(i.fields) >= simili.MIN_FIELDS]
    backend: dict[frozenset[str], list[catalogo_codice.Item]] = {}
    for item in shaped:
        if item.kind == catalogo_codice.Kind.CLASS and item.file.endswith(".py"):
            backend.setdefault(frozenset(map(simili.field_key, item.fields)), []).append(item)
    entries = []
    for item in shaped:
        if item.kind != catalogo_codice.Kind.TYPE:
            continue
        for twin in backend.get(frozenset(map(simili.field_key, item.fields)), []):
            text = f"{item.name} = {twin.file} {twin.name}"
            entries.append(Entry("forme", (item.file,), text))
    return entries


def same_rules(rules: list[catalogo_css.Rule] | None = None) -> list[Entry]:
    """Rules of the app's sheets with the same declarations as another, of any sheet.

    One declaration (`display: contents`) is a utility many elements share, no copied rule: as
    for fields, a shape starts at two."""
    rules = catalogo_css.collect() if rules is None else rules
    entries = []
    for group in catalogo_css.identical(rules):
        if len(group[0].declarations) < simili.MIN_FIELDS:
            continue
        for rule in group:
            if catalogo_css.is_design(rule.file):
                continue
            entries += [
                Entry("regole", (rule.file,), f"{rule.name} = {other.file} {other.name}")
                for other in group
                if other is not rule
            ]
    return entries


def parse_stylelint(report: list[dict]) -> list[Entry]:
    entries = []
    for result in report:
        file = relative(result["source"])
        for warning in result["warnings"]:
            plain = STYLELINT_SCOPED.sub("", STYLELINT_LINE_REF.sub("", warning["text"]))
            text = f"{warning['rule']} {plain}"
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


BOARDS = "handoff/desktop/pagine"
BOARD_SHEET = f"{BOARDS}/astrolog.css"
HELMET = re.compile(r"<helmet>.*?</helmet>", re.S)
# a line that only closes tags has no content to copy
CLOSING_ONLY = re.compile(r"^[ \t]*(?:</[\w-]+>[ \t]*)+$", re.M)
# the dc runtime's frame of every board's code, props, state and theme read: never a copy
PROLOGUE = re.compile(
    r"^[ \t]*(?:class Component extends DCLogic \{|renderVals\(\) \{"
    r"|if \(!ALpronto\(this[^)]*\)\) return \{ pronto: false \};"
    r"|const p = this\.props, s = this\.state, set = o => this\.setState\(o\), "
    r"modo = p\.modo \|\| 'scuro', accento = p\.accento, t = AL\.tema\(modo, accento\);)[ \t]*$",
    re.M,
)
# a board's tail, `</x-dc>` to the runtime's class line: shell, as its head
TAIL = re.compile(
    r"</x-dc>\n<script[^>\n]*data-dc-script[^>\n]*>\nclass Component extends [^\n]*\n"
)


def strict_sheets(target: str, tool: str, config: str = "stylelint.severo.json") -> list[Entry]:
    """Sheets under stylelint.severo.json: copies, overrides, written values, !important."""
    command = node("stylelint/bin/stylelint.mjs", "--config", config)
    with tempfile.TemporaryDirectory() as out:
        output = Path(out) / "stylelint.json"
        command += ["--formatter", "json", "--output-file", str(output), target]
        run(command, cwd=FRONTEND, ok_codes=(0, 2))
        report = output.read_text(encoding="utf-8")
    return [replace(entry, tool=tool) for entry in parse_stylelint(json.loads(report))]


def board_sheet() -> list[Entry]:
    # the strict rules plus few steps per scale (piano 44.3.2.8.1)
    return strict_sheets(f"../{BOARD_SHEET}", "tavole-foglio", "stylelint.tavole.json")


def app_sheets() -> list[Entry]:
    """Every sheet of the app, Design's delivery included, under the boards' strict rules."""
    return strict_sheets("src/**/*.css", "fogli-severi")


def parse_html_validate(report: list[dict]) -> list[Entry]:
    entries = []
    for result in report:
        file = relative(result["filePath"])
        lines = (ROOT / file).read_text(encoding="utf-8").splitlines()
        for message in result["messages"]:
            line = lines[message["line"] - 1]
            text = line[message["column"] - 1 :][: message.get("size", 80)][:CALL_TEXT]
            entries.append(Entry("tavole-stili", (file,), f"{message['ruleId']} {text}"))
    return entries


def board_styles() -> list[Entry]:
    """style= and <style> on the desktop boards (html-validate): each one goes to the sheet."""
    boards = sorted(
        relative(str(path)) for path in (ROOT / BOARDS).rglob("*.html") if path.is_file()
    )
    command = node("html-validate/bin/html-validate.mjs", "--config", "htmlvalidate.tavole.json")
    # to a file: on Linux a piped stdout over 64 KB is cut when the tool exits with 1
    with tempfile.TemporaryDirectory() as out:
        output = Path(out) / "html-validate.json"
        run(command + ["--formatter", f"json={output}", *(f"../{b}" for b in boards)], FRONTEND)
        report = output.read_text(encoding="utf-8") if output.exists() else "[]"
    return parse_html_validate(json.loads(report or "[]"))


def parse_board_code(report: list[dict]) -> list[Entry]:
    """Limits as the app's, and colours written in the code (eslint.tavole.config.js)."""
    entries = []
    for result in report:
        lines = Path(result["filePath"]).read_text(encoding="utf-8").splitlines()
        for message in result["messages"]:
            rule = message.get("ruleId")
            if rule in LIMIT_RULES:
                text = _limit(message)
            elif rule == "no-restricted-syntax":
                text = f"colore {_flagged(lines, message)}"[:CALL_TEXT]
            else:
                raise RuntimeError(f"eslint: {message['message']}")
            entries.append(Entry("tavole-codice", (relative(result["filePath"]),), text))
    return entries


def board_code() -> list[Entry]:
    """The boards' scripts and componenti/*.js under ESLint (eslint-plugin-html)."""
    command = node("eslint/bin/eslint.js", "--no-config-lookup", "--no-inline-config")
    command += ["-c", "frontend/eslint.tavole.config.js", "--format", "json"]
    with tempfile.TemporaryDirectory() as out:
        output = Path(out) / "eslint.json"
        run(command + ["-o", str(output), f"{BOARDS}/**/*.html", f"{BOARDS}/**/*.js"])
        report = output.read_text(encoding="utf-8")
    return parse_board_code(json.loads(report))


def shell_blanked(text: str) -> str:
    """A board with the runtime's page shell (up to `<x-dc>`, and its `<helmet>` head) as
    blank lines, and its tail from `</x-dc>` to the runtime's `class Component` line: never a
    copy; a `<style>` there is tavole-stili's."""
    at = text.find("<x-dc>")
    if at < 0:
        return text
    cut = at + len("<x-dc>\n")
    text = "\n" * text[:cut].count("\n") + text[cut:]
    text = HELMET.sub(lambda m: "\n" * m[0].count("\n"), text)
    text = TAIL.sub(lambda m: "\n" * m[0].count("\n"), text)
    return PROLOGUE.sub("", CLOSING_ONLY.sub("", text))


def board_file(path: Path) -> bool:
    """A board's own file: not the generated runtime (support.js) nor a minified library."""
    generated = path.name == "support.js" or path.name.endswith(".min.js")
    return path.suffix in {".html", ".js", ".css"} and not generated


def board_copies() -> list[Entry]:
    """Copied blocks in the desktop boards and their sheet (jscpd, as for the app)."""
    with tempfile.TemporaryDirectory() as out:
        copy = Path(out) / "tavole"
        for path in (ROOT / BOARDS).rglob("*"):
            if path.is_file() and board_file(path):
                target = copy / path.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                text = path.read_text(encoding="utf-8", errors="replace")
                target.write_text(shell_blanked(text), encoding="utf-8")
        command = node("jscpd/run-jscpd.js", "--min-tokens", "60", "--absolute", "--silent")
        command += ["--reporters", "json", "--output", out, "--format", "markup,javascript,css"]
        command += [str(copy / BOARDS)]
        run(command, ok_codes=(0,))
        report = json.loads((Path(out) / "jscpd-report.json").read_text(encoding="utf-8"))
        back_to_boards(report, copy)
    return [replace(entry, tool="tavole-copie") for entry in parse_jscpd(report)]


def back_to_boards(report: dict, copy: Path) -> None:
    """Copy paths in a jscpd report back to the boards' own; jscpd writes them resolved,
    on Windows with the long-path prefix."""
    for clone in report["duplicates"]:
        for side in ("firstFile", "secondFile"):
            found = Path(clone[side]["name"].removeprefix("\\\\?\\"))
            name = found.resolve().relative_to(copy.resolve())
            clone[side]["name"] = str(ROOT / name)


Tool = Callable[[], list[Entry]]
TOOLS: dict[str, Tool] = {
    "tavole-foglio": board_sheet,
    "tavole-stili": board_styles,
    "tavole-copie": board_copies,
    "fogli-severi": app_sheets,
    "tavole-codice": board_code,
    "jscpd": jscpd,
    "knip": knip,
    "vulture": vulture,
    "stile": style,
    "stylelint": stylelint,
    "conti": sums,
    "limiti": limits,
    "fogli": sheets,
    "classi": unused_classes,
    "forme": same_shapes,
    "regole": same_rules,
    "grandezze": doppioni_codice.quantities,
    "gemelle": doppioni_codice.twins,
    "costanti": doppioni_valori.constants,
    "librerie": doppioni_testi.libraries,
    "testi": texts,
    "metodo": doppioni_testi.method,
    "contratti": doppioni_contratti.contracts,
    "colonne": doppioni_dati.columns,
    "rotte": doppioni_dati.routes,
}
# Which tools a touched file can change.
TOOL_FILES = {
    "tavole-foglio": re.compile(rf"^{BOARD_SHEET}$"),
    "tavole-stili": re.compile(rf"^{BOARDS}/.*\.html$"),
    "tavole-copie": re.compile(rf"^{BOARDS}/.*\.(css|html|js)$"),
    "fogli-severi": re.compile(r"^frontend/src/.*\.css$"),
    "tavole-codice": re.compile(rf"^{BOARDS}/.*\.(html|js)$"),
    "jscpd": re.compile(
        r"^(backend/astrolog/.*\.(py|sql)|frontend/src/.*\.(ts|tsx|css)|tools/.*\.py|"
        r"backend/tests/test_pipeline_.*\.py)$"
    ),
    "knip": re.compile(r"^frontend/(src|tests)/.*\.(ts|tsx)$"),
    "vulture": re.compile(r"^backend/astrolog/.*\.py$"),
    "stile": re.compile(r"^frontend/src/.*\.tsx$"),
    "stylelint": re.compile(r"^frontend/src/.*\.css$"),
    "conti": re.compile(r"^frontend/src/.*\.tsx$"),
    "limiti": re.compile(r"^frontend/src/.*\.tsx?$"),
    "fogli": re.compile(r"^frontend/src/.*\.(ts|tsx|css)$"),
    "classi": re.compile(r"^frontend/src/.*\.(ts|tsx|css)$"),
    "forme": re.compile(r"^(frontend/src/.*\.tsx?|backend/astrolog/.*\.py)$"),
    "regole": re.compile(r"^frontend/src/.*\.css$"),
    "grandezze": re.compile(
        r"^(backend/astrolog/.*\.py|frontend/src/.*\.tsx?|docs/domini/glossario\.md)$"
    ),
    "gemelle": re.compile(r"^backend/(astrolog/.*|tests/test_models_match_dataclasses)\.py$"),
    "costanti": re.compile(r"^(backend/astrolog/.*\.py|frontend/src/.*\.tsx?)$"),
    "librerie": re.compile(r"^(frontend/package\.json|backend/pyproject\.toml)$"),
    "testi": re.compile(r"^frontend/src/.*\.tsx?$"),
    "contratti": re.compile(r"^(docs/domini/.*\.md|backend/astrolog/.*\.(py|sql))$"),
    "metodo": re.compile(
        r"^(CLAUDE\.md|\.claude/(agents|commands|skills/[^/]+|hooks)/[^/]+\.(md|py)|ruff\.toml|"
        r"\.pre-commit-config\.yaml|frontend/eslint(\.ordine)?\.config\.js|tools/(commenti|tetti)\.py)$"
    ),
    "colonne": re.compile(r"^backend/astrolog/schema\.sql$"),
    "rotte": re.compile(r"^backend/astrolog/api/.*\.py$"),
}
# A touched file among these compares every entry of its tool: the glossary moves every home.
TOOL_WHOLE = {
    "grandezze": re.compile(r"^docs/domini/glossario\.md$"),
    "costanti": re.compile(r"^backend/astrolog/(units|levels)\.py$"),
    "gemelle": re.compile(r"^backend/tests/test_models_match_dataclasses\.py$"),
    # a route's entry sits on its router; its answer's model lives in api/models_*.py
    "rotte": re.compile(r"^backend/astrolog/api/models.*\.py$"),
    # a contract names code: code renamed or gone makes its entry, on the contract
    "contratti": re.compile(r"^backend/astrolog/.*\.(py|sql)$"),
}


def scope(argv: list[str]) -> tuple[set[str] | None, list[str]]:
    """Touched files (None: everything) and the tools they can change."""
    touched = {file.replace("\\", "/") for file in argv}
    if not touched or any(WHOLE_RUN.match(file) for file in touched):
        return None, list(TOOLS)
    touched = {file for file in touched if not catalogo_css.is_design(file)}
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
    if touched is None or touched & set(files.split(" | ")):
        return True
    whole = TOOL_WHOLE.get(tool)
    return whole is not None and any(map(whole.match, touched))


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


def first_measure(tool: str, path: Path = BASELINE) -> int:
    """Adds a new tool's findings to the list; -1 when the tool is unknown or already listed."""
    baseline = read_baseline(path)
    if tool not in TOOLS or any(line.split("\t", 1)[0] == tool for line in baseline):
        return -1
    found = measure([tool])
    header = [
        line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("#")
    ]
    lines = sorted((baseline + found).elements())
    path.write_text("\n".join(header + lines) + "\n", encoding="utf-8", newline="\n")
    return sum(found.values())


def main(argv: list[str]) -> int:
    if argv == ["--riscrivi"]:
        print(f"Tolte {rewrite(measure(list(TOOLS)))} voci da {BASELINE.name}.")
        return 0
    if len(argv) == 2 and argv[0] == "--misura-iniziale":
        added = first_measure(argv[1])
        if added < 0:
            print(
                f"{argv[1]}: strumento sconosciuto o gia' nell'elenco (l'elenco solo si accorcia)."
            )
            return 1
        print(f"Aggiunte {added} voci di {argv[1]} a {BASELINE.name}.")
        return 0
    touched, tools = scope(argv)
    new, gone = compare(measure(tools), read_baseline(), touched, tools)
    report(new, gone)
    return 1 if new or gone else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
