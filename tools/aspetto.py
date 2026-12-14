"""Same look, proved: the computed style of every element of every board, before and after.

Uso: python tools/aspetto.py fotografa CARTELLA USCITA.json [--solo NOME] [--intero]
     python tools/aspetto.py confronta PRIMA.json DOPO.json
     python tools/aspetto.py incontri CARTELLA SELETTORI.json USCITA.json
     python tools/aspetto.py classi CARTELLA USCITA.json
     python tools/aspetto.py pagine CARTELLA USCITA.json
     python tools/aspetto.py morti CARTELLA SOSPETTI.json USCITA.json

A sheet rewritten by a tool (piano 44.3.2.8) is equal when every element of every board, in
both modes, computes the same style, pseudo-elements included. Hover and focus states are not
reached: the rewriting tool keeps the cascade order of rules that can meet on one element.
"""

import functools
import json
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cattura

# a board's first render, then its fonts and data files
LOAD_S = 4.0
# Chromes at once: a state board of 40000 elements is heavy
WORKERS = 6
DUMP_JS = r"""(async () => {
  await document.fonts.ready;
  // finite ones to their end, endless ones still at their start
  for (const a of document.getAnimations()) {
    try { a.finish(); } catch (e) { a.pause(); a.currentTime = 0; }
  }
  const out = {};
  const hash = (s) => {
    let h1 = 0xdeadbeef, h2 = 0x41c6ce57;
    for (let i = 0; i < s.length; i++) {
      const c = s.charCodeAt(i);
      h1 = Math.imul(h1 ^ c, 2654435761); h2 = Math.imul(h2 ^ c, 1597334677);
    }
    h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
    h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
    return (h2 >>> 0).toString(36) + (h1 >>> 0).toString(36);
  };
  const UNDRAWN = new Set(['style', 'link', 'script', 'meta', 'title', 'helmet']);
  const walk = (root, path) => {
    let n = 0;
    for (const el of root.children) {
      // never drawn: a sheet moving out of a board must not renumber its siblings
      if (UNDRAWN.has(el.tagName.toLowerCase())) continue;
      const here = `${path}/${el.tagName.toLowerCase()}${n++}`;
      const parts = [];
      const tag = el.tagName.toLowerCase();
      const field = tag === 'input' || tag === 'textarea';
      for (const pseudo of [null, '::before', '::after', '::placeholder', '::marker']) {
        if ((pseudo === '::placeholder' && !field) || (pseudo === '::marker' && tag !== 'li')) {
          parts.push('');
          continue;
        }
        const s = getComputedStyle(el, pseudo);
        // tokens are means, not looks: a sheet may add or rename them
        const names = Array.from(s).filter((k) => !k.startsWith('--')).sort();
        parts.push(names.map((k) => k + ':' + s.getPropertyValue(k)).join(';'));
      }
      if (FULL === null) out[here] = parts.map(hash).join('|');
      else if (here.startsWith(FULL)) out[here] = parts.join('|');
      if (el.shadowRoot) walk(el.shadowRoot, here + '#');
      walk(el, here);
    }
  };
  walk(document, '');
  return out;
})()"""
# the selectors that match one same element, as pairs of their indices
MEET_JS = r"""((queries) => {
  const on = new Map();
  queries.forEach((q, i) => {
    let found = [];
    try { found = document.querySelectorAll(q); } catch (e) { return; }
    for (const el of found) { if (!on.has(el)) on.set(el, []); on.get(el).push(i); }
  });
  const pairs = new Set();
  for (const list of on.values())
    for (let a = 0; a < list.length; a++)
      for (let b = a + 1; b < list.length; b++) pairs.add(list[a] + ',' + list[b]);
  return [...pairs];
})(QUERIES)"""
# for each class, the classes every element wearing it also wears
WORN_JS = r"""(() => {
  const with_ = {};
  for (const el of document.querySelectorAll('[class]')) {
    const mine = [...el.classList];
    for (const c of mine) {
      with_[c] = with_[c] ? with_[c].filter((o) => mine.includes(o)) : mine.filter((o) => o !== c);
    }
  }
  return with_;
})()"""
# each suspect (selector, property) taken out of the sheet, on top of those already out: 1 when
# a box or a longhand it sets on its elements changes, 0 when nothing does, -1 when nothing matches
DEAD_JS = r"""((suspects) => {
  // a board may load the sheet twice (its link and tema.js): every copy is changed
  const ours = (s) => /\/astrolog\.css(\?|$)/.test(s.href || '');
  const sheets = [...document.styleSheets].filter(ours);
  if (!sheets.length) return suspects.map(() => -1);
  // a transition would show the old value right after the change: none while trying
  const still = document.createElement('style');
  still.textContent = '*, *::before, *::after '
    + '{ transition: none !important; animation: none !important; }';
  document.head.appendChild(still);
  const rules = [];
  const visit = (list) => {
    for (const r of list) {
      if (r instanceof CSSStyleRule) rules.push(r);
      else if (r.cssRules) visit(r.cssRules);
    }
  };
  for (const sheet of sheets) visit(sheet.cssRules);
  const split = (text) => {
    const out = [];
    let depth = 0, from = 0;
    for (let i = 0; i < text.length; i++) {
      if (text[i] === '(') depth++;
      else if (text[i] === ')') depth--;
      else if (text[i] === ',' && depth === 0) {
        out.push(text.slice(from, i).trim());
        from = i + 1;
      }
    }
    out.push(text.slice(from).trim());
    return out;
  };
  const names = [...getComputedStyle(document.documentElement)];
  // a size moves the others too: every element's box joins its own styles
  const everyone = [...document.querySelectorAll('*')];
  const boxes = () => everyone.map((e) => {
    const r = e.getBoundingClientRect();
    return `${r.x},${r.y},${r.width},${r.height}`;
  });
  const parts = ['', '::before', '::after'];
  const look = (els, props) => [...boxes(), ...els.map((e) => parts.map((p) => {
    const s = getComputedStyle(e, p || null);
    return props.map((k) => s.getPropertyValue(k)).join(';');
  }).join('|'))];
  // the selector as Chrome writes it, so every rule holding it is found
  const written = (s) => {
    const at = sheets[0].insertRule(`${s}{}`, sheets[0].cssRules.length);
    const text = sheets[0].cssRules[at].selectorText;
    sheets[0].deleteRule(at);
    return text;
  };
  // two declarations can stand in for each other (a width and a height): a removal that changes
  // nothing stays out while the next is tried, and all come back at the end
  const kept = [];
  const verdicts = suspects.map((c) => {
    let els;
    try {
      els = [...document.querySelectorAll(c.s)];
      c = { ...c, s: written(c.s) };
    } catch (e) { return -1; }
    if (!els.length) return -1;
    const sets = (k) => k === c.p || k.startsWith(c.p + '-') || c.longhands.includes(k);
    const props = names.filter(sets);
    const all = [...new Set(els.flatMap((e) => [e, ...e.querySelectorAll('*')]))];
    const before = look(all, props);
    const undo = [];
    for (const r of rules) {
      const list = split(r.selectorText);
      if (!list.includes(c.s)) continue;
      // Chrome does not restyle after a selectorText change: the others get a copy instead
      const css = r.style.cssText;
      r.style.removeProperty(c.p);
      if (r.style.cssText === css) continue;
      const parent = r.parentRule || r.parentStyleSheet;
      const at = [...parent.cssRules].indexOf(r);
      const rest = list.filter((x) => x !== c.s);
      let copy = null;
      if (rest.length) {
        parent.insertRule(`${rest.join(', ')}{${css}}`, at + 1);
        copy = parent.cssRules[at + 1];
        rules.push(copy);
      }
      undo.push(() => {
        if (copy) {
          parent.deleteRule([...parent.cssRules].indexOf(copy));
          rules.splice(rules.indexOf(copy), 1);
        }
        r.style.cssText = css;
      });
    }
    if (!undo.length) return -1;
    const after = look(all, props);
    undo.reverse();
    if (before.every((v, i) => v === after[i])) { kept.push(...undo); return 0; }
    for (const u of undo) u();
    return 1;
  });
  for (const u of kept.reverse()) u();
  return verdicts;
})(SUSPECTS)"""
# the classes of each element on the board, once per set
PAGE_JS = r"""[...new Set([...document.querySelectorAll('[class]')]
  .map((e) => [...e.classList].sort().join(' ')))]"""
# a class= of the source: the classes it writes and those its template may add
CLASS_ATTR = re.compile(r"""class="([^"]*)"|className: '([^']*)'""")
SOURCE_CLASS = re.compile(r"al-[a-z0-9_-]*[a-z0-9]")
LIGHT_JS = (
    "document.querySelectorAll('[data-modo]').forEach(e => e.setAttribute('data-modo', 'chiaro'));"
    "document.documentElement.setAttribute('data-modo', 'chiaro'); 1"
)
# a heavy board under several Chromes mounts late: read only once its DOM holds still
SETTLE_JS = r"""(async () => {
  if (document.readyState !== 'complete') await new Promise((r) => addEventListener('load', r));
  let count = -1, still = 0;
  for (let i = 0; i < 120 && still < 3; i++) {
    await new Promise((r) => setTimeout(r, 500));
    const now = document.getElementsByTagName('*').length;
    still = now === count ? still + 1 : 0;
    count = now;
  }
  await document.fonts.ready;
  return still >= 3;
})()"""


def _serve(folder: Path) -> ThreadingHTTPServer:
    handler = functools.partial(_Quiet, directory=str(folder))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class _Quiet(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


def boards(folder: Path, only: str | None = None) -> list[str]:
    """The boards of a delivery's `pagine/`, components out: they render inside the boards."""
    names = sorted(p.name for p in folder.glob("*.html"))
    return [n for n in names if only is None or only in n]


def _both_modes(folder: Path, names: list[str], script: str) -> dict[str, tuple]:
    """A script's value on each board, dark then light, several Chromes at once."""
    server = _serve(folder)
    port = server.server_address[1]

    def one(name: str) -> tuple:
        plan = {
            "url": f"http://127.0.0.1:{port}/{name}",
            "carica": LOAD_S,
            "passi": [
                {"js": SETTLE_JS, "attesa": 0},
                {"js": script, "attesa": 0},
                {"js": LIGHT_JS},
                {"js": SETTLE_JS, "attesa": 0},
                {"js": script},
            ],
        }
        settled, dark, _, settled_again, light = cattura.run(plan)["values"]
        if not (settled and settled_again):
            raise RuntimeError(f"{name}: la tavola non si ferma in 60 s")
        sys.stdout.write(f"{name}\n")
        return dark, light

    try:
        with ThreadPoolExecutor(WORKERS) as pool:
            return dict(zip(names, pool.map(one, names), strict=True))
    finally:
        server.shutdown()


def shoot(
    folder: Path, only: str | None = None, full: str | None = None
) -> dict[str, dict[str, dict[str, str]]]:
    """Board, mode, element path: its computed style hashed, or whole under the path `full`."""
    dump = DUMP_JS.replace("FULL", json.dumps(full))
    values = _both_modes(folder, boards(folder, only), dump)
    return {name: {"scuro": dark, "chiaro": light} for name, (dark, light) in values.items()}


def meetings(folder: Path, queries: list[str]) -> list[tuple[int, int]]:
    """Pairs of queries that match one same element on some board, in either mode."""
    script = MEET_JS.replace("QUERIES", json.dumps(queries))
    found: set[tuple[int, int]] = set()
    for dark, light in _both_modes(folder, boards(folder), script).values():
        for pair in dark + light:
            first, second = pair.split(",")
            found.add((int(first), int(second)))
    return sorted(found)


def dead(folder: Path, suspects: list[dict]) -> list[dict]:
    """The suspects that reach some element and change none on any board, in either mode."""
    script = DEAD_JS.replace("SUSPECTS", json.dumps(suspects))
    seen = [0] * len(suspects)
    alive = [False] * len(suspects)
    for dark, light in _both_modes(folder, boards(folder), script).values():
        for verdicts in (dark, light):
            for at, verdict in enumerate(verdicts):
                seen[at] += verdict == 0
                alive[at] |= verdict == 1
    return [s for at, s in enumerate(suspects) if seen[at] and not alive[at]]


def _written(path: Path) -> list[set[str]]:
    """Each class= of a source file, template branches included: every class it may wear."""
    text = path.read_text(encoding="utf-8", errors="replace")
    return [set(SOURCE_CLASS.findall("".join(found))) for found in CLASS_ATTR.findall(text)]


def pages(folder: Path) -> dict[str, list[list[str]]]:
    """What one page can put side by side, and the elements its source has that no board shows.

    `pagine`: each board's classes, shown or written in its file or in any component (a menu,
    a tab or a dialog closed on opening is in the source only). `nascosti`: the class sets of
    the source no element on the boards wears, so a tool reading the boards cannot judge them.
    """
    shown = _both_modes(folder, boards(folder), PAGE_JS)
    parts = [s for p in sorted((folder / "componenti").glob("*.html")) for s in _written(p)]
    shared = set().union(*parts) if parts else set()
    worn: list[set[str]] = []
    found = []
    for name, (dark, light) in shown.items():
        elements = [set(e.split()) for e in {*dark, *light}]
        worn += elements
        written = set().union(*_written(folder / name), shared)
        found.append(sorted(set().union(*elements, written)))
    every = [s for p in sorted(folder.glob("*.html")) for s in _written(p)] + parts
    hidden = {frozenset(s) for s in every if s and not any(s <= e for e in worn)}
    return {"pagine": found, "nascosti": sorted(sorted(s) for s in hidden)}


def elements(folder: Path) -> list[list[str]]:
    """The class sets elements wear: on the boards in both modes, and each class of the sources."""
    found = {
        frozenset(element.split())
        for dark, light in _both_modes(folder, boards(folder), PAGE_JS).values()
        for element in (*dark, *light)
    }
    sources = [*folder.glob("*.html"), *(folder / "componenti").glob("*.html")]
    found |= {frozenset(names) for source in sources for names in _written(source) if names}
    return sorted(sorted(names) for names in found)


def worn_together(folder: Path) -> dict[str, list[str]]:
    """For each class, the classes worn with it on every element of every board, both modes."""
    found: dict[str, set[str]] = {}
    for dark, light in _both_modes(folder, boards(folder), WORN_JS).values():
        for seen in (dark, light):
            for name, others in seen.items():
                found[name] = found[name] & set(others) if name in found else set(others)
    return {name: sorted(others) for name, others in sorted(found.items())}


def compare(before: dict, after: dict) -> list[str]:
    """Every board, mode or element whose style differs, with the first differing property."""
    lines = []
    for board in sorted(set(before) | set(after)):
        for mode in ("scuro", "chiaro"):
            old = before.get(board, {}).get(mode, {})
            new = after.get(board, {}).get(mode, {})
            if len(old) != len(new):
                lines.append(f"{board} {mode}: {len(old)} elementi -> {len(new)}")
            for path in sorted(set(old) & set(new)):
                if old[path] != new[path]:
                    lines.append(
                        f"{board} {mode} {path}: {_first_difference(old[path], new[path])}"
                    )
    return lines


def _first_difference(old: str, new: str) -> str:
    for at, (a, b) in enumerate(zip(old.split("|"), new.split("|"), strict=True)):
        first = dict(p.split(":", 1) for p in a.split(";") if ":" in p)
        second = dict(p.split(":", 1) for p in b.split(";") if ":" in p)
        changed = sorted(k for k in first.keys() | second.keys() if first.get(k) != second.get(k))
        if changed:
            where = ["", "::before", "::after", "::placeholder", "::marker"][at]
            key = changed[0]
            return f"{where}{key} {first.get(key)!r} -> {second.get(key)!r} (+{len(changed) - 1})"
    return "?"


def main(argv: list[str]) -> int:
    """Shoot a folder into a file, or compare two shots; 1 when they differ."""
    if len(argv) >= 3 and argv[0] == "fotografa":
        only = argv[argv.index("--solo") + 1] if "--solo" in argv else None
        # --intero [PERCORSO]: whole styles, of the elements under the path when given
        full = None
        if "--intero" in argv:
            after = argv[argv.index("--intero") + 1 :]
            full = after[0] if after and after[0].startswith("/") else ""
        shot = shoot(Path(argv[1]), only, full)
        Path(argv[2]).write_text(json.dumps(shot), encoding="utf-8")
        return 0
    if len(argv) == 4 and argv[0] == "incontri":
        listed = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
        pairs = meetings(Path(argv[1]), [item["q"] for item in listed])
        Path(argv[3]).write_text(json.dumps(pairs), encoding="utf-8")
        return 0
    if len(argv) == 3 and argv[0] == "classi":
        Path(argv[2]).write_text(json.dumps(worn_together(Path(argv[1]))), encoding="utf-8")
        return 0
    if len(argv) == 4 and argv[0] == "morti":
        suspects = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
        Path(argv[3]).write_text(json.dumps(dead(Path(argv[1]), suspects)), encoding="utf-8")
        return 0
    if len(argv) == 3 and argv[0] == "pagine":
        Path(argv[2]).write_text(json.dumps(pages(Path(argv[1]))), encoding="utf-8")
        return 0
    if len(argv) == 3 and argv[0] == "confronta":
        before, after = (json.loads(Path(p).read_text(encoding="utf-8")) for p in argv[1:])
        lines = compare(before, after)
        for line in lines[:200]:
            sys.stdout.write(line + "\n")
        sys.stdout.write(f"aspetto: {len(lines)} differenze\n")
        return 1 if lines else 0
    sys.stdout.write(__doc__ or "")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
