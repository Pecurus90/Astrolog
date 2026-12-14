"""Part two of the catalogue: every other look of the boards, as the browser crops it.

Bare controls with the kept piece they become; each other piece and each component with its looks
today, the most common kept and the rest marked by what differs; pieces no open board shows.
"""

import html
import re
import shutil
from collections import defaultdict
from pathlib import Path

import inventario_pezzi as ip

# a look that differs from the kept one only here takes its colour from the data
DATA_PROPS = frozenset({"background-color", "background-image", "color", "border-top-color"})
BUTTON = {"pieno": "Principale", "contorno": "Secondaria", "tenue": "Terza",
          "testo": "Come un collegamento", "pericolo": "Cancella o toglie"}  # fmt: skip
BARE_INTO = {"scelte": "voce di una Scelta", "campi": "Campo", "tendine": "Tendina"}
PAGES_SHOWN = 4
SIZE_PROPS = frozenset({"height", "padding-top", "padding-left", "font-size", "border-radius"})
CONTROL_MAX_PX = 48  # taller than a row control: an image, a tile, a day, not a button
# components drawn by one piece of part one, and the page frame (its look is the page)
SAME_AS_PIECE = frozenset({"Telaio", "TesseraMisura", "PillolaScelta", "SceltaTema"})
# one margin and one gap, as part one proposes for the Carte
ONE_SIZE = frozenset({"Carta"})


def props(sig: str) -> dict[str, str]:
    body = sig.split("|", 2)[2]
    return dict(p.split(":", 1) for p in body.split(";") if ":" in p)


def differs(look: dict, kept: dict) -> list[str]:
    """Drawn properties that differ; the height of a composite follows its content."""
    a, b = props(look["sig"]), props(kept["sig"])
    return sorted(k for k in a if a[k] != b.get(k) and k != "height")


def verdict(look: dict, kept: dict, one_size: bool = False) -> str:
    """Kept, colour from the data, a size to decide (variant or retouch), or a retouch."""
    if look is kept:
        return '<b class="cat-tieni">il piu\' usato: tieni</b>'
    diff = differs(look, kept)
    if not diff:
        return '<b class="cat-tieni">stesso aspetto, altezza dal contenuto</b>'
    said = ", ".join(diff)
    if set(diff) <= DATA_PROPS:
        return f'<b class="cat-tieni">resta: colore dai dati</b> ({said})'
    if one_size:
        return f'<b class="cat-diventa">ritocco: diventa il piu\' usato</b> ({said})'
    return f'<b class="cat-dubbio">variante o ritocco?</b> ({said})'


def bare_into(look: dict) -> str:
    """The kept piece a bare control becomes; empty when it is no simple control."""
    if look["family"] in BARE_INTO:
        return BARE_INTO[look["family"]]
    height = re.match(r"[\d.]+", props(look["sig"]).get("height", ""))
    tall = height is not None and float(height[0]) > CONTROL_MAX_PX
    if tall or any(c in look["classes"] for c in ("(figure)", "(g)", "(div)")):
        return ""
    return BUTTON[nearest(look)]


def nearest(look: dict) -> str:
    return max(look["match"].items(), key=lambda kv: kv[1])[0] if look["match"] else "testo"


def bare_verdict(look: dict) -> str:
    """A choice or a field is sure; a link or a button only resembles a kept button."""
    if look["family"] in BARE_INTO:
        return f'<b class="cat-diventa">diventa {html.escape(BARE_INTO[look["family"]])}</b>'
    into = bare_into(look)
    if into:
        return f'<b class="cat-dubbio">somiglia a {html.escape(into)}: da decidere</b>'
    return '<b class="cat-dubbio">non e\' un pulsante semplice (immagine, giorno, tessera)</b>'


class Crops:
    """Crops copied next to the page, so the catalogue travels with its pictures."""

    def __init__(self, src: Path | None, dest: Path) -> None:
        self.src, self.dest = src, dest

    def img(self, look: dict) -> str:
        if not self.src or not look.get("shot"):
            return '<span class="cat-nota">nessun ritaglio</span>'
        self.dest.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self.src / look["shot"], self.dest / look["shot"])
        return f'<img src="{self.dest.name}/{look["shot"]}" alt="">'


def _where(look: dict) -> str:
    pages = sorted(look["pages"].items(), key=lambda p: -p[1])
    shown = ", ".join(f"{html.escape(p)} ({n})" for p, n in pages[:PAGES_SHOWN])
    more = f" e altre {len(pages) - PAGES_SHOWN}" if len(pages) > PAGES_SHOWN else ""
    return f'<b>{look["count"]} elementi</b><span class="cat-nota">{shown}{more}</span>'


def _row(crops: Crops, look: dict, label: str, said: str) -> str:
    texts = html.escape(" / ".join(look["texts"]))
    return (f"<tr><td class=\"cat-ritaglio\">{crops.img(look)}</td><th>{html.escape(label)}"
            f"<span class=\"cat-nota\">{texts}</span></th><td>{_where(look)}</td>"
            f"<td>{said}</td></tr>")  # fmt: skip


def _table(title: str, note: str, rows: list[str]) -> str:
    head = "<tr><th>Oggi</th><th>Classi</th><th>Sulle tavole</th><th>Proposta</th></tr>"
    return (
        f'<section><h2>{html.escape(title)}</h2><p class="cat-nota">{note}</p>'
        f"<table>{head}{''.join(rows)}</table></section>"
    )


def bare_section(looks: list[dict], crops: Crops) -> str:
    bare = [g for g in looks if any(c.startswith("(") for c in g["classes"])]
    bare.sort(key=lambda g: -g["count"])
    rows = []
    for g in bare:
        cls = ", ".join(sorted(g["classes"]))
        rows.append(_row(crops, g, cls, bare_verdict(g)))
    total = sum(g["count"] for g in bare)
    note = (
        f"{total} elementi in {len(bare)} aspetti: collegamenti e pulsanti senza la classe "
        "di un pezzo. Il pulsante a cui somigliano viene dal colore e dal bordo; "
        "quale pezzo diventano lo decidi tu."
    )
    return _table("Controlli senza classe", note, rows)


def _grouped(looks: list[dict], crops: Crops, label: str) -> list[str]:
    by_cls: dict[str, list[dict]] = defaultdict(list)
    for g in looks:
        by_cls[max(g["classes"], key=g["classes"].get)].append(g)
    rows = []
    for cls, group in sorted(by_cls.items(), key=lambda kv: -sum(g["count"] for g in kv[1])):
        group.sort(key=lambda g: -g["count"])
        rows += [
            _row(crops, g, label or cls, verdict(g, group[0], label in ONE_SIZE)) for g in group
        ]
    return rows


def kebab(name: str) -> str:
    return re.sub(r"(?<!^)([A-Z])", r"-\1", name).lower()


def shown_elsewhere(looks: list[dict], family: str) -> list[str]:
    """Components that are a piece already shown, and the page frame: one look each elsewhere."""
    if family != "componente":
        return []
    pieces = {g["block"].removeprefix("al-") for g in looks if g["family"] != "componente"}
    pieces = (pieces | ip.COVERED) - {""}
    names = {g["block"] for g in looks if g["family"] == "componente"}
    return [n for n in names if n in SAME_AS_PIECE or kebab(n) in pieces]


def piece_sections(looks: list[dict], crops: Crops, title: str, family: str) -> str:
    mine = [g for g in looks if g["family"] == family]
    blocks = sorted({g["block"] for g in mine} - set(shown_elsewhere(looks, family)))
    out = []
    for b in blocks:
        group = [g for g in mine if g["block"] == b]
        n = sum(g["count"] for g in group)
        note = f"{title}: oggi {len(group)} aspetti su {n} elementi."
        out.append(_table(b, note, _grouped(group, crops, b if family == "componente" else "")))
    return "".join(out)


def hidden_section(looks: list[dict], sheet: str, boards: Path) -> str:
    seen = {g["block"] for g in looks}
    hidden = [b for b in ip.pieces(sheet) if f"al-{b}" not in seen]
    source = "".join(p.read_text(encoding="utf-8") for p in boards.rglob("*.html"))
    items = []
    for b in hidden:
        n = len(re.findall(rf"\bal-{re.escape(b)}(?![a-z0-9_-])", source))
        said = f"{n} volte nel sorgente delle tavole" if n else "mai usato: si toglie dal foglio"
        items.append(f"<li><code>al-{b}</code>: {said}</li>")
    note = (
        "Pezzi del foglio che nessuna tavola aperta mostra (finestre chiuse, stati non "
        "scelti): si guardano nel cambio, uno per uno."
    )
    return (
        f'<section><h2>Non visibili nelle tavole aperte</h2><p class="cat-nota">{note}</p>'
        f"<ul>{''.join(items)}</ul></section>"
    )
