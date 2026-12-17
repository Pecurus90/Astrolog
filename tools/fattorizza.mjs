// Design's sheet rewritten as one rule per set of selectors sharing declarations (piano 44.3.2.8).
// Usage: node tools/fattorizza.mjs selettori SHEET OUT.json | scrivi SHEET MEETINGS.json SELECTORS.json OUT.css [WORN.json [PAGES.json [SUSPECTS.json]]] | togli SHEET DEAD.json OUT.css
import { readFileSync, writeFileSync } from "node:fs";
import { family } from "./famiglie.mjs";
import { load, parser, postcss } from "./frontend_moduli.mjs";

const { selectorSpecificity, compare } = await load(
  "@csstools/selector-specificity",
);

// the phone and the token homes are rules of their own: never merged, still ordered
const PHONE = /data-formato="?telefono|[\w-]-tel\b|--tel\b|@media \(max-width/;
const THEME = String.raw`(:root|(\[data-(modo|accento)(="[\w-]+")?\])+)`;
const TOKEN_HOME = new RegExp(`^${THEME}(\\s*,\\s*${THEME})*$`);
const GROUPING = new Set(["media", "supports", "container", "layer"]);
const LEGACY_ELEMENTS = new Set([
  ":before",
  ":after",
  ":first-line",
  ":first-letter",
]);

const contextOf = (node) => {
  const chain = [];
  for (let at = node.parent; at && at.type !== "root"; at = at.parent) {
    if (at.type !== "atrule" || !GROUPING.has(at.name)) return null;
    // the layers are worked out again on every run
    if (at.name !== "layer") chain.unshift(`@${at.name} ${at.params}`);
  }
  return chain;
};

// shorthands and what they set (CSS specs, "Shorthand" lines): the prefix covers the rest
const SHORTHANDS = new Set([
  "margin",
  "padding",
  "border",
  "border-top",
  "border-right",
  "border-bottom",
  "border-left",
  "border-width",
  "border-style",
  "border-color",
  "border-block",
  "border-inline",
  "border-image",
  "border-radius",
  "outline",
  "background",
  "font",
  "flex",
  "grid",
  "grid-template",
  "grid-row",
  "grid-column",
  "transition",
  "animation",
  "text-decoration",
  "list-style",
  "overflow",
  "column-rule",
  "mask",
  "scroll-margin",
  "scroll-padding",
  "inset-block",
  "inset-inline",
  "margin-block",
  "margin-inline",
  "padding-block",
  "padding-inline",
  "container",
  "text-emphasis",
  "offset",
  "contain-intrinsic-size",
  "font-variant",
  "font-synthesis",
]);
const SETS = {
  inset: ["top", "right", "bottom", "left"],
  gap: ["row-gap", "column-gap"],
  "grid-gap": ["row-gap", "column-gap", "grid-row-gap", "grid-column-gap"],
  "place-items": ["align-items", "justify-items"],
  "place-content": ["align-content", "justify-content"],
  "place-self": ["align-self", "justify-self"],
  font: ["line-height"],
  "white-space": ["text-wrap-mode", "white-space-collapse"],
  "text-wrap": ["text-wrap-mode", "text-wrap-style"],
  "flex-flow": ["flex-direction", "flex-wrap"],
  "grid-area": [
    "grid-row-start",
    "grid-row-end",
    "grid-column-start",
    "grid-column-end",
  ],
  grid: ["grid-auto-flow", "grid-auto-rows", "grid-auto-columns"],
  columns: ["column-width", "column-count"],
  "border-width": [
    "border-top-width",
    "border-right-width",
    "border-bottom-width",
    "border-left-width",
  ],
  "border-style": [
    "border-top-style",
    "border-right-style",
    "border-bottom-style",
    "border-left-style",
  ],
  "border-color": [
    "border-top-color",
    "border-right-color",
    "border-bottom-color",
    "border-left-color",
  ],
  "border-radius": [
    "border-top-left-radius",
    "border-top-right-radius",
    "border-bottom-right-radius",
    "border-bottom-left-radius",
  ],
};
// prefix but not part: Flexbox 7.1, Grid 7.4, UI 4 5.1, Overflow 3, Text Decoration 4
const NOT_SET_BY = {
  border: ["border-radius", "border-spacing", "border-collapse"],
  flex: ["flex-direction", "flex-wrap", "flex-flow"],
  grid: [
    "grid-row",
    "grid-column",
    "grid-area",
    "grid-gap",
    "grid-row-gap",
    "grid-column-gap",
  ],
  outline: ["outline-offset"],
  overflow: ["overflow-wrap", "overflow-anchor", "overflow-clip-margin"],
  background: ["background-blend-mode"],
  "text-decoration": ["text-decoration-skip-ink"],
};

function sets(shorthand, longhand) {
  if ((SETS[shorthand] ?? []).includes(longhand)) return true;
  // corners belong to border-radius alone (Backgrounds 3, 5.1), not to border-top
  if (longhand.endsWith("-radius") && shorthand !== "border-radius")
    return false;
  if (!SHORTHANDS.has(shorthand) || !longhand.startsWith(`${shorthand}-`))
    return false;
  return !(NOT_SET_BY[shorthand] ?? []).some(
    (n) => longhand === n || longhand.startsWith(`${n}-`),
  );
}

// what a property sets, itself included, through shorthands of shorthands
const setSeen = new Map();
function setBy(prop) {
  if (!setSeen.has(prop)) {
    const all = new Set([prop]);
    const universe = [...KNOWN, ...Object.values(SETS).flat(), ...SHORTHANDS];
    for (let grew = true; grew;) {
      grew = false;
      for (const other of universe) {
        if (!all.has(other) && [...all].some((p) => sets(p, other))) {
          all.add(other);
          grew = true;
        }
      }
    }
    setSeen.set(prop, all);
  }
  return setSeen.get(prop);
}
const KNOWN = new Set();
// a logical side (block, inline) lands on a physical one: CSS Logical Properties, 4.2
const logical = (p) => /-(block|inline)(-|$)/.test(p);

// two properties that can override one another: they set one same property
const relatedSeen = new Map();
function related(first, second) {
  if (first === second || first === "all" || second === "all") return true;
  const key = `${first}\u0000${second}`;
  if (!relatedSeen.has(key)) {
    const mine = setBy(first);
    const shared = [...setBy(second)].some((p) => mine.has(p));
    const sides =
      (logical(first) || logical(second)) && family(first) === family(second);
    relatedSeen.set(key, shared || sides);
  }
  return relatedSeen.get(key);
}

const isElement = (node) =>
  node.type === "pseudo" &&
  (node.value.startsWith("::") || LEGACY_ELEMENTS.has(node.value));

const lastCompound = (selector) => {
  const nodes = [];
  for (const node of selector.nodes) {
    if (node.type === "combinator") nodes.length = 0;
    else nodes.push(node);
  }
  return nodes;
};

function describe(text) {
  const selector = parser().astSync(text).first;
  const subject = lastCompound(selector);
  const classes = subject.filter((n) => n.type === "class").map((n) => n.value);
  const tag = subject.find((n) => n.type === "tag")?.value.toLowerCase() ?? "";
  const element = subject
    .filter(isElement)
    .map((n) => n.value.replace(/^:+/, "::"))
    .join("");
  const reference = subject
    .filter((n) => n.type !== "pseudo" || isElement(n))
    .join("")
    .trim();
  // what can meet on the page: states, attributes and pseudo-elements away, matches widened
  const query = parser((root) => {
    root.each((one) => {
      for (const node of [...one.nodes]) {
        const state =
          node.type === "pseudo" && !/^:(is|where|has)$/.test(node.value);
        if (node.type === "attribute" || state) node.remove();
      }
      // a compound left empty matches anything
      let empty = true;
      for (const node of [...one.nodes]) {
        if (node.type === "combinator") {
          if (empty) one.insertBefore(node, parser.universal());
          empty = true;
        } else empty = false;
      }
      if (empty) one.append(parser.universal());
    });
  }).processSync(text, { lossless: false });
  const spec = selectorSpecificity(selector);
  // classes the page must hold for the selector to match anything
  const needs = [
    ...text.replace(/:not\([^)]*\)/g, "").matchAll(/\.([\w-]+)/g),
  ].map((m) => m[1]);
  return {
    text,
    classes,
    tag,
    element,
    reference,
    query: query.trim(),
    spec,
    needs,
  };
}

// the purity check's count (tools/purezza_css.py, specificity): classes, attributes, states
const THEME_ATTRIBUTE = /\[data-(modo|accento|formato)(="[\w-]+")?\]/g;
function counted(selector) {
  let plain = selector
    .replace(/:where\([^)]*\)/g, "")
    .replace(THEME_ATTRIBUTE, "");
  plain = plain.replace(/::[\w-]+/g, "").replace(/:(not|is|has)\(/g, "(");
  return (plain.match(/\.[\w-]+|\[[^\]]+\]|:[\w-]+/g) ?? []).length;
}
const MAX_COUNTED = 3;

// a class worn only with another of its compound adds nothing to what the compound matches:
// the block beside its modifier (BEM, en.bem.info), what the boards always show together, or
// anything beside the numbered class the export gives one element
function lighter(text, worn) {
  if (counted(text) <= MAX_COUNTED) return text;
  return parser((root) => {
    root.each((one) => {
      const compounds = [[]];
      for (const node of one.nodes) {
        if (node.type === "combinator") compounds.push([]);
        else compounds.at(-1).push(node);
      }
      for (const compound of compounds) {
        for (const node of compound.filter((n) => n.type === "class")) {
          if (counted(one.toString()) <= MAX_COUNTED) return;
          const others = compound.filter(
            (n) => n.type === "class" && n !== node && n.parent,
          );
          const implied = others.some((o) =>
            o.value in worn
              ? worn[o.value].includes(node.value)
              : o.value.startsWith(`${node.value}--`) ||
                (NUMBERED.test(o.value) && !NUMBERED.test(node.value)),
          );
          if (implied) node.remove();
        }
      }
    });
  }).processSync(text);
}

// forced: what still weighs too much puts its ancestors in :where(), which weighs nothing
// (Selectors 4, 4.6); the subject keeps its own weight
function forced(text, worn) {
  const light = lighter(text, worn);
  if (!FORCE || counted(light) <= MAX_COUNTED) return light;
  const selector = parser().astSync(light).first;
  const cut = selector.nodes.findLastIndex((n) => n.type === "combinator");
  if (cut < 0) return light;
  const head = selector.nodes.slice(0, cut).join("").trim();
  let tail = selector.nodes.slice(cut).join("");
  // then the subject's exclusions, which weigh as their argument (Selectors 4, 17)
  if (counted(`:where(${head})${tail}`) > MAX_COUNTED) {
    const nots = tail.match(/:not\([^)]*\)/g) ?? [];
    for (const not of nots) tail = tail.replace(not, "");
    if (nots.length) tail += `:where(${nots.join("")})`;
  }
  return `:where(${head})${tail}`;
}

function read(path) {
  const root = postcss.parse(readFileSync(path, "utf8"));
  const items = [];
  const fixed = [];
  const unlayered = [];
  const statement = root.nodes.find(
    (n) => n.type === "atrule" && n.name === "layer" && !n.nodes,
  );
  SOURCE_LAYERED = Boolean(statement);
  if (statement) LAYERS = statement.params.split(",").map((s) => s.trim());
  let comments = [];
  const visit = (node) => {
    if (node.type === "comment") {
      comments.push(node.text);
      return;
    }
    // outside every layer it beats them all (Cascade 5, 6.4): kept whole, where it was
    const outside = node.type === "rule" || GROUPING.has(node.name);
    if (SOURCE_LAYERED && node.parent === root && outside && node.name !== "layer") {
      unlayered.push(...comments.map((text) => postcss.comment({ text })), node);
      comments = [];
      return;
    }
    if (node.type === "atrule") {
      if (GROUPING.has(node.name)) node.each(visit);
      else fixed.push(node);
      return;
    }
    if (node.type !== "rule") return;
    const context = contextOf(node);
    const inner = node.nodes
      .filter((n) => n.type === "comment")
      .map((n) => n.text);
    const decls = node.nodes.filter((n) => n.type === "decl");
    const head = [...context, node.selector].join(" ");
    const own =
      TOKEN_HOME.test(node.selector.trim()) ||
      PHONE.test(head) ||
      decls.length === 0;
    let srcLayer = null;
    for (let at = node.parent; at && at.type !== "root"; at = at.parent)
      if (at.type === "atrule" && at.name === "layer") srcLayer = at.params.trim();
    items.push({
      node,
      srcLayer,
      context: context.join(" "),
      contextChain: context,
      selectors: node.selectors.map((s) => s.trim()),
      decls: decls.map((d) => ({
        prop: d.prop.toLowerCase(),
        value: d.value,
        important: d.important,
      })),
      own,
      // a rule kept whole keeps its comments inside
      comments: own ? comments : [...comments, ...inner],
    });
    comments = [];
  };
  root.each(visit);
  return { root, items, fixed, unlayered, trailing: comments };
}

function selectorsCommand(sheet, out) {
  const { items } = read(sheet);
  const seen = new Map();
  for (const item of items)
    for (const s of item.selectors)
      if (!seen.has(s)) seen.set(s, describe(s).query);
  const list = [...seen.entries()]
    .sort(([a], [b]) => (a < b ? -1 : 1))
    .map(([s, q]) => ({ s, q }));
  writeFileSync(out, JSON.stringify(list));
}

function atomsOf(items) {
  const atoms = [];
  items.forEach((item, at) => {
    item.decls.forEach((d, index) => {
      item.selectors.forEach((s, which) => {
        const key = `${d.prop}: ${d.value}${d.important ? " !important" : ""}`;
        const plain = d.prop.replace(/^-(webkit|moz|ms)-/, "");
        KNOWN.add(plain);
        atoms.push({
          item: at,
          index,
          selector: s,
          origin: item.origins?.[which] ?? s,
          prop: d.prop,
          plain,
          value: d.value,
          key,
          important: d.important,
        });
      });
    });
  });
  // a declaration set again later by the same selector, same condition, is dead
  const last = new Map();
  for (const atom of atoms) last.set(atomSlot(items, atom), atom);
  return atoms.filter(
    (a) => items[a.item].own || last.get(atomSlot(items, a)) === a,
  );
}

const atomSlot = (items, a) =>
  `${items[a.item].srcLayer}\u0000${items[a.item].context}\u0000${a.origin}\u0000${a.prop}\u0000${a.important}`;

function groupsOf(items, atoms) {
  const owners = new Map();
  for (const atom of atoms) {
    const item = items[atom.item];
    const slot = item.own
      ? `#${atom.item}`
      : `${atom.layer}\u0000${atom.band}\u0000${item.context}\u0000${atom.key}`;
    if (!owners.has(slot)) owners.set(slot, []);
    owners.get(slot).push(atom);
  }
  const groups = new Map();
  for (const [slot, mine] of owners) {
    const item = items[mine[0].item];
    const selectors = [...new Set(mine.map((a) => a.selector))].sort();
    const name = item.own
      ? slot
      : `${mine[0].layer}\u0000${mine[0].band}\u0000${item.context}\u0000${selectors.join(",")}`;
    if (!groups.has(name)) {
      groups.set(name, {
        name,
        item: mine[0].item,
        own: item.own,
        selectors,
        atoms: [],
        context: item.context,
        layer: mine[0].layer,
      });
    }
    groups.get(name).atoms.push(...mine);
  }
  const list = [...groups.values()];
  list.forEach((g, at) => {
    g.id = at;
    g.first = Math.min(...g.atoms.map((a) => a.item * 1000 + a.index));
    for (const atom of g.atoms) atom.group = at;
  });
  return list;
}

const before = (a, b) =>
  a.item < b.item || (a.item === b.item && a.index < b.index);

function meetingsOf(path, list) {
  const pairs = new Set();
  for (const [i, j] of JSON.parse(readFileSync(path, "utf8")))
    pairs.add(`${list[i].s}\u0000${list[j].s}`);
  return pairs;
}

// cascade layers (CSS Cascade 5, 6.4): the boards' own <style>, the standard pieces, the
// pages and composites; a later layer wins whatever the specificity
let LAYERS = ["tavola", "pezzi", "pagine", "telefono"];
// a sheet that already names its layers keeps them, and its rules outside every layer
let SOURCE_LAYERED = false;
// FATTORIZZA_FORZA: merge and lighten even when a winner changes (piano 44.3.2.8)
const FORCE = Boolean(process.env.FATTORIZZA_FORZA);
const IGNORED = new Set();
// what a forced order may get wrong: paint only, never size, wrapping, display or type
const MINOR =
  /^(color|background(-color)?|box-shadow|border(-\w+)?-color|outline(-color)?|opacity|cursor|text-decoration(-\w+)?|fill|stroke|border-radius|border-\w+-radius|transition|accent-color|caret-color)$/;
const NUMBERED = /__[a-z-]+-\d+$/;
const PAGE_BLOCKS = new Set(
  [
    "arch",
    "attr",
    "avvio",
    "cerca",
    "comune",
    "conf",
    "crediti",
    "dash",
    "imp",
    "meteo",
    "misure",
    "notti",
    "piano",
    "plan",
    "prog",
    "ric",
    "sel",
    "sel2",
    "sis",
    "stat",
    "torre",
  ].map((b) => `al-${b}`),
);
// the phone overrides the desktop: a layer of its own, on top
const startLayer = (items, a) =>
  items[a.item].srcLayer ? LAYERS.indexOf(items[a.item].srcLayer) :
  PHONE.test(`${items[a.item].context} ${a.origin}`) ? 3 : nameLayer(a.origin);
// a page's class: a numbered element of the export, a composite (al-c-), a page block
function nameLayer(selector) {
  const page = (selector.match(/\.[\w-]+/g) ?? []).some((c) => {
    const name = c.slice(1);
    const block = name.split(/__|--/)[0];
    return (
      NUMBERED.test(name) || block.startsWith("al-c-") || PAGE_BLOCKS.has(block)
    );
  });
  return page ? 2 : 1;
}
const layerKey = (items, a) =>
  items[a.item].own ? `#${a.item}` : `${a.item}|${a.index}|${a.origin}`;

// what can fight over one element: properties that override one another, even through a
// third, share a bucket
function bucketsOf(atoms, described) {
  const props = [...new Set(atoms.map((a) => a.plain))];
  const root = new Map(props.map((p) => [p, p]));
  const find = (p) => (root.get(p) === p ? p : find(root.get(p)));
  for (let i = 0; i < props.length; i++)
    for (let j = i + 1; j < props.length; j++)
      if (related(props[i], props[j])) root.set(find(props[i]), find(props[j]));
  const buckets = new Map();
  for (const atom of atoms) {
    const d = described.get(atom.origin);
    const name = [find(atom.plain), atom.important, d.element].join("|");
    if (!buckets.has(name)) buckets.set(name, []);
    buckets.get(name).push(atom);
  }
  return [...buckets.values()];
}

// each declaration starts in the layer of its selector's name and climbs to the layer of
// every declaration it beat in the source: no winner ever ends below its loser
const CLIMBS = [];
function layersOf(items, atoms, described, meet) {
  const layer = new Map();
  for (const a of atoms) {
    const k = layerKey(items, a);
    layer.set(k, Math.max(layer.get(k) ?? 0, startLayer(items, a)));
  }
  // a sheet with its own layers already has each winner in place
  if (SOURCE_LAYERED) return layer;
  const wins = [];
  for (const [a, b] of pairsOf(atoms, described, () => true)) {
    if (!fight(a, b, described, meet)) continue;
    const was = compare(
      described.get(a.origin).spec,
      described.get(b.origin).spec,
    );
    const [loser, winner] = was > 0 ? [b, a] : [a, b];
    wins.push([
      layerKey(items, winner),
      layerKey(items, loser),
      `${winner.origin} {${winner.key}} > ${loser.origin} {${loser.key}}`,
    ]);
  }
  for (let changed = true; changed;) {
    changed = false;
    for (const [w, l, said] of wins) {
      if (layer.get(w) < layer.get(l)) {
        layer.set(w, layer.get(l));
        CLIMBS.push(said);
        changed = true;
      }
    }
  }
  return layer;
}

// two declarations of one bucket, the earlier first, when `keep` holds for them
function* pairsOf(atoms, described, keep) {
  for (const bucket of bucketsOf(atoms, described))
    for (let i = 0; i < bucket.length; i++)
      for (let j = i + 1; j < bucket.length; j++)
        if (keep(bucket[i], bucket[j]))
          yield before(bucket[i], bucket[j])
            ? [bucket[i], bucket[j]]
            : [bucket[j], bucket[i]];
}

// two declarations that can override one another on one element
function fight(a, b, described, meet) {
  if (a.key === b.key && a.origin === b.origin) return false;
  // a prefixed alias set to the same value: either order gives the same
  if (a.plain === b.plain && a.value === b.value) return false;
  return (
    related(a.plain, b.plain) && mayMeet(a.origin, b.origin, described, meet)
  );
}

function cascadeEdges(items, atoms, described, meet) {
  // each pair that can fight over one element keeps its winner: across layers by the layer,
  // within one by specificity when the rewritten selectors still tell them apart the same
  // way, else by order (loser first)
  const edges = [];
  const reversed = new Set();
  const sameLayer = (x, y) => x.layer === y.layer;
  for (const [a, b] of pairsOf(atoms, described, sameLayer)) {
    const was = compare(
      described.get(a.origin).spec,
      described.get(b.origin).spec,
    );
    const now = compare(
      described.get(a.selector).spec,
      described.get(b.selector).spec,
    );
    if (was !== 0 && Math.sign(was) === Math.sign(now)) continue;
    if (was === 0 && now < 0) continue;
    if (!fight(a, b, described, meet)) continue;
    // the original winner: higher specificity, or the later one when equal
    const [loser, winner] = was > 0 ? [b, a] : [a, b];
    const nowWinner = now === 0 ? null : now > 0 ? a : b;
    if (nowWinner === loser) {
      // forced: a lighter selector may lose on paint, never on size or type
      if (FORCE && MINOR.test(a.plain) && MINOR.test(b.plain)) continue;
      if (process.env.FATTORIZZA_PERCHE)
        CLIMBS.push(
          `inverte: ${winner.selector} {${winner.key}} < ${loser.selector} {${loser.key}}`,
        );
      for (const atom of [a, b])
        if (atom.origin !== atom.selector) reversed.add(atom.origin);
      continue;
    }
    if (nowWinner === winner) continue;
    edges.push([loser, winner]);
  }
  return { edges, reversed };
}

// the classes of each board, when given: what one page puts side by side
let PAGES = null;
// the class sets of the source that no board shows open (tools/aspetto.py pages)
let HIDDEN = [];
// where the losers of the cascade go, when asked
let SUSPECTS_OUT = null;

function mayMeet(first, second, described, meet) {
  if (first === second) return true;
  if (
    meet.has(`${first}\u0000${second}`) ||
    meet.has(`${second}\u0000${first}`)
  )
    return true;
  const a = described.get(first);
  const b = described.get(second);
  // one element has one tag: a <select> is never a <span>
  if (a.tag && b.tag && a.tag !== b.tag) return false;
  // a subject without class was measured on the boards too: only a closed piece is left
  if (!a.classes.length || !b.classes.length)
    return HIDDEN.some((set) =>
      [...a.needs, ...b.needs].every((c) => set.has(c)),
    );
  // an element of the source no board shows open (a menu, a closed tab) may wear both
  const both = [...a.classes, ...b.classes];
  if (HIDDEN.some((set) => both.every((c) => set.has(c)))) return true;
  if (!a.classes.some((c) => b.classes.includes(c))) return false;
  // the export numbers each element's own class: two numbers, two elements
  const own = (d) => d.classes.filter((c) => NUMBERED.test(c));
  if (own(a).length && own(b).length && !own(a).some((c) => own(b).includes(c)))
    return false;
  // the app shows one page at a time, drawn from its board: classes no board holds together
  // never meet
  if (!PAGES) return true;
  const needs = [...a.needs, ...b.needs];
  return PAGES.some((page) => needs.every((c) => page.has(c)));
}

function specificityEdges(groups, described, dropped) {
  // stylelint compares the selectors of one at-rule block: only the top level shares one
  const byReference = new Map();
  for (const g of groups) {
    // a list of selectors is left out, as stylelint's selectors-within-list does
    if (g.context || g.selectors.length > 1) continue;
    for (const s of g.selectors) {
      const d = described.get(s);
      if (!d.reference) continue;
      const at = `${g.layer}\u0000${d.reference}`;
      if (!byReference.has(at)) byReference.set(at, []);
      byReference.get(at).push([g.id, d.spec, s]);
    }
  }
  const edges = [];
  for (const entries of byReference.values()) {
    for (const [g, spec, s] of entries) {
      for (const [h, other, t] of entries) {
        const key = `${s}\u0000${t}`;
        if (g !== h && compare(spec, other) < 0 && !dropped.has(key))
          edges.push([g, h, null, null, key]);
      }
    }
  }
  return edges;
}

function order(groups, edges) {
  const next = groups.map(() => new Set());
  const into = groups.map(() => 0);
  for (const [a, b] of edges) {
    if (a !== b && !next[a].has(b)) {
      next[a].add(b);
      into[b]++;
    }
  }
  const ready = groups.filter((g) => into[g.id] === 0).map((g) => g.id);
  const done = [];
  while (ready.length) {
    ready.sort((x, y) => groups[y].first - groups[x].first);
    const g = ready.pop();
    done.push(g);
    for (const h of next[g]) if (--into[h] === 0) ready.push(h);
  }
  if (done.length < groups.length)
    return { done, stuck: groups.filter((g) => into[g.id] > 0), next };
  return { done };
}

const place = (a) => a.item * 1000 + a.index;
let nextBand = 1;

function split(groups, edges, sorted, dropped) {
  const byPair = new Map();
  for (const e of edges) {
    const key = `${e[0]},${e[1]}`;
    if (!byPair.has(key)) byPair.set(key, []);
    byPair.get(key).push(e);
  }
  const inStuck = new Set(sorted.stuck.map((g) => g.id));
  const prior = new Map();
  for (const g of inStuck) {
    for (const h of sorted.next[g]) {
      if (!inStuck.has(h)) continue;
      if (!prior.has(h)) prior.set(h, new Set());
      prior.get(h).add(g);
    }
  }
  const cycles = findCycles(
    sorted.stuck.map((g) => g.id),
    prior,
  );
  if (!cycles.length) throw new Error("bloccati senza ciclo");
  for (const cycle of cycles) splitOne(groups, cycle, byPair, dropped);
  return cycles.length;
}

function findCycles(stuck, prior) {
  // every stuck group waits on a stuck one: walking back over them meets a cycle
  const open = new Set(stuck);
  const cycles = [];
  for (const start of stuck) {
    if (!open.has(start)) continue;
    const seen = new Map();
    const path = [];
    let at = start;
    while (at !== undefined && !seen.has(at)) {
      seen.set(at, path.length);
      path.push(at);
      at = [...(prior.get(at) ?? [])].find((g) => open.has(g));
    }
    if (at === undefined) continue;
    const cycle = path.slice(seen.get(at)).reverse();
    cycles.push(cycle);
    for (const g of cycle) open.delete(g);
  }
  return cycles;
}

function splitOne(groups, cycle, byPair, dropped) {
  // a merged group caught in a cycle is cut where its atoms leave and re-enter the cycle
  const span = (g) =>
    Math.max(...g.atoms.map(place)) - Math.min(...g.atoms.map(place));
  const merged = cycle
    .map((id) => groups[id])
    .filter((g) => !g.own && new Set(g.atoms.map(place)).size > 1);
  const pair = (g, h) => byPair.get(`${g},${h}`) ?? [];
  // forced (Marco 14/12, small differences accepted): the cycle gives up one cascade order
  // and the rules stay merged; stylelint's order (soft edges) is kept
  if (FORCE) {
    for (let i = 0; i < cycle.length; i++) {
      const all = pair(cycle[i], cycle[(i + 1) % cycle.length]);
      if (all.length && all.every((e) => e[2] && MINOR.test(e[2].plain))) {
        for (const e of all)
          IGNORED.add(
            `${place(e[2])}|${e[2].selector}|${place(e[3])}|${e[3].selector}`,
          );
        return;
      }
    }
  }
  if (!merged.length) {
    // the sheet itself orders these selectors against their specificity: left to the selectors
    for (let i = 0; i < cycle.length; i++) {
      const soft = pair(cycle[i], cycle[(i + 1) % cycle.length]).filter(
        (e) => e[4],
      );
      if (soft.length) {
        for (const e of soft) dropped.add(e[4]);
        return;
      }
    }
    // a cycle made by lightened selectors: they keep their old form
    const lightened = cycle.flatMap((id) =>
      groups[id].atoms
        .filter((a) => a.origin !== a.selector)
        .map((a) => a.origin),
    );
    if (lightened.length) {
      CLIMBS.push(
        `ciclo: ${cycle.map((id) => groups[id].selectors.join(", ")).join(" -> ")}`,
      );
      throw new KeepSelectors(lightened);
    }
    throw new Error(
      `ciclo senza gruppi da dividere: ${cycle.map((id) => groups[id].selectors[0])}`,
    );
  }
  const g = merged.sort((x, y) => span(y) - span(x))[0];
  const at = cycle.indexOf(g.id);
  const after = cycle[(at + 1) % cycle.length];
  const prior = cycle[(at + cycle.length - 1) % cycle.length];
  const leaving = pair(g.id, after)
    .filter((e) => e[2])
    .map((e) => place(e[2]));
  const entering = pair(prior, g.id)
    .filter((e) => e[3])
    .map((e) => place(e[3]));
  const places = g.atoms.map(place).sort((x, y) => x - y);
  let cut = places[Math.floor(places.length / 2)];
  if (
    leaving.length &&
    entering.length &&
    Math.max(...leaving) < Math.min(...entering)
  ) {
    cut = Math.min(...entering);
  }
  if (cut === places[0]) cut = places.find((p) => p > places[0]);
  // only the declarations the cycle runs through move; the others stay merged
  const caught = new Set([
    ...pair(g.id, after)
      .filter((e) => e[2])
      .map((e) => e[2].key),
    ...pair(prior, g.id)
      .filter((e) => e[3])
      .map((e) => e[3].key),
  ]);
  const moves = (atom) =>
    place(atom) >= cut && (!caught.size || caught.has(atom.key));
  if (!g.atoms.some(moves) || g.atoms.every(moves)) caught.clear();
  const band = nextBand++;
  for (const atom of g.atoms) if (moves(atom)) atom.band = band;
}

class KeepSelectors extends Error {
  constructor(selectors) {
    super("selettori da tenere");
    this.selectors = selectors;
  }
}

function writeCommand(
  sheet,
  meetingsPath,
  selectorsPath,
  out,
  wornPath,
  kept = new Set(),
) {
  try {
    nextBand = 1;
    return writeOnce(sheet, meetingsPath, selectorsPath, out, wornPath, kept);
  } catch (error) {
    if (!(error instanceof KeepSelectors)) throw error;
    for (const s of error.selectors) kept.add(s);
    return writeCommand(
      sheet,
      meetingsPath,
      selectorsPath,
      out,
      wornPath,
      kept,
    );
  }
}

function writeOnce(sheet, meetingsPath, selectorsPath, out, wornPath, kept) {
  const { root, items, fixed, unlayered, trailing } = read(sheet);
  const list = JSON.parse(readFileSync(selectorsPath, "utf8"));
  const worn = wornPath ? JSON.parse(readFileSync(wornPath, "utf8")) : {};
  const described = new Map();
  const know = (s) => described.has(s) || described.set(s, describe(s));
  for (const item of items) for (const s of item.selectors) know(s);
  const meet = meetingsOf(meetingsPath, list);
  // a rewritten selector that would turn a winner into a loser keeps its old form
  let atoms, cascade, layers;
  for (;;) {
    for (const item of items) {
      item.origins ??= item.selectors;
      item.selectors = item.origins.map((s) =>
        item.own || kept.has(s) ? s : forced(s, worn),
      );
      item.selectors.forEach(know);
    }
    atoms = atomsOf(items);
    layers ??= layersOf(items, atoms, described, meet);
    for (const atom of atoms) atom.layer = layers.get(layerKey(items, atom));
    const found = cascadeEdges(items, atoms, described, meet);
    cascade = found.edges;
    if (!found.reversed.size) break;
    for (const s of found.reversed) kept.add(s);
  }
  for (const atom of atoms) atom.band = 0;
  let groups, sorted, inside, cascadeCount, edges;
  let splits = 0;
  let merges = 0;
  const dropped = new Set();
  settle();
  for (let round = 0; round < 6; round++) {
    const done = mergeBack(groups, edges);
    if (!done) break;
    merges += done;
    settle();
  }
  const report = {
    regole: items.length,
    gruppi: groups.length,
    atomi: atoms.length,
    divisioni: splits,
    riunioni: merges,
    specificita_lasciate: dropped.size,
    selettori_alleggeriti: new Set(
      items.flatMap((i) => i.origins.filter((s, k) => s !== i.selectors[k])),
    ).size,
    selettori_tenuti: [...kept],
    saliti: Object.entries(
      Object.groupBy(
        atoms.filter((a) => a.layer > startLayer(items, a)),
        (a) => a.origin,
      ),
    ).length,
    archi_cascata: cascadeCount,
    archi_specificita: edges.length - cascadeCount,
  };
  emit(root, items, fixed, unlayered, trailing, groups, sorted, inside, out);
  process.stdout.write(JSON.stringify(report, null, 1) + "\n");
  if (process.env.FATTORIZZA_PERCHE)
    process.stdout.write(
      [...why(groups, edges), ...CLIMBS.map((c) => `sale: ${c}`)].join("\n") +
        "\n",
    );
  if (SUSPECTS_OUT)
    writeFileSync(SUSPECTS_OUT, JSON.stringify(suspects(cascade, items)));

  function settle() {
    for (;;) {
      groups = groupsOf(items, atoms);
      edges = [];
      inside = new Map();
      for (const [a, b] of cascade) {
        if (IGNORED.has(`${place(a)}|${a.selector}|${place(b)}|${b.selector}`))
          continue;
        if (a.group !== b.group) edges.push([a.group, b.group, a, b]);
        else if (a.key !== b.key) {
          if (!inside.has(a.group)) inside.set(a.group, []);
          inside.get(a.group).push([a.key, b.key]);
        }
      }
      cascadeCount = edges.length;
      edges.push(...specificityEdges(groups, described, dropped));
      sorted = order(groups, edges);
      if (!sorted.stuck) break;
      splits += split(groups, edges, sorted, dropped);
      process.stderr.write(
        `gruppi ${groups.length}, bloccati ${sorted.stuck.length}, divisioni ${splits}\n`,
      );
    }
  }
}

// the losers of the cascade, perhaps beaten on every element they reach: for the boards to try
// (tools/aspetto.py morti); states cannot be reached there, so selectors with one stay out
// a standard piece serves pages still to come: only a page's or a composite's own class goes
// (standard = neither element nor variant, tools/purezza_tavole.py standard_bases)
function suspects(cascade, items) {
  const classes = new Set(
    items.flatMap((i) =>
      i.origins.flatMap((s) =>
        [...s.matchAll(/\.(al-[\w-]+)/g)].map((m) => m[1]),
      ),
    ),
  );
  const bases = new Set([...classes].filter((c) => !/__|--/.test(c)));
  const own = (s) =>
    [...s.matchAll(/\.(al-[\w-]+)/g)].some(
      (m) => !bases.has(m[1].split(/__|--/)[0]),
    );
  const seen = new Map();
  for (const [loser] of cascade) {
    const s = loser.origin;
    if (PHONE.test(s) || TOKEN_HOME.test(s) || !own(s)) continue;
    // the boards are tried still: a motion cannot be seen there
    if (/^(transition|animation)/.test(loser.plain)) continue;
    // an element no board shows open could still need it
    const subject = describe(s).classes;
    if (HIDDEN.some((set) => subject.every((c) => set.has(c)))) continue;
    if (/(^|[^:]):(?!:)/.test(s.replace(/:(where|is|not|has)\(/g, "(")))
      continue;
    const key = `${s}\u0000${loser.prop}`;
    if (!seen.has(key))
      seen.set(key, { s, p: loser.prop, longhands: [...setBy(loser.plain)] });
  }
  return [...seen.values()];
}

// a declaration the boards prove dead leaves its rule; the selector keeps the rest, in place
function removeCommand(sheet, deadPath, out) {
  const root = postcss.parse(readFileSync(sheet, "utf8"));
  const dead = JSON.parse(readFileSync(deadPath, "utf8"));
  let removed = 0;
  for (const { s, p } of dead) {
    root.walkRules((rule) => {
      const selectors = rule.selectors.map((x) => x.trim());
      if (!selectors.includes(s)) return;
      // the phone is not on the boards: its rules stay as they are
      const chain = [];
      for (let at = rule.parent; at && at.type !== "root"; at = at.parent)
        if (at.type === "atrule") chain.push(`@${at.name} ${at.params}`);
      if (PHONE.test([...chain, rule.selector].join(" "))) return;
      const hit = rule.nodes.filter((n) => n.type === "decl" && n.prop === p);
      if (!hit.length) return;
      removed += hit.length;
      if (selectors.length > 1) {
        const alone = rule.clone({ selectors: [s] });
        alone.raws.before = "\n";
        alone.walkComments((c) => c.remove());
        rule.selectors = selectors.filter((x) => x !== s);
        rule.after(alone);
        alone.walkDecls(p, (d) => d.remove());
        if (!alone.nodes.length) alone.remove();
        return;
      }
      for (const d of hit) d.remove();
      if (!rule.nodes.some((n) => n.type === "decl")) rule.remove();
    });
  }
  writeFileSync(out, root.toString());
  process.stdout.write(`morti: ${removed} dichiarazioni tolte\n`);
}

function why(groups, edges) {
  // for two groups left with the same declarations, the chain of groups that keeps them apart
  const next = groups.map(() => []);
  for (const e of edges) if (e[0] !== e[1]) next[e[0]].push(e);
  const shape = (g) =>
    `${g.context}\u0000${[...new Set(g.atoms.map((a) => a.key))].sort().join(";")}`;
  const byShape = new Map();
  for (const g of groups)
    if (!g.own) byShape.set(shape(g), [...(byShape.get(shape(g)) ?? []), g.id]);
  const name = (id) => groups[id].selectors.slice(0, 2).join(", ");
  const kind = (e) =>
    e[4]
      ? "specificita"
      : `${e[2].selector} {${e[2].key}} < ${e[3].selector} {${e[3].key}}`;
  const lines = [];
  for (const ids of byShape.values()) {
    if (ids.length < 2) continue;
    const [from, to] = ids;
    const back = new Map([[from, null]]);
    const queue = [from];
    while (queue.length && !back.has(to)) {
      const at = queue.shift();
      for (const e of next[at])
        if (!back.has(e[1])) {
          back.set(e[1], e);
          queue.push(e[1]);
        }
    }
    const chain = [];
    for (let e = back.get(to); e; e = back.get(e[0]))
      chain.unshift(`  ${name(e[0])} -> ${name(e[1])}: ${kind(e)}`);
    lines.push(
      `${name(from)} = ${name(to)}`,
      ...(chain.length
        ? chain
        : ["  (nessun cammino da qui: forse al contrario)"]),
    );
  }
  return lines;
}

function mergeBack(groups, edges) {
  // two groups split apart come back together when no group must stand between them
  const parent = groups.map((_, i) => i);
  const find = (x) => (parent[x] === x ? x : (parent[x] = find(parent[x])));
  const next = groups.map(() => new Set());
  for (const [a, b] of edges) if (a !== b) next[a].add(b);
  const between = (from, to) => {
    const seen = new Set([from]);
    const queue = [];
    for (const h of next[from]) {
      const r = find(h);
      if (r !== to && !seen.has(r)) {
        seen.add(r);
        queue.push(r);
      }
    }
    while (queue.length) {
      const at = queue.pop();
      for (const h of next[at]) {
        const r = find(h);
        if (r === to) return true;
        if (!seen.has(r)) {
          seen.add(r);
          queue.push(r);
        }
      }
    }
    return false;
  };
  const candidates = new Map();
  const add = (name, g) => {
    if (!candidates.has(name)) candidates.set(name, []);
    candidates.get(name).push(g.id);
  };
  for (const g of groups) {
    if (g.own) continue;
    add(`s\u0000${g.layer}\u0000${g.context}\u0000${g.selectors.join(",")}`, g);
    for (const key of new Set(g.atoms.map((a) => a.key)))
      add(`k\u0000${g.layer}\u0000${g.context}\u0000${key}`, g);
  }
  let merged = 0;
  for (const ids of candidates.values()) {
    for (let i = 0; i < ids.length; i++) {
      for (let j = i + 1; j < ids.length; j++) {
        const [a, b] = [find(ids[i]), find(ids[j])];
        if (a === b || between(a, b) || between(b, a)) continue;
        parent[b] = a;
        for (const h of next[b]) next[a].add(h);
        next[a].delete(a);
        merged++;
      }
    }
  }
  const bands = new Map();
  for (const g of groups) {
    const r = find(g.id);
    if (r === g.id && ![...groups].some((h) => h.id !== r && find(h.id) === r))
      continue;
    if (!bands.has(r)) bands.set(r, nextBand++);
    for (const atom of g.atoms) atom.band = bands.get(r);
  }
  return merged;
}

function emit(root, items, fixed, unlayered, trailing, groups, sorted, inside, out) {
  const outRoot = postcss.root();
  for (const node of root.nodes)
    if (node.type === "atrule" && ["charset", "import"].includes(node.name))
      outRoot.append(node.clone());
  for (const node of fixed)
    if (!["charset", "import"].includes(node.name))
      outRoot.append(node.clone());
  outRoot.append(postcss.atRule({ name: "layer", params: LAYERS.join(", ") }));
  const blocks = LAYERS.map((name) =>
    postcss.atRule({ name: "layer", params: name, nodes: [] }),
  );
  for (const node of unlayered) outRoot.insertBefore(outRoot.last, node.clone());
  for (const block of blocks.slice(SOURCE_LAYERED ? 0 : 1)) outRoot.append(block);
  const told = new Set();
  for (const id of sorted.done) {
    const g = groups[id];
    const item = items[g.item];
    const into = blocks[g.layer];
    const rule = g.own ? item.node.clone() : emitRule(g, inside.get(id) ?? []);
    let holder = rule;
    for (const at of [...item.contextChain].reverse()) {
      const [name, ...params] = at.slice(1).split(" ");
      holder = postcss.atRule({
        name,
        params: params.join(" "),
        nodes: [holder],
      });
    }
    const carried = new Set(g.atoms.map((a) => a.item));
    for (const from of [...carried].sort((x, y) => x - y)) {
      if (told.has(from)) continue;
      told.add(from);
      for (const text of items[from].comments)
        into.append(postcss.comment({ text }));
    }
    into.append(holder);
  }
  for (const block of blocks) if (SOURCE_LAYERED && !block.nodes.length) block.remove();
  for (const text of trailing) outRoot.append(postcss.comment({ text }));
  outRoot.walk((n) => {
    n.raws.before =
      n.parent === outRoot || blocks.includes(n.parent) ? "\n" : " ";
    if (n.type === "rule" || n.type === "atrule")
      n.raws.between = n.nodes ? " " : "";
    if (n.nodes) {
      n.raws.after = blocks.includes(n) ? "\n" : " ";
      n.raws.semicolon = true;
    }
  });
  writeFileSync(out, outRoot.toString().trimStart() + "\n");
}

function emitRule(group, inside) {
  const firstOf = new Map();
  for (const atom of [...group.atoms].sort((x, y) => place(x) - place(y))) {
    if (!firstOf.has(atom.key)) firstOf.set(atom.key, atom);
  }
  // declarations that override each other keep their order, the rest their first place
  const after = new Map([...firstOf.keys()].map((k) => [k, new Set()]));
  const waits = new Map([...firstOf.keys()].map((k) => [k, 0]));
  for (const [first, second] of inside) {
    if (!after.get(first).has(second)) {
      after.get(first).add(second);
      waits.set(second, waits.get(second) + 1);
    }
  }
  const keys = [];
  const ready = [...firstOf.keys()].filter((k) => waits.get(k) === 0);
  while (ready.length) {
    ready.sort((x, y) => place(firstOf.get(y)) - place(firstOf.get(x)));
    const key = ready.pop();
    keys.push(firstOf.get(key));
    for (const next of after.get(key))
      if (waits.set(next, waits.get(next) - 1).get(next) === 0)
        ready.push(next);
  }
  if (keys.length < firstOf.size && !FORCE)
    throw new Error(`ordine interno in ciclo: ${group.selectors[0]}`);
  for (const atom of firstOf.values())
    if (!keys.includes(atom)) keys.push(atom);
  const rule = postcss.rule({ selector: group.selectors.join(", ") });
  for (const atom of keys) {
    const decl = atom.key.replace(/ !important$/, "");
    const cut = decl.indexOf(": ");
    rule.append(
      postcss.decl({
        prop: decl.slice(0, cut),
        value: decl.slice(cut + 2),
        important: atom.important,
      }),
    );
  }
  return rule;
}

const [command, ...args] = process.argv.slice(2);
if (command === "selettori") selectorsCommand(args[0], args[1]);
else if (command === "scrivi") {
  if (args[5]) {
    const held = JSON.parse(readFileSync(args[5], "utf8"));
    PAGES = held.pagine.map((p) => new Set(p));
    HIDDEN = held.nascosti.map((s) => new Set(s));
  }
  SUSPECTS_OUT = args[6] ?? null;
  writeCommand(args[0], args[1], args[2], args[3], args[4]);
} else if (command === "togli") removeCommand(args[0], args[1], args[2]);
else {
  process.stdout.write(
    "node tools/fattorizza.mjs selettori SHEET OUT.json | scrivi SHEET MEETINGS.json SELECTORS.json OUT.css [WORN.json [PAGES.json [SUSPECTS.json]]] | togli SHEET DEAD.json OUT.css\n",
  );
  process.exit(2);
}
