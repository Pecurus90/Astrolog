"""Inline styles of Design's desktop boards into classes, by tool (piano 44.3.2.8.1).

Uso: python tools/pulisci_tavole.py linea|stili [CARTELLA]

`stili`: a board's own `<style>` leaves, its resets, keyframes and the runtime's rule live in
the sheet (tema.js loads it on every board); a state board's frame background is `al-tavola`.

Each `style=` becomes one class of the board's page, in a `ritocchi` layer after every other:
an inline style beat every rule, the last layer does too (CSS Cascade 5, 6.4.4). A value fed
by data stays on the element as `--page-prop:{{ v }}`, the rule reads it with var().
Same declarations on one page, one class. NINA boards stay out: redrawn on catalogue pieces.
Proof of same look: tools/aspetto.py, before and after. CARTELLA defaults to handoff/desktop's.
"""

import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from purezza_css import defined_classes
from purezza_tavole import LEFT_OUT, MARKUP
from voce import ROOT

FOLDER = ROOT / "handoff" / "desktop" / "pagine"
# NINA boards are redrawn on catalogue pieces by hand, never converted as they are
REDRAWN = re.compile(r"NINA")
LAYER = "ritocchi"
STYLE = re.compile(r'\sstyle="([^"]*)"')
CLASS = re.compile(r'(\sclass=")([^"]*)(")')
PREFIX = re.compile(r"\b(al-[a-z0-9-]+?)__")
STATE_BOARD = re.compile(r" stati\.dc\.html$")
LAYER_LIST = re.compile(r"^@layer ([\w, -]+);", re.M)
# properties on a scale (frontend/stylelint.tavole.json)
SCALED = re.compile(
    r"^((padding|margin)(-[a-z-]+)?|(row-|column-)?gap|.*radius|font-size|box-shadow)$"
)
STYLE_TAG = re.compile(r"<style>(.*?)</style>(\n?)", re.S)
EMPTY_HELMET = re.compile(r"<helmet>\s*</helmet>\n?")
FRAME_BACKGROUND = "background:var(--tavola-fondo)"
FRAME_CLASS = "al-tavola"
TEXT_ONLY = ("font", "color", "letter-spacing", "line-height", "text-", "white-space")


def declarations(written: str) -> list[tuple[str, str]]:
    """`prop:value` pairs of a style attribute, `;` inside templates and parens kept."""
    found, depth, start, at = [], 0, 0, 0
    while at < len(written):
        if written.startswith("{{", at):
            at = written.index("}}", at) + 2
            continue
        char = written[at]
        depth += {"(": 1, ")": -1}.get(char, 0)
        if char == ";" and depth == 0:
            found.append(written[start:at])
            start = at + 1
        at += 1
    found.append(written[start:])
    pairs = []
    for item in filter(None, (d.strip() for d in found)):
        prop, _, value = item.partition(":")
        pairs.append((prop.strip(), value.strip()))
    return pairs


def role(pairs: list[tuple[str, str]]) -> str:
    """A word for what the box does, as the sheet's own page classes name it."""
    values = dict(pairs)
    display = values.get("display", "")
    if "grid" in display:
        return "griglia"
    if "flex" in display:
        return "colonna" if values.get("flex-direction", "").startswith("column") else "riga"
    if values.get("position") == "absolute":
        return "strato"
    if all(p.startswith(TEXT_ONLY) for p, _ in pairs):
        return "testo"
    return "blocco"


@dataclass(frozen=True)
class Split:
    """One style attribute: the rule's declarations and what stays on the element."""

    rule: tuple[str, ...]
    kept: str
    pairs: tuple[tuple[str, str], ...]


def split(written: str, short: str) -> Split:
    """Static declarations to the rule; a data value to `--short-prop`, read by the rule."""
    rule, kept, pairs = [], [], []
    for prop, value in declarations(written):
        if "{{" not in value:
            rule.append(f"{prop}: {value}")
            pairs.append((prop, value))
        elif prop.startswith("--"):
            kept.append(f"{prop}:{value}")
        elif SCALED.match(prop):
            # a size from data dodges the scale: it stays in sight, inline, as before
            return Split((), written, ())
        else:
            name = f"--{short}-{prop}"
            kept.append(f"{name}:{value}")
            rule.append(f"{prop}: var({name}, revert-layer)")
            pairs.append((prop, value))
    return Split(tuple(rule), ";".join(kept), tuple(pairs))


@dataclass
class Names:
    """Class names of one page: one per set of declarations, never one the sheet has."""

    prefix: str
    taken: set[str]
    given: dict[tuple[str, ...], str] = field(default_factory=dict)

    def name(self, found: Split) -> str:
        if found.rule not in self.given:
            word, number = role(list(found.pairs)), 1
            while f"{self.prefix}__{word}-{number}" in self.taken:
                number += 1
            name = f"{self.prefix}__{word}-{number}"
            self.taken.add(name)
            self.given[found.rule] = name
        return self.given[found.rule]


def _tag_bounds(text: str, at: int) -> tuple[int, int]:
    start = text.rindex("<", 0, at)
    end, inside = at, False
    while inside or text[end] != ">":
        inside ^= text[end] == '"'
        end += 1
    return start, end


def rewrite(markup: str, names: Names, short: str) -> tuple[str, dict[str, tuple[str, ...]]]:
    """The markup with classes for styles, and the rules the classes need."""
    rules: dict[str, tuple[str, ...]] = {}
    out, done = [], 0
    for found in STYLE.finditer(markup):
        parts = split(found.group(1), short)
        if not parts.rule:
            continue
        name = names.name(parts)
        rules[name] = parts.rule
        start, end = _tag_bounds(markup, found.start())
        tag = markup[start:end]
        local = found.start() - start, found.end() - start
        style = f' style="{parts.kept}"' if parts.kept else ""
        tag = tag[: local[0]] + style + tag[local[1] :]
        worn = CLASS.search(tag)
        if worn:
            tag = tag[: worn.end(2)] + f" {name}" + tag[worn.end(2) :]
        else:
            cut = local[0] + len(style)
            tag = tag[:cut] + f' class="{name}"' + tag[cut:]
        out.append(markup[done:start] + tag)
        done = end
    out.append(markup[done:])
    return "".join(out), rules


def with_layer(sheet: str, rules: dict[str, tuple[str, ...]]) -> str:
    """The sheet with the `ritocchi` layer last in the order and its rules at the end."""
    listed = LAYER_LIST.search(sheet)
    if listed and LAYER not in listed.group(1).replace(" ", "").split(","):
        sheet = sheet.replace(listed.group(0), f"@layer {listed.group(1)}, {LAYER};", 1)
    body = "".join(f".{name} {{ {'; '.join(decl)}; }}\n" for name, decl in rules.items())
    opening = f"@layer {LAYER} {{\n"
    if opening in sheet:
        head, _, tail = sheet.rpartition("}")
        return head + body + "}" + tail
    return sheet + opening + body + "}\n"


def page_prefix(path: Path, text: str) -> str:
    """The page's class prefix: its most worn one, the board frame for a state board."""
    if STATE_BOARD.search(path.name):
        return "al-tavola"
    worn = Counter(PREFIX.findall(" ".join(m[1] for m in CLASS.findall(text))))
    if worn:
        return worn.most_common(1)[0][0]
    stem = path.name.split(".")[0]
    return "al-c-" + re.sub(r"(?<!^)(?=[A-Z])|\s+", "-", stem).lower().replace("--", "-")


def clean(folder: Path) -> tuple[int, int]:
    """Every board's inline styles into classes; (boards changed, rules written)."""
    sheet_path = folder / "astrolog.css"
    sheet = sheet_path.read_text(encoding="utf-8")
    taken = defined_classes(sheet)
    paths = sorted(folder.rglob("*.html"))
    for path in paths:
        taken |= set(re.findall(r"\bal-[a-z0-9_-]+", path.read_text(encoding="utf-8")))
    rules: dict[str, tuple[str, ...]] = {}
    pages: dict[str, Names] = {}
    changed = 0
    for path in paths:
        if LEFT_OUT.search(path.name) or REDRAWN.search(path.name) or path.name == "support.js":
            continue
        text = path.read_text(encoding="utf-8")
        markup = MARKUP.search(text)
        if not markup:
            continue
        prefix = page_prefix(path, markup.group(1))
        names = pages.setdefault(prefix, Names(prefix, taken))
        short = prefix.removeprefix("al-").removeprefix("c-")
        new, found = rewrite(markup.group(1), names, short)
        if new != markup.group(1):
            path.write_text(text.replace(markup.group(1), new, 1), encoding="utf-8", newline="")
            rules.update(found)
            changed += 1
    sheet_path.write_text(with_layer(sheet, rules), encoding="utf-8", newline="")
    return changed, len(rules)


def unstyled(text: str) -> str:
    """A board without its own `<style>`, the runtime's rule too; the frame takes a class."""
    markup = MARKUP.search(text)
    if not markup:
        return text
    framed = False

    def kept(found: re.Match[str]) -> str:
        nonlocal framed
        framed |= FRAME_BACKGROUND in found[1]
        return ""

    inside = EMPTY_HELMET.sub("", STYLE_TAG.sub(kept, markup.group(1)))
    text = text[: markup.start(1)] + inside + text[markup.end(1) :]
    if framed:
        text = text.replace("<html>", f'<html class="{FRAME_CLASS}">', 1)
        text = text.replace("<body>", f'<body class="{FRAME_CLASS}">', 1)
    return text


def unstyle(folder: Path) -> int:
    """Every board's `<style>` to the sheet's: boards changed."""
    changed = 0
    for path in sorted(folder.rglob("*.html")):
        if LEFT_OUT.search(path.name) or REDRAWN.search(path.name):
            continue
        text = path.read_text(encoding="utf-8")
        new = unstyled(text)
        if new != text:
            path.write_text(new, encoding="utf-8", newline="")
            changed += 1
    return changed


def main(argv: list[str]) -> int:
    """Run one batch on the boards; 2 on a wrong call."""
    if not argv or argv[0] not in {"linea", "stili"} or len(argv) > 2:
        sys.stdout.write(__doc__ or "")
        return 2
    folder = Path(argv[1]) if len(argv) > 1 else FOLDER
    if argv[0] == "stili":
        sys.stdout.write(f"stili: {unstyle(folder)} tavole senza <style> proprio\n")
        return 0
    changed, written = clean(folder)
    sys.stdout.write(f"linea: {changed} tavole, {written} classi nel layer {LAYER}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
