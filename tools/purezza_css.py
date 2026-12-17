"""Purity of a style sheet, desktop only (piano 44.3.2.7): checks on the rules of the text.

Phone rules stay out: the phone is redrawn from scratch after the desktop (Marco 13/12), so a
rule under `[data-formato="telefono"]`, a `-tel` class or a `max-width` query is not judged.
"""

import gzip
import re
from collections import defaultdict
from itertools import combinations

from catalogo_css import Rule, identical, near, rules, split
from voce import Entry

PHONE = re.compile(r'data-formato="?telefono|[\w-]-tel\b|--tel\b|@media \(max-width')
# Tokens are defined at the root and under the theme attributes, nowhere else.
_THEME = r'(:root|(\[data-(modo|accento)(="[\w-]+")?\])+)'
TOKEN_HOME = re.compile(rf"^{_THEME}(\s*,\s*{_THEME})*$")
TOKEN_DEFINITION = re.compile(r"^(--[\w-]+):(.*)$")
THEME_ATTRIBUTE = re.compile(r'\[data-(modo|accento|formato)(="[\w-]+")?\]')
# BEM: a block, its variant and one state (en.bem.info, "CSS: nested selectors").
MAX_SPECIFICITY = 3
# Heavier than nine pages in ten of the web: Web Almanac 2021, CSS, fig. 1.5 (rules per page)
# and fig. 1.1 (transfer size), 90th percentile on desktop.
MAX_RULES = 1841
MAX_GZIP_BYTES = 257 * 1024
# A base waiting to be written: two declarations together in at least three rules.
BASE_DECLARATIONS = 2
BASE_RULES = 3


def desktop(file: str, text: str) -> list[Rule]:
    """The rules of a sheet that the desktop uses."""
    return [r for r in rules(file, text) if not PHONE.search(r.name)]


def same(pool: list[Rule]) -> list[Entry]:
    """Rules with the same declarations that one place can hold: one rule under a selector list."""
    at = {id(rule): index for index, rule in enumerate(pool)}
    return [
        Entry("identiche", (group[0].file,), " = ".join(r.name for r in group))
        for group in identical(pool)
        if _one_place(pool, sorted(at[id(r)] for r in group))
    ]


def selectors(rule: Rule) -> list[str]:
    """The selectors of a rule, commas inside :is() or :where() kept."""
    return [s.strip() for s in split(rule.name.split(" @")[0], ",")]


def _key(selector: str) -> str:
    """What stylelint no-descending-specificity compares: the last compound, pseudo-classes out."""
    last = re.split(r"\s+|\s*[>+~]\s*", re.sub(r"\([^()]*\)", "()", selector).strip())[-1]
    return re.sub(r"(?<!:):[\w-]+(\(\))?", "", last)


def _weight(selector: str) -> tuple[int, int]:
    types = re.findall(r"(?:^|[\s>+~(,])([a-z][\w-]*)", re.sub(r":where\([^)]*\)", "", selector))
    return specificity(selector), len(types)


def _blocks(selector: str) -> set[str]:
    """BEM blocks of the last compound: variants of one block can sit on one element."""
    return {c.split("__")[0].split("--")[0] for c in re.findall(r"\.([\w-]+)", _key(selector))}


def _overturns(other: Rule, theirs: str, selector: str, moved: Rule) -> bool:
    """Same weight, same block, same property: moving past it changes who wins."""
    return (
        _weight(theirs) == _weight(selector)
        and bool(_blocks(theirs) & _blocks(selector))
        and bool(_properties(other.declarations) & _properties(moved.declarations))
    )


def _fits(pool: list[Rule], moved: list[Rule], start: int, end: int, down: bool) -> bool:
    """Moved selectors past the rules between: stylelint order kept, no winner overturned."""
    for rule in moved:
        for selector in selectors(rule):
            key, mine = _key(selector), _weight(selector)
            for other in pool[start:end]:
                for theirs in selectors(other):
                    if _overturns(other, theirs, selector, rule):
                        return False
                    if not key or _key(theirs) != key:
                        continue  # stylelint skips a last compound of pseudo-classes only
                    if (down and _weight(theirs) > mine) or (not down and _weight(theirs) < mine):
                        return False
    return True


def _one_place(pool: list[Rule], places: list[int]) -> bool:
    """Some place of the group where every other member's selectors can move in order."""
    for target in places:
        moved_down = [pool[p] for p in places if p < target]
        moved_up = [pool[p] for p in places if p > target]
        first, last = places[0], places[-1]
        if _fits(pool, moved_down, first + 1, target, down=True) and _fits(
            pool, moved_up, target + 1, last, down=False
        ):
            return True
    return False


def _properties(declarations: frozenset[str]) -> set[str]:
    return {d.split(":", 1)[0] for d in declarations}


def one_off(pool: list[Rule]) -> list[tuple[Rule, Rule]]:
    """Pairs with the same declarations but one property, any size: base plus variant."""
    by_context: dict[str, list[Rule]] = defaultdict(list)
    for rule in pool:
        if rule.declarations:
            by_context[rule.name[rule.name.find(" @") :] if " @" in rule.name else ""].append(rule)
    pairs = []
    for group in by_context.values():
        for first, second in combinations(group, 2):
            differ = first.declarations ^ second.declarations
            shared = first.declarations & second.declarations
            # one lone declaration plus extras is no base: a base is BASE_DECLARATIONS together
            added = (
                first.declarations < second.declarations or second.declarations < first.declarations
            )
            if (
                differ
                and shared
                and len(_properties(differ)) == 1
                and not (added and len(shared) < BASE_DECLARATIONS)
            ):
                pairs.append((first, second))
    return pairs


def alike(pool: list[Rule]) -> list[Entry]:
    """Near rules: three quarters shared (Jaccard), or all shared but one property."""
    pairs = {(a.name, b.name): (a, b) for a, b in near(pool) + one_off(pool)}
    return [
        Entry("quasi", (a.file,), f"{a.name} ~ {b.name}: {_difference(a, b)}")
        for a, b in pairs.values()
    ]


def _difference(first: Rule, second: Rule) -> str:
    only_first = sorted(first.declarations - second.declarations)
    only_second = sorted(second.declarations - first.declarations)
    return f"{'; '.join(only_first) or '-'} -> {'; '.join(only_second) or '-'}"


def repeated(pool: list[Rule]) -> list[Entry]:
    """Declarations that travel together under different selectors: a base not written."""
    together: dict[tuple[str, ...], list[Rule]] = defaultdict(list)
    for rule in pool:
        for pair in combinations(sorted(rule.declarations), BASE_DECLARATIONS):
            together[pair].append(rule)
    found = []
    for pair, where in together.items():
        if len(where) >= BASE_RULES:
            names = ", ".join(r.name for r in where)
            found.append(
                Entry("ripetute", (where[0].file,), f"{'; '.join(pair)} in {len(where)}: {names}")
            )
    return found


def stray_tokens(pool: list[Rule]) -> list[Entry]:
    """A custom property set to a written value outside the token homes: a token in disguise."""
    found = []
    for rule in pool:
        if TOKEN_HOME.match(rule.name.split(" @")[0]):
            continue
        for declaration in sorted(rule.declarations):
            match = TOKEN_DEFINITION.match(declaration)
            if match and "var(" not in match.group(2):
                found.append(Entry("token", (rule.file,), f"{rule.name}: {declaration}"))
    return found


def weight(file: str, text: str, pool: list[Rule]) -> list[Entry]:
    """Rules and transferred bytes over the 90th percentile of the web."""
    found = []
    if len(pool) > MAX_RULES:
        found.append(Entry("peso", (file,), f"{len(pool)} regole desktop, tetto {MAX_RULES}"))
    packed = len(gzip.compress(text.encode("utf-8")))
    if packed > MAX_GZIP_BYTES:
        found.append(Entry("peso", (file,), f"{packed} byte compressi, tetto {MAX_GZIP_BYTES}"))
    return found


def specificity(selector: str) -> int:
    """Classes, attributes and pseudo-classes of one selector; theme attributes count nothing."""
    plain = THEME_ATTRIBUTE.sub("", re.sub(r":where\([^)]*\)", "", selector))
    plain = re.sub(r"::[\w-]+", "", plain)
    plain = re.sub(r":(not|is|has)\(", "(", plain)
    return len(re.findall(r"\.[\w-]+|\[[^\]]+\]|:[\w-]+", plain))


def specific(pool: list[Rule]) -> list[Entry]:
    """Selectors past one block, one variant and one state (BEM), the theme aside."""
    found = []
    for rule in pool:
        for selector in rule.name.split(" @")[0].split(","):
            if specificity(selector) > MAX_SPECIFICITY:
                found.append(Entry("specificita", (rule.file,), selector.strip()))
    return found


def phone_lines(text: str) -> set[int]:
    """Line numbers inside a phone rule, for tools that report by line."""
    lines: set[int] = set()
    stack: list[bool] = []
    prelude_start, line = 0, 1
    for at, char in enumerate(text):
        if char == "\n":
            line += 1
        if char == "{":
            prelude = re.sub(r"/\*.*?\*/", "", text[prelude_start:at], flags=re.S)
            stack.append(bool(PHONE.search(prelude)) or any(stack))
            prelude_start = at + 1
        elif char == "}":
            if stack and stack[-1]:
                lines.add(line)
            if stack:
                stack.pop()
            prelude_start = at + 1
        elif char == ";":
            prelude_start = at + 1
        if stack and stack[-1]:
            lines.add(line)
    return lines


def defined_classes(text: str) -> set[str]:
    """`al-*` classes the sheet dresses, comments out."""
    return set(re.findall(r"\.(al-[a-z0-9_-]+)", re.sub(r"/\*.*?\*/", "", text, flags=re.S)))


def sheet(file: str, text: str) -> list[Entry]:
    """Every rule check of one sheet, desktop rules only."""
    pool = desktop(file, text)
    found = same(pool) + alike(pool) + repeated(pool) + stray_tokens(pool) + specific(pool)
    return found + weight(file, text, pool)
