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
export const PIECES = [
  "al-bottone",
  "al-scelta__voce",
  "al-pillola",
  "al-campo",
  "al-tendina",
  "al-segno",
  "al-interruttore",
];
// what a piece looks like; place (width, margin, grid, position, flex) stays with the page
export const LOOK =
  /^(color|background(-[\w-]+)?|border(-[\w-]+)?|box-shadow|outline(-[\w-]+)?|padding(-[\w-]+)?|height|min-height|font-(size|weight)|letter-spacing|line-height|text-transform|text-decoration(-[\w-]+)?)$/;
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

export function onPiece(selector, worn) {
  // true when the styled element wears a page class and is a standard piece
  if (PHONE.test(selector)) return false;
  const { classes, pseudoElement } = subject(selector);
  if (pseudoElement) return false;
  const page = classes.filter((c) => PAGE.test(c) && !PIECES.includes(c));
  if (!page.length) return false;
  const wears = new Set(classes);
  for (const c of page) for (const w of worn[c] ?? []) wears.add(w);
  return PIECES.some((p) => wears.has(p));
}

export function strip(css, worn) {
  const root = postcss.parse(css);
  let dropped = 0;
  root.walkRules((rule) => {
    if (rule.parent.type === "atrule" && rule.parent.name === "keyframes")
      return;
    const hit = rule.selectors.filter((s) => onPiece(s, worn));
    if (!hit.length) return;
    const looks = rule.nodes.filter(
      (n) => n.type === "decl" && LOOK.test(n.prop),
    );
    if (!looks.length) return;
    const rest = rule.selectors.filter((s) => !hit.includes(s));
    if (rest.length) {
      const bare = rule.clone({ selectors: hit });
      bare.nodes
        .filter((n) => n.type === "decl" && LOOK.test(n.prop))
        .forEach((n) => n.remove());
      rule.selectors = rest;
      if (bare.nodes.some((n) => n.type === "decl")) rule.after(bare);
    } else {
      looks.forEach((n) => n.remove());
      if (!rule.nodes.some((n) => n.type === "decl")) rule.remove();
    }
    dropped += looks.length * hit.length;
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
