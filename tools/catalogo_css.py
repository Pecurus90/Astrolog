"""The rules of the style sheets (piano 44.3.2.2.1): each selector, its comment, its declarations.

Uso: python tools/catalogo_css.py --design   Design's sheets: rules without a comment, groups
                                             with the same declarations, near pairs (per-design)

A rule is one selector list with its block; inside @media, @container, @supports or
@starting-style it carries the context in its name ("sel @media (...)"), because the same
declarations under another condition are another rule. @keyframes, @font-face and @property
hold no selectors and stay out. The description is the comment right above the rule; a group
comment over a run of rules describes only the first, as for constants.

Design's sheets (the delivery in consegna/ and the old v37.3 one) are read, never edited: their
rules enter the catalogue even without a comment, and what they miss goes to Design.
"""

import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "frontend" / "src"
DESIGN_SHEET = re.compile(r"^frontend/src/stili/(astrolog\.css|consegna/|vecchio/)")
CONTEXTS = ("@media", "@container", "@supports", "@starting-style", "@layer", "@scope")
# Near pair: at least three declarations and three quarters of them shared (Jaccard).
NEAR_MIN = 3
NEAR_SHARED = 0.75
COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)


@dataclass(frozen=True)
class Rule:
    """One rule of a sheet: name with context, comment above, block, declarations."""

    file: str
    name: str
    comment: str
    body: str
    declarations: frozenset[str]


def is_design(file: str) -> bool:
    """A sheet of Design's: read and catalogued, never edited, its gaps reported to Design."""
    return bool(DESIGN_SHEET.match(file))


def declarations(block: str) -> frozenset[str]:
    """`property:value` of each declaration, comments out, spaces and case of the name squeezed."""
    text = COMMENT.sub("", block)
    found = set()
    for part in split(text, ";"):
        name, colon, value = part.partition(":")
        if colon and name.strip():
            found.add(f"{name.strip().lower()}:{' '.join(value.split())}")
    return frozenset(found)


def split(text: str, separator: str) -> Iterator[str]:
    """Pieces of `text` between separators outside parentheses and quotes; " " is any space."""
    depth, quote, start = 0, "", 0
    for at, char in enumerate(text):
        if quote:
            quote = "" if char == quote else quote
        elif char in "\"'":
            quote = char
        elif char in "([":
            depth += 1
        elif char in ")]":
            depth -= 1
        elif depth == 0 and (char == separator or (separator == " " and char.isspace())):
            yield text[start:at]
            start = at + 1
    yield text[start:]


def _block_end(text: str, opened: int) -> int:
    """Index past the brace closing the block opened at `opened`; quotes, comments skipped."""
    depth, at = 0, opened
    while at < len(text):
        if text.startswith("/*", at):
            close = text.find("*/", at + 2)
            at = len(text) if close < 0 else close + 2
            continue
        char = text[at]
        if char in "\"'":
            close = text.find(char, at + 1)
            at = len(text) if close < 0 else close + 1
            continue
        depth += {"{": 1, "}": -1}.get(char, 0)
        at += 1
        if depth == 0:
            return at
    return len(text)


def rules(file: str, text: str) -> list[Rule]:
    """Every rule of a sheet, in order, with the context of the at-rules around it."""
    return list(_rules(file, text, 0, len(text), ""))


def _rules(file: str, text: str, start: int, end: int, context: str) -> Iterator[Rule]:
    """Rules between `start` and `end`; at-rules with rules inside recurse with their context."""
    at, prelude_start, comment = start, start, ""
    while at < end:
        if text.startswith("/*", at):
            close = text.find("*/", at + 2)
            close = end if close < 0 else close + 2
            # a comment inside a prelude (`.a /* x */ .b`) describes nothing and keeps `.a`
            if not text[prelude_start:at].strip():
                comment = text[at + 2 : close - 2]
                prelude_start = close
            at = close
            continue
        char = text[at]
        if char == ";":
            # an at-rule without block (@import): no rule, and no comment carried past it
            at = prelude_start = at + 1
            comment = ""
            continue
        if char == "}":
            at = prelude_start = at + 1
            continue
        if char != "{":
            at += 1
            continue
        closed = _block_end(text, at)
        prelude = " ".join(COMMENT.sub(" ", text[prelude_start:at]).split())
        yield from _one(file, text, (prelude, at, closed, context), comment)
        comment, at, prelude_start = "", closed, closed


def _one(file: str, text: str, found: tuple[str, int, int, str], comment: str) -> Iterator[Rule]:
    """The rule a prelude opens, or the rules inside an at-rule that holds selectors."""
    prelude, opened, closed, context = found
    if prelude.startswith(CONTEXTS):
        # @scope wraps old sheets while pages move (piano 44.3.2.5): same rule, same name
        inner = context if prelude.startswith("@scope") else f"{context} {prelude}".strip()
        yield from _rules(file, text, opened + 1, closed - 1, inner)
        return
    if prelude.startswith("@"):
        return
    body = text[opened + 1 : closed - 1]
    name = f"{prelude} {context}".strip()
    yield Rule(file, name, " ".join(comment.split()), body.strip(), declarations(body))


def sheets() -> list[Path]:
    """Every .css under frontend/src."""
    return sorted(SHEETS.rglob("*.css"))


def collect() -> list[Rule]:
    """The rules of every sheet of the app, Design's included."""
    found: list[Rule] = []
    for path in sheets():
        file = path.relative_to(ROOT).as_posix()
        found += rules(file, path.read_text(encoding="utf-8"))
    return found


def _context(rule: Rule) -> str:
    """The at-rule part of the name: two rules compare only under the same condition."""
    return rule.name[rule.name.find(" @") :] if " @" in rule.name else ""


def identical(pool: list[Rule]) -> list[list[Rule]]:
    """Groups of two or more rules with the same declarations under the same context."""
    by_shape: dict[tuple[str, frozenset[str]], list[Rule]] = {}
    for rule in pool:
        if rule.declarations:
            by_shape.setdefault((_context(rule), rule.declarations), []).append(rule)
    return [group for group in by_shape.values() if len(group) > 1]


def near(pool: list[Rule]) -> list[tuple[Rule, Rule]]:
    """Pairs sharing three quarters of their declarations (at least three each), not identical."""
    pairs = []
    shaped = [r for r in pool if len(r.declarations) >= NEAR_MIN]
    for first, second in combinations(shaped, 2):
        if _context(first) != _context(second) or first.declarations == second.declarations:
            continue
        shared = len(first.declarations & second.declarations)
        if shared / len(first.declarations | second.declarations) >= NEAR_SHARED:
            pairs.append((first, second))
    return pairs


def design_report(found: list[Rule]) -> list[str]:
    """Lines for Design, per sheet: counts, then each group of rules with the same declarations."""
    lines = []
    for sheet in sorted({r.file for r in found if is_design(r.file)}):
        own = [r for r in found if r.file == sheet]
        bare = sum(1 for r in own if not described(r))
        same = identical(own)
        lines.append(
            f"{sheet}: regole {len(own)}, senza commento {bare}, gruppi identici {len(same)} "
            f"({sum(map(len, same))} regole), coppie quasi-doppie {len(near(own))}"
        )
        lines += ["  = " + "  |  ".join(r.name for r in group) for group in same]
    return lines


def described(rule: Rule) -> bool:
    """A comment with words; a banner of `=` or `-` describes nothing."""
    return any(char.isalpha() for char in rule.comment)


def main(argv: list[str]) -> int:
    """Print the report for Design."""
    if argv != ["--design"]:
        print(__doc__)
        return 2
    print("\n".join(design_report(collect())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
