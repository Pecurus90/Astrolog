// @vitest-environment jsdom
/** `src/memoriaDelBrowser.ts`: legge, scrive, dimentica, e tace se il browser rifiuta. */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import { lettoDalBrowser, scrittoNelBrowser } from "../src/memoriaDelBrowser"

beforeEach(() => localStorage.clear())
afterEach(() => vi.restoreAllMocks())

describe("memoria del browser", () => {
  it("scrive, rilegge e dimentica con null", () => {
    expect(lettoDalBrowser("k")).toBeNull()
    scrittoNelBrowser("k", "v")
    expect(lettoDalBrowser("k")).toBe("v")
    scrittoNelBrowser("k", null)
    expect(localStorage.getItem("k")).toBeNull()
  })

  it("una finestra privata che rifiuta: niente letto, niente errore", () => {
    const no = () => {
      throw new DOMException("no", "SecurityError")
    }
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(no)
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(no)
    vi.spyOn(Storage.prototype, "removeItem").mockImplementation(no)
    expect(lettoDalBrowser("k")).toBeNull()
    expect(() => scrittoNelBrowser("k", "v")).not.toThrow()
    expect(() => scrittoNelBrowser("k", null)).not.toThrow()
  })
})
