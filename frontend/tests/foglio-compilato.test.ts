/**
 * Il foglio come esce dal build: lightningcss, il minificatore CSS di Vite 8, fonde
 * `backdrop-filter` con `-webkit-backdrop-filter` e tiene solo l'ultimo; Chrome ignora il
 * prefisso, e il vetro (`.al-vetro`, `.al-bottone--vetro`) restava senza sfocatura.
 */
import { readFileSync } from "node:fs"
import { resolve } from "node:path"

import { transform } from "lightningcss"
import { describe, expect, it } from "vitest"

import config from "../vite.config"
import { senzaDoppioneWebkit } from "../vetroNelBuild"

const FOGLIO = readFileSync(resolve(process.cwd(), "src/stili/consegna/astrolog.css"), "utf-8")
const SENZA_PREFISSO = /(?<![-\w])backdrop-filter\s*:/g
const CON_PREFISSO = /-webkit-backdrop-filter\s*:/g
// Vite 8's default build.cssTarget (chrome111, edge111, firefox114, safari16.4, ios16.4)
const v = (major: number, minor = 0) => (major << 16) | (minor << 8)
const DESTINAZIONI = {
  chrome: v(111),
  edge: v(111),
  firefox: v(114),
  safari: v(16, 4),
  ios_saf: v(16, 4),
}

/** The sheet through this config's CSS plugins, then lightningcss as Vite minifies. */
function compilato(): string {
  let css = FOGLIO
  for (const p of config.plugins?.flat() ?? []) {
    if (p && typeof p === "object" && "transform" in p && typeof p.transform === "function") {
      const fuori = (p.transform as (c: string, id: string) => { code: string } | null)(
        css,
        "/src/stili/consegna/astrolog.css",
      )
      if (fuori) css = fuori.code
    }
  }
  const codice = Buffer.from(css)
  return transform({
    filename: "astrolog.css",
    code: codice,
    minify: true,
    targets: DESTINAZIONI,
  }).code.toString()
}

const conta = (testo: string, r: RegExp) => testo.match(r)?.length ?? 0

describe("il foglio compilato", () => {
  const uscita = compilato()

  it("tiene ogni backdrop-filter senza prefisso, e il prefisso per Safari", () => {
    const prima = conta(FOGLIO, SENZA_PREFISSO)
    expect(prima).toBeGreaterThan(0)
    expect(conta(uscita, SENZA_PREFISSO)).toBe(prima)
    expect(conta(uscita, CON_PREFISSO)).toBeGreaterThanOrEqual(prima)
  })

  it("lightningcss resta: i prefissi che aggiunge per Safari arrivano", () => {
    expect(uscita).toContain("-webkit-user-select:none")
  })
})

describe("senzaDoppioneWebkit", () => {
  it("toglie il prefissato solo dove la regola scrive anche l'altro", () => {
    const css =
      ".a{backdrop-filter:var(--v);-webkit-backdrop-filter:var(--v)}.b{-webkit-backdrop-filter:blur(2px)}"
    expect(senzaDoppioneWebkit(css)).toBe(
      ".a{backdrop-filter:var(--v);}.b{-webkit-backdrop-filter:blur(2px)}",
    )
  })
})
