// Each block's rules reordered so a lighter selector comes first (stylelint no-descending-specificity).
// Usage: node tools/ordina_foglio.mjs SHEET OUT.css [ELEMENTS.json]. Cascade kept: only equal weights setting one family keep order.
import { readFileSync, writeFileSync } from "node:fs";
import { family } from "./famiglie.mjs";
import { load, parser, postcss } from "./frontend_moduli.mjs";

const { selectorSpecificity, compare } = await load(
  "@csstools/selector-specificity",
);
const STYLELINT = new URL(
  "../frontend/node_modules/stylelint/lib/",
  import.meta.url,
);
const normalizeSelector = (
  await import(new URL("utils/normalizeSelector.mjs", STYLELINT).href)
).default;
const { pseudoElements } = await import(
  new URL("reference/selectors.mjs", STYLELINT).href
);
const GROUPING = new Set(["media", "supports", "container"]);

// stylelint's reference: the last compound, pseudo-classes out (its rule, lines 160-181)
const reference = (selector) => {
  const node = normalizeSelector(selector, {}).node;
  const parts = node.split((n) => parser.isCombinator(n));
  const kept = (parts.at(-1) ?? []).filter(
    (n) =>
      !parser.isPseudo(n) ||
      n.value.startsWith("::") ||
      pseudoElements.has(n.value.replaceAll(":", "")),
  );
  return kept.length ? kept.join("") : null;
};

const weight = (selector) => {
  const s = selectorSpecificity(selector);
  return { s, key: `${s.a},${s.b},${s.c}` };
};

// stylelint.severo.json selector-max-specificity
const MAX = { a: 0, b: 3, c: 0 };

// over the limit: simple parts, left to right, into :where() until it fits; pseudo-elements stay
function lightened(selector) {
  const sel = selector.clone();
  const parts = [];
  sel.walk((n) => {
    if (
      n.parent === sel &&
      !parser.isCombinator(n) &&
      !parser.isPseudoElement(n)
    ) {
      parts.push(n);
    }
  });
  for (const part of parts) {
    if (compare(selectorSpecificity(sel), MAX) <= 0) break;
    const wrap = parser.pseudo({ value: ":where" });
    const inner = parser.selector({});
    wrap.spaces.before = part.spaces.before;
    part.spaces.before = "";
    part.replaceWith(wrap);
    inner.append(part);
    wrap.append(inner);
  }
  return sel;
}

// the classes the matched element itself wears: the last compound's, :where() ones too
function classesOf(compound) {
  const names = new Set();
  for (const n of compound ?? []) {
    if (parser.isClassName(n)) names.add(n.value);
    if (
      parser.isPseudoClass(n) &&
      n.value === ":where" &&
      n.nodes.length === 1
    ) {
      n.nodes[0].each((m) => parser.isClassName(m) && names.add(m.value));
    }
  }
  return names;
}

// the element's own classes, and its nearest ancestor's in the selector
function subjectOf(sel) {
  const parts = sel.split((n) => parser.isCombinator(n));
  return { own: classesOf(parts.at(-1)), up: classesOf(parts.at(-2)) };
}

// the class sets elements wear on the boards and in their sources; none given: all meet
let WORN = null;

function wornTogether(x, y) {
  const all = [...new Set([...x, ...y])];
  if (!all.length) return true;
  const lists = all.map((c) => WORN.get(c) ?? []);
  const rarest = lists.reduce((m, l) => (l.length < m.length ? l : m));
  return rarest.some((set) => all.every((c) => set.has(c)));
}

// ancestors too: a block is never nested in itself, so two variants never hold one item
function meets(a, b) {
  if (!WORN || !a.subjects || !b.subjects) return true;
  return a.subjects.some((x) =>
    b.subjects.some(
      (y) =>
        wornTogether(x.own, y.own) &&
        (!x.up.size || !y.up.size || wornTogether(x.up, y.up)),
    ),
  );
}

const keysOf = (rule, key, keys) => {
  rule.walkDecls((d) => keys.add(`${key}|${family(d.prop)}`));
};

// a rule splits into one item per weight; a grouping block is one item
function itemsOf(child) {
  if (child.type === "atrule" && GROUPING.has(child.name)) {
    const keys = new Set();
    child.walkRules((r) => {
      for (const sel of parser().astSync(r.selector).nodes) {
        keysOf(r, weight(sel).key, keys);
      }
    });
    return [{ node: child, keys, refs: [] }];
  }
  const byWeight = new Map();
  for (const written of parser().astSync(child.selector).nodes) {
    const was = selectorSpecificity(written);
    const sel = lightened(written);
    const w = weight(sel);
    const group = `${w.key}|${was.a},${was.b},${was.c}`;
    if (!byWeight.has(group)) {
      byWeight.set(group, { ...w, was, sels: [], refs: [], subjects: [] });
    }
    byWeight.get(group).sels.push(sel.toString().trim());
    byWeight.get(group).subjects.push(subjectOf(sel));
    const ref = reference(sel);
    if (ref) byWeight.get(group).refs.push(ref);
  }
  return [...byWeight.values()].map((g) => {
    const keys = new Set();
    keysOf(child, g.key, keys);
    return { node: child, ...g, keys };
  });
}

// equal weights: the one that weighed more as written wins, then the later one
const later = (a, b, i, j) => {
  if (!a.was || !b.was) return i < j;
  const c = compare(a.was, b.was);
  return c === 0 ? i < j : c < 0;
};

const specOf = (key) => key.slice(0, key.indexOf("|"));

function clash(a, b) {
  const specs = new Set([...b.keys].map(specOf));
  for (const key of a.keys) {
    if (b.keys.has(key)) return true;
    // `all` resets every family
    if (key.endsWith("|all") && specs.has(specOf(key))) return true;
  }
  return [...b.keys].some(
    (key) =>
      key.endsWith("|all") &&
      [...a.keys].some((k) => specOf(k) === specOf(key)),
  );
}

function edgesOf(items) {
  const after = items.map(() => new Set());
  for (let i = 0; i < items.length; i++) {
    for (let j = i + 1; j < items.length; j++) {
      if (!clash(items[i], items[j]) || !meets(items[i], items[j])) continue;
      if (later(items[i], items[j], i, j)) after[i].add(j);
      else after[j].add(i);
    }
  }
  const byRef = new Map();
  items.forEach((it, i) => {
    for (const ref of new Set(it.refs)) {
      if (!byRef.has(ref)) byRef.set(ref, []);
      byRef.get(ref).push(i);
    }
  });
  for (const list of byRef.values()) {
    for (const u of list) {
      for (const v of list) {
        if (compare(items[u].s, items[v].s) < 0) after[u].add(v);
      }
    }
  }
  return after;
}

// first the earliest item free to go: the order moves only where it must
function sorted(items) {
  const after = edgesOf(items);
  const before = items.map(() => 0);
  after.forEach((set) => set.forEach((v) => before[v]++));
  const out = [];
  const free = new Set(items.keys().filter((i) => before[i] === 0));
  while (free.size) {
    const i = Math.min(...free);
    free.delete(i);
    out.push(items[i]);
    for (const v of after[i]) if (--before[v] === 0) free.add(v);
  }
  if (out.length !== items.length) throw new Error("ordine: ciclo");
  return folded(out, items, after);
}

const precedes = (after, a, b) =>
  a.members.some((i) => b.members.some((j) => after[i].has(j)));

// a split list can repeat another rule's selectors: the two join, up or down, if nothing between is in the way
function folded(order, items, after) {
  const first = new Map();
  // a rule's weights still side by side go out as one rule: that is the list stylelint compares
  const out = [];
  for (const it of order) {
    const last = out.at(-1);
    const index = items.indexOf(it);
    if (
      it.sels &&
      last?.sels &&
      last.sources[0] === it.node &&
      last.sources.length === 1
    ) {
      last.sels = [...last.sels, ...it.sels];
      last.members.push(index);
      continue;
    }
    out.push({ ...it, members: [index], sources: [it.node] });
  }
  out.forEach((it, p) => {
    const key = it.sels ? [...it.sels].sort().join(", ") : null;
    const at = key === null ? undefined : first.get(key);
    if (at === undefined) {
      if (key !== null) first.set(key, p);
      return;
    }
    const between = out.slice(at + 1, p).filter(Boolean);
    const earlier = out[at];
    const joined = {
      members: [...earlier.members, ...it.members],
      sources: [...earlier.sources, ...it.sources],
    };
    if (!between.some((o) => precedes(after, o, it))) {
      Object.assign(earlier, joined);
      out[p] = null;
    } else if (!between.some((o) => precedes(after, earlier, o))) {
      Object.assign(it, joined);
      out[at] = null;
      first.set(key, p);
    } else {
      // Marco 14/12: the repeat joins the rule already there; what it loses to is listed
      const up = between.filter((o) => precedes(after, o, it));
      FORCED.push(`${key}: ${up.map((o) => o.sels?.[0]).join(" | ")}`);
      Object.assign(earlier, joined);
      out[p] = null;
    }
  });
  return out.filter(Boolean);
}

// a later declaration replaces the same property, unless that one is !important and it is not
function overridden(rule, decl) {
  if (decl.type !== "decl") return;
  const same = rule.nodes.filter(
    (d) => d.type === "decl" && d.prop === decl.prop,
  );
  if (same.some((d) => d.important && !decl.important)) return;
  for (const d of same) d.remove();
  rule.append(decl.clone());
}

function emit(order, notes) {
  const out = [];
  for (const it of order) {
    const told = [];
    for (const source of it.sources) {
      told.push(...(notes.get(source) ?? []));
      notes.delete(source);
    }
    if (!it.sels) {
      out.push(...told, it.node);
      continue;
    }
    const [head, ...rest] = it.sources;
    const rule = head.clone({ selector: it.sels.join(", ") });
    for (const more of rest) more.each((d) => overridden(rule, d));
    out.push(...told, rule);
  }
  return out;
}

const familiesOf = (it) =>
  new Set([...it.keys].map((k) => k.slice(k.indexOf("|") + 1)));

// lightened selectors that may now lose to a heavier rule they used to beat: the list to look at
function inverted(items) {
  const found = [];
  items.forEach((r, i) => {
    if (!r.was || compare(r.was, r.s) === 0) return;
    const mine = familiesOf(r);
    items.forEach((z, j) => {
      if (!z.was || compare(z.s, r.s) <= 0 || !meets(r, z)) return;
      const won = compare(r.was, z.was);
      if (won < 0 || (won === 0 && i < j)) return;
      const shared = [...familiesOf(z)].filter((f) => mine.has(f));
      if (shared.length)
        found.push(`${r.sels[0]} < ${z.sels[0]} (${shared.join(" ")})`);
    });
  });
  return found;
}

const INVERTED = [];
const FORCED = [];

// a block's children: rules and grouping blocks move; anything else holds its place
function reorder(block) {
  const children = [...block.nodes];
  const result = [];
  let run = [];
  let pending = [];
  const notes = new Map();
  const flush = () => {
    INVERTED.push(...inverted(run));
    result.push(...emit(sorted(run), notes));
    run = [];
  };
  for (const child of children) {
    if (child.type === "comment") {
      pending.push(child);
      continue;
    }
    const moves =
      child.type === "rule" ||
      (child.type === "atrule" && GROUPING.has(child.name));
    if (!moves) {
      flush();
      result.push(...pending, child);
      pending = [];
      continue;
    }
    notes.set(child, pending);
    pending = [];
    run.push(...itemsOf(child));
  }
  flush();
  result.push(...pending);
  block.removeAll();
  for (const node of result) block.append(node.clone());
}

const [sheet, outPath, wornPath] = process.argv.slice(2);
if (!outPath) {
  process.stdout.write(
    "node tools/ordina_foglio.mjs SHEET OUT.css [ELEMENTS.json]\n",
  );
  process.exit(2);
}
if (wornPath) {
  WORN = new Map();
  for (const names of JSON.parse(readFileSync(wornPath, "utf8"))) {
    const set = new Set(names);
    for (const name of set) {
      if (!WORN.has(name)) WORN.set(name, []);
      WORN.get(name).push(set);
    }
  }
}
const root = postcss.parse(readFileSync(sheet, "utf8"));
reorder(root);
root.walkAtRules("layer", (layer) => {
  if (layer.nodes) reorder(layer);
});
writeFileSync(outPath, root.toString());
const lines = (found) => found.map((line) => `  ${line}\n`).join("");
process.stdout.write(
  `ordina: ${INVERTED.length} selettori alleggeriti forse battuti ora\n${lines(INVERTED)}` +
    `ordina: ${FORCED.length} doppi uniti a forza, ora prima di\n${lines(FORCED)}`,
);
