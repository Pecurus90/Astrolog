"""Inventory of looks on the desktop boards, from the browser (piano 44.3.2.8.1).

Every piece of the sheet's pezzi layer, every component, every control without a piece class:
one record per distinct computed look, with a crop, how many elements, on which boards.
A bare control is matched to the nearest kept button by its computed colours and border.
Usage: python tools/inventario_pezzi.py OUT_FOLDER   (writes OUT_FOLDER/inventario.json)
"""

import contextlib
import json
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse
from collections.abc import Iterator
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cattura import Page, _kill_tree, _start, connect, find_chrome

ROOT = Path(__file__).resolve().parent.parent
BOARDS = ROOT / "handoff" / "desktop" / "pagine"
SHEET = BOARDS / "astrolog.css"
LOAD_S = 6.0  # the boards' runtime renders after load
CROP_MAX = (700, 260)
# properties that place a box, not draw it: a block with only these is layout, not a piece
LAYOUT = frozenset(
    [
        "display",
        "flex",
        "flex-direction",
        "flex-wrap",
        "flex-grow",
        "flex-shrink",
        "flex-basis",
        "grid",
        "grid-template-columns",
        "grid-template-rows",
        "grid-column",
        "grid-row",
        "grid-area",
        "gap",
        "row-gap",
        "column-gap",
        "margin",
        "margin-top",
        "margin-bottom",
        "margin-left",
        "margin-right",
        "width",
        "height",
        "min-width",
        "min-height",
        "max-width",
        "max-height",
        "position",
        "inset",
        "top",
        "right",
        "bottom",
        "left",
        "align-items",
        "align-self",
        "align-content",
        "justify-content",
        "justify-self",
        "justify-items",
        "order",
        "overflow",
        "overflow-x",
        "overflow-y",
        "white-space",
        "text-align",
        "box-sizing",
        "z-index",
        "cursor",
        "place-items",
        "place-self",
        "word-break",
        "overflow-wrap",
        "vertical-align",
    ]
)
# blocks drawn in part one of the catalogue, selectors as the first inventory had them
FAMILIES = [
    ["interruttori", "[role=switch], .al-interruttore", "al-interruttore", "box"],
    ["scelte", ".al-scelta__voce, [role=radio], [role=tab]", "al-scelta", "box"],
    ["pulsanti", "button, [role=button], a.al-bottone, .al-bottone", "al-bottone", "box"],
    ["tendine", "select, .al-tendina", "al-tendina", "box"],
    ["campi", "input:not([type=checkbox]):not([type=radio]):not([type=range]), textarea, "
     ".al-campo", "al-campo", "box"],
    ["pillole", ".al-pillola", "al-pillola", "box"],
    ["segni", ".al-segno", "al-segno", "box"],
    ["carte", ".al-riquadro, .al-tessera, .al-pannello", "al-", "card"],
    ["testi", ".al-testo", "al-testo", "type"],
]  # fmt: skip
COVERED = {"bottone", "pillola", "segno", "testo", "scelta", "campo", "tendina", "pannello",
           "riquadro", "tessera", "interruttore", "imp-carta"}  # fmt: skip


def _rules(css: str) -> Iterator[tuple[list[str], list[str]]]:
    start, end = css.index("@layer pezzi {"), css.index("@layer pagine {")
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css[start + 14 : end]):
        props = [d.split(":")[0].strip() for d in body.split(";") if ":" in d]
        yield [s.strip() for s in sel.split(",")], props


def pieces(css: str) -> list[str]:
    """Blocks of the pezzi layer that draw something: one at least of their rules paints."""
    drawn: dict[str, bool] = {}
    for selectors, props in _rules(css):
        for s in selectors:
            m = re.match(r"\.al-([a-z0-9-]+?)(?:__|(?![a-z0-9_-]))", s)
            if not m or m[1].startswith("c-") or "--" in m[1]:
                continue
            paints = any(p not in LAYOUT and not p.startswith("--") for p in props)
            drawn[m[1]] = drawn.get(m[1], False) or paints
    return sorted(b for b, paints in drawn.items() if paints and b not in COVERED)


COLLECT = r"""((families, pieces, owners) => {
  const BOX = ['background-color','background-image','color','border-top-width','border-top-style',
    'border-top-color','border-radius','padding-top','padding-left','font-size','font-weight',
    'height','box-shadow','text-transform','letter-spacing','opacity'];
  const MATCH = ['background-color','color','box-shadow','border-top-width','border-top-color'];
  const look = (el, keys) => { const s = getComputedStyle(el);
    return keys.map(k => k + ':' + s.getPropertyValue(k)).join(';'); };
  const refs = {};
  const host = document.createElement('div');
  host.setAttribute('data-modo', document.querySelector('[data-modo]')?.dataset.modo || 'scuro');
  document.body.append(host);
  for (const v of ['pieno', 'contorno', 'tenue', 'testo', 'pericolo']) {
    const b = document.createElement('button');
    b.className = 'al-bottone al-bottone--' + v; b.textContent = 'x'; host.append(b);
    refs[v] = getComputedStyle(b);
  }
  const near = el => { const s = getComputedStyle(el); let best = '', score = -1;
    for (const [v, r] of Object.entries(refs)) {
      const n = MATCH.filter(k => r.getPropertyValue(k) === s.getPropertyValue(k)).length;
      if (n > score) { best = v; score = n; } }
    return best; };
  const seen = new Set(), out = [];
  window.__els = [];
  const KEYS = {box: BOX, type: ['font-size','font-weight','color','letter-spacing',
    'text-transform','line-height','font-family'], card: ['background-color','background-image',
    'border-top-width','border-top-color','border-radius','padding-top','padding-left','box-shadow']};
  const add = (el, family, block, cls, match, keys = BOX) => {
    const r = el.getBoundingClientRect();
    if (r.width < 4 || r.height < 4) return;
    const s = getComputedStyle(el);
    if (s.visibility === 'hidden' || s.opacity === '0') return;
    window.__els.push(el);
    const text = (el.innerText || el.getAttribute('aria-label') || el.value || '').trim()
      .replace(/\s+/g, ' ').slice(0, 30);
    out.push({i: window.__els.length - 1, family, block, cls, match,
      sig: family + '|' + block + '|' + look(el, keys), text});
  };
  // a control wearing another piece's root class is that piece's, not bare
  const pieceOf = el => [...el.classList].some(c => owners.includes(c.slice(3)));
  for (const [family, sel, prefix, keys] of families) {
    for (const el of document.querySelectorAll(sel)) {
      if (seen.has(el) || host.contains(el)) continue;
      const std = [...el.classList]
        .filter(c => c.startsWith(prefix) && !/__[a-z-]+-\d+$/.test(c)).sort();
      const bare = !std.length && !pieceOf(el);
      if (!std.length && !bare) continue;
      seen.add(el);
      add(el, family, prefix, std.join(' ') || '(' + el.tagName.toLowerCase() + ')',
        bare ? near(el) : '', KEYS[keys]);
    }
  }
  for (const b of pieces) for (const el of document.querySelectorAll('.al-' + b)) {
    if (seen.has(el) || host.contains(el)) continue;
    seen.add(el);
    const mods = [...el.classList].filter(c => c.startsWith('al-' + b + '--')).sort();
    add(el, 'pezzo', 'al-' + b, ['al-' + b, ...mods].join(' '), '');
  }
  const roots = new Set();
  for (const w of document.querySelectorAll('[data-sc-name^="componenti/"]')) {
    const el = [...w.querySelectorAll('*')].find(e => { const r = e.getBoundingClientRect();
      return r.width >= 4 && r.height >= 4; });
    if (!el || roots.has(el) || host.contains(el)) continue;
    roots.add(el);
    const name = w.dataset.scName.slice(11);
    add(el, 'componente', name, name, '');
  }
  host.remove();
  return out;
})"""
SCROLL = """(() => { const e = window.__els[%d]; if (!e) return null;
  e.scrollIntoView({block: 'center', inline: 'center'});
  const r = e.getBoundingClientRect();
  return [r.left + scrollX, r.top + scrollY, r.width, r.height]; })()"""


@contextlib.contextmanager
def _server() -> Iterator[str]:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    cmd = [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"]
    proc = subprocess.Popen(cmd, cwd=BOARDS, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1)
        yield f"http://127.0.0.1:{port}/"
    finally:
        proc.kill()
        proc.wait()


def _crop(page: Page, i: int, shot: Path) -> str:
    box = page.evaluate(SCROLL % i)
    if not box:
        return ""
    time.sleep(0.3)
    x, y, w, h = box
    w, h = min(w, CROP_MAX[0]), min(h, CROP_MAX[1])
    try:
        page.shot(str(shot), [max(0, x - 8), max(0, y - 8), w + 16, h + 16])
    except RuntimeError:
        return ""
    return shot.name


def _board(page: Page, name: str, found: list[dict], groups: dict, out: Path) -> None:
    for b in found:
        g = groups.get(b["sig"])
        if g is None:
            n = len(groups) + 1
            shot = _crop(page, b["i"], out / f"r{n:04d}.png")
            g = groups[b["sig"]] = {"n": n, "family": b["family"], "block": b["block"],
                                    "shot": shot, "sig": b["sig"], "count": 0, "pages": {},
                                    "classes": {}, "match": {}, "texts": []}  # fmt: skip
        g["count"] += 1
        g["pages"][name] = g["pages"].get(name, 0) + 1
        g["classes"][b["cls"]] = g["classes"].get(b["cls"], 0) + 1
        if b["match"]:
            g["match"][b["match"]] = g["match"].get(b["match"], 0) + 1
        if len(g["texts"]) < 4 and b["text"] and b["text"] not in g["texts"]:
            g["texts"].append(b["text"])


def inventory(out: Path) -> list[dict]:
    blocks = pieces(SHEET.read_text(encoding="utf-8"))
    # text is no control: a link wearing only al-testo is a bare control
    owners = json.dumps(blocks + sorted(COVERED - {"testo"}))
    groups: dict[str, dict] = {}
    boards = sorted(p.name for p in BOARDS.glob("*.dc.html"))
    with _server() as base, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        proc, url = _start(find_chrome(), (1440, 900), profile)
        try:
            with connect(url, max_size=2**27) as ws:
                page = Page(ws)
                page.call("Page.enable")
                for board in boards:
                    page.call("Page.navigate", {"url": base + urllib.parse.quote(board)})
                    time.sleep(LOAD_S)
                    js = f"{COLLECT}({json.dumps(FAMILIES)}, {json.dumps(blocks)}, {owners})"
                    found = page.evaluate(js) or []
                    _board(page, board.removesuffix(".dc.html"), found, groups, out)
                    print(board, len(found), "aspetti", len(groups), flush=True)
        finally:
            _kill_tree(proc)
    return sorted(groups.values(), key=lambda g: (g["family"], g["block"], -g["count"]))


def main(argv: list[str]) -> int:
    out = Path(argv[0])
    out.mkdir(parents=True, exist_ok=True)
    looks = inventory(out)
    (out / "inventario.json").write_text(json.dumps(looks, ensure_ascii=False, indent=1), "utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
