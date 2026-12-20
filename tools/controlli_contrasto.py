"""The contrast of the delivery's colours, **measured** on the sheet's real values.

Why here and not in the frontend suite: axe, inside jsdom, has no layout and loads no CSS, so a
contrast there is measured by nobody.

Non-obvious constraints:

* **The thresholds are not ours**: WCAG 2.2, 1.4.3 asks 4.5:1 of text, 1.4.11 asks 3:1 of what
  carries meaning by its shape.
* **The sheet declares its own pairs** beside each token (`--tenue: #a6a6b0; /* 7.3:1 su carta */`):
  every one is measured in its theme, mode and accent, and must reach its threshold and say the
  truth (a token changed without its comment is a red too). `N:1 col testo` says the token is
  the ground under --testo: composed on --carta, like a lit row.
* **A colour with transparency has no contrast of its own**: it is composed on its ground.
* **A ratio written in a form not read is a red**, not a pair skipped in silence.
* The sheet comes from Design; a red here is a defect of the board, fixed in the sheet with its
  fingerprint and said in handoff/differenze-dalle-tavole.md (Marco 20/12: --accento-50).
"""

import os
import re

STILI = ("frontend", "src", "stili")
FOGLIO = "consegna/astrolog.css"

TEXT, SHAPE = 4.5, 3.0  # [C WCAG 2.2, 1.4.3 and 1.4.11]
# what a declared pair carries by its shape, not by words: 1.4.11
SHAPES = ("barra",)
# the sheet rounds its declared ratio to a tenth, not always the same way
ROUNDING = 0.1
MODES = ("scuro", "chiaro")
BLOCK = re.compile(
    r'^\[data-modo="(scuro|chiaro)"\](?:\[data-accento="([a-z]+)"\])?[^{]*\{(.*)\}\s*$'
)
DECLARED = re.compile(r"(--[a-z0-9-]+):\s*([^;]+);\s*/\*([^*]*:1 (?:su|col) [^*]*)\*/")
# `su g`: the token on --g; `col t`: the token is the ground of --t, composed on --carta
PAIR = re.compile(r"(\d+(?:\.\d+)?):1 (su|col) ([a-z0-9-]+)")
_ONE = r"\d+(?:\.\d+)?:1 (?:su|col) [a-z0-9-]+"
# `[label: ]N:1 su token[, N:1 col token]`: any other form is said, not skipped
FORM = re.compile(rf"\s*(?:[^*]*?[:;,]\s*)?{_ONE}(?:,\s*{_ONE})*\s*")
WRITTEN = re.compile(r"\d:1\b")
CARD = "--carta"


def read_sheet(root: str) -> str | list[str]:
    """The delivery's sheet, or the **list of faults** to return when it is missing."""
    path = os.path.join(root, *STILI, *FOGLIO.split("/"))
    if not os.path.isfile(path):
        return [f"{'/'.join((*STILI, FOGLIO))}: non c'e', e allora non si e' misurato niente"]
    with open(path, encoding="utf-8") as h:
        return h.read()


def _values(body: str) -> dict[str, str]:
    body = re.sub(r"/\*.*?\*/", "", body, flags=re.S)
    return {n: v.strip() for n, v in re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", body)}


def themes(text: str) -> dict[tuple[str, str], tuple[dict[str, str], str]]:
    """Every (mode, accent): its resolved tokens and the body of its own block.

    Says if a mode's base block is not found: a sheet that changed its selector would otherwise
    stop being measured in silence."""
    bases: dict[str, str] = {}
    accents: dict[tuple[str, str], str] = {}
    for line in text.splitlines():
        found = BLOCK.match(line)
        if not found:
            continue
        mode, accent, body = found.groups()
        if accent:
            accents[(mode, accent)] = body
        else:
            bases.setdefault(mode, body)
    missing = [m for m in MODES if m not in bases]
    if missing:
        raise ValueError(
            f"il blocco del modo {missing[0]} non si trova: il foglio ha cambiato selettore"
        )
    out = {(m, "ambra"): (_values(bases[m]), bases[m]) for m in MODES}
    for (mode, accent), body in accents.items():
        out[(mode, accent)] = ({**_values(bases[mode]), **_values(body)}, body)
    return out


def _resolve(name: str, values: dict[str, str], seen: tuple[str, ...] = ()) -> str:
    def swap(ref: re.Match[str]) -> str:
        if ref.group(1) in seen:
            raise ValueError(f"{name}: rimando circolare su {ref.group(1)}")
        return _resolve(ref.group(1), values, (*seen, name))

    return re.sub(r"var\((--[a-z0-9-]+)\)", swap, values[name])


def colour(written: str, on: str = "#000000") -> tuple[int, int, int]:
    """(r, g, b) of a sheet colour, composed on `on` when it has transparency."""
    written = written.strip()
    if written.startswith("#"):
        raw = written.lstrip("#")
        if len(raw) == 3:
            raw = "".join(c * 2 for c in raw)
        r, g, b = (int(raw[i : i + 2], 16) for i in (0, 2, 4))
        return r, g, b
    parts = re.fullmatch(r"rgba?\(([^)]+)\)", written)
    if not parts:
        raise ValueError(f"colore che non so leggere: {written!r}")
    channels, _, alpha_written = parts.group(1).partition("/")
    numbers = [n for n in re.split(r"[\s,]+", channels.strip()) if n]
    if alpha_written:
        numbers.append(alpha_written.strip())
    if len(numbers) not in (3, 4):
        raise ValueError(f"colore che non so leggere: {written!r}")
    alpha = float(numbers[3]) if len(numbers) > 3 else 1.0
    ground = colour(on)
    r, g, b = (
        round(int(c) * alpha + f * (1 - alpha)) for c, f in zip(numbers[:3], ground, strict=True)
    )
    return r, g, b


def _light(rgb: tuple[int, int, int]) -> float:
    def channel(c: int) -> float:
        s = c / 255
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(over: str, under: str) -> float:
    """WCAG 2.2 ratio, 1 to 21; `over` may be transparent and is composed on `under`."""
    high, low = sorted((_light(colour(over, on=under)), _light(colour(under))), reverse=True)
    return (high + 0.05) / (low + 0.05)


def below(root: str) -> list[str]:
    """Declared pairs under their threshold or not saying their true ratio, in every theme."""
    text = read_sheet(root)
    if isinstance(text, list):
        return text
    try:
        every = themes(text)
    except ValueError as why:
        return [str(why)]
    faults = []
    for (mode, accent), (values, body) in sorted(every.items()):
        declared = DECLARED.findall(body)
        unread = len(WRITTEN.findall(body)) - sum(len(PAIR.findall(c)) for _, _, c in declared)
        if unread or not all(FORM.fullmatch(c) for _, _, c in declared):
            faults.append(f"{mode}/{accent}: un rapporto scritto non si legge come `N:1 su token`")
        for name, _, comment in declared:
            for pair in PAIR.findall(comment):
                faults += _fault(f"{mode}/{accent}: {name}", comment, pair, values)
    return faults


def _fault(
    where: str, comment: str, pair: tuple[str, str, str], values: dict[str, str]
) -> list[str]:
    """The fault of one declared pair (`said`, `su`|`col`, `other`) of a token, or none."""
    said, verb, other = pair
    name = where.rsplit(": ", 1)[1]
    token, partner = _resolve(name, values), _resolve(f"--{other}", values)
    if verb == "su":
        measured = contrast(token, partner)
    else:
        ground = "#{:02x}{:02x}{:02x}".format(*colour(token, on=_resolve(CARD, values)))
        measured = contrast(partner, ground)
    need = SHAPE if any(s in comment for s in SHAPES) else TEXT
    where = f"{where} {verb} --{other} = {measured:.2f}:1"
    if measured < need:
        return [f"{where}, serve {need}:1"]
    if abs(measured - float(said)) > ROUNDING:
        return [f"{where}, il foglio dice {said}:1"]
    return []
