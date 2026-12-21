"""Purity of the design, zero tolerance (piano 44.3.2.7): Design's delivery and the frontend.

Uso: python tools/purezza.py consegna [CARTELLA] [--rapporto FILE.md]
     python tools/purezza.py frontend [--rifatti] [--rapporto FILE.md]

Every finding is red: no list of exceptions, no ceiling that only shrinks. Desktop only, the
phone is redrawn from scratch later (Marco 13/12). CARTELLA is a delivery's `pagine/`, by
default the one in handoff/desktop; give another to check a delivery before copying it.
"""

import json
import re
import sys
import tempfile
from pathlib import Path

import purezza_css
import purezza_tavole
from ordine import CLOSING_ONLY, FRONTEND, HELMET, PROLOGUE, node, run
from voce import ROOT, Entry

DELIVERY = ROOT / "handoff" / "desktop" / "pagine"
COPY = ROOT / "frontend" / "src" / "stili" / "consegna"
STYLELINT_CONFIG = FRONTEND / "stylelint.purezza.json"
# Low on purpose: jscpd's default is 50 tokens, a repeated control is shorter.
COPY_TOKENS = "30"
# An import names what a module uses, the language wants it in each module: no copy to take out
# (jscpd's --ignore-pattern); one statement from a line's start, no quote before its `from`.
IMPORT = r'(?m)^import [^;"]*?from "[^"]*"'
# Findings printed by a run: enough to start fixing, few enough for a CI log.
SHOWN = 40
# The closings that end a line: nesting, they join one block's end to the next one's start.
CLOSING_END = re.compile(r"(?:</[\w-]+>[ \t]*)+$", re.M)
# A state board copies its page by purpose: it shows the states, it is never ported as code.
STATE_BOARD = re.compile(r" stati\.dc\.html$")
CUSTOM_SET = re.compile(r"(?<![\w-])(--[a-zA-Z][\w-]*)\s*:")
CATEGORIES = {
    "identiche": "Regole con le stesse dichiarazioni: una regola sola, coi selettori in elenco.",
    "quasi": "Regole quasi uguali (3/4 in comune, o tutto tranne una proprieta'): base + variante.",
    "ripetute": "Due dichiarazioni insieme in tre o piu' regole: una base da scrivere una volta.",
    "token": "Una --proprieta' con un valore scritto fuori dai token (:root e temi).",
    "specificita": "Selettori oltre blocco + variante + stato (BEM), temi esclusi.",
    "peso": "Foglio oltre il 90o percentile del web (Web Almanac 2021).",
    "stylelint": "Regole di stylelint: doppioni, !important, valori senza token, token ignoti.",
    "classi": "Classi usate senza regola, regole senza chi le usa, classi composte a pezzi.",
    "stile-in-linea": "style= o script con proprieta' vere, <style> fuori dal foglio: classi.",
    "nudi": "Bottoni, link, tendine e campi senza la classe di un pezzo standard.",
    "valori-dallo-script": "Colori e px scritti come testo nello script: token e classi.",
    "pezzi-rifatti": "Classi di pagina sostituite da un pezzo del catalogo, ancora nelle tavole.",
    "copie": "Markup o codice copiato (jscpd, 30 token); nelle tavole, riga del markup o codice.",
    "testi": "Testi uguali o quasi uguali sotto chiavi diverse.",
    "knip": "File, esportazioni o dipendenze che nessuno usa.",
    "copia": "Il foglio nel frontend non e' quello della consegna controllata.",
}


def stylelint(sheets: list[Path], cwd: Path, references: list[Path]) -> list[Entry]:
    """Strict stylelint on the sheets; disable comments ignored, phone lines left out."""
    with tempfile.TemporaryDirectory() as out:
        config = Path(out) / "stylelint.json"
        extended = {
            "extends": [str(STYLELINT_CONFIG)],
            "referenceFiles": [str(p) for p in references],
        }
        config.write_text(json.dumps(extended), encoding="utf-8")
        report = Path(out) / "report.json"
        command = node("stylelint/bin/stylelint.mjs", "--config", str(config), "--ignore-disables")
        command += ["--formatter", "json", "--output-file", str(report), *map(str, sheets)]
        run(command, cwd=cwd, ok_codes=(0, 2))
        results = json.loads(report.read_text(encoding="utf-8"))
    found = []
    for result in results:
        source = Path(result["source"])
        phone = purezza_css.phone_lines(source.read_text(encoding="utf-8"))
        for warning in result["warnings"]:
            if warning["line"] not in phone:
                text = f"riga {warning['line']}: {warning['text']}"
                found.append(Entry("stylelint", (_shown(source),), text))
    return found


def _shown(path: Path) -> str:
    """A path from the repo root when inside it, else as given."""
    path = Path(str(path).removeprefix("\\\\?\\").removeprefix("//?/"))
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def copies(files: list[Path], cwd: Path) -> list[Entry]:
    """Blocks of at least COPY_TOKENS tokens found twice."""
    with tempfile.TemporaryDirectory() as out:
        command = node("jscpd/run-jscpd.js", "--min-tokens", COPY_TOKENS, "--silent", "--absolute")
        command += ["--max-size", "10mb", "--max-lines", "1000000", "--ignore-pattern", IMPORT]
        command += ["--reporters", "json", "--output", out, *map(str, files)]
        run(command, cwd=cwd, ok_codes=(0,))
        report = json.loads((Path(out) / "jscpd-report.json").read_text(encoding="utf-8"))
    found = []
    for clone in report["duplicates"]:
        sides = [clone["firstFile"], clone["secondFile"]]
        where = tuple(f"{_shown(Path(s['name']))}:{s['start']}" for s in sides)
        found.append(Entry("copie", where, f"{clone['format']}, {clone['lines']} righe"))
    return found


def _custom_properties_set(pool: list[purezza_tavole.Board]) -> str:
    """The --properties the boards set from data, as a sheet stylelint can read."""
    names = set()
    for board in pool:
        for written in purezza_tavole.STYLE_ATTR.findall(board.markup):
            names |= set(CUSTOM_SET.findall(written))
        names |= set(re.findall(r"""['"](--[a-zA-Z][\w-]*)['"]""", board.code))
        for written in purezza_tavole.STYLE_IN_CODE.findall(board.code):
            names |= set(CUSTOM_SET.findall(written))
    return ":root {" + "".join(f"{n}: 0;" for n in sorted(names)) + "}"


def delivery(root: Path) -> list[Entry]:
    """Every check on a delivery's `pagine/`: sheet, boards, copies."""
    # stylelint runs from the frontend: a relative folder would point there
    root = root.resolve()
    sheet_path = root / "astrolog.css"
    sheet_file = _shown(sheet_path)
    sheet = sheet_path.read_text(encoding="utf-8")
    pool = purezza_tavole.boards(root)
    found = purezza_css.sheet(sheet_file, sheet)
    with tempfile.TemporaryDirectory() as out:
        reference = Path(out) / "dai-dati.css"
        reference.write_text(_custom_properties_set(pool), encoding="utf-8")
        found += stylelint([sheet_path], FRONTEND, [sheet_path, reference])
    for board in pool:
        board_file = _shown(root / board.file)
        found += [Entry(e.tool, (board_file,), e.text) for e in _board_checks(sheet, board)]
    shown = {b.file: _shown(root / b.file) for b in pool}
    found += [
        Entry(e.tool, tuple(shown.get(f, f) for f in e.files), e.text)
        for e in purezza_tavole.classes(sheet, pool, sheet_file)
    ]
    catalogue = root.parent / "catalogo" / "estratti.json"
    if catalogue.exists():
        changes = purezza_tavole.catalogue_changes(
            json.loads(catalogue.read_text(encoding="utf-8"))
        )
        pieces = purezza_tavole.piece_items(sheet)
        drawn = purezza_tavole.drawn_classes(sheet)
        found += [
            Entry(e.tool, tuple(shown.get(f, f) for f in e.files), e.text)
            for e in purezza_tavole.replaced(changes, pieces, drawn, pool)
        ]
    else:
        found.append(
            Entry("pezzi-rifatti", (_shown(catalogue),), "catalogo mancante: nulla da confrontare")
        )
    return found + _board_copies([b for b in pool if not STATE_BOARD.search(b.file)], shown)


def _board_copies(pool: list[purezza_tavole.Board], shown: dict[str, str]) -> list[Entry]:
    """Copies in the boards' markup and code, the runtime's page shell and helmet left out."""
    with tempfile.TemporaryDirectory() as out:
        names: dict[str, str] = {}
        for at, board in enumerate(pool):
            for suffix, text in (
                (".html", _shell_blanked(board.markup)),
                (".js", PROLOGUE.sub("", board.code)),
            ):
                if text.strip():
                    path = Path(out) / f"{at}{suffix}"
                    path.write_text(text, encoding="utf-8")
                    names[path.resolve().as_posix()] = shown[board.file]
        found = copies(sorted(Path(out).iterdir()), Path(out))
    return [Entry(e.tool, tuple(_named(f, names) for f in e.files), e.text) for e in found]


def _shell_blanked(markup: str) -> str:
    """Page tags, helmet and the closings that end a line blanked: no content to copy."""
    markup = HELMET.sub(lambda m: "\n" * m[0].count("\n"), purezza_tavole.PAGE_TAGS.sub("", markup))
    return CLOSING_END.sub("", CLOSING_ONLY.sub("", markup))


def _named(where: str, names: dict[str, str]) -> str:
    path, _, line = where.rpartition(":")
    return f"{names.get(Path(path).resolve().as_posix(), path)}:{line}"


def _board_checks(sheet: str, board: purezza_tavole.Board) -> list[Entry]:
    found = purezza_tavole.inline_styles([board]) + purezza_tavole.script_styles([board])
    found += purezza_tavole.script_values([board])
    return found + purezza_tavole.bare_controls(sheet, [board])


def report(found: list[Entry], target: str) -> str:
    """The report for Marco and Design: per check, what the rule is, then every finding."""
    lines = [
        f"# Purezza: {target}",
        "",
        f"{len(found)} voci, desktop. Zero tolleranza: ogni voce va tolta.",
        "",
    ]
    for category, rule in CATEGORIES.items():
        mine = sorted((e for e in found if e.tool == category), key=Entry.line)
        if not mine:
            continue
        lines += [f"## {category} ({len(mine)})", "", rule, ""]
        lines += [f"- `{' | '.join(e.files)}` {e.text}" for e in mine]
        lines.append("")
    return "\n".join(lines)


def copied(delivered: Path = DELIVERY, copy: Path = COPY) -> list[Entry]:
    """The frontend's sheets and icons are the delivery's, byte for byte: the hook judges them."""
    found = []
    for path in sorted([*copy.glob("*.css"), *copy.glob("*.js")]):
        # the icons' sprite sits beside the delivery's components, not beside its sheet
        source = delivered / ("componenti" if path.suffix == ".js" else "") / path.name
        if not source.is_file() or source.read_bytes() != path.read_bytes():
            found.append(Entry("copia", (_shown(path),), f"diverso da {_shown(source)}"))
    return found


def main(argv: list[str]) -> int:
    """Run one target, print the counts, write the report if asked; 1 if any finding."""
    args = list(argv)
    written = None
    if "--rapporto" in args:
        at = args.index("--rapporto")
        written = Path(args[at + 1])
        del args[at : at + 2]
    only_moved = "--rifatti" in args
    if only_moved:
        args.remove("--rifatti")
    if not args or args[0] not in {"consegna", "frontend"} or len(args) > 2:
        print(__doc__)
        return 2
    if args[0] == "consegna":
        found = delivery(Path(args[1])) if len(args) > 1 else delivery(DELIVERY) + copied()
    else:
        # here, not at the top: purezza_frontend imports this module back
        import purezza_frontend

        found = purezza_frontend.frontend()
        if only_moved:
            found = purezza_frontend.on_moved(found, purezza_frontend.moved())
    if written:
        written.write_text(report(found, args[0]), encoding="utf-8")
    for category in CATEGORIES:
        count = sum(1 for e in found if e.tool == category)
        if count:
            print(f"{category}: {count}")
    # the CI keeps no report: the first findings, so a red hook says where
    for entry in sorted(found, key=Entry.line)[:SHOWN]:
        print(f"  {entry.line()}")
    print(f"purezza {args[0]}: {len(found)} voci")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
