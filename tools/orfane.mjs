// A selector naming a class no board wears leaves the sheet; a rule left empty goes too (piano 44.3.2.8.1).
// Usage: node tools/orfane.mjs SHEET UNUSED.json OUT.css
import { readFileSync, writeFileSync } from "node:fs";
import { parser, postcss } from "./frontend_moduli.mjs";

// a class inside :not() is not needed by the element: the selector still matches without it
function needs(selector, unused) {
  let hit = false;
  parser((root) => {
    root.walkClasses((node) => {
      for (let at = node.parent; at; at = at.parent)
        if (at.type === "pseudo" && at.value === ":not") return;
      if (unused.has(node.value)) hit = true;
    });
  }).processSync(selector);
  return hit;
}

function emptyUp(node) {
  for (let at = node; at && at.type === "atrule" && !at.nodes?.length; ) {
    const up = at.parent;
    at.remove();
    at = up;
  }
}

const [sheet, unusedPath, out] = process.argv.slice(2);
const unused = new Set(JSON.parse(readFileSync(unusedPath, "utf8")));
const root = postcss.parse(readFileSync(sheet, "utf8"));
let removed = 0;
root.walkRules((rule) => {
  if (rule.parent.type === "atrule" && rule.parent.name.endsWith("keyframes")) return;
  const kept = rule.selectors.filter((s) => !needs(s, unused));
  removed += rule.selectors.length - kept.length;
  if (kept.length === rule.selectors.length) return;
  if (kept.length) {
    rule.selectors = kept;
    return;
  }
  const up = rule.parent;
  rule.remove();
  emptyUp(up);
});
writeFileSync(out, root.toString());
process.stdout.write(`${removed}\n`);
