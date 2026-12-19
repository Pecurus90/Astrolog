"""Similar items (piano 44.3.2.2, 44.3.2.2.0): each new or rewritten item, its closest, answered.

Uso: python tools/simili.py [--base REF]   esce 1 se un simile non ha risposta o dice "si usa"

REF is PRE_COMMIT_FROM_REF when pre-commit gives it (CI of a push), else HEAD (the commit being
made); a run with --all-files and no ref, as in a PR, sees nothing touched and checks nothing.
An item (function, component, class, method, type; constants aside) is touched when REF has none
with its file, name and kind, or had one with another code: docstring, comments and formatting don't
count. Closeness is the TF-IDF cosine of one document per item: name, description and body
together; words split on snake and camel case, so a rewrite in the other language or with other
names still meets the original by its description and its body. A class or type also meets, after
its 5 by text, every class or type sharing half its fields: a hand-written copy of an API shape.
A CSS rule of the app's sheet (piano 44.3.2.2.1) meets only rules, Design's included, by text and
by its declarations as fields; its code is its declarations. Design's sheets are never touched here.

Each touched item and each of its similar is one line of tools/simili_risposte.txt:
  <file> <name> -> <file> <name>: diversa perche' <motivo>
  <file> <name> -> <file> <name>: si usa quella        (blocks: the new one goes)
An answer, once written, stays: it is the record of why two close functions both exist.
"""

import ast
import math
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import catalogo_codice as cc
from catalogo_css import is_design

TOP = 5
SHAPED = frozenset({cc.Kind.CLASS, cc.Kind.TYPE, cc.Kind.RULE})
# One shared field (`name`) is no shape; half the fields of the two together is a copy to answer.
MIN_FIELDS = 2
SAME_FIELDS = 0.5
ANSWERS = Path(__file__).resolve().parent / "simili_risposte.txt"
WORD = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+")
# Keywords of both languages and glue words: they say nothing of what a function does.
NOISE_WORDS = (
    "and are as async await break case catch class const continue def default del elif else "
    "export false for from function if import in interface is lambda let new none not null of "
    "or pass raise return self string number boolean the this to true try type undefined var "
    "void while with yield"
)
NOISE = frozenset(NOISE_WORDS.split())
# A CSS rule's name is its selector, spaces and colons inside: the answer's words anchor the end.
ANSWER_LINE = re.compile(r"^(\S+ .+?) -> (\S+ .+?): ((?:diversa perche'|si usa).*)$")
TS_COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.DOTALL)
TEXT_KEY = re.compile(r"""(["'`])[a-z][\w-]*(?:\.[\w-]+)+\1""")
CODE_FILE = re.compile(r"^(backend/astrolog/.*\.py|frontend/src/.*((?<!\.d)\.tsx?|\.css))$")


def words(text: str) -> list[str]:
    """Lower-case words of identifiers and prose, split on snake and camel case, noise out."""
    found = (w.lower() for w in WORD.findall(text))
    return [w for w in found if len(w) > 2 and w not in NOISE]


def _vectors(texts: list[str]) -> list[dict[str, float]]:
    """TF-IDF vector of each text against the others, unit length."""
    counted = [Counter(words(t)) for t in texts]
    seen_in = Counter(w for c in counted for w in c)
    total = len(texts)
    vectors = []
    for counts in counted:
        vector = {w: n * math.log((1 + total) / (1 + seen_in[w])) for w, n in counts.items()}
        norm = math.sqrt(sum(v * v for v in vector.values())) or 1.0
        vectors.append({w: v / norm for w, v in vector.items()})
    return vectors


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
    return sum(v * b.get(w, 0.0) for w, v in a.items())


def rank(
    touched: list[cc.Item], catalogue: list[cc.Item]
) -> dict[cc.Item, list[tuple[float, cc.Item]]]:
    """For each touched function, the TOP closest functions and components, itself out."""
    pool = [i for i in catalogue if i.kind != cc.Kind.CONSTANT]
    pool += [t for t in touched if t not in pool]
    # One document per item, as search engines do: a same body weighs by its many words
    vectors = _vectors([f"{i.name}\n{i.description}\n{i.body}" for i in pool])
    ranked = {}
    for new in touched:
        at = pool.index(new)
        scored = [
            (_cosine(vectors[at], vectors[index]), item)
            for index, item in enumerate(pool)
            if (item.file, item.name) != (new.file, new.name) and _same_family(new, item)
        ]
        scored.sort(key=lambda pair: (-pair[0], pair[1].file, pair[1].name))
        closest = scored[:TOP]
        # a shape copied with other words: by its fields, after the five by text
        closest += [pair for pair in by_fields(new, pool) if pair[1] not in {i for _, i in closest}]
        ranked[new] = closest
    return ranked


def _same_family(new: cc.Item, other: cc.Item) -> bool:
    """A CSS rule meets only rules, code meets only code: a selector is no function's double."""
    return (new.kind == cc.Kind.RULE) == (other.kind == cc.Kind.RULE)


def field_key(name: str) -> str:
    """A field's name as both languages write it: start_time and startTime meet."""
    return name.replace("_", "").lower()


def by_fields(new: cc.Item, catalogue: list[cc.Item]) -> list[tuple[float, cc.Item]]:
    """Classes and types sharing at least half their fields with `new` (Jaccard), closest first."""
    if new.kind not in SHAPED or len(new.fields) < MIN_FIELDS:
        return []
    own = {field_key(f) for f in new.fields}
    scored = []
    for other in catalogue:
        if other.kind not in SHAPED or len(other.fields) < MIN_FIELDS:
            continue
        if not _same_family(new, other):
            continue
        if (other.file, other.name) == (new.file, new.name):
            continue
        theirs = {field_key(f) for f in other.fields}
        score = len(own & theirs) / len(own | theirs)
        if score >= SAME_FIELDS:
            scored.append((round(score, 2), other))
    scored.sort(key=lambda pair: (-pair[0], pair[1].file, pair[1].name))
    return scored[:TOP]


def similar(new: cc.Item, catalogue: list[cc.Item]) -> list[tuple[float, cc.Item]]:
    """The TOP functions and components closest to `new`, closest first, itself out."""
    return rank([new], catalogue)[new]


def _empty(statement: ast.stmt) -> bool:
    """`pass` or a bare `...`."""
    if isinstance(statement, ast.Pass):
        return True
    return isinstance(statement, ast.Expr) and getattr(statement.value, "value", None) is Ellipsis


def shape(item: cc.Item) -> str:
    """The code alone: no docstring, no comments, no formatting."""
    if item.kind == cc.Kind.RULE:
        # a rule's code is its declarations, in any order
        return "\n".join(sorted(item.fields))
    if item.file.endswith(".py"):
        # a method's lines are indented: read inside a class, as written
        text = f"class _:\n{item.body}" if item.kind == cc.Kind.METHOD else item.body
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
                continue
            if ast.get_docstring(node, clean=False) is not None:
                node.body = node.body[1:] or [ast.Pass()]
            # `pass` or `...` waiting for a docstring is no code either
            if len(node.body) == 1 and _empty(node.body[0]):
                node.body = [ast.Pass()]
        return ast.unparse(tree)
    # Prettier's choices (spaces, semicolons, trailing commas) are formatting too
    # a text moved to another key ("page.retry" to "action.retry") is the same code
    body = TEXT_KEY.sub("KEY", TS_COMMENT.sub("", item.body))
    code = re.sub(r"[\s;]+", "", body)
    return re.sub(r",(?=[)\]}])", "", code)


def touched(current: list[cc.Item], base: list[cc.Item]) -> list[cc.Item]:
    """Functions and components REF lacks, or had with other code."""
    # TS keeps types and values apart: `type Via` and `function Via` are two items
    before = {(i.file, i.name, i.kind): shape(i) for i in base if i.kind != cc.Kind.CONSTANT}
    return [
        i
        for i in current
        if i.kind != cc.Kind.CONSTANT and before.get((i.file, i.name, i.kind)) != shape(i)
    ]


def read_answers(text: str) -> dict[tuple[str, str], str]:
    """(touched, similar) -> answer, from tools/simili_risposte.txt."""
    answers = {}
    for line in text.splitlines():
        if match := ANSWER_LINE.match(line.strip()):
            answers[(match.group(1), match.group(2))] = match.group(3).strip()
    return answers


def _key(item: cc.Item) -> str:
    return f"{item.file} {item.name}"


def _shared(new: cc.Item, other: cc.Item) -> str:
    """` (campi in comune: n su m)` when both have fields, for the reviewer's answer."""
    own, theirs = {field_key(f) for f in new.fields}, {field_key(f) for f in other.fields}
    if not own or not theirs:
        return ""
    return f" (campi in comune: {len(own & theirs)} su {len(own | theirs)})"


def check(ranked: dict[cc.Item, list[tuple[float, cc.Item]]], answers: dict) -> list[str]:
    """Report every touched function; return the answer lines still owed or refusing it."""
    owed = []
    for new, closest in ranked.items():
        print(f"nuova: {new.file} {new.name} -- {new.description or '(senza descrizione)'}")
        for score, other in closest:
            shared = _shared(new, other)
            print(f"  {score:.2f} {other.file} {other.name} -- {other.description}{shared}")
            pair = f"{_key(new)} -> {_key(other)}"
            answer = answers.get((_key(new), _key(other)), "")
            if answer.startswith("si usa"):
                owed.append(f"{pair}: {answer}   <- si usa quella: la nuova va tolta")
            elif not answer.startswith("diversa perche'") or len(answer) <= len("diversa perche'"):
                owed.append(f"{pair}: ")
    return owed


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=cc.ROOT, capture_output=True, encoding="utf-8", check=False
    )


def base_items(ref: str, files: list[str]) -> list[cc.Item]:
    """The items of `files` as they were at REF; a file REF lacks has none."""
    items: list[cc.Item] = []
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        ts_paths = []
        for file in files:
            shown = _git("show", f"{ref}:{file}")
            if shown.returncode != 0:
                continue
            if file.endswith(".py"):
                items += cc.python_items(file, shown.stdout)
                continue
            if file.endswith(".css"):
                items += cc.css_items(file, shown.stdout)
                continue
            path = root / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(shown.stdout, encoding="utf-8")
            ts_paths.append(path)
        items += cc.typescript_items(ts_paths, root=root)
    return items


def main(argv: list[str]) -> int:
    """Exit 1 when a similar of a touched function has no answer, or says "si usa"."""
    # a description with Greek letters (H alpha) breaks a cp1252 pipe on Windows
    sys.stdout.reconfigure(encoding="utf-8")
    default = os.environ.get("PRE_COMMIT_FROM_REF") or "HEAD"
    ref = argv[argv.index("--base") + 1] if "--base" in argv else default
    names = _git("diff", "--name-only", ref).stdout.splitlines()
    # Design's sheets are read, never edited: a new delivery is answered by Design, not here
    files = sorted(
        f for f in names if CODE_FILE.match(f) and not is_design(f) and (cc.ROOT / f).exists()
    )
    catalogue = cc.collect()
    changed = touched([i for i in catalogue if i.file in files], base_items(ref, files))
    if not changed:
        print("Nessuna voce nuova o riscritta: niente simili da guardare.")
        return 0
    text = ANSWERS.read_text(encoding="utf-8") if ANSWERS.exists() else ""
    owed = check(rank(changed, catalogue), read_answers(text))
    if not owed:
        return 0
    print(f'\nRisposte che mancano in tools/{ANSWERS.name} ("diversa perche\' ..." o "si usa"):')
    print("\n".join(owed))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
