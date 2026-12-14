// A page class on a standard piece keeps only its place: the piece's look comes from the piece
// (piano 44.3.2.8.1, Marco 14/12: one variant per thing).
// Usage: node tools/spoglia.mjs SHEET WORN.json OUT.css
import { createRequire } from "node:module";
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const require = createRequire(
  new URL("../frontend/package.json", import.meta.url),
);
const load = async (name) => import(pathToFileURL(require.resolve(name)).href);
const postcss = (await load("postcss")).default;
const parser = (await load("postcss-selector-parser")).default;

// the standard pieces of the sheet, one per kind of thing
// what a piece looks like; place (width, margin, grid, position, flex) stays with the page
const CONTROL =
  /^(color|background(-[\w-]+)?|border(-[\w-]+)?|box-shadow|outline(-[\w-]+)?|padding(-[\w-]+)?|height|min-height|font-(size|weight)|letter-spacing|line-height|text-transform|text-decoration(-[\w-]+)?)$/;
// a text's colour often says a state (the current page): it stays with the page
const TYPE = /^(font-(size|weight)|letter-spacing|line-height|text-transform)$/;
const CARD =
  /^(background(-[\w-]+)?|border(-[\w-]+)?|box-shadow|padding(-[\w-]+)?)$/;
export const PIECES = {
  "al-bottone": CONTROL,
  "al-scelta__voce": CONTROL,
  "al-pillola": CONTROL,
  "al-campo": CONTROL,
  "al-tendina": CONTROL,
  "al-segno": CONTROL,
  "al-interruttore": CONTROL,
  "al-testo": TYPE,
  "al-tessera": CARD,
  "al-riquadro": CARD,
  "al-pannello": CARD,
};
const PAGE = /^al-([a-z]+__|c-[a-z-]+__)/;
const PHONE = /data-formato="?telefono|--tel\b/;

function subject(selector) {
  // the last compound: the classes of the element the rule styles, and its pseudo-element
  let classes = [];
  let pseudoElement = false;
  parser((root) => {
    // top level only: a class inside :not() or :where() is not worn by the element
    for (const node of root.first.nodes) {
      if (node.type === "combinator") {
        classes = [];
        pseudoElement = false;
      } else if (node.type === "class") classes.push(node.value);
      else if (
        node.type === "pseudo" &&
        /^::?(before|after|placeholder|marker)|^::/.test(node.value)
      )
        pseudoElement = true;
    }
  }).processSync(selector);
  return { classes, pseudoElement };
}

export function piecesOf(selector, worn) {
  // the standard pieces the styled element is, when it also wears a page class
  if (PHONE.test(selector)) return [];
  const { classes, pseudoElement } = subject(selector);
  if (pseudoElement) return [];
  const page = classes.filter((c) => PAGE.test(c) && !(c in PIECES));
  if (!page.length) return [];
  const wears = new Set(classes);
  for (const c of page) for (const w of worn[c] ?? []) wears.add(w);
  return Object.keys(PIECES).filter((p) => wears.has(p));
}

const isLook = (pieces) => (n) =>
  n.type === "decl" && pieces.some((p) => PIECES[p].test(n.prop));

export function strip(css, worn) {
  const root = postcss.parse(css);
  let dropped = 0;
  root.walkRules((rule) => {
    if (rule.parent.type === "atrule" && rule.parent.name === "keyframes")
      return;
    const groups = new Map();
    const rest = [];
    for (const s of rule.selectors) {
      const pieces = piecesOf(s, worn);
      const key = pieces.join(" ");
      if (!pieces.length || !rule.nodes.some(isLook(pieces))) rest.push(s);
      else groups.set(key, [...(groups.get(key) ?? []), s]);
    }
    if (!groups.size) return;
    for (const [key, selectors] of [...groups].reverse()) {
      const bare = rule.clone({ selectors });
      const looks = bare.nodes.filter(isLook(key.split(" ")));
      dropped += looks.length * selectors.length;
      looks.forEach((n) => n.remove());
      if (bare.nodes.some((n) => n.type === "decl")) rule.after(bare);
    }
    if (rest.length) rule.selectors = rest;
    else rule.remove();
  });
  return { css: root.toString(), dropped };
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(process.argv[1]).href
) {
  const [sheet, wornPath, out] = process.argv.slice(2);
  if (!out) {
    process.stdout.write("node tools/spoglia.mjs SHEET WORN.json OUT.css\n");
    process.exit(2);
  }
  const worn = JSON.parse(readFileSync(wornPath, "utf8"));
  const { css, dropped } = strip(readFileSync(sheet, "utf8"), worn);
  writeFileSync(out, css);
  process.stdout.write(
    `spoglia: ${dropped} dichiarazioni d'aspetto tolte dalle classi di pagina\n`,
  );
}
