"""Purity of Design's boards (piano 44.3.2.7): classes, inline styles, bare controls.

A board is a `.dc.html` page: markup in `<x-dc>`, code in `<script data-dc-script>`, data in
`componenti/*.js`. Read as text, never run. NINA boards wait for the plugin and stay out.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from purezza_css import PHONE, defined_classes
from voce import Entry

MARKUP = re.compile(r"<x-dc>(.*?)</x-dc>", re.S)
# the board page's own tags: a frame class sits there, out of the runtime's markup
PAGE_TAGS = re.compile(r"<(?:html|body)\b[^>]*>")
SCRIPT = re.compile(r"<script[^>]*data-dc-script[^>]*>(.*?)</script>", re.S)
PLAIN_SCRIPT = re.compile(r"<script([^>]*)>(.*?)</script>", re.S)
STYLE_BLOCK = re.compile(r"<style>(.*?)</style>", re.S)
STYLE_ATTR = re.compile(r'\bstyle="([^"]*)"')
CLASS_ATTR = re.compile(r'\bclass(?:e)?="([^"]*)"')
TEMPLATE = re.compile(r"\{\{.*?\}\}")
CONTROL = re.compile(r"<(button|a|select|input|textarea)\b([^>]*)>")
# a backslash only escapes: read two ways it costs exponential time (CodeQL py/redos)
STRING = re.compile(r"""(['"`])((?:\\.|(?!\1)[^\\\n])*)\1""")
CLASS_NAME = re.compile(r"^al-[a-z0-9_-]+$")
# The runtime's own rule: imported components draw no box of their own (support.js, not ported).
RUNTIME_STYLE = '[data-sc-name^="componenti/"]{display:contents}'
# A minified library and the generated runtime are not boards.
LEFT_OUT = re.compile(r"\.min\.js$|componenti/support\.js$")
STYLE_OBJECT = re.compile(r"\bstyle\s*:\s*\{")
# the standard pieces layer, up to its closing brace alone on a line
PIECES_LAYER = re.compile(r"^@layer pezzi \{\n(.*?)^\}$", re.M | re.S)
OBJECT_KEY = re.compile(r"""(?:^|,)\s*(?:(['"])(.*?)\1|([\w$-]+))\s*:""")
STYLE_SET = re.compile(r"""\.style\.(?:setProperty\(\s*(['"])(.*?)\1|([A-Za-z]+)\s*=(?!=))""")
STYLE_IN_CODE = re.compile(r'\bstyle="([^"]*)"')


@dataclass(frozen=True)
class Board:
    """One file of the delivery: its path from the delivery root, markup and code."""

    file: str
    markup: str
    code: str


def _without_comments(code: str) -> str:
    code = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
    return re.sub(r"(?m)(^|[^:\\'\"])//.*$", r"\1", code)


def boards(root: Path) -> list[Board]:
    """Every board and data file of a delivery, NINA boards too (piano 44.3.2.8.1)."""
    found = []
    for path in sorted(root.rglob("*.html")) + sorted(root.rglob("componenti/*.js")):
        file = path.relative_to(root).as_posix()
        if LEFT_OUT.search(file):
            continue
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".js":
            found.append(Board(file, "", _without_comments(text)))
            continue
        markup = MARKUP.search(text)
        code = SCRIPT.search(text)
        inside = markup.group(1) if markup else text
        page = "".join(PAGE_TAGS.findall(text[: markup.start()])) if markup else ""
        written = _without_comments(code.group(1)) if code else ""
        if not markup and not code:
            # plain page: its inline scripts are code, the rest is markup
            inline = [s for attrs, s in PLAIN_SCRIPT.findall(inside) if "src=" not in attrs]
            written = "\n".join(_without_comments(s) for s in inline)
            inside = PLAIN_SCRIPT.sub("", inside)
        found.append(Board(file, page + re.sub(r"<!--.*?-->", "", inside, flags=re.S), written))
    return found


def used_classes(board: Board) -> tuple[set[str], set[str]]:
    """Classes written in full, and the prefixes a class is glued to (`'al-x--' + v`)."""
    words = []
    for written in CLASS_ATTR.findall(board.markup):
        words += TEMPLATE.sub(" ", written).split()
    for _, inside in STRING.findall(board.code):
        words += re.split(r"[\s\"'=<>]+", inside.replace("${", " ${"))
    tokens = {w for w in words if w.startswith("al-")}
    glued = {w for w in tokens if w.endswith(("-", "_"))}
    return {w for w in tokens - glued if CLASS_NAME.match(w)}, glued


def classes(sheet_text: str, pool: list[Board], sheet_file: str) -> list[Entry]:
    """Classes used and not dressed, dressed and not used, glued from pieces."""
    defined = defined_classes(sheet_text)
    used: set[str] = set()
    pieces: set[str] = set()
    found = []
    for board in pool:
        written, glued = used_classes(board)
        used |= written
        pieces |= glued
        found += [
            Entry("classi", (board.file,), f"{c}: usata, il foglio non la veste")
            for c in sorted(written - defined)
        ]
        found += [
            Entry("classi", (board.file,), f"{p}: classe composta nel codice, scrivila intera")
            for p in sorted(glued)
        ]
    # a class reached by a glued piece is said once, with the piece
    unused = sorted(
        c for c in defined - used if not PHONE.search(c) and not c.startswith(tuple(pieces))
    )
    return found + [
        Entry("classi", (sheet_file,), f"{c}: vestita, nessuna tavola la usa") for c in unused
    ]


def inline_styles(pool: list[Board]) -> list[Entry]:
    """style= setting a property: only custom properties fed by data (`--x:{{ v }}`) stay."""
    found = []
    for board in pool:
        for written in STYLE_ATTR.findall(board.markup):
            for declaration in filter(None, (d.strip() for d in written.split(";"))):
                if not (declaration.startswith("--") and "{{" in declaration):
                    found.append(Entry("stile-in-linea", (board.file,), declaration))
        for block in STYLE_BLOCK.findall(board.markup):
            rest = block.replace(RUNTIME_STYLE, "").strip()
            if rest:
                found.append(
                    Entry("stile-in-linea", (board.file,), f"<style> fuori dal foglio: {rest}")
                )
    return found


def _top_level(code: str, start: int) -> str:
    """The text of the object opened at `start`, nested braces and parentheses blanked."""
    depth, out = 0, []
    for char in code[start:]:
        if char in "{(":
            depth += 1
        elif char in "})":
            depth -= 1
            if depth == 0:
                break
        elif depth == 1:
            out.append(char)
            continue
        out.append(" " if depth > 1 else "")
    return "".join(out)


def script_styles(pool: list[Board]) -> list[Entry]:
    """Styles the code writes: only custom properties (`'--x': v`, setProperty('--x')) stay."""
    found = []
    for board in pool:
        for opened in STYLE_OBJECT.finditer(board.code):
            for _, quoted, bare in OBJECT_KEY.findall(_top_level(board.code, opened.end() - 1)):
                key = quoted or bare
                if not key.startswith("--"):
                    found.append(
                        Entry("stile-in-linea", (board.file,), f"dallo script: style {key}")
                    )
        for _, named, prop in STYLE_SET.findall(board.code):
            if named and not named.startswith("--"):
                text = f".style.setProperty('{named}')"
            elif prop:
                text = f".style.{prop}"
            else:
                continue
            found.append(Entry("stile-in-linea", (board.file,), f"dallo script: {text}"))
        for written in STYLE_IN_CODE.findall(board.code):
            if any(not d.strip().startswith("--") for d in written.split(";") if d.strip()):
                text = f"dallo script: style= nel markup scritto, {written}"
                found.append(Entry("stile-in-linea", (board.file,), text))
    return found


def standard_bases(sheet_text: str) -> set[str]:
    """The standard pieces: classes of the sheet that are neither elements nor variants."""
    return {c for c in defined_classes(sheet_text) if "__" not in c and "--" not in c}


def piece_items(sheet_text: str) -> set[str]:
    """Elements of the standard pieces (`al-scelta__voce`): classes of the `pezzi` layer."""
    layer = PIECES_LAYER.search(sheet_text)
    return {c for c in defined_classes(layer.group(1)) if "__" in c} if layer else set()


def bare_controls(sheet_text: str, pool: list[Board]) -> list[Entry]:
    """Buttons, links, menus and fields of a page without a standard piece's class."""
    bases = standard_bases(sheet_text) | piece_items(sheet_text)
    found = []
    for board in pool:
        if board.file.startswith("componenti/"):
            continue
        for tag, attributes in CONTROL.findall(board.markup):
            written = CLASS_ATTR.search(attributes)
            if tag == "a" and not written:
                continue  # a link in a sentence: the sheet's base `a` dresses it
            names = set(TEMPLATE.sub(" ", written.group(1)).split()) if written else set()
            if not names & bases:
                said = written.group(1) if written else "senza classe"
                found.append(Entry("nudi", (board.file,), f"<{tag}> {said}"))
    return found
