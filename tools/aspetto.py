"""Same look, proved: the computed style of every element of every board, before and after.

Uso: python tools/aspetto.py fotografa CARTELLA USCITA.json [--solo NOME] [--intero]
     python tools/aspetto.py confronta PRIMA.json DOPO.json
     python tools/aspetto.py incontri CARTELLA SELETTORI.json USCITA.json
     python tools/aspetto.py classi CARTELLA USCITA.json

A sheet rewritten by a tool (piano 44.3.2.8) is equal when every element of every board, in
both modes, computes the same style, pseudo-elements included. Hover and focus states are not
reached: the rewriting tool keeps the cascade order of rules that can meet on one element.
"""

import functools
import json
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
  const walk = (root, path) => {
    let n = 0;
    for (const el of root.children) {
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
