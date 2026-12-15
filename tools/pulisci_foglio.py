"""Clean Design's desktop sheet by tool, not by hand (piano 44.3.2.8), one batch at a time.

Uso: python tools/pulisci_foglio.py token|regole|morti|scala|misure|ordina|orfane [FOGLIO]
     python tools/pulisci_foglio.py azzera PREFISSO [FOGLIO]

`orfane`: a selector naming a class no board (NINA too), catalogue or data file wears leaves
the sheet, an emptied rule with it (tools/orfane.mjs); phone classes and glued pieces stay;
two rules left with one selector list join when no rule between sets the same properties.
`azzera PREFISSO [FOGLIO]`: every selector of a component's classes leaves, before the
component, rebuilt on the catalogue pieces, gets its few placing rules (Marco 15/12).

`token`: every written length and colour that stylelint wants as a custom property becomes
`var(--...)`: the scale's token when one has the same value (--t for type, --r for corners,
--s for the rest), else a new token named by its value; a token a class sets to a written
value, and no other class sets, moves to `:root`.
`regole`: one rule per set of selectors sharing declarations, in an order that keeps every
winner (tools/fattorizza.mjs), from what meets on the boards beside the sheet.
`morti`: a declaration of a page's own selector that loses on every element it reaches, on
every board, leaves the sheet (tried in the browser, tools/aspetto.py); then `regole`.
`scala`: every --d size token onto one scale (SIZES, strokes apart), named --s when a space
step has the value, else --z; small differences accepted (Marco 14/12, piano 44.3.2.8.1).
`misure`: few steps per scale (MERGED, KEPT), drop shadows on three levels (an upward one apart),
small sizes used as spaces on the nearest space step; the boards take the kept names too.
`ordina`: in each layer a lighter selector before a heavier one on the same element, one over
0,3,0 lightened with :where(), a split list joined to its repeat (tools/ordina_foglio.mjs, the
rules stylelint.severo.json counts); only rules whose classes an element wears together hold
each other (aspetto.elements).
FOGLIO defaults to handoff/desktop's. Proof of same look: tools/aspetto.py, before and after.
"""

import json
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import aspetto
import catalogo_css
import purezza_css
from ordine import FRONTEND, node, run
from purezza_tavole import RUNTIME_STYLE, boards, used_classes
from voce import ROOT

SHEET = ROOT / "handoff" / "desktop" / "pagine" / "astrolog.css"
ENGINE = ROOT / "tools" / "fattorizza.mjs"
REQUIRED = "value-type-custom-property-required-list"
EXPECTED = re.compile(r'^Expected "(.*)" to be a custom property, as of type "<([\w-]+)>"')
LENGTH = re.compile(r"^(-?)(\d*\.?\d+)([a-z%]*)$")
TOKEN = re.compile(r"(--[\w-]+)\s*:\s*([^;{}]+?)\s*(?=;|})")
ROOT_BLOCK = re.compile(r"^:root\s*\{", re.M)
# Font sizes take the type scale, corners the corner scale, everything else the space scale.
TYPE_PROPERTIES = ("font-size", "font")
NEW_TOKENS_NOTE = (
    "/* v139 pulito (piano 44.3.2.8): misure e colori fuori scala, scritti una volta */"
)
COLOR_BASES = {(0, 0, 0): "nero", (255, 255, 255): "bianco"}
# unlayered styles beat every layer (CSS Cascade 5, 6.4.4): a board's reset goes under the sheet
BOARD_STYLE = re.compile(r"<style>(?![^<]*@layer tavola\{)(.*?)</style>", re.S)
# the sheet never styles html or body: their rules have nothing to lose to it
FRAME_RULE = re.compile(r"(?<![\w-])(?:html|body)(?:\s*,\s*(?:html|body))*\s*\{[^{}]*\}")


@dataclass(frozen=True)
class Written:
    """One written value stylelint wants as a token: where, what, of which type."""

    start: int
    end: int
    value: str
    kind: str


def written_values(sheet: Path) -> list[Written]:
    """The written lengths and colours of a sheet, as offsets into its text."""
    text = sheet.read_text(encoding="utf-8")
    starts = [0]
    for line in text.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    config = {"rules": json.loads((FRONTEND / "stylelint.purezza.json").read_text())["rules"]}
    config["rules"] = {REQUIRED: config["rules"][REQUIRED]}
    with tempfile.TemporaryDirectory() as out:
        (Path(out) / "c.json").write_text(json.dumps(config), encoding="utf-8")
        report = Path(out) / "r.json"
        command = node("stylelint/bin/stylelint.mjs", "--config", str(Path(out) / "c.json"))
        command += ["--formatter", "json", "--output-file", str(report), str(sheet)]
        run(command, cwd=FRONTEND, ok_codes=(0, 2))
        warnings = json.loads(report.read_text(encoding="utf-8"))[0]["warnings"]
    found = []
    for warning in warnings:
        match = EXPECTED.match(warning["text"])
        if not match:
            continue
        start = starts[warning["line"] - 1] + warning["column"] - 1
        end = starts[warning["endLine"] - 1] + warning["endColumn"] - 1
        if text[start:end] != match[1]:
            raise ValueError(f"riga {warning['line']}: {text[start:end]!r} != {match[1]!r}")
        found.append(Written(start, end, match[1], match[2]))
    return found


def property_at(text: str, at: int) -> str:
    """The property of the declaration holding offset `at`."""
    begin = max(text.rfind(";", 0, at), text.rfind("{", 0, at)) + 1
    return text[begin:at].split(":", 1)[0].strip().lower()


def fixed_tokens(text: str) -> dict[str, str]:
    """Tokens set once, in a plain `:root` block: their value is the same in every theme."""
    seen: dict[str, list[str]] = {}
    for match in TOKEN.finditer(_without_comments(text)):
        seen.setdefault(match[1], []).append(match[2])
    plain = set()
    for block in ROOT_BLOCK.finditer(text):
        end = text.index("}", block.end())
        plain |= {m[1] for m in TOKEN.finditer(_without_comments(text[block.start() : end + 1]))}
    return {name: values[0] for name, values in seen.items() if len(values) == 1 and name in plain}


def _without_comments(text: str) -> str:
    return re.sub(r"/\*.*?\*/", lambda m: " " * len(m[0]), text, flags=re.S)


def _scale(prop: str) -> tuple[str, ...]:
    if prop in TYPE_PROPERTIES:
        return ("--t-",)
    if "radius" in prop:
        return ("--r-", "--raggio-")
    return ("--s-",)


def length_token(prop: str, value: str, tokens: dict[str, str]) -> tuple[str, str]:
    """The `var()` for a written length, and the token's name; a negative one goes by calc()."""
    match = LENGTH.match(value)
    if not match:
        raise ValueError(f"lunghezza non letta: {value}")
    sign, number, unit = match.groups()
    plain = f"{number}{unit}"
    name = ""
    for prefix in _scale(prop):
        same = [n for n, v in tokens.items() if n.startswith(prefix) and _same_length(v, plain)]
        if same:
            name = sorted(same, key=_scale_order)[0]
            break
    if not name:
        shown = number if number[0] != "." else "0" + number
        name = "--d-" + shown.replace(".", "-") + ("" if unit == "px" else unit)
    used = f"var({name})"
    return (f"calc(-1 * {used})" if sign else used), name


def _scale_order(name: str) -> tuple[int, str]:
    # the numbered scale first, then the named tokens
    return (0 if re.search(r"-\d+$", name) else 1, name)


def _same_length(token_value: str, plain: str) -> bool:
    return token_value.strip() == plain


def rgba(value: str) -> tuple[int, int, int, float] | None:
    """A colour as red, green, blue, alpha; None for what is not a written colour."""
    value = value.strip().lower()
    named = {"black": "#000000", "white": "#ffffff"}
    value = named.get(value, value)
    if re.fullmatch(r"#[0-9a-f]{3}", value):
        value = "#" + "".join(c * 2 for c in value[1:])
    if re.fullmatch(r"#[0-9a-f]{6}", value):
        return (int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16), 1.0)
    match = re.fullmatch(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+)\s*)?\)", value)
    if match:
        alpha = float(match[4]) if match[4] else 1.0
        return (int(match[1]), int(match[2]), int(match[3]), alpha)
    return None


def color_token(value: str, tokens: dict[str, str]) -> str:
    """A token of the same colour, generic names first; else a new one, base name and alpha."""
    wanted = rgba(value)
    if wanted is None:
        raise ValueError(f"colore non letto: {value}")
    same = sorted((n for n, v in tokens.items() if rgba(v) == wanted), key=_color_order)
    if same:
        return same[0]
    red, green, blue, alpha = wanted
    # a token's name says where it is used, not its colour: only black and white lend theirs
    base = COLOR_BASES.get((red, green, blue), f"c-{red:02x}{green:02x}{blue:02x}")
    return f"--{base}-{round(alpha * 100)}"


def _color_order(name: str) -> tuple[int, int, str]:
    return (0 if name[2:] in COLOR_BASES.values() else 1, len(name), name)


def tokenize(text: str, found: list[Written]) -> str:
    """The sheet with every written value as a token, the new tokens added to `:root`."""
    tokens = fixed_tokens(text)
    new: dict[str, str] = {}
    out = text
    for item in sorted(found, key=lambda w: w.start, reverse=True):
        if item.kind == "length":
            used, name = length_token(property_at(text, item.start), item.value, tokens)
            plain = item.value.lstrip("-")
        elif item.kind == "color":
            name = color_token(item.value, tokens)
            used, plain = f"var({name})", _color_text(item.value)
        else:
            raise ValueError(f"tipo non previsto: {item.kind} {item.value}")
        if name not in tokens and new.setdefault(name, plain) != plain:
            raise ValueError(f"{name}: {new[name]} e {plain}")
        out = out[: item.start] + used + out[item.end :]
    return _add_tokens(out, new)


def _color_text(value: str) -> str:
    red, green, blue, alpha = rgba(value) or (0, 0, 0, 1.0)
    return (
        f"rgba({red},{green},{blue},{alpha:g})" if alpha < 1 else f"#{red:02x}{green:02x}{blue:02x}"
    )


def _add_tokens(text: str, new: dict[str, str]) -> str:
    if not new:
        return text
    block = ROOT_BLOCK.search(text)
    if block is None:
        raise ValueError("nessun :root nel foglio")
    # :root holds no braces of its own: its first } closes it, on one line or many
    end = text.index("}", block.end())
    lines = [NEW_TOKENS_NOTE]
    lines += [f"{name}: {value};" for name, value in sorted(new.items(), key=_new_order)]
    return text[:end].rstrip() + " " + " ".join(lines) + " " + text[end:]


def _new_order(item: tuple[str, str]) -> tuple[int, float, str]:
    name, value = item
    match = LENGTH.match(value)
    return (0, float(match[2]), name) if match else (1, 0.0, name)


def rooted(text: str) -> tuple[str, int]:
    """Tokens a desktop rule sets to a written value, set by no other desktop rule: to `:root`."""
    pool = purezza_css.desktop("f", text)
    homes = [r for r in pool if purezza_css.TOKEN_HOME.match(r.name.split(" @")[0])]
    setters: dict[str, list[str]] = {}
    for rule in pool:
        if rule in homes:
            continue
        for declaration in rule.declarations:
            match = purezza_css.TOKEN_DEFINITION.match(declaration)
            if match:
                setters.setdefault(match[1], []).append(match[2])
    moved = {}
    for name, values in setters.items():
        if len(values) == 1 and "var(" not in values[0]:
            written = re.compile(rf"\s*{re.escape(name)}\s*:\s*{re.escape(values[0])}\s*;")
            if len(written.findall(text)) == 1:
                text = written.sub("", text)
                moved[name] = values[0]
    if not moved:
        return text, 0
    block = ROOT_BLOCK.search(text)
    if block is None:
        raise ValueError("nessun :root nel foglio")
    end = text.index("\n}", block.end())
    lines = [f"  {name}: {value};" for name, value in sorted(moved.items())]
    return text[:end] + "\n" + "\n".join(lines) + text[end:], len(moved)


# piano 44.3.2.8.1: one size scale for the old --d tokens; strokes apart, layouts over 720 kept
SIZES = (4, 6, 8, 10, 12, 14, 16, 18, 20, 24, 28, 32, 36, 40, 44, 48, 56, 64, 72, 80, 96, 112,
         128, 160, 200, 240, 280, 320, 400, 480, 560, 640, 720)  # fmt: skip
STROKES = (1, 1.5, 2, 3)
OLD_SIZE = re.compile(r"\s*(--d-[\w-]+)\s*:\s*([^;{}]+?)\s*;")
SCALE_NOTE = "/* scala unica delle dimensioni (piano 44.3.2.8.1) */"


def snapped(value: str) -> str:
    """A written size on the one scale: the nearest step, ties to the bigger one."""
    match = LENGTH.match(value)
    if not match or match[3] != "px" or match[1]:
        return value
    px = float(match[2])
    if px > SIZES[-1]:
        return value
    steps = STROKES if px < SIZES[0] else SIZES
    best = min(steps, key=lambda s: (abs(s - px), -s))
    return f"{best:g}px"


def _size_name(value: str, space: dict[str, str]) -> str:
    if value in space:
        return space[value]
    plain = ("0" + value if value.startswith(".") else value).removesuffix("px")
    return "--z-" + plain.replace(".", "-")


def to_scale(text: str) -> tuple[str, int, int]:
    """Every --d token onto the size scale: (text, old tokens, tokens after)."""
    space = {v: k for k, v in TOKEN.findall(text) if re.fullmatch(r"--s-\d+", k)}
    defined = {k for k, _ in TOKEN.findall(text)}
    old = dict(OLD_SIZE.findall(text))
    renamed, new = {}, {}
    for name, value in old.items():
        target = snapped(value)
        renamed[name] = _size_name(target, space)
        # a second run finds the scale already written: never twice
        if renamed[name] not in defined:
            new[renamed[name]] = target
    text = OLD_SIZE.sub("", text)
    text = re.sub(r"var\((--d-[\w-]+)\)", lambda m: f"var({renamed.get(m[1], m[1])})", text)
    block = ROOT_BLOCK.search(text)
    if block is None:
        raise ValueError("nessun :root nel foglio")
    end = text.index("}", block.end())
    if not new:
        return text, len(old), 0
    lines = [SCALE_NOTE] if SCALE_NOTE not in text else []
    lines += [f"{n}: {v};" for n, v in sorted(new.items(), key=_new_order)]
    return text[:end].rstrip() + " " + " ".join(lines) + " " + text[end:], len(old), len(new)


# piano 44.3.2.8.1: few steps per scale; a merged token's uses take the kept one (Marco 14/12:
# small differences accepted). Corners 6, type 9, translucent black and white 3 each.
MERGED = {
    "--r-6": "--r-5", "--r-7": "--r-5", "--r-cornice": "--r-5", "--raggio-carta": "--r-5",
    "--raggio-carta-tel": "--r-5", "--raggio-interno": "--r-4", "--raggio-pillola": "--r-pillola",
    "--t-micro": "--t-nota", "--t-numero-grande": "--t-numero-enorme",
    "--t-numero-gigante": "--t-numero-enorme",
    "--nero-18": "--nero-22", "--nero-28": "--nero-22", "--nero-30": "--nero-35",
    "--nero-45": "--nero-50", "--nero-55": "--nero-50", "--bianco-10": "--bianco-14",
    "--bianco-16": "--bianco-14", "--c-08080a-62": "--nero-50", "--c-0c0c10-62": "--nero-50",
    "--ombra-vetro": "--ombra-2", "--ombra-bordo": "--ombra-su", "--ombra-foglio": "--ombra-su",
    "--ombra-finestra": "--ombra-3",
}  # fmt: skip
# colours written once by the `token` batch: the palette colour of the same hue, mixed
MIXED = {
    "--c-ece6d6-85": "color-mix(in srgb, var(--luna-chiara) 85%, transparent)",
    "--c-8a8474-35": "color-mix(in srgb, var(--luna-linea) 35%, transparent)",
}
KEPT = {
    "--r-5": "28px",
    "--r-pillola": "999px",
    "--nero-22": "rgba(0,0,0,0.22)",
    "--nero-35": "rgba(0,0,0,0.35)",
    "--nero-50": "rgba(0,0,0,0.5)",
    "--bianco-14": "rgba(255,255,255,0.14)",
    "--ombra-1": "0 var(--s-3) var(--s-6) var(--nero-22)",
    "--ombra-2": "0 var(--s-5) var(--z-40) var(--nero-35)",
    "--ombra-3": "0 var(--s-6) var(--s-9) var(--nero-50)",
    "--ombra-su": "0 calc(-1 * var(--s-4)) var(--z-40) var(--nero-50)",
}
# a drop shadow's level by its blur, in px: up to 24 near, up to 40 raised, beyond floating
SHADOW_LEVELS = ((24, "--ombra-1"), (40, "--ombra-2"))
SPACE = re.compile(r"^(padding|margin)(-[a-z-]+)?$|^(row-|column-)?gap$")
HAIRLINE = re.compile(r"var\(--z-1(?:-5)?\)")
SIZE_USE = re.compile(r"var\((--z-[\w-]+)\)")
SPACE_USE = re.compile(r"var\((--[sz]-[\w-]+)\)")
# from 96 px a space is layout (room for a column), the size scale's own step
LAYOUT_SPACE = 96
DECLARATION = re.compile(r"(?<=[;{])(\s*)([a-z-]+)(\s*:\s*)([^;{}]+)")
REDUCE_NOTE = "/* poche misure per scala (piano 44.3.2.8.1) */"


def _split_top(value: str, sep: str) -> list[str]:
    return [p.strip() for p in catalogo_css.split(value, sep) if p.strip()]


def _px(word: str, lengths: dict[str, float]) -> float | None:
    match = re.fullmatch(r"var\((--[\w-]+)\)", word)
    if match:
        return lengths.get(match[1])
    found = LENGTH.match(word)
    return float(found[2]) if found and found[3] in ("px", "") else None


def _shadow(value: str, lengths: dict[str, float]) -> str:
    parts = []
    for part in _split_top(value, ","):
        words = _split_top(part, " ")
        blur = _px(words[2], lengths) if len(words) in (4, 5) and words[0] != "inset" else None
        spread = _px(words[3], lengths) if len(words) == 5 else 0
        if blur and not spread:
            # a shadow cast upwards (a bar or sheet on the bottom edge) keeps its direction
            upward = words[1].startswith(("-", "calc(-1"))
            level = "--ombra-su" if upward else ""
            level = level or next((n for top, n in SHADOW_LEVELS if blur <= top), "--ombra-3")
            part = f"var({level})"
        else:
            # a length left written inside a ring takes the token of the same size
            named = {px: n for n, px in sorted(lengths.items(), reverse=True)}
            part = " ".join(_named_length(w, named) for w in _split_top(part, " "))
        parts.append(part)
    return ", ".join(parts)


def _named_length(word: str, named: dict[float, str]) -> str:
    found = LENGTH.match(word)
    if found and found[3] == "px" and not found[1] and float(found[2]) in named:
        return f"var({named[float(found[2])]})"
    return word


def _space_step(found: re.Match[str], lengths: dict[str, float]) -> str:
    """A size below the layout ones, used as a space: the nearest space step, ties up."""
    px = lengths.get(found[1])
    steps = {n: v for n, v in lengths.items() if n.startswith("--s-")}
    if px is None or px >= LAYOUT_SPACE or not steps:
        return found[0]
    return f"var({min(steps, key=lambda n: (abs(steps[n] - px), -steps[n]))})"


def _own_step(found: re.Match[str], lengths: dict[str, float], prefix: str) -> str:
    """A space step written as a type size or a corner: the nearest step of that scale, ties up."""
    px = lengths.get(found[1])
    steps = {n: v for n, v in lengths.items() if n.startswith(prefix)}
    if px is None or not steps:
        return found[0]
    return f"var({min(steps, key=lambda n: (abs(steps[n] - px), -steps[n]))})"


def _declaration(found: re.Match[str], lengths: dict[str, float]) -> str:
    lead, prop, colon, value = found.groups()
    if prop == "box-shadow":
        value = _shadow(value, lengths)
    elif SPACE.match(prop):
        value = SIZE_USE.sub(lambda m: _space_step(m, lengths), value)
    elif "radius" in prop:
        value = HAIRLINE.sub("0", value)
        value = SPACE_USE.sub(lambda m: _own_step(m, lengths, "--r-"), value)
    elif prop == "font-size":
        value = SPACE_USE.sub(lambda m: _own_step(m, lengths, "--t-"), value)
    return lead + prop + colon + value


def _merged_uses(text: str) -> str:
    def use(found: re.Match[str]) -> str:
        name = found[1]
        return MIXED.get(name) or f"var({MERGED.get(name, name)})"

    return re.sub(r"var\((--[\w-]+)\)", use, text)


def reduced(text: str) -> str:
    """The sheet on few steps per scale: merged tokens, shadow levels, hairline spaces."""
    lengths = {}
    for name, value in TOKEN.findall(_without_comments(text)):
        px = _px(value.strip(), {})
        if px is not None and re.match(r"--([sz]-|t-|r-\d)", name):
            lengths[name] = px
    text = DECLARATION.sub(lambda m: _declaration(m, lengths), text)
    text = re.sub(r"var\(--accento\)22\b", "var(--accento-14)", text)
    text = _merged_uses(text)
    for name in [*MERGED, *MIXED, *KEPT]:
        text = re.sub(rf"\s*{re.escape(name)}\s*:\s*[^;{{}}]+;", "", text)
    text = text.replace(" " + REDUCE_NOTE, "")
    block = ROOT_BLOCK.search(text)
    if block is None:
        raise ValueError("nessun :root nel foglio")
    end = text.index("}", block.end())
    lines = [REDUCE_NOTE, *(f"{n}: {v};" for n, v in KEPT.items())]
    return text[:end].rstrip() + " " + " ".join(lines) + " " + text[end:]


def rename_in_boards(folder: Path) -> int:
    """The boards and their code take the kept token names; files changed."""
    changed = 0
    for board in [*folder.glob("**/*.html"), *folder.glob("**/*.js")]:
        text = board.read_text(encoding="utf-8")
        renamed = _merged_uses(text)
        if renamed != text:
            board.write_text(renamed, encoding="utf-8", newline="")
            changed += 1
    return changed


ENGINE_CALL = ["node", str(ENGINE)]
ORDER_CALL = ["node", str(ROOT / "tools" / "ordina_foglio.mjs")]
# rounds of pruning: each one can free losers the round before kept alive
PRUNE_ROUNDS = 5


def _board_facts(sheet: Path, out: Path) -> list[Path]:
    """What meets, what is worn together and what each board holds, read once for the batch."""
    listed, met, worn, held = (out / n for n in ("sel.json", "met.json", "worn.json", "pages.json"))
    run([*ENGINE_CALL, "selettori", str(sheet), str(listed)], ok_codes=(0,))
    queries = [item["q"] for item in json.loads(listed.read_text(encoding="utf-8"))]
    # two readings: a board read early can miss elements; more meetings, fewer implications
    pairs = set(aspetto.meetings(sheet.parent, queries))
    pairs |= set(aspetto.meetings(sheet.parent, queries))
    met.write_text(json.dumps(sorted(pairs)), encoding="utf-8")
    first, second = aspetto.worn_together(sheet.parent), aspetto.worn_together(sheet.parent)
    both = {k: sorted(set(v) & set(second.get(k, []))) for k, v in first.items()}
    worn.write_text(json.dumps(both), encoding="utf-8")
    held.write_text(json.dumps(aspetto.pages(sheet.parent)), encoding="utf-8")
    return [met, listed, worn, held]


def _layered(found: re.Match[str]) -> str:
    """The board frame (html, body) and the runtime's rule stay unlayered, as they were."""
    text = found.group(1)
    runtime = RUNTIME_STYLE if RUNTIME_STYLE in text else ""
    text = text.replace(RUNTIME_STYLE, "")
    frame = "".join(m.group(0) for m in FRAME_RULE.finditer(text))
    rest = FRAME_RULE.sub("", text)
    layered = f"@layer tavola{{{rest}}}" if rest.strip() else ""
    return f"<style>{runtime}{frame}{layered}</style>"


def layer_boards(folder: Path) -> int:
    """Each board's own <style> into the lowest layer, under the sheet's; boards changed."""
    changed = 0
    for board in [*folder.glob("*.html"), *folder.glob("componenti/*.html")]:
        text = board.read_text(encoding="utf-8")
        # a board without the sheet (the transit map over Leaflet) has nothing to go under
        if "astrolog.css" not in text and '<dc-import name="componenti/' not in text:
            continue
        layered = BOARD_STYLE.sub(_layered, text)
        if layered != text:
            board.write_text(layered, encoding="utf-8", newline="")
            changed += 1
    return changed


def _merge(sheet: Path, facts: list[Path], out: Path, suspects: Path | None = None) -> str:
    """tools/fattorizza.mjs on the sheet, in place; the losers of its cascade when asked."""
    met, listed, worn, held = facts
    merged = out / "astrolog.css"
    files = [sheet, met, listed, merged, worn, held, *([suspects] if suspects else [])]
    report = run([*ENGINE_CALL, "scrivi", *(str(f) for f in files)], ok_codes=(0,))
    sheet.write_bytes(merged.read_bytes())
    layer_boards(sheet.parent)
    return report


def merge_rules(sheet: Path) -> str:
    """The `regole` batch: what meets on the boards, then tools/fattorizza.mjs; its report."""
    with tempfile.TemporaryDirectory() as out:
        return _merge(sheet, _board_facts(sheet, Path(out)), Path(out))


def prune(sheet: Path) -> str:
    """The `morti` batch: losers no board ever sees win leave the sheet, then rules merge again."""
    lines = []
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder)
        facts = _board_facts(sheet, out)
        suspects, dead = out / "suspects.json", out / "dead.json"
        before = sheet.read_bytes()
        for _ in range(PRUNE_ROUNDS):
            _merge(sheet, facts, out, suspects)
            sheet.write_bytes(before)
            found = aspetto.dead(sheet.parent, json.loads(suspects.read_text(encoding="utf-8")))
            if not found:
                break
            dead.write_text(json.dumps(found), encoding="utf-8")
            pruned = out / "pruned.css"
            said = run([*ENGINE_CALL, "togli", str(sheet), str(dead), str(pruned)])
            # dead only in a phone rule, which stays: nothing left to free
            if said.startswith("morti: 0 "):
                break
            lines.append(said)
            sheet.write_bytes(pruned.read_bytes())
            before = sheet.read_bytes()
        lines.append(_merge(sheet, facts, out))
    return "".join(lines)


def order(sheet: Path) -> str:
    """The `ordina` batch: tools/ordina_foglio.mjs on the sheet, in place, with the elements."""
    with tempfile.TemporaryDirectory() as folder:
        worn, out = Path(folder) / "elements.json", Path(folder) / "astrolog.css"
        worn.write_text(json.dumps(aspetto.elements(sheet.parent)), encoding="utf-8")
        report = run([*ORDER_CALL, str(sheet), str(out), str(worn)], ok_codes=(0,))
        sheet.write_bytes(out.read_bytes())
    return report


def orphans(sheet: Path) -> str:
    """The `orfane` batch: selectors naming a class no board, catalogue or data file wears."""
    used: set[str] = set()
    glued: set[str] = set()
    for board in boards(sheet.parent.parent, nina=True):
        written, pieces = used_classes(board)
        used, glued = used | written, glued | pieces
    text = sheet.read_text(encoding="utf-8")
    unused = sorted(
        c
        for c in purezza_css.defined_classes(text) - used
        if not purezza_css.PHONE.search(c) and not c.startswith(tuple(glued))
    )
    return f"orfane: {len(unused)} classi senza tavola, {_without(sheet, unused)} selettori tolti\n"


def cleared(sheet: Path, prefix: str) -> str:
    """The `azzera` batch: every selector of a component's classes, before new rules."""
    mine = re.compile(rf"^{re.escape(prefix)}($|__|--)")
    found = sorted(
        c for c in purezza_css.defined_classes(sheet.read_text(encoding="utf-8")) if mine.match(c)
    )
    return f"azzera: {len(found)} classi di {prefix}, {_without(sheet, found)} selettori tolti\n"


def _without(sheet: Path, classes: list[str]) -> str:
    with tempfile.TemporaryDirectory() as folder:
        listed, out = Path(folder) / "classes.json", Path(folder) / "astrolog.css"
        listed.write_text(json.dumps(classes), encoding="utf-8")
        said = run(["node", str(ROOT / "tools" / "orfane.mjs"), str(sheet), str(listed), str(out)])
        sheet.write_bytes(out.read_bytes())
    return said.strip()


def main(argv: list[str]) -> int:
    """Run one batch on the sheet; 2 on a wrong call."""
    batches = {"token", "regole", "morti", "scala", "misure", "ordina", "orfane"}
    if len(argv) in (2, 3) and argv[0] == "azzera":
        sys.stdout.write(cleared(Path(argv[2]) if len(argv) > 2 else SHEET, argv[1]))
        return 0
    if not argv or argv[0] not in batches or len(argv) > 2:
        sys.stdout.write(__doc__ or "")
        return 2
    sheet = Path(argv[1]) if len(argv) > 1 else SHEET
    if argv[0] == "ordina":
        sys.stdout.write(order(sheet.resolve()))
        return 0
    if argv[0] == "scala":
        text, before, after = to_scale(sheet.read_text(encoding="utf-8"))
        sheet.write_text(text, encoding="utf-8", newline="")
        sys.stdout.write(f"scala: {before} token --d diventano {after} misure nuove\n")
        return 0
    if argv[0] == "misure":
        sheet.write_text(reduced(sheet.read_text(encoding="utf-8")), encoding="utf-8", newline="")
        boards = rename_in_boards(sheet.parent)
        sys.stdout.write(f"misure: foglio ridotto, {boards} tavole coi nomi tenuti\n")
        return 0
    if argv[0] == "orfane":
        sys.stdout.write(orphans(sheet.resolve()))
        return 0
    if argv[0] == "morti":
        sys.stdout.write(prune(sheet.resolve()))
        return 0
    if argv[0] == "regole":
        sys.stdout.write(merge_rules(sheet.resolve()))
        return 0
    found = written_values(sheet)
    text, moved = rooted(tokenize(sheet.read_text(encoding="utf-8"), found))
    sheet.write_text(text, encoding="utf-8", newline="")
    sys.stdout.write(f"token: {len(found)} valori scritti portati ai token, {moved} in :root\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
