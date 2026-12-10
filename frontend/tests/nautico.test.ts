/**
 * «Nautico» ha un senso solo, quello della convenzione (USNO: crepuscolo nautico = Sole fra -6 e
 * -12 gradi). La finestra delle notti senza buio astronomico e' il Sole sotto -12: Notti e Meteo
 * dicono i gradi, non «buio nautico» (Marco, Issue #141).
 */
import { describe, expect, it as caso } from "vitest"

import { en } from "../src/i18n/en"
import { it } from "../src/i18n/it"

const CHIAVI = [
  "nights.sky.nautical",
  "nights.sky.nautical.one",
  "nights.sky.nautical.short",
  "nights.sky.nautical.short.one",
  "meteo.night.label.nautical",
  "meteo.facts.window.nautical",
  "meteo.facts.window.sun_down.note",
] as const

describe("la finestra col Sole sotto -12 gradi", () => {
  caso.each(CHIAVI)("%s dice i gradi, non il nautico", (chiave) => {
    expect(it[chiave]).toContain("−12°")
    expect(it[chiave].toLowerCase()).not.toContain("nautic")
    expect(en[chiave]).toContain("−12°")
    expect(en[chiave].toLowerCase()).not.toContain("nautical")
  })
})
