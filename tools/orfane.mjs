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
// two rules left with one selector list join, when no rule between sets what the later one sets
const props = (rule) => new Set(rule.nodes.filter((n) => n.type === "decl").map((d) => d.prop));
function join(parent) {
  const seen = new Map();
  for (const node of [...(parent.nodes ?? [])]) {
    if (node.type === "atrule") join(node);
    if (node.type !== "rule") continue;
    const key = node.selectors.map((s) => s.trim()).join(",");
    const first = seen.get(key);
    seen.set(key, node);
    if (!first) continue;
    const mine = props(node);
    let between = first.next();
    let clear = true;
    for (; between && between !== node; between = between.next()) {
      if (between.type === "comment") continue;
      const theirs = between.type === "rule" ? props(between) : null;
      if (!theirs || [...mine].some((p) => theirs.has(p))) clear = false;
    }
    if (!clear) continue;
    for (const d of node.nodes.filter((n) => n.type === "decl")) first.append(d.clone());
    node.remove();
    seen.set(key, first);
  }
}
join(root);
writeFileSync(out, root.toString());
process.stdout.write(`${removed}\n`);
