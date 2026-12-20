/**
 * Il numero di un campo scritto a mano: la virgola vale il punto, vuoto o non numero non e' un
 * numero (la soglia resta com'era).
 */
import { describe, expect, it } from "vitest"

import { numeroScritto } from "../src/scritto"

describe("numeroScritto", () => {
  it("legge la virgola come punto decimale", () => {
    expect(numeroScritto("2,5")).toBe(2.5)
    expect(numeroScritto("3.25")).toBe(3.25)
  })

  it("vuoto o non numero: nessun numero", () => {
    expect(numeroScritto("")).toBeUndefined()
    expect(numeroScritto("   ")).toBeUndefined()
    expect(numeroScritto("abc")).toBeUndefined()
  })
})
